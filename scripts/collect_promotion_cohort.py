"""One-time bounded K Dreams collection for a reviewed semester promotion roster."""
from concurrent.futures import ThreadPoolExecutor,as_completed
from copy import deepcopy
from datetime import date,datetime,timezone
from pathlib import Path
import argparse,hashlib,json,re,threading,time
from urllib.error import HTTPError
from kdreams_provider import fetch,parse_schedule,parse_players,race_identity,_title,classes
from source_http import Document,cells
from previous_meetings import _meeting,_profile
from promotion_cohort import require,compact,immutable,encode,CUTOFF,TERM
from venues import VENUES

class Reader:
 def __init__(self,folder):
  self.folder=Path(folder);self.folder.mkdir(parents=True,exist_ok=True);self.locks={};self.guard=threading.Lock();self.stopped=threading.Event()
 def read(self,url):
  require(url.startswith('https://keirin.kdreams.jp/'),'Unexpected cohort source')
  with self.guard:lock=self.locks.setdefault(url,threading.Lock())
  with lock:
   key=hashlib.sha256(url.encode()).hexdigest();path=self.folder/(key+'.json')
   if path.exists():data=json.loads(path.read_text());return Document(data['html']).root,data['observed_at']
   require(not self.stopped.is_set(),'Source collection stopped after provider denial')
   try:doc,stamp=fetch(url)
   except HTTPError as e:
    if e.code in (401,403,429):self.stopped.set()
    raise
   # Preserve exact source body only in the task cache; publish normalized facts.
   # fetch returns the parsed DOM, so keep a lossless HTML serialization for reuse.
   def html(n):
    from html import escape
    if isinstance(n,str):return escape(n)
    if not n.tag:return ''.join(html(c) for c in n.children)
    attrs=''.join(' '+k+'="'+escape(v or '',quote=True)+'"' for k,v in n.attrs.items())
    return '<'+n.tag+attrs+'>'+''.join(html(c) for c in n.children)+('' if n.tag in Document.VOID else '</'+n.tag+'>')
   path.write_text(encode({'url':url,'observed_at':stamp,'html':html(doc)}));time.sleep(.15)
   return doc,stamp
 def card(self,day,code,number):
  target=date.fromisoformat(day);url=f'https://keirin.kdreams.jp/racecard/{target:%Y/%m/%d}/'
  doc,_=self.read(url);meetings=parse_schedule(doc,url,target)
  candidates=[(m,u) for m in meetings for u in m['urls'] if race_identity(u)['code']==code]
  require(candidates,'Requested historical venue unavailable')
  exact=[(m,u) for m,u in candidates if race_identity(u)['race']==number]
  if not exact:
   # The calendar sometimes links only 1R. Keep its literal event/day/delay,
   # change just the observed race number, then verify K's title and full row.
   m,u=candidates[0];exact=[(m,u[:-3]+f'{number:02}/')]
  require(len(set(u for _,u in exact))==1,'Ambiguous historical calendar race')
  meeting,source=exact[0];doc,stamp=self.read(source);_title(doc,source)
  return source,doc,stamp,meeting['grade_code']

CODES={compact(v[0]):k for k,v in VENUES.items()};CODES.update({'平':'13','いわき平':'13','前橋':'22'})
def profile_meetings(person,before):
 starts=sorted((deepcopy(d) for d in person['profile_starts'] if d['race_type'].startswith(('A級','S級')) and d['race_date']<before and d['race_date']<=CUTOFF),key=lambda d:d['race_date'])
 groups=[]
 for d in starts:
  code=CODES.get(compact(d['venue']));require(code,'Unknown profile venue '+d['venue'])
  d.update(player_id=person['player_id'],provider='keirin-alpha',race_id=f"{d['race_number']:02}{code}{d['race_date'].replace('-','')}",video_url=None,home=None,back=None,start=None,final_half_record=None)
  if not groups or groups[-1]['venue_code']!=code or (date.fromisoformat(d['race_date'])-date.fromisoformat(groups[-1]['days'][-1]['race_date'])).days>3:
   groups.append({'venue':VENUES[code][0],'venue_code':code,'grade_code':None,'start_date':d['race_date'],'start_date_inferred':True,'provider':'keirin-alpha','days':[]})
  groups[-1]['days'].append(d)
 return groups

