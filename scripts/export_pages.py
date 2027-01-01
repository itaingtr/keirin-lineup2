"""Export verified cards as public, flat GitHub Pages files."""
import argparse
from datetime import datetime,timezone
import json
from pathlib import Path
import re
from display_json import encode
from public_assets import publish_asset
from published_card import parse_page, page_date
from venues import identity
from rakuten_marks import CUTOVER, validate_marks
from render_races import script_json
from rider_identities import CONDITION_CUTOVER
from rider_features import rider_features
from official_page import official_page
from rider_details_page import apply_details
from calendar_export import export_calendar
from daily_results import export_results

BASE='/keirin-lineup2/'
REPOSITORY='itaingtr/keirin-lineup2'
SHARED=('comments.css','comments.js','predictions.js','odds-current.js','odds-comparison.js','odds-current-rakuten.js',
        'comments-passphrase.js','rider-condition.css','rider-condition.js')
TOP_BUTTON=f'''<button type="button" class="refresh-button home-button" onclick="location.href='{BASE}'" aria-label="トップページへ">トップ</button>'''
CALENDAR_BUTTON=f'''<button type="button" class="refresh-button calendar-button" onclick="location.href='{BASE}calendar/index.html'" aria-label="日程カレンダーへ">日程</button>'''
RESULTS_BUTTON=f'''<button type="button" class="refresh-button results-button" onclick="location.href='{BASE}daily-results/index.html'" aria-label="S級全選手の成績一覧へ">全選手成績</button>'''
PREVIOUS_CUTOVER='20261110'
PREVIOUS_ASSETS=('previous-meetings.js','previous-meetings.css')
MOBILE_STYLE='''<style id="mobile-readability-style">
@media(max-width:640px){
html{overflow-x:auto}
body{width:calc(100vw / 1.2544);zoom:1.2544;overflow:visible}
.table-wrap{overflow:visible;overscroll-behavior-x:auto}
.table-wrap .odds-content{overflow:visible}
.table-wrap tbody tr{grid-template-columns:38px max(218px,calc(100vw / 1.2544 - 75px)) minmax(0,1fr)}
.table-wrap td.race{justify-self:stretch;width:100%;min-width:0;gap:6px}
.table-wrap .video-actions{margin-left:auto}
}
</style>'''


def history_video_links(page):
    old_function = "function meetingResultUrl(result){const url=new URL(result.result_url);url.searchParams.set('playerIds',result.player_id);return url.href;}"
    new_function = "function meetingVideoUrl(result,r){return videoUrl({...r,meetingDay:result.meeting_day,race:result.race_number});}"
    if old_function not in page and new_function not in page:
        raise ValueError("Previous-race link renderer is missing")
    page = page.replace(old_function, new_function)
    page = page.replace('meetingResultUrl(result)', 'meetingVideoUrl(result,r)')
    page = page.replace("target=\"_self\" title=\"'+escapeHtml(description)+'\" aria-label=\"'+escapeHtml(p.name+' '+description+'の競走成績を開く')+'\"", "target=\"_blank\" rel=\"noopener\" onclick=\"return openVideo(event,this.href)\" title=\"'+escapeHtml(description+'の楽天レース動画を開きます')+'\" aria-label=\"'+escapeHtml(p.name+' '+description+'の楽天レース動画を開く')+'\"")
    page = page.replace("着順を押すと同じタブで公式の競走成績を開き、対象選手の背景を緑にします。", "着順を押すと、その日の該当レースの楽天Kドリームス動画を開きます。")
    return page.replace('着順・ライブは同じタブで公式ページを開きます。', 'ライブは同じタブで公式ページを開きます。')


def rakuten_page(page, day, marks):
    races=parse_page(page)
    target=day[:4]+'-'+day[4:6]+'-'+day[6:]
    validate_marks(marks,races,target)
    records={r['source_url']:{p['no']:p['mark'] for p in r['players']} for r in marks['races']}
    for race in races:
        for player in race['players']:
            player['mark']=records[race['source']][player['no']]
    page=re.sub(r'const races=(.*);\nconst body=',lambda m:'const races='+script_json(races)+';\nconst body=',page,count=1)
    url_function="function rakutenRaceUrl(r){return 'https://my.keirin.kdreams.jp'+r.commentKey;}"
    if all(identity(r['source'])['provider']=='kdreams' for r in races):
        url_function='function rakutenRaceUrl(r){return r.source;}'
    page=page.replace('function liveUrl(r)',url_function+'\nfunction liveUrl(r)',1)
    old='''href="'+r.source+'" data-comment-key="'''
    new='''href="'+rakutenRaceUrl(r)+'" data-race-source="'+r.source+'" data-comment-key="'''
    if page.count(old)!=1:raise ValueError('Race link renderer is missing')
    page=page.replace(old,new,1)
    page=page.replace('<span class="prediction-mark">','<span class="prediction-mark" title="楽天Kドリームスの予想印">')
    page=re.sub(r'<script src="[^"]*/predictions\.js[^"]*" defer></script>','',page,count=1)
    page=page.replace('/odds-current.js','/odds-current-rakuten.js')
    page=page.replace('予想印はウィンチケットAI予想の上位順（◎・○・▲・△）を表示しています。','予想印は楽天Kドリームスの掲載印を表示しています。')
    page=page.replace('並び予想とライン構成はウィンチケットの各レース詳細を反映しています。','並び予想とライン構成は各レース詳細を反映しています。')
    page=page.replace('選手成績はウィンチケット掲載の直近4か月の値です。','選手成績は直近4か月の値です。')
    return page,races



