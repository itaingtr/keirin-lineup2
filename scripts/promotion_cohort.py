"""Verified semester A-to-S directory with an immutable pre-promotion baseline."""
from pathlib import Path
from datetime import date,datetime,timezone
from copy import deepcopy
import argparse,hashlib,json,re,unicodedata
from display_json import encode
from venues import VENUES

FIELDS=('s','b','nige','makuri','sashi','mark')
CUTOFF='2026-12-31'
TERM='202701'
def require(value,message):
    if not value:raise ValueError(message)
def compact(value):return re.sub(r'\s+','',unicodedata.normalize('NFKC',str(value)))
def clean(value):return re.sub(r'【\d+†([^】]+)】',r'\1',value)
def source_profiles(folder,roster):
    wanted={(compact(p['name']),int(p['period'])):p for p in roster};out={}
    for path in sorted(Path(folder).glob('season-profiles-batch-*.txt')):
        text=path.read_text()
        chunks=re.split(r'(?m)(?=^競輪 .+\(https://keirin-alpha.com/racers/\d{6}\.html\))',text)
        for chunk in chunks:
            url=re.search(r'\(https://keirin-alpha.com/racers/(\d{6})\.html\)',chunk)
            if not url:continue
            lines=[clean(m[1]) for line in chunk.splitlines() if (m:=re.match(r'L\d+:\s?(.*)',line))]
            flat='\n'.join(lines)
            head=re.search(r'(?m)^# (.+)$',flat) or re.search(r'^競輪 (.+?)[（(]',chunk);period=re.search(r'(?m)^期\s*\|\s*(\d+)期',flat)
            registration=re.search(r'(?m)^登録番号\s*\|\s*(\d{6})',flat)
            if not (head and period and registration):continue
            key=(compact(head[1]),int(period[1]));require(key in wanted,'Profile not on reviewed cohort')
            require(registration[1]==url[1],'Profile registration differs')
            row=deepcopy(wanted[key]);row.update(player_id=url[1],identity_source_url='https://keirin-alpha.com/racers/'+url[1]+'.html',identity_verified=True)
            row['source_reference']=re.search(r'【([^】]+view\d+)】',chunk)[1]
            cls=re.search(r'(?m)^級班\s*\|\s*([AS][123S])',flat)
            row['profile_class']=cls[1] if cls else None
            birth=re.search(r'生年月日\s*\|\s*(\d{4})年(\d+)月(\d+)日',flat)
            if birth:row['birth_date']=date(*map(int,birth.groups())).isoformat()
            stats={}
            for key_,label in [('s','S（スタート）'),('b','B（バック先頭）'),('nige','逃げ'),('makuri','捲り'),('sashi','差し'),('mark','マーク')]:
                m=re.search(r'(?m)^\s*\* '+re.escape(label)+r' (\d+)\s*$',flat)
                stats[key_]=int(m[1]) if m else None
            score=re.search(r'今期の競走得点(\d{2,3}\.\d+)点',flat)
            score_day=re.search(r'(\d{1,2})月(\d{1,2})日時点',flat)
            row['profile_baseline_observation']={'stats':stats,'score':score[1] if score else None,'scope':'source_profile_counts','source_url':row['identity_source_url'],'source_data_date':date(2026,int(score_day[1]),int(score_day[2])).isoformat() if score_day else None}
            events=[]
            for m in re.finditer(r'(\d{4})年(\d+)月(\d+)日からS級([12])班です[（(]A級([12])班から昇級',flat):
                when=date(*map(int,m.groups()[:3])).isoformat();events.append({'date':when,'kind':'regular' if when=='2027-01-01' else 'special','from_class':'A'+m[5],'to_class':'S'+m[4]})
            row['events']=events
            starts=[];inside=False
            for line in lines:
                if line=='## 最近の成績':inside=True;continue
                if inside and line.startswith('## '):break
                if not inside or '|' not in line:continue
                cells=[c.strip() for c in line.split('|')]
                if len(cells)!=6:continue
                day=re.fullmatch(r'(\d{1,2})/(\d{1,2})',cells[0]);race=re.fullmatch(r'(.+?)(\d{1,2})R',cells[1])
                if not day or not race:continue
                when=date(2026,int(day[1]),int(day[2])).isoformat()
                if when>CUTOFF:continue
                kind=unicodedata.normalize('NFKC',cells[2]);rank=re.fullmatch(r'([1-9])着',cells[4])
                starts.append({'race_date':when,'venue':race[1].strip(),'race_number':int(race[2]),'race_type':kind,'order':int(rank[1]) if rank else None,'accident':None if rank else cells[4],'finish_label':cells[5],'source_url':row['identity_source_url']})
            row['profile_starts']=starts
            out[row['name']]=row
    return out

def immutable(root,relative,data):
    payload=encode(data).encode();sha=hashlib.sha256(payload).hexdigest();name=relative+'/'+sha+'.json';path=Path(root)/name
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():require(path.read_bytes()==payload,'Immutable cohort record differs')
    else:path.write_bytes(payload)
    return {'path':name,'sha256':sha}