def previous_person(doc,source,stamp,person):
 ident=race_identity(source);players=parse_players(doc,expected_classes={'A1','A2','A3','S1','S2','SS'},partial=True)
 matches=[p for p in players if compact(p['name'])==compact(person['name']) and p['period']==int(person['period'])]
 require(len(matches)==1,'Historical entry car/name/period differs')
 player=matches[0];require(not player.get('player_id') or player['player_id']==person['player_id'],'Public registration differs')
 tables=[t for t in doc.find_all('table') if 'past_racecard_table' in classes(t)];require(len(tables)==1,'Historical previous table unavailable')
 found=[]
 for row in tables[0].find_all('tr'):
  vs=cells(row);numbers=[compact(c.text()) for c in vs if 'num' in classes(c)]
  if numbers!=[str(player['no'])]:continue
  ix=[i for i,c in enumerate(vs) if 'rider' in classes(c)];require(len(ix)==1,'Historical rider cell ambiguous');i=ix[0]
  name,period=_profile(vs[i].text());require(name==compact(person['name']) and period==int(person['period']),'Historical table identity differs')
  for offset in (4,3):
   try:
    m=_meeting(vs[i+offset],date.fromisoformat(ident['start'][:4]+'-'+ident['start'][4:6]+'-'+ident['start'][6:]),person['player_id'],source,stamp)
    if m and m['venue_code'] and all(compact(d['race_type']).startswith(('A級','S級')) for d in m['days']):m['provider']='kdreams';found.append(m)
   except ValueError as error:print('COHORT MEETING PENDING',person['name'],str(error),flush=True)
 return player,found

