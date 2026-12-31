"""Verified A-to-S class transitions; immutable source facts, no inferred scores."""
from datetime import date,datetime,timezone
from pathlib import Path
from urllib.parse import urljoin,urlsplit
import hashlib,json,re,time
from calendar import monthrange
from urllib.error import HTTPError
from source_http import fetch,compact_text
from venues import identity
from display_json import encode

PREFIX='promotions'

def require(value,message):
    if not value:raise ValueError(message)

def profile_url(identifier):
    require(re.fullmatch(r'\d{6}',identifier) is not None,'Invalid promotion rider ID')
    return 'https://www.winticket.jp/keirin/cyclist/'+identifier

def parse(doc,person,url,observed):
    text=' '.join(doc.visible_text().split())
    compact=compact_text(text)
    identifier=person.get('playerId') or person.get('player_id')
    require(url==profile_url(identifier),'Promotion profile URL differs')
    require(compact_text(person['name'])+'選手のプロフィール' in compact,'Promotion profile name differs')
    require(re.search('登録番号'+identifier+r'(?:期別|登録期)'+str(person['period'])+'期',compact),'Promotion profile registration/period differs')
    histories=[]
    for li in doc.find_all('li'):
        value=compact_text(li.text())
        m=re.fullmatch(r'([AS]級[123S]班)\((\d{4})年(\d{1,2})月(\d{1,2})日\)(特別昇級|特別昇班)?',value)
        if m:
            when=date(int(m[2]),int(m[3]),int(m[4])).isoformat()
            histories.append({'class':m[1],'date':when,'special':m[5]=='特別昇級'})
    histories=sorted({(h['date'],h['class']):h for h in histories}.values(),key=lambda h:h['date'])
    require(histories,'Promotion class history unavailable')
    require(len({h['date'] for h in histories})==len(histories),'Conflicting promotion class dates')
    events=[]
    for previous,current in zip(histories,histories[1:]):
        if previous['class'].startswith('A') and current['class'].startswith('S'):
            events.append({'date':current['date'],'kind':'special' if current['special'] else 'regular',
                           'from_class':previous['class'],'to_class':current['class'],'score':None,'score_status':'unavailable'})
    # Smallest rendered meeting containers bind their score to literal race links.
    scores={}
    for anchor in doc.find_all('a'):
        href=urljoin(url,anchor.attrs.get('href',''))
        if '/racecard/' not in href:continue
        try:race=identity(href)
        except ValueError:continue
        container=anchor
        for _ in range(9):
            if container is None:break
            value=compact_text(container.visible_text())
            found=re.search(r'競走得点(\d{2,3}\.\d{2})',value)
            if found:
                links={urljoin(url,a.attrs.get('href','')) for a in container.find_all('a') if '/racecard/' in a.attrs.get('href','')}
                starts=set()
                for link in links:
                    try:starts.add(identity(link)['start'])
                    except ValueError:pass
                if len(starts)==1:
                    scores.setdefault(race['date'],{'value':found[1],'url':href,'race_date':race['date']})
                break
            container=container.parent
    for event in events:
        possible=[s for day,s in scores.items() if day>=event['date'].replace('-','')]
        if possible:
            first=min(possible,key=lambda s:s['race_date'])
            # The profile must still contain the preceding A meeting; otherwise
            # an old transition's first S entry may already have scrolled out.
            older=[day for day in scores if day<event['date'].replace('-','')]
            if older:
                event.update(score=first['value'],score_status='first_s_entry',score_source_url=first['url'],score_race_date=first['race_date'])
    return {'schema_version':1,'provider':'winticket','player_id':identifier,'name':person['name'],'period':str(person['period']),
            'source_url':url,'observed_at':observed,'class_history':histories,'events':events}

def read_index(site):
    path=Path(site)/PREFIX/'current.json'
    return json.loads(path.read_text()) if path.exists() else {'schema_version':1,'players':{}}

def read_person(site,entry):
    payload=(Path(site)/entry['path']).read_bytes()
    require(hashlib.sha256(payload).hexdigest()==entry['sha256'],'Promotion snapshot checksum differs')
    return json.loads(payload)

