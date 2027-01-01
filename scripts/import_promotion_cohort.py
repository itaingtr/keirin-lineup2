"""Register a checked semester cohort in existing immutable rider/promotion stores."""
import argparse,json
from pathlib import Path
from datetime import datetime,timezone
from promotion_cohort import read_checked,immutable,encode,require
from rider_history import read_index,read_player,save_player,merge_meetings,_previous_meetings,person,HistoryConflict
from promotions import read_index as read_promotions,read_person,merge_supplement

def register(site,term='202701'):
 site=Path(site);root=site/'promotion-cohorts'/term;pointer=json.loads((root/'current.json').read_text())
 require(len(pointer['players'])==pointer['expected_players'],'Cohort collection is incomplete')
 rows=[read_checked(site,ref) for ref in pointer['players']];index=read_index(site);promos=read_promotions(site)
 for row in rows:
  identifier=row['player_id'];require(row['identity_verified'] and row['identity_source_url']=='https://keirin-alpha.com/racers/'+identifier+'.html','Registration lacks verified source')
  old=index['players'].get(identifier);require(not old or person(old)==person(row),'Stored registration identity differs')
  observed=_previous_meetings({'meetings':[m for m in row['pre_meetings'] if m.get('provider')=='kdreams']})
  previous=read_player(site,old)['meetings'] if old else []
  try:merged=merge_meetings(previous,observed)
  except HistoryConflict as error:
   print('KEEP CHECKED HISTORY',identifier,str(error),flush=True);merged=previous
  save_player(site,index,row,merged,checked=(old or {}).get('checked_contexts',[]),pending=(old or {}).get('pending_contexts',[]))
  old_p=promos['players'].get(identifier)
  facts=read_person(site,old_p) if old_p else {'schema_version':1,'provider':'keirin-alpha','parser_version':2,'player_id':identifier,'name':row['name'],'period':str(row['period']),'source_url':row['identity_source_url'],'observed_at':datetime.now(timezone.utc).isoformat(),'class_history':[],'events':[]}
  require(person(facts)==person(row),'Promotion registration identity differs')
  event={**row['promotion'],'score':None,'score_status':'unavailable'}
  facts=merge_supplement(facts,{'name':row['name'],'period':str(row['period']),'events':[event],'supersedes':[pointer['term']] if event['kind']=='special' else []})
  year,month=map(int,pointer['term'].split('-')[:2]);require(month in (1,7),'Invalid promotion semester')
  previous_start=f'{year-1 if month==1 else year:04}-{7 if month==1 else 1:02}-01'
  facts['term_classes']={'previous_start':previous_start,'previous_class':'A','current_start':pointer['term'],'current_class':'S'}
  facts['cohort_ref']={'path':str(root.relative_to(site)/'current.json'),'baseline_cutoff':pointer['baseline_cutoff']}
  ref=immutable(site,'promotions/'+identifier,facts);promos['players'][identifier]={**ref,'contexts':sorted(set((old_p or {}).get('contexts',[])+['cohort:'+term]))}
 (site/'rider-history/current.json').write_text(encode(index));(site/'promotions/current.json').write_text(encode(promos))
 return len(rows)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--site',type=Path,default=Path('site'));p.add_argument('--term',default='202701');a=p.parse_args();print('REGISTERED PROMOTION COHORT',register(a.site,a.term))