FINAL_RACE_EMBED_STYLE = """<style id="final-race-embed-style">
body.final-race-embed header,body.final-race-embed .tools,body.final-race-embed #venue-nav,body.final-race-embed footer,body.final-race-embed .page-bottom{display:none!important}
body.final-race-embed main{max-width:none;margin:0;padding:0}
body.final-race-embed .table-wrap{max-width:none;margin:0}
</style>"""


def final_race_embed(page):
    """Keep the dated race renderer and links, with an optional single-final view."""
    races = page.find('const races=')
    body = page.find('const body=document.getElementById("rows")', races)
    position = page.find('\n', body)
    if races < 0 or body < 0 or position < 0:
        raise ValueError('Dated race renderer is missing')
    position += 1
    selector = '''
if(new URLSearchParams(location.search).has("finalRace")){
 const query=new URLSearchParams(location.search);
 const selected=Number(query.get("finalRace"));
 const title=r=>String(r.raceType||"").normalize("NFKC").replace(/\\s/g,"");
 const finals=races.filter(r=>Number(r.race)===selected&&title(r).endsWith("決勝")&&!title(r).includes("準決勝"));
 races.splice(0,races.length,...finals);
 document.body.classList.add("final-race-embed");
}
'''
    page = page[:position] + selector + page[position:]
    if '</head>' not in page:
        raise ValueError('Dated race page head is missing')
    return page.replace('</head>', FINAL_RACE_EMBED_STYLE + '</head>', 1)


def public_html(page,day,marks=None,identities=None,details=None):
    if page_date(page)!=day:
        raise ValueError('Page date mismatch')
    # GitHub Pages has no Worker redirect endpoint. Keep ordinary same-tab links.
    result=re.sub(r'function webUrl\(source\)\{[^}]*\}',
                  'function webUrl(source){return source;}',page,count=1)
    result=re.sub(r'<base href="[^"]*">(?:<script>if\([^<]*?</script>)?',
                  '<base href="'+BASE+'data/'+day+'/">',result,count=1)
    for name in SHARED:
        result=re.sub(r'((?:href|src)=")(?:\./|/)?'+re.escape(name),
                      lambda match:match[1]+BASE+name,result)
    result=re.sub(r'value="(?:\./|/)?(?:line)?(\d{8})\.html/?"',
                  lambda match:'value="'+BASE+'line'+match[1]+'.html"',result)
    if day>='20261025':
        result=re.sub(r'(<button[^>]*class="refresh-button"[^>]*>更新</button>)',
                      lambda match:match[1]+TOP_BUTTON,result,count=1)
        # 1.12 * 1.12: enlarge the layout without pre-zooming Safari's visual
        # viewport. One document scroller lets pinching and horizontal panning
        # use the same scroll range instead of competing nested containers.
        result=re.sub(r'(name="viewport" content="width=device-width,initial-scale=)[\d.]+',
                      r'\g<1>1',result,count=1)
        result=result.replace('</head>',MOBILE_STYLE+'</head>',1)
    if day>='20261029':
        result=history_video_links(result)
    expected=parse_page(page)
    if day>=CUTOVER:
        result,expected=rakuten_page(result,day,marks)
    if day>=CONDITION_CUTOVER:
        result,expected=rider_features(result,day,identities)
    if all(identity(r['source'])['provider']=='kdreams' for r in expected):
        result=official_page(result)
    if details is not None:
        result,expected=apply_details(result,details)
        if result.count(TOP_BUTTON)!=1:raise ValueError('Top navigation renderer differs')
        result=result.replace(TOP_BUTTON,TOP_BUTTON+CALENDAR_BUTTON,1)
    if day>='20261114':
        anchor=CALENDAR_BUTTON if details is not None else TOP_BUTTON
        result=result.replace(anchor,anchor+RESULTS_BUTTON,1)
    if day>='20261113':
        from compact_presentation import apply as apply_compact_presentation
        result=apply_compact_presentation(result,day)
        from direct_replay import apply as apply_direct_replay
        result=apply_direct_replay(result,day)
    if day>='20261109' and 'data-auto-odds="true"' not in result:
        result=re.sub(r'<body\b','<body data-auto-odds="true"',result,count=1)
    if 'data-contest-odds="true"' in result:
        result,count=re.subn(r'(/odds-comparison\.js)(?:\?[^"\s]*)?',r'\1?v=contest-20261105',result,count=1)
        if count!=1:raise ValueError('Contest odds reader is missing')
    if 'data-auto-odds="true"' in result:
        result,count=re.subn(r'(/odds-comparison\.js)(?:\?[^"\s]*)?',r'\1?v=auto-20261109',result,count=1)
        if count!=1:raise ValueError('Automatic comparison reader is missing')
        result,count=re.subn(r'(/odds-current-rakuten\.js)(?:\?[^"\s]*)?',r'\1?v=auto-20261109',result,count=1)
        if count!=1:raise ValueError('Automatic odds reader is missing')
    result = final_race_embed(result)
    if parse_page(result)!=expected or '/open-web?' in result:
        raise ValueError('Do not alter race data or retain server-only links')
    return result