def read_checked(site,ref):
    raw=(Path(site)/ref['path']).read_bytes();require(hashlib.sha256(raw).hexdigest()==ref['sha256'],'Cohort checksum differs');return json.loads(raw)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--profiles',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    source=json.loads(a.source.read_text());profiles=source_profiles(a.profiles,source['players'])
    data={**source,'term':'2027-01-01','baseline_cutoff':CUTOFF,'players':[profiles.get(p['name'],p) for p in source['players']]}
    a.output.write_text(encode(data));print('COHORT IDENTITIES',len(profiles),'/',len(data['players']))


def export_cohort(site,output):
    from published_card import parse_page
    from public_assets import asset_version
    from venues import identity
    site,output=Path(site),Path(output);pointer=site/'promotion-cohorts'/TERM/'current.json'
    if not pointer.exists():return None
    index=json.loads(pointer.read_text());require(len(index['players'])==index.get('expected_players',len(index['players'])),'Promotion cohort collection is not complete');rows=[];people={};ids=set()
    for ref in index['players']:
        row=read_checked(site,ref)
        require((row['player_id'],row['name'],int(row['period']))==(ref['player_id'],ref['name'],int(ref['period'])),'Cohort reference identity differs')
        require(re.fullmatch(r'\d{6}',row['player_id']) and row.get('identity_verified') is True and row['identity_source_url']=='https://keirin-alpha.com/racers/'+row['player_id']+'.html','Unverified promotion identity')
        require(row['player_id'] not in ids,'Duplicate promoted registration');ids.add(row['player_id'])
        baseline=row.get('baseline')
        if baseline:
            require(isinstance(baseline.get('stats'),list) and len(baseline['stats'])==6 and all(type(n) is int and n>=0 for n in baseline['stats']),'Invalid fixed A counts')
            require(type(baseline.get('score')) in (int,float) and 0<baseline['score']<200,'Invalid fixed A score')
        require(not baseline or baseline['as_of']==CUTOFF and baseline['source_date']<=CUTOFF,'Fixed A baseline crosses cutoff')
        p={k:deepcopy(row.get(k)) for k in ('player_id','name','period','prefecture','birth_date','promotion','baseline','baseline_status','history_status','a_meetings','pre_meetings','pre_history_before','identity_source_url')}
        if not p['promotion']:p['promotion']={'date':'2027-01-01','kind':'regular','from_class':row['previous_class'],'to_class':row['announced_class']}
        people[compact(p['name']),int(p['period'])]=p;rows.append(p)
    # Reuse only exact, observed S-class entries after this class transition.
    # The fixed A snapshot is never recomputed by daily exports.
    for path in sorted(site.glob('line*.html/index.html')):
        try:races=parse_page(path.read_text())
        except (ValueError,OSError):continue
        for race in races:
            kind=compact(race.get('raceType',''))
            if not kind.startswith('S級'):continue
            ident=identity(race['source']);day=ident['date'];actual=day[:4]+'-'+day[4:6]+'-'+day[6:]
            for member in race['players']:
                p=people.get((compact(member['name']),int(member['period'])))
                if not p:continue
                if member.get('playerId') and member['playerId']!=p['player_id']:continue
                if (date.fromisoformat(actual)-date.fromisoformat(p['promotion']['date'])).days < -7:continue
                p['latest_s']={'date':actual,'source_url':race['source'],'stats':deepcopy(member['stats']),'score':member.get('rawScore'),'meeting_results':deepcopy(member.get('meetingResults',[])),'age':member.get('age'),'style':member.get('style')}
    # Standard read-only catalogue provides the same profile/count display and
    # pinned rider-history references used by 全選手成績.
    catalogue=output/'daily-results/riders.json'
    stock={p['player_id']:p for p in json.loads(catalogue.read_text()).get('players',[])} if catalogue.exists() else {}
    for p in rows:
        saved=stock.get(p['player_id'])
        if saved and compact(saved['name'])==compact(p['name']) and int(saved['period'])==int(p['period']):
            for key in ('age','style','history_ref','recent_meetings'):p[key]=deepcopy(saved.get(key))
    destination=output/'promotion-riders';destination.mkdir(parents=True,exist_ok=True)
    data={'schema_version':1,'term':index['term'],'baseline_cutoff':CUTOFF,'roster_source':index['roster_source'],'players':rows}
    (destination/'202701.json').write_text(encode(data))
    page=(site/'promotion-riders/index.html').read_text()
    for name in ('app.js','style.css'):
        raw=(site/'promotion-riders'/name).read_bytes();(destination/name).write_bytes(raw);page=page.replace('./'+name+'"','./'+name+'?v='+asset_version(raw)+'"')
    (destination/'index.html').write_text(page)
    return {'players':len(rows),'fixed_baselines':sum(bool(p['baseline']) for p in rows),'ten_meetings':sum(len(p['pre_meetings'] or [])==10 for p in rows),'path':'promotion-riders/202701.json'}
