"""Store and read checked card snapshots for the public renderer."""
from datetime import date
from pathlib import Path
import hashlib
import json
import re
import subprocess

from venues import identity


def git_read(ref, path, *, optional=False):
    result=subprocess.run(['git','show',ref+':'+path],capture_output=True)
    if optional and result.returncode:
        return None
    if result.returncode:
        raise ValueError('Saved display card is unavailable: '+path)
    return result.stdout


def parse_page(page):
    match=re.search(r'const races=(.*);\nconst body=',page)
    if not match:
        raise ValueError('Published card missing')
    races=json.loads(match[1])
    if not isinstance(races,list) or not races:
        raise ValueError('Empty published card')
    return races


def read_published(ref):
    raw=git_read(ref,'fallback/cards/current.json',optional=True)
    if raw is None:
        return None
    pointer=json.loads(raw)
    target=date.fromisoformat(pointer['target_date'])
    expected='fallback/cards/'+target.strftime('%Y%m%d')+'/runs/'+pointer['revision']+'.json'
    if (pointer.get('schema_version')!=1 or pointer.get('provider') not in ('winticket','kdreams')
            or not re.fullmatch(r'run-\d+-\d+',pointer['revision']) or pointer['path']!=expected):
        raise ValueError('Invalid saved card pointer')
    payload=git_read(ref,expected)
    if hashlib.sha256(payload).hexdigest()!=pointer['sha256']:
        raise ValueError('Saved card checksum differs')
    card=json.loads(payload)
    if card.get('schema_version')!=1 or card.get('provider')!=pointer.get('provider') or card.get('target_date')!=target.isoformat():
        raise ValueError('Saved card date/provider differs')
    races=parse_page(card['html'])
    if any(identity(r['source'])['date']!=target.strftime('%Y%m%d') for r in races):
        raise ValueError('Saved card has another race date')
    return card,races,target.isoformat()


def page_date(page):
    days={identity(race['source'])['date'] for race in parse_page(page)}
    if len(days)!=1:
        raise ValueError('Mixed race dates')
    return days.pop()


def materialize_card(card,site):
    day=card['target_date'].replace('-','');site=Path(site)
    if page_date(card['html'])!=day:
        raise ValueError('Saved card date mismatch')
    current=site/'index.html'
    if current.exists() and page_date(current.read_text())>day:
        raise ValueError('Refusing to regress the public top page')
    dated=site/('line'+day+'.html');dated.mkdir(parents=True,exist_ok=True)
    current.write_text(card['html']);(dated/'index.html').write_text(card['html'])
    for name,body in card['assets'].items():
        if name not in ('media.json','odds.json','odds-config.json','rakuten-marks.json','rider-identities.json','rider-details.json'):
            raise ValueError('Unexpected display asset')
        (dated/name).write_text(body)