def daily_previous_page(site,output,page,day):
    """Opt a checked daily card into the approved previous-meeting layout.

    The preview retains its fixed snapshot and separate data file. A daily
    snapshot is accepted only by the identity/checksum validator, and this
    function changes exported presentation without rewriting any source card.
    """
    if day<PREVIOUS_CUTOVER:return page,None
    from previous_daily import load_daily
    data=load_daily(site,day,page)
    if data is None:return page,None
    from previous_presentation import enrich
    data=enrich(data,site,parse_page(page))
    page,count=re.subn(r'<body\b','<body data-previous-meetings="true" data-previous-meetings-src="previous-daily.json"',page,count=1)
    if count!=1:raise ValueError('Daily previous-meeting body is missing')
    for name in PREVIOUS_ASSETS:
        content=(Path(site)/name).read_bytes()
        from direct_replay import history_asset
        name,content=history_asset(name,content,day)
        from partial_history import reader_asset
        name,content=reader_asset(name,content,day)
        url = publish_asset(output, name, content)
        if name.endswith('.css'):
            tag=f'<link rel="stylesheet" href="{url}">'
            page=page.replace('</head>',tag+'</head>',1)
        else:
            tag=f'<script src="{url}"></script>'
            page=page.replace('</body>',tag+'</body>',1)
    relative='data/'+day+'/previous-daily.json'
    destination=Path(output)/relative
    destination.parent.mkdir(parents=True,exist_ok=True)
    destination.write_text(encode(data))
    return page,{'target_date':data['target_date'],'data_path':relative,**data.get('summary',{})}


def _history_layers(site,output,page,day,*,allow_missing=False):
    """Use each checked history independently, including the last valid cache."""
    from rider_history import export_daily
    results=[]
    for label,reader in (('previous',daily_previous_page),('ten',export_daily)):
        try:
            page,data=reader(site,output,page,day)
        except (ValueError,FileNotFoundError,KeyError) as error:
            if not allow_missing:raise
            print('OPTIONAL HISTORY UNAVAILABLE',label,day,type(error).__name__,str(error),flush=True)
            data=None
        results.append(data)
    return page,*results


def render_daily_card(site, output, source, directory, day, *, allow_missing_history=False):
    """Apply the shared render sequence to a checked card and its display assets."""
    from history_refinements import apply as refine_history
    from race_results_page import apply as apply_race_results

    marks = json.loads((directory / 'rakuten-marks.json').read_text()) if day >= CUTOVER else None
    identities = json.loads((directory / 'rider-identities.json').read_text()) if day >= CONDITION_CUTOVER else None
    details_path = directory / 'rider-details.json'
    details = json.loads(details_path.read_text()) if details_path.exists() else None
    page = public_html(source, day, marks, identities, details)
    page, previous, ten = _history_layers(site, output, page, day, allow_missing=allow_missing_history)
    page = apply_race_results(page, site, output, day)
    from result_conditions import apply as apply_result_conditions
    from promotions import export as export_promotions
    page=export_promotions(site,output,page,day)
    return apply_result_conditions(refine_history(page, site, output, day), site, output, day), previous, ten