def collect(site,races,read=fetch):
    site=Path(site);index=read_index(site);changed=False;seen=set()
    for race in races:
        ctx=identity(race['source']);context=ctx['code']+':'+ctx['start']
        for player in race['players']:
            identifier=player.get('playerId')
            if not identifier or identifier in seen:continue
            seen.add(identifier);old=index['players'].get(identifier)
            if old and context in old.get('contexts',[]):
                prior=read_person(site,old)
                pending=any(e.get('score') is None and e['date']<=ctx['date'][:4]+'-'+ctx['date'][4:6]+'-'+ctx['date'][6:] for e in prior['events'])
                if not pending or prior['observed_at'][:10]==datetime.now(timezone.utc).date().isoformat():continue
            try:
                if read is fetch:time.sleep(.5)
                url=profile_url(identifier);doc,observed=read(url,[])
                data=parse(doc,player,url,observed);payload=encode(data).encode();digest=hashlib.sha256(payload).hexdigest()
                relative=f'{PREFIX}/{identifier}/{digest}.json';path=site/relative;path.parent.mkdir(parents=True,exist_ok=True)
                if not path.exists():
                    with path.open('xb') as handle:handle.write(payload)
                else:require(path.read_bytes()==payload,'Immutable promotion snapshot differs')
                index['players'][identifier]={'path':relative,'sha256':digest,'contexts':sorted(set((old or {}).get('contexts',[])+[context]))}
                changed=True;print('PROMOTION CHECKED',identifier,'events',len(data['events']),'scores',sum(e['score'] is not None for e in data['events']),flush=True)
            except Exception as error:
                print('PROMOTION PENDING',identifier,type(error).__name__,str(error)[:160],flush=True)
                if isinstance(error,HTTPError) and error.code in (401,403,429):
                    raise ValueError('Promotion provider denied access; stop source requests') from None
    if changed:
        (site/PREFIX/'current.json').write_text(encode(index))
    return changed

def merge_supplement(row,extra):
    if not extra:return row
    require((extra['name'],str(extra['period']))==(row['name'],str(row['period'])),'Supplement identity differs')
    events={e['date']:dict(e) for e in row['events'] if e['date'] not in extra.get('supersedes',[])}
    for e in extra['events']:
        saved=events.get(e['date'],{})
        events[e['date']]={**saved,**e}
        if not e.get('score') and saved.get('score'):
            for key in ('score','score_status','score_source_url','score_race_date','score_observed_at'):
                if key in saved:events[e['date']][key]=saved[key]
    return dict(row,events=sorted(events.values(),key=lambda e:e['date']))

def within_promotion_months(events,target):
    if not events:return False
    event=events[-1];promoted=date.fromisoformat(event['date'])
    month=promoted.month+3;year=promoted.year+(month-1)//12;month=(month-1)%12+1
    end=date(year,month,min(promoted.day,monthrange(year,month)[1]))
    first=event.get('score_race_date')
    start=min(promoted,date.fromisoformat(first[:4]+'-'+first[4:6]+'-'+first[6:])) if first else promoted
    return start<=target<end

def export(site,output,page,day):
    if day<'20261231':return page
    from published_card import parse_page
    from public_assets import publish_asset
    supplement_path=Path(site)/PREFIX/'supplements.json'
    supplements=json.loads(supplement_path.read_text())['players'] if supplement_path.exists() else {}
    index=read_index(site);data={};target=date.fromisoformat(day[:4]+'-'+day[4:6]+'-'+day[6:])
    previous_term=date(target.year if target.month>6 else target.year-1,1 if target.month>6 else 7,1).isoformat()
    current_term=date(target.year,7 if target.month>6 else 1,1).isoformat()
    for race in parse_page(page):
        for player in race['players']:
            identifier=player.get('playerId');entry=index['players'].get(identifier)
            extra=supplements.get(identifier)
            if not entry and not extra:continue
            row=read_person(site,entry) if entry else {'player_id':identifier,'name':extra['name'],'period':extra['period'],'events':[],'class_history':[]}
            if extra:
                row=merge_supplement(row,extra)
            require((row['player_id'],compact_text(row['name']),str(row['period']))==(identifier,compact_text(player['name']),str(player['period'])),'Promotion display identity differs')
            events=sorted([e for e in row['events'] if e['date']<=target.isoformat() or (e.get('score_race_date','99999999')<=day and e.get('score_status')=='first_s_entry')],key=lambda e:e['date'])
            classes=[h for h in row['class_history'] if h['date']<=previous_term]
            active=[h for h in row['class_history'] if h['date']<=target.isoformat()]
            currently_s=bool(active and active[-1]['class'].startswith('S'))
            previous_a=currently_s and bool((classes and classes[-1]['class'].startswith('A'))
                                           or any(e['date']>=current_term for e in events))
            term=row.get('term_classes',{})
            if term.get('current_start')==current_term:
                previous_a=term.get('current_class')=='S' and term.get('previous_class')=='A'
            elif term.get('current_start','9999')<current_term and any(e['date']==current_term for e in events):
                previous_a=term.get('current_class')=='A'
            if any((e['kind']=='special' or e.get('score_race_date','99999999')<=day) and e['date']>=current_term for e in events):previous_a=True
            data[identifier]={'events':events,'previous_a':previous_a,'recent_promotion':within_promotion_months(events,target),'name':row['name'],'period':row['period']}
    content=encode(data).replace('<','\\u003c')
    url=publish_asset(output,'promotion-display.js',(Path(site)/'promotion-display.js').read_bytes())
    page=page.replace('</head>','<script type="application/json" id="promotion-data">'+content+'</script><script src="'+url+'"></script></head>',1)
    return page
