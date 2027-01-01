"""Read the deployed website anonymously and compare its public files."""
import argparse
from datetime import date,timedelta
import hashlib
import json
from pathlib import Path
import re
import time
from urllib.parse import urljoin, quote
from urllib.request import Request,urlopen
from export_pages import BASE,page_date,SHARED


def verification_files(site):
    """Public artifacts which must match the checked export before receipt."""
    current=(site/'index.html').read_text();day=page_date(current)
    files=['index.html','line'+day+'.html',*SHARED,'data/'+day+'/media.json','data/'+day+'/odds-config.json']
    if (site/'line GP.html').is_file():
        files.extend(['line GP.html','data/gp2026/ten-meetings.json','data/gp2026/previous-daily.json'])
    if (site/'odds/index.html').is_file():
        files.extend(['odds/index.html','odds/report.css','odds/report.js'])
    if (site/'handoff/index.html').is_file():files.append('handoff/index.html')
    if 'data-history-refinements="20261116"' in current:
        from history_refinements import ASSETS, RESULT_READER
        files.extend([*ASSETS, RESULT_READER])
    if 'data-card-header="compact-20261115"' in current:
        from compact_navigation import ASSETS,ODDS_ASSETS,CUTOVER
        files.extend([*ASSETS,*ODDS_ASSETS])
        for name in ('line'+CUTOVER+'.html','results'+CUTOVER+'.html'):
            if (site/name).is_file():files.append(name)
    if 'data-replay-links="mp4"' in current:
        for name in ('previous-meetings-mp4.js','ten-meetings-mp4.js'):
            if (site/name).is_file():files.append(name)
    if 'data-race-results="true"' in current:
        from race_results_page import ASSETS
        files.extend([*ASSETS,'results.html','results'+day+'.html'])
        previous_results=(date(int(day[:4]),int(day[4:6]),int(day[6:]))-timedelta(days=1)).strftime('%Y%m%d')
        if (site/('results'+previous_results+'.html')).exists():files.append('results'+previous_results+'.html')
    if day>='20261030':files.append('data/'+day+'/rakuten-marks.json')
    if day>='20261102':files.append('data/'+day+'/rider-identities.json')
    if (site/'data'/day/'rider-details.json').exists():files.append('data/'+day+'/rider-details.json')
    def include_ten(raw):
        relative='data/'+raw+'/ten-meetings.json'
        files.extend(['ten-meetings.js','ten-meetings.css',relative])
        data=json.loads((site/relative).read_text())
        if data.get('history_storage')=='rider-master':
            files.extend(p['history_ref']['path'] for r in data['races'] for p in r['players'] if p.get('history_ref'))
    files.extend(re.findall(r'/keirin-lineup2/((?:previous|ten)-meetings[^"/?]*-partial\.js)\?',current))
    if 'data-ten-meetings="true"' in current:include_ten(day)
    if 'data-previous-meetings="true"' in current:
        if 'data-previous-meetings-src="previous-daily.json"' not in current:
            raise ValueError('Daily previous-meeting data source differs')
        files.extend(['previous-meetings.js','previous-meetings.css',
                      'data/'+day+'/previous-daily.json'])
        # A delayed rollout may finish after the top has advanced overnight.
        # Check the preceding adopted date too, without growing the daily HTTP
        # workload with the entire archive.
        previous=(date(int(day[:4]),int(day[4:6]),int(day[6:]))-timedelta(days=1)).strftime('%Y%m%d')
        earlier=site/('line'+previous+'.html')
        if earlier.exists() and 'data-previous-meetings="true"' in earlier.read_text():
            if page_date(earlier.read_text())!=previous:
                raise ValueError('Previous adopted page date differs')
            files.extend([earlier.name,'data/'+previous+'/previous-daily.json'])
            if 'data-ten-meetings="true"' in earlier.read_text():include_ten(previous)
    if (site/'index2.html').exists():
        preview_day=page_date((site/'index2.html').read_text())
        files.extend(['index2.html','previous-meetings.js','previous-meetings.css',
                      'data/'+preview_day+'/previous-meetings.json'])
        if 'data-ten-meetings="true"' in (site/'index2.html').read_text():
            files.extend(['ten-meetings.js','ten-meetings.css','data/'+preview_day+'/ten-meetings.json'])
    if (site/'promotion-riders').is_dir():
        files.extend(p.relative_to(site).as_posix() for p in sorted((site/'promotion-riders').rglob('*')) if p.is_file())
    # Calendar files are public build outputs, including the generated daily
    # link index before a separate calendar UI is supplied.
    if (site/'calendar').is_dir():
        files.extend(p.relative_to(site).as_posix() for p in sorted((site/'calendar').rglob('*')) if p.is_file())
    if (site/'daily-results').is_dir():
        files.extend(p.relative_to(site).as_posix() for p in sorted((site/'daily-results').iterdir()) if p.is_file())
        catalogue=site/'daily-results/riders.json'
        if catalogue.exists():
            players=json.loads(catalogue.read_text())['players']
            files.extend(p['profile_ref']['path'] for p in players if p.get('profile_ref'))
            files.extend(p['history_ref']['path'] for p in players if p.get('history_ref'))
        for path in sorted((site/'data').glob('*/all-rider-results.json')):
            files.append(path.relative_to(site).as_posix())
            data=json.loads(path.read_text())
            if path.parent.name==day:
                ref=data['assets'].get('previous')
                if ref:files.append(ref['path'])
                files.extend(p['history_ref']['path'] for r in data['races'] for p in r['players'] if p.get('history_ref'))
    return list(dict.fromkeys(files))


def verify(site,base):
    expected='https://itaingtr.github.io'+BASE
    if base.rstrip('/')+'/'!=expected:raise ValueError('Unexpected public Pages address')
    current=(site/'index.html').read_text();day=page_date(current)
    files=verification_files(site)
    # A new deployment can take a short time to reach the public Pages CDN.
    stamp=hashlib.sha256(current.encode()).hexdigest()[:16]
    for attempt in range(12):
        try:
            for path in files:
                url=urljoin(expected,quote(path))+'?verify='+stamp+'-'+str(attempt)
                with urlopen(Request(url,headers={'Cache-Control':'no-cache'}),timeout=20) as response:
                    if response.status!=200 or not response.geturl().startswith(expected):
                        raise ValueError('Public access unexpectedly requires a redirect or login')
                    if response.read()!=(site/path).read_bytes():raise ValueError('Published bytes differ: '+path)
            print('PUBLIC PAGES HTTP PASS',expected,'and line'+day+'.html',len(files),'anonymous HTTP checks',flush=True)
            return
        except Exception:
            if attempt==11:raise
            time.sleep(5)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--site',type=Path,required=True);parser.add_argument('--base',required=True)
    args=parser.parse_args();verify(args.site,args.base)
