"""Refresh only riders whose new meeting has not been checked yet."""
import argparse,json,os,time
from pathlib import Path
from urllib.request import Request,urlopen

from published_card import read_published
from rider_history import refresh_subset,known_histories,apply_official,apply_kdreams,encode,require
from ten_meetings import collect
from ten_preview import validate

REPOSITORY='itaingtr/keirin-lineup2'

def request_refresh(opener=urlopen, *, workflow='rider-history.yml'):
    require(os.environ.get('GITHUB_REPOSITORY')==REPOSITORY,'Wrong history-refresh repository')
    require(workflow in ('rider-history.yml','recent-flags.yml'),'Unexpected history worker')
    base='https://api.github.com/repos/'+REPOSITORY+'/actions/workflows/'+workflow
    headers={'Authorization':'Bearer '+os.environ['GITHUB_TOKEN'],'Accept':'application/vnd.github+json',
             'Content-Type':'application/json','X-GitHub-Api-Version':'2022-11-28'}
    with opener(Request(base+'/runs?per_page=20',headers=headers),timeout=30) as response:
        runs=json.load(response).get('workflow_runs',[])
    if any(row.get('status') in ('in_progress','queued','waiting','pending','requested') for row in runs):
        print('SHARED HISTORY REFRESH already active',flush=True);return False
    with opener(Request(base+'/dispatches',data=b'{"ref":"main","inputs":{}}',headers=headers,method='POST'),timeout=30) as response:
        require(response.status==204,'Shared history refresh was not accepted')
    print('SHARED HISTORY REFRESH queued',flush=True);return True

def collect_batch(site,card,races,*,provider=None):
    if os.environ.get('KEIRIN_SOURCE_POLICY')=='kdreams':
        require(provider in (None,'kdreams'),'K-only source policy forbids official history reads')
    provider=provider or ('kdreams' if os.environ.get('KEIRIN_SOURCE_POLICY')=='kdreams' else 'keirin.jp')
    require(provider in ('keirin.jp','kdreams'),'Unknown history source policy')
    if provider=='kdreams':
        from previous_flags import _person
        valid=[]
        for race in races:
            if all(_person(p,'playerId' if 'playerId' in p else 'player_id') is not None
                   or not p.get('playerId') and not p.get('player_id') and card['target_date'] >= '2027-01-01'
                   for p in race['players']):valid.append(race)
            else:print('K HISTORY RACE PENDING stable rider identity unavailable',race['source'],flush=True)
        races=valid
    selected=refresh_subset(site,races,provider=provider)
    if not selected:
        print('SHARED HISTORY REFRESH no missing meeting contexts; source_reads=0',flush=True)
        return {'data':None,'races':[]}
    if provider=='kdreams':
        from previous_meetings import collect as collect_previous
        from previous_daily import load_daily
        try:previous=load_daily(site,card['target_date'].replace('-',''),card['html'])
        except (ValueError,OSError):previous=None
        cached={r['source_url']:r for r in (previous or {}).get('races',[])}
        pending={p['player_id'] for p in (previous or {}).get('pending_history',[])}
        # K validates the full published roster before projecting riders.
        needed={r['source'] for r in selected}
        selected=[r for r in races if r['source'] in needed]
        batches=[]
        for race in selected:
            try:
                saved=cached.get(race['source'])
                receipts=[s for s in (previous or {}).get('sources',[])
                          if s.get('provider')=='kdreams' and s.get('kind')=='previous_meetings' and s.get('url')==race['source']]
                if saved and receipts and all(p['player_id'] not in pending and not p.get('unavailable_meetings') for p in saved['players']):
                    batches.append({'schema_version':1,'provider':'kdreams','target_date':card['target_date'],
                                    'races':[saved],'sources':receipts})
                    print('K HISTORY REUSED checked previous-meeting snapshot',race['source'],flush=True)
                else:
                    if batches:time.sleep(1)
                    batches.append(collect_previous([race],card['target_date'],allow_partial=True))
            except Exception as error:
                print('K HISTORY RACE PENDING',race['source'],type(error).__name__,str(error)[:220],flush=True)
        successful={r['source_url'] for b in batches for r in b['races']}
        selected=[r for r in selected if r['source'] in successful]
        if not selected:return {'data':None,'races':[]}
        data={'schema_version':1,'provider':'kdreams','target_date':card['target_date'],
              'races':[r for b in batches for r in b['races']],
              'sources':[s for b in batches for s in b.get('sources',[])]}
    else:
        known=known_histories(site,selected)
        data=collect(selected,card['target_date'],known=known)
    page='const races='+json.dumps(selected,ensure_ascii=False,separators=(',',':'))+';\nconst body='
    validate(data,page)
    return {'data':data,'races':selected}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('request','collect','apply'))
    parser.add_argument('--site',type=Path,default=Path('site'))
    parser.add_argument('--output',type=Path)
    parser.add_argument('--input',type=Path)
    parser.add_argument('--provider',choices=('keirin.jp','kdreams'))
    args=parser.parse_args()
    if args.mode=='request':request_refresh();return
    if args.mode=='collect':
        card,races,_=read_published('FETCH_HEAD')
        data=collect_batch(args.site,card,races,provider=args.provider);args.output.write_text(encode(data))
        if os.environ.get('GITHUB_OUTPUT'):
            with open(os.environ['GITHUB_OUTPUT'],'a') as handle:handle.write('refresh='+str(data['data'] is not None).lower()+'\n')
    else:
        batch=json.loads(args.input.read_text())
        if batch['data'] is not None:
            apply=apply_kdreams if batch['data'].get('provider')=='kdreams' else apply_official
            apply(args.site,batch['data'],batch['races'])

if __name__=='__main__':main()
