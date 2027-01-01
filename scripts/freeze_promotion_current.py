"""Save source-verified final semester observations without future refreshes."""
from concurrent.futures import ThreadPoolExecutor,as_completed
from copy import deepcopy
from pathlib import Path
import argparse,json,re,unicodedata
from collect_promotion_cohort import Reader,previous_person,CODES
from promotion_cohort import compact,require,encode,immutable,read_checked
from published_card import parse_page
from venues import identity

def collect(p,reader,day,venue,race):
 url,doc,stamp,_=reader.card(day,CODES[compact(venue)],race);player,meetings=previous_person(doc,url,stamp,p)
 return {'player_id':p['player_id'],'name':p['name'],'period':p['period'],'frozen_current':{'date':day,'source_url':url,'provider':'kdreams','observed_at':stamp,'stats':player['stats'],'score':player['score'],'total_starts':player.get('total_starts'),'age':player.get('age'),'style':player.get('style')},'frozen_previous_meetings':meetings}

def save_freeze(site,term,snapshot):
 """Commit a complete, identity-matched boundary snapshot to immutable records."""
 from promotion_cohort import adjacent
 site=Path(site);boundary=adjacent(term,1);expected=boundary[:4]+'-'+boundary[4:]+'-01'
 require(snapshot['as_of']==expected,'Freeze must be the next semester first day')
 pointer=site/'promotion-cohorts'/term/'current.json';index=json.loads(pointer.read_text());saved={p['player_id']:p for p in snapshot['players']}
 require(len(saved)==len(snapshot['players'])==len(index['players']),'Incomplete final semester snapshot')
 refs=[]
 for ref in index['players']:
  row=read_checked(site,ref);current=saved[row['player_id']]
  require((compact(current['name']),str(current['period']))==(compact(row['name']),str(row['period'])),'Frozen identity differs')
  require(current['frozen_current']['date']<=expected,'Frozen source is after boundary')
  if row.get('frozen_as_of'):
   require(row['frozen_as_of']==expected and row.get('frozen_current')==current['frozen_current'] and row.get('frozen_previous_meetings')==current['frozen_previous_meetings'],'Final semester snapshot is already frozen')
  row.update(frozen_current=current['frozen_current'],frozen_previous_meetings=current['frozen_previous_meetings'],frozen_as_of=expected)
  new=immutable(site,'promotion-cohorts/'+term+'/players/'+row['player_id'],row);refs.append({k:row[k] for k in ('player_id','name','period')}|new)
 index['players']=refs;index['frozen_as_of']=expected;pointer.write_text(encode(index))

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--roster',type=Path,required=True);parser.add_argument('--profiles',type=Path,required=True);parser.add_argument('--cache',type=Path,required=True);parser.add_argument('--output',type=Path,required=True);parser.add_argument('--as-of',required=True);parser.add_argument('--profile-pattern',default='cohort-profile-{player_id}.txt');a=parser.parse_args();rows=json.loads(a.roster.read_text());reader=Reader(a.cache);results=[]
 with ThreadPoolExecutor(max_workers=4) as pool:
  tasks={}
  for p in rows:
   text=(a.profiles/a.profile_pattern.format(player_id=p['player_id'])).read_text();text=re.sub(r'【\d+†([^】]+)】',r'\1',text);text=re.sub(r'(?m)^L\d+: ?', '',text);text=unicodedata.normalize('NFKC',text);starts=[]
   for match in re.finditer(r'(?m)^(\d{1,2})/(\d{1,2})\s*\|\s*(.+?)(\d+)R\s*\|\s*S級',text):
    month_day=match[1].zfill(2)+'-'+match[2].zfill(2);year=int(a.as_of[:4])-(month_day>a.as_of[5:]);day=str(year)+'-'+month_day
    if day<=a.as_of:starts.append((day,match[3].strip(),int(match[4])))
   require(starts,'No pre-cutoff S source '+p['name']);day,venue,race=max(starts);tasks[pool.submit(collect,p,reader,day,venue,race)]=p
  for task in as_completed(tasks):
   p=tasks[task]
   try:row=task.result();results.append(row);print('FROZEN',len(results),'/',len(rows),p['name'],row['frozen_current']['date'],flush=True)
   except Exception as e:print('FREEZE PENDING',p['name'],str(e),flush=True)
   a.output.write_text(encode({'as_of':a.as_of,'players':results}))
if __name__=='__main__':main()