def collect_person(person,reader):
 person=deepcopy(person);special={'小玉拓真':'2026-12-11','池野健太':'2026-12-23','古賀勝大':'2026-12-23','一丸尚伍':'2026-12-23'}
 person['promotion']={'date':special.get(person['name'],'2027-01-01'),'kind':'special' if person['name'] in special else 'regular','from_class':person['previous_class'],'to_class':'S2' if person['name'] in special else person['announced_class'],'announced_class':person['announced_class'],'source_url':person['identity_source_url'] if person['name'] not in special else 'https://keirin-jinsei.jp/columns/news/kyuhan-2027-zenki-itsu-kimaru/'}
 before=person['promotion']['date']
 boundary=date.fromisoformat(before).toordinal()-7
 observed_s=[d['race_date'] for d in person['profile_starts'] if d['race_type'].startswith('S級') and boundary<=date.fromisoformat(d['race_date']).toordinal()<date.fromisoformat(before).toordinal()]
 if observed_s:before=min(observed_s)
 person['pre_history_before']=before
 groups=profile_meetings(person,before);require(groups,'No observed A-class meetings')
 a_groups=[m for m in groups if all(d['race_type'].startswith('A級') for d in m['days'])];require(a_groups,'No observed A-class starts')
 last=a_groups[-1]['days'][-1];baseline=None;errors=[];verified=[];cursor=(last['race_date'],a_groups[-1]['venue_code'],last['race_number']);seen=set()
 for step in range(7):
  if cursor in seen:break
  seen.add(cursor)
  try:
   source,doc,stamp,grade=reader.card(*cursor);player,previous=previous_person(doc,source,stamp,person)
   if baseline is None:
    require(cursor[0]<=CUTOFF and cursor[0]<before,'Baseline crosses promotion/cutoff')
    # This literal A race's primary table is the same four-month statistic
    # definition as the existing all-rider directory, never profile percentages.
    primary=[t for t in doc.find_all('table') if 'racecard_table' in classes(t) and '直近4ヶ月の成績' in compact(t.text()) and 'none' not in classes(t)]
    member_classes=[]
    for t in primary:
     for tr in t.find_all('tr'):
      vs=cells(tr)
      for i,c in enumerate(vs):
       if 'rider' in classes(c) and _profile(c.text())==(compact(person['name']),int(person['period'])):member_classes.append(compact(vs[i+1].text()))
    require(len(member_classes)==1 and member_classes[0] in ('A1','A2','A3'),'Baseline is not an A-class entry')
    baseline={'as_of':CUTOFF,'source_date':cursor[0],'provider':'kdreams','source_url':source,'observed_at':stamp,'scope':'直近4か月・A級最終確認出走表','stats':player['stats'],'score':player['score'],'total_starts':player.get('total_starts'),'age':player.get('age'),'style':player.get('style')}
    a_groups[-1]['grade_code']=grade
   require(previous,'No earlier identified meetings')
   verified.extend(previous)
   if len({(m['venue_code'],m['start_date']) for m in verified})>=10:break
   older=min(previous,key=lambda m:m['start_date']);days=[d for d in older['days'] if d.get('race_number') and not d.get('unavailable')]
   require(days,'Earlier A meeting has no verified race coordinates')
   d=days[-1];cursor=(d['race_date'],older['venue_code'],d['race_number'])
  except Exception as e:
   errors.append(type(e).__name__+': '+str(e)[:220]);break
 # Prefer K's complete meeting columns; a profile window may start mid-meeting.
 merged=[]
 for m in sorted([*groups,*verified],key=lambda m:(m['provider']=='kdreams',m['start_date'])):
  dates={d['race_date'] for d in m['days']};over=[i for i,x in enumerate(merged) if x['venue_code']==m['venue_code'] and dates & {d['race_date'] for d in x['days']}]
  for i in reversed(over):merged.pop(i)
  merged.append(m)
 merged=sorted((m for m in merged if all(d['race_date']<before and d['race_date']<=CUTOFF for d in m['days'])),key=lambda m:m['start_date'])[-10:]
 person.update(baseline=baseline,pre_meetings=merged,a_meetings=[m for m in merged if all(compact(d['race_type']).startswith('A級') for d in m['days'])],collection_errors=errors,history_status='complete' if len(merged)==10 else 'pending',baseline_status='verified' if baseline else 'pending')
 return person

def main():
 p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--site',type=Path,default=Path('site'));p.add_argument('--cache',type=Path,required=True);p.add_argument('--workers',type=int,default=4);a=p.parse_args()
 data=json.loads(a.input.read_text());require(len(data['players'])==111 and all(p.get('identity_verified') for p in data['players']),'Reviewed cohort is incomplete')
 root=a.site/'promotion-cohorts'/TERM;root.mkdir(parents=True,exist_ok=True);reader=Reader(a.cache);saved=[]
 with ThreadPoolExecutor(max_workers=min(4,a.workers)) as pool:
  tasks={pool.submit(collect_person,person,reader):person for person in data['players']}
  for task in as_completed(tasks):
   person=tasks[task]
   try:row=task.result()
   except Exception as e:row={**person,'baseline':None,'pre_meetings':[],'a_meetings':[],'history_status':'pending','baseline_status':'pending','collection_errors':[type(e).__name__+': '+str(e)[:240]]}
   ref=immutable(a.site,'promotion-cohorts/'+TERM+'/players/'+row['player_id'],row);saved.append({'player_id':row['player_id'],'name':row['name'],'period':row['period'],**ref})
   print('COHORT SAVED',len(saved),'/',len(data['players']),row['name'],'A meetings',len(row['pre_meetings']),'baseline',row['baseline_status'],row.get('collection_errors',[]),flush=True)
   checkpoint={'schema_version':1,'term':'2027-01-01','baseline_cutoff':CUTOFF,'expected_players':len(data['players']),'roster_source':data['source_url'],'players':sorted(saved,key=lambda p:p['player_id'])}
   (root/'current.json').write_text(encode(checkpoint))
 require(len(saved)==111,'Cohort collection is incomplete')
 print('COHORT COLLECTION DONE',len(saved),flush=True)
if __name__=='__main__':main()