def export(site,output,repository=REPOSITORY,*,allow_missing_current_history=False):
    site,output=Path(site),Path(output)
    output.mkdir(parents=True,exist_ok=True)
    for name in SHARED:
        if name=='odds-current-rakuten.js':
            script=(site/'odds-current.js').read_text()
            if 'new URL(link.href).pathname' not in script:raise ValueError('Odds race identity reader is missing')
            (output/name).write_text(script.replace('new URL(link.href).pathname','new URL(link.dataset.raceSource || link.href).pathname'))
        else:
            (output/name).write_bytes((site/name).read_bytes())
    current=(site/'index.html').read_text();current_day=page_date(current)
    dates = []
    current_export = None
    for directory in sorted(site.iterdir()):
        match=re.fullmatch(r'line(\d{8})\.html',directory.name)
        if not match or not (directory/'index.html').is_file():continue
        day = match[1]
        dates.append(day)
        source = (directory / 'index.html').read_text()
        allow_missing = allow_missing_current_history and day == current_day
        rendered, previous, ten_daily = render_daily_card(
            site, output, source, directory, day, allow_missing_history=allow_missing)
        if day == current_day:
            current_export = (rendered, previous, ten_daily)
            if source != current:
                # The stored root can differ in markup the export normalizes.
                # Keep checking that both sources produce the same public page.
                current_export = render_daily_card(
                    site, output, current, directory, day, allow_missing_history=allow_missing)
                if current_export[0] != rendered:
                    raise ValueError('Root and current date page must be identical')
        (output / f'line{day}.html').write_text(rendered)
        assets=output/'data'/day;assets.mkdir(parents=True,exist_ok=True)
        for file in directory.glob('*.json'):
            # These are existing public display fields, never raw source backups.
            (assets/file.name).write_bytes(file.read_bytes())
        if day>='20261025':
            providers={identity(r['source'])['provider'] for r in parse_page(source)}
            prefix='fallback/kdreams/exacta' if providers=={'kdreams'} else 'fallback/exacta'
            endpoint='https://raw.githubusercontent.com/'+repository+'/odds-diagnostics/'+prefix+'/'+day+'/latest.json'
            (assets/'odds-config.json').write_text(json.dumps({'endpoint':endpoint},separators=(',',':')))
    if current_export is None:
        raise ValueError('Current dated page is missing')
    page, previous, ten_daily = current_export
    (output / 'index.html').write_text(page)
    calendar=export_calendar(site,output,dates,current_day,BASE)
    from race_results_page import OFFICIAL_CUTOVER as RESULTS_CUTOVER,export_all_results
    race_results=export_all_results(site,output,dates) if current_day>=RESULTS_CUTOVER else None
    (output/'.nojekyll').write_text('')
    races=parse_page(page)
    from previous_preview import export_preview
    preview=export_preview(site,output)
    from ten_preview import export_ten_preview
    from ten_preview_gate import ready_for_export
    ten_preview=export_ten_preview(site,output) if ready_for_export(site) else None
    if ten_preview is not None:preview=ten_preview
    from compact_navigation import export_navigation
    compact_navigation=export_navigation(site,output,dates,current_day)
    daily_results=export_results(site,output,dates)
    from finals_page import export_finals
    finals=export_finals(site,output,dates)
    from rider_search import export_search
    rider_search=export_search(site,output) if (site/'daily-results/search.html').is_file() else None
    from promotion_cohort import export_cohort
    promotion_cohort=export_cohort(site,output)
    if (site/'odds/index.html').is_file():
        from public_assets import publish_asset
        (output/'odds').mkdir(exist_ok=True)
        report_page = (site/'odds/index.html').read_text()
        for name in ('report.js', 'report.css'):
            url = publish_asset(output, 'odds/'+name, (site/'odds'/name).read_bytes())
            report_page = report_page.replace('"'+name+'"', '"'+url+'"')
        (output/'odds/index.html').write_text(report_page)
    if current_day >= '20261226':
        from grand_prix import export_gp
        export_gp(site, output, dates)
    handoff=site/'handoff/index.html'
    if handoff.is_file():
        destination=output/'handoff/index.html'
        destination.parent.mkdir(parents=True,exist_ok=True)
        destination.write_bytes(handoff.read_bytes())
    return {'target_date':current_day[:4]+'-'+current_day[4:6]+'-'+current_day[6:],
            'dates':dates,'races':len(races),'riders':sum(len(r['players']) for r in races),
            'base_url':'https://itaingtr.github.io'+BASE,'database_writes':0,
            'calendar_index':BASE+'calendar/dates.json','calendar_days':len(calendar['days']),
            'previous_preview':preview,'previous_daily':previous,'ten_preview':ten_preview,'ten_daily':ten_daily,
            'daily_results':daily_results,'race_results':race_results,'rider_search':rider_search,
            'compact_navigation':compact_navigation,'finals':finals,'promotion_cohort':promotion_cohort}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--site',type=Path,default=Path('site'))
    parser.add_argument('--output',type=Path,default=Path('public'))
    args=parser.parse_args();print(json.dumps(export(args.site,args.output),ensure_ascii=False))
