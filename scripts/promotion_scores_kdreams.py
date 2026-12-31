"""Verify the exact first-S entry score using public K Dreams cards."""
from pathlib import Path
from datetime import date,datetime,timezone,timedelta
import json,sys
from urllib.error import HTTPError
from kdreams_provider import fetch,parse_schedule,parse_players,Document,compact,race_identity,_title
from source_http import cells
from promotions import require,merge_supplement
path=Path(sys.argv[1]);records=json.loads(path.read_text());cache={}
def read(url):
 if url not in cache:cache[url]=fetch(url)[0]
 return cache[url]
supplement=json.loads(Path('site/promotions/supplements.json').read_text())['players']
records=[merge_supplement(person,supplement.get(person['player_id'])) for person in records]
for person in records:
 for first in person.get('first_s_dates',[]):
  day=date.fromisoformat(first['date']);candidates=[e for e in person['events'] if abs((date.fromisoformat(e['date'])-day).days)<=180]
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
      matches.append((f"{p['score']:.2f}",url))
   require(len(matches)==1,'First S score unavailable or ambiguous')
   value,url=matches[0];event.update(score=value,score_status='first_s_entry',score_source_url=url,score_race_date=day.strftime('%Y%m%d'),score_observed_at=datetime.now(timezone.utc).isoformat())
   print('FIRST S SCORE VERIFIED',person['player_id'],day,value,flush=True)
  except HTTPError as error:
   if error.code in (401,403,429):raise
   print('FIRST S SCORE PENDING',person['player_id'],str(error),flush=True)
  except ValueError as error:print('FIRST S SCORE PENDING',person['player_id'],str(error),flush=True)
path.write_text(json.dumps(records,ensure_ascii=False,separators=(',',':')))
