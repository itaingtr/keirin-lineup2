"""Verify the exact first-S entry score using public K Dreams cards."""
from pathlib import Path
from datetime import date,datetime,timezone,timedelta
import json,sys
from urllib.error import HTTPError
from kdreams_provider import fetch,parse_schedule,parse_players,Document,compact,race_identity,_title
from source_http import cells
from published_card import parse_page
from kdreams_provider import classes
import re
from promotions import require,merge_supplement
path=Path(sys.argv[1]);records=json.loads(path.read_text());cache={}
def read(url):
 if url not in cache:cache[url]=fetch(url)[0]
 return cache[url]
supplement=json.loads(Path('site/promotions/supplements.json').read_text())['players']
records=[merge_supplement(person,supplement.get(person['player_id'])) for person in records]
current={p['playerId']:r for r in parse_page(Path('site/index.html').read_text()) for p in r['players'] if p.get('playerId')}
def previous_a(doc,person):
 for table in doc.find_all('table'):
  if not all(label in compact(table.text()) for label in ('今場所成績','前場所成績','前々場所成績')):continue
  for row in table.find_all('tr'):
   values=cells(row);indexes=[i for i,c in enumerate(values) if 'rider' in classes(c) and compact(person['name']) in compact(c.text())]
   if len(indexes)!=1:continue
   i=indexes[0]
   if len(values)<=i+3:continue
   prior=compact(values[i+3].text());this=compact(values[i+2].text())
   if 'A級' in prior and 'S級' not in prior and not re.search(r'\d{1,2}/\d{1,2}',this):return True
 return False
for person in records:
 first_dates=list(person.get('first_s_dates',[]));race=current.get(person['player_id'])
 if race:
  raw=race['meetingStart'];start=date.fromisoformat(raw[:4]+'-'+raw[4:6]+'-'+raw[6:])
  if any(not e.get('score') and 0<=(date.fromisoformat(e['date'])-start).days<=7 for e in person['events']):
   first_dates.append({'date':start.isoformat(),'venue':race['venue'],'needs_previous_a':True})
 for first in first_dates:
  day=date.fromisoformat(first['date']);candidates=[e for e in person['events'] if -7<=(day-date.fromisoformat(e['date'])).days<=180]
  if not candidates:continue
  event=min(candidates,key=lambda e:abs((date.fromisoformat(e['date'])-day).days))
  if event.get('score'):continue
  try:
   calendar=f'https://keirin.kdreams.jp/racecard/{day:%Y/%m/%d}/'
   meetings=parse_schedule(read(calendar),calendar,day)
   matches=[]
   for meeting in meetings:
    if compact(meeting['venue'])!=compact(first['venue']):continue
    for url in meeting['urls']:
     doc=read(url);title=_title(doc,url)
     if 'S級' not in compact(title):continue
     players=parse_players(doc,expected_classes={'S1','S2','SS'},partial=True)
     for p in players:
      if p['name']!=compact(person['name']) or str(p['period'])!=str(person['period']):continue
      require(not p.get('player_id') or p['player_id']==person['player_id'],'First S entry ID differs')
      if first.get('needs_previous_a') and not previous_a(doc,person):continue
      raw_scores=[]
      for table in doc.find_all('table'):
       if '直近4ヶ月の成績' not in compact(table.text()):continue
       for row in table.find_all('tr'):
        values=cells(row)
        for i,c in enumerate(values):
         if 'rider' in classes(c) and compact(p['name']) in compact(c.text()) and len(values)>i+4:raw_scores.append(compact(values[i+4].text()))
      require(len(raw_scores)==1 and re.fullmatch(r'\d{2,3}\.\d{2}',raw_scores[0]),'Exact first S score column unavailable')
      matches.append((raw_scores[0],url))
   require(len(matches)==1,'First S score unavailable or ambiguous')
   value,url=matches[0];event.update(score=value,score_status='first_s_entry',score_source_url=url,score_race_date=day.strftime('%Y%m%d'),score_observed_at=datetime.now(timezone.utc).isoformat())
   if first.get('needs_previous_a'):event['first_s_evidence']='初日S級出走表・今場所未出走・前場所A級を本人行で照合'
   print('FIRST S SCORE VERIFIED',person['player_id'],day,value,flush=True)
  except HTTPError as error:
   if error.code in (401,403,429):raise
   print('FIRST S SCORE PENDING',person['player_id'],str(error),flush=True)
  except ValueError as error:print('FIRST S SCORE PENDING',person['player_id'],str(error),flush=True)
path.write_text(json.dumps(records,ensure_ascii=False,separators=(',',':')))
