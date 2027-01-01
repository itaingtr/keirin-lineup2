"""Collect verified first-S entry snapshots and their preceding ten meetings.

Input is a reviewed, identity-checked semester roster. Only K Dreams is fetched.
"""
from concurrent.futures import ThreadPoolExecutor,as_completed
from copy import deepcopy
from datetime import date
from pathlib import Path
import argparse,json
from collect_promotion_cohort import Reader,previous_person,CODES
from kdreams_provider import parse_schedule,parse_players,_title
from promotion_cohort import require,compact,immutable,encode,read_checked

def collect(person,reader,cutoff):
 p=deepcopy(person);first=p.get('first_s');entry=None;meetings=[];errors=[]
 try:
  require(first,'First S entry date unavailable')
  day=date.fromisoformat(first['date']);calendar=f'https://keirin.kdreams.jp/racecard/{day:%Y/%m/%d}/'
  doc,_=reader.read(calendar);schedule=parse_schedule(doc,calendar,day);found=[]
  for m in schedule:
   if compact(m['venue'])!=compact(first['venue']):continue
   for url in m['urls']:
    doc,stamp=reader.read(url)
    title=compact(_title(doc,url))
    if any(c in title for c in ('A級','L級','ガールズ')):continue
    matches=[x for x in parse_players(doc,expected_classes={'S1','S2','SS'},partial=True) if compact(x['name'])==compact(p['name']) and int(x['period'])==int(p['period'])]
    if not matches:continue
    require(len(matches)==1 and (not matches[0].get('player_id') or matches[0]['player_id']==p['player_id']),'First S identity differs')
    x=matches[0];_,prior=previous_person(doc,url,stamp,p)
    found.append(({'source_date':first['date'],'source_url':url,'provider':'kdreams','observed_at':stamp,'stats':x['stats'],'score':x['score'],'total_starts':x.get('total_starts'),'age':x.get('age'),'style':x.get('style'),'scope':'S級初出走時の出走表'},prior))
  require(len(found)==1,'First S entry unavailable or ambiguous');entry,meetings=found[0]
  seen=set()
  for step in range(5):
   if len({(m['venue_code'],m['start_date']) for m in meetings})>=10:break
   older=min(meetings,key=lambda m:m['start_date']);days=[d for d in older['days'] if d.get('race_number') and not d.get('unavailable')];require(days,'Earlier race coordinates unavailable');last=days[-1];cursor=(last['race_date'],older['venue_code'],last['race_number'])
   if cursor in seen:break
   seen.add(cursor);url,doc,stamp,_=reader.card(*cursor);_,prior=previous_person(doc,url,stamp,p);require(prior,'Earlier meetings unavailable');meetings.extend(prior)
 except Exception as e:errors.append(type(e).__name__+': '+str(e)[:200])
 merged={}
 for m in meetings:
  if all(d['race_date']<first['date'] for d in m['days']):merged[m['venue_code'],m['start_date']]=m
 if not p.get('pre_meetings'):p['pre_meetings']=sorted(merged.values(),key=lambda m:m['start_date'])[-10:]
 p.update(promotion_entry=entry,promotion_entry_status='verified' if entry else 'pending',entry_collection_errors=errors)
 p.setdefault('baseline',None);p.setdefault('baseline_status','pending');p.setdefault('a_meetings',[m for m in p['pre_meetings'] if all(d['race_type'].startswith('A級') for d in m['days'])]);p.setdefault('history_status','complete' if len(p['pre_meetings'])==10 else 'pending');p.setdefault('pre_history_before',first['date'] if first else p['promotion']['date'])
 return p

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--input',type=Path,required=True);parser.add_argument('--term',required=True);parser.add_argument('--site',type=Path,default=Path('site'));parser.add_argument('--cache',type=Path,required=True);a=parser.parse_args();rows=json.loads(a.input.read_text());first=date(int(a.term[:4]),int(a.term[4:]),1);from datetime import timedelta
 cutoff=(first-timedelta(days=1)).isoformat();reader=Reader(a.cache);saved=[];root=a.site/'promotion-cohorts'/a.term;root.mkdir(parents=True,exist_ok=True)
 with ThreadPoolExecutor(max_workers=4) as pool:
  jobs={pool.submit(collect,p,reader,cutoff):p for p in rows}
  for job in as_completed(jobs):
   row=job.result();ref=immutable(a.site,'promotion-cohorts/'+a.term+'/players/'+row['player_id'],row);saved.append({k:row[k] for k in ('player_id','name','period')}|ref)
   print('ENTRY',len(saved),'/',len(rows),row['name'],row['promotion_entry_status'],'meetings',len(row['pre_meetings']),row['entry_collection_errors'],flush=True)
   index={'schema_version':1,'term':first.isoformat(),'baseline_cutoff':cutoff,'expected_players':len(rows),'roster_source':'https://keirin-alpha.com/shokyugo/','players':sorted(saved,key=lambda p:p['player_id'])};(root/'current.json').write_text(encode(index))
if __name__=='__main__':main()
