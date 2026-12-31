"""Append only validated public profile display facts; retain every older version."""
from pathlib import Path
from datetime import date,datetime,timezone
from urllib.parse import urlsplit
import argparse,hashlib,json,re
from display_json import encode
from promotions import read_index,require
from published_card import parse_page
p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--site',type=Path,default=Path('site'));a=p.parse_args()
races=parse_page((a.site/'index.html').read_text());members={p['playerId']:p for r in races for p in r['players'] if p.get('playerId')}
contexts={p['playerId']:r['venueCode']+':'+r['meetingStart'] for r in races for p in r['players'] if p.get('playerId')}
index=read_index(a.site);records=json.loads(a.input.read_text());require(bool(records),'No verified promotion profiles; preserve stock')
for row in records:
 identifier=row['player_id'];person=members.get(identifier)
 require(person and row['name']==person['name'] and str(row['period'])==str(person['period']),'Promotion import identity differs')
 require(row['schema_version']==1 and row['provider']=='keirin-alpha' and row['source_url']=='https://keirin-alpha.com/racers/'+identifier+'.html','Promotion import source differs')
 stamp=datetime.fromisoformat(row['observed_at']);require(stamp.tzinfo is not None and stamp<=datetime.now(timezone.utc),'Invalid promotion time')
 for e in row['events']:
  date.fromisoformat(e['date']);require(e['kind'] in ('regular','special'),'Unknown promotion kind')
  if e['score'] is not None:
   require(re.fullmatch(r'\d{2,3}\.\d{2}',e['score']),'Invalid entry score')
   url=urlsplit(e['score_source_url']);require(url.scheme=='https' and ((url.hostname=='keirin-alpha.com' and url.path.startswith('/kekka/')) or (url.hostname=='keirin.kdreams.jp' and '/racedetail/' in url.path)),'Invalid score source')
 payload=encode(row).encode();sha=hashlib.sha256(payload).hexdigest();relative=f'promotions/{identifier}/{sha}.json';path=a.site/relative;path.parent.mkdir(parents=True,exist_ok=True)
 if path.exists():require(path.read_bytes()==payload,'Immutable promotion facts differ')
 else:
  with path.open('xb') as f:f.write(payload)
 old=index['players'].get(identifier,{})
 index['players'][identifier]={'path':relative,'sha256':sha,'contexts':sorted(set(old.get('contexts',[])+[contexts[identifier]]))}
(a.site/'promotions/current.json').write_text(encode(index))
print('PROMOTION FACTS APPENDED',len(records),'riders',sum(len(r['events']) for r in records),'events',sum(e['score'] is not None for r in records for e in r['events']),'first-S scores')
