"""Compact, date-bound card headings and mirrored navigation; display only."""
from datetime import datetime, timedelta
import html
from pathlib import Path
import re

from public_assets import publish_asset
from published_card import parse_page
from venues import identity, VENUES

BASE = '/keirin-lineup2/'
CUTOVER = '20261115'
MARKER = 'compact-20261115'
ASSETS = ('compact-navigation.css', 'compact-navigation.js')
ODDS_ASSETS = ('odds-current-compact.js', 'odds-comparison-compact.js')


def _compact_odds(page, site, output):
    """Keep archived readers intact; compact cards use their checked date."""
    if 'data-initial-odds' not in page:
        return page
    for source, previous, name in [('odds-current.js','odds-current-rakuten.js',ODDS_ASSETS[0]),
                                   ('odds-comparison.js','odds-comparison.js',ODDS_ASSETS[1])]:
        script = (Path(site)/source).read_text()
        if source == 'odds-current.js':
            script = script.replace('new URL(link.href).pathname','new URL(link.dataset.raceSource || link.href).pathname')
        url = publish_asset(output, name, script.encode())
        page, count = re.subn(r'(src=")'+re.escape(BASE+previous)+r'(?:\?[^"\s]*)?(?=")',
                             lambda match: match[1]+url,page,count=1)
        if count != 1:
            raise ValueError('Compact odds reader tag differs: '+previous)
    return page


def _quick_links(day):
    links=[('home-button','','トップ'),('calendar-button','calendar/index.html','日程'),
           ('results-button','daily-results/index.html','全選手成績'),
           ('odds-page-button','odds/index.html?date='+day,'オッズ')]
    if day >= '20270101':links.insert(3,('promotion-button','promotion-riders/index.html','昇級選手'))
    return ''.join('<a class="refresh-button '+kind+'" href="'+BASE+path+'">'+label+'</a>'
                   for kind,path,label in links)


def _day_link(day, offset, available, all_results):
    target = (datetime.strptime(day, '%Y%m%d').date()+timedelta(days=offset)).strftime('%Y%m%d')
    label, kind = ('昨日','yesterday-button') if offset < 0 else ('翌日','tomorrow-button')
    classes = 'refresh-button '+kind
    if target not in available:
        return '<button type="button" class="'+classes+'" disabled aria-label="'+label+'の出走表は未公開">'+label+'</button>'
    href = BASE+('results' if all_results else 'line')+target+'.html'
    return '<a class="'+classes+'" href="'+href+'">'+label+'</a>'


def alternate_video_menu(races, day):
    """Optional venue/day links. The normal Rakuten replay stays first."""
    broadcasts = {('13','20261228'):'Wox8NaYccTc', ('13','20261229'):'oogaYfYaniY',
                  ('13','20261230'):'E04X0oWjjaE', ('35','20261226'):'k65gg-I3XAk'}
    entries = {}
    for race in races:
        code = identity(race['source'])['code']
        entries[day,code] = VENUES[code][0]
        for player in race['players']:
            for record in player.get('meetingResults', []):
                entries[record['race_date'].replace('-', ''), code] = VENUES[code][0]
    rows = []
    for (date, code), venue in sorted(entries.items(), reverse=True):
        label = f'{int(date[4:6])}/{int(date[6:])} {html.escape(venue)}'
        url = ('https://api.sp.oddspark.com/keirin/SpRaceList.do?gamenId=S809'
               '&amp;gamenKoumokuId=votePopupKeirinRaceList&amp;joCd='+code+'&amp;kaisaiBi='+date)
        movie = broadcasts.get((code,date))
        if movie:
            backup = f'<a href="https://www.youtube.com/watch?v={movie}">YouTube中継</a>'
        else:
            from urllib.parse import quote_plus
            query = quote_plus(f'{venue}競輪 {date[:4]}/{date[4:6]}/{date[6:]} 中継')
            backup = f'<a href="https://www.youtube.com/results?search_query={query}">YouTube検索</a>'
        rows.append(f'<div>{label}　<a href="{url}">オッズパーク</a>　{backup}</div>')
    return ('<details style="font-size:12px;line-height:2;color:#31486a"><summary style="cursor:pointer">'
            '映像が開かないときはこちらにゃ（代替映像）</summary>'
            '楽天を優先しているにゃ。オッズパークでは各Rの「レース映像」を選んでにゃ。'
            + ''.join(rows) + '</details>')


def apply(page, site, output, day, available, *, all_results=False):
    if not all_results and day < CUTOVER:
        return page
    if 'data-card-header=' in page:
        raise ValueError('Compact card navigation already applied')
    if day not in available:
        raise ValueError('Displayed card is not in the published dates')
    races = parse_page(page)
    if {identity(row['source'])['date'] for row in races} != {day}:
        raise ValueError('Compact card date differs')
    date = datetime.strptime(day, '%Y%m%d').date()
    label = f'{date.month}月{date.day}日'
    title = f'{label} 全{len(races)}レース・{sum(len(row["players"]) for row in races)}人'
    options = []
    for value in sorted(available, reverse=True):
        item = datetime.strptime(value, '%Y%m%d').date()
        href = BASE+('results' if all_results else 'line')+value+'.html'
        options.append('<option value="'+href+'"'+(' selected' if value==day else '')+'>'+str(item.month)+'月'+str(item.day)+'日</option>')
    controls = '<select id="date-select" aria-label="日付を選択">'+''.join(options)+'</select>'
    controls += _day_link(day,-1,available,all_results)+_day_link(day,1,available,all_results)
    controls += '<button type="button" class="refresh-button reload-button" onclick="location.reload()" aria-label="ページを更新">更新</button>'
    nav = '<section class="compact-navigation" aria-label="ページ上部のメニュー"><div class="compact-date-row">'+controls+'</div>'
    nav += '<nav class="compact-quick-row" aria-label="基本メニュー">'+_quick_links(day)+'</nav>'
    nav += alternate_video_menu(races,day)
    nav += '<nav id="venue-nav" class="venue-navigation compact-venues" aria-label="開催競輪場と全結果"></nav></section>'
    page, count = re.subn(r'<header\b[^>]*>[\s\S]*?</header>',
                         '<header class="compact-card-heading"><h1>'+html.escape(title)+'</h1></header>',page,count=1)
    if count != 1:
        raise ValueError('Card heading is missing')
    page, count = re.subn(r'<div class="tools">[\s\S]*?</div>\s*<nav\b[^>]*\bid="venue-nav"[^>]*>[\s\S]*?</nav>',nav,page,count=1)
    if count != 1:
        raise ValueError('Card navigation is missing')
    page = re.sub(r'<title>[\s\S]*?</title>','<title>'+html.escape(title)+'</title>',page,count=1)
    if '20261226' <= day <= '20261230':
        page = page.replace('</h1></header>', '</h1><a class="gp-link" href="'+BASE+'line%20GP.html" aria-label="グランプリの出走表と予想オッズ">GP</a></header>', 1)
        page = page.replace('</head>', '<style>.compact-card-heading{position:relative}.gp-link{position:absolute;right:12px;top:6px;padding:4px 12px;border-radius:5px;background:#ffdf82;color:#34270a;text-decoration:none;font:bold 13px/18px system-ui}</style></head>', 1)
    # Remove the superseded prose; search, shared comments and status messages remain available.
    page = re.sub(r'<footer\b[^>]*>[\s\S]*?</footer>','',page,count=1)
    page = re.sub(r'<p class="notice">[\s\S]*?</p>','',page,count=1)
    footer = '<section class="compact-page-footer" aria-label="ページ下部のメニュー"><nav class="compact-quick-row" aria-label="基本メニュー">'+_quick_links(day)+'</nav>'
    footer += '<nav id="venue-nav-bottom" class="venue-navigation compact-venues" aria-label="開催競輪場と全結果"></nav></section>'
    if page.count('</main>') != 1:
        raise ValueError('Card main container differs')
    page = page.replace('</main>',footer+'</main>',1)
    page = page.replace('<body','<body data-card-header="'+MARKER+'"',1)
    for name in ASSETS:
        content = (Path(site)/name).read_bytes()
        url = publish_asset(output, name, content)
        if name.endswith('.css'):
            page = page.replace('</head>','<link rel="stylesheet" href="'+url+'"></head>',1)
        else:
            page = page.replace('</body>','<script src="'+url+'"></script></body>',1)
    return _compact_odds(page,site,output)


def export_navigation(site, output, dates, current_day):
    output = Path(output)
    result_dates = [day for day in dates if (output/('results'+day+'.html')).is_file()]
    paths = [('index.html',current_day,False)]
    paths += [('line'+day+'.html',day,False) for day in dates if day >= CUTOVER]
    paths += [('results'+day+'.html',day,True) for day in result_dates]
    changed = []
    for name,day,all_results in paths:
        before = (output/name).read_text()
        after = apply(before,site,output,day,result_dates if all_results else dates,all_results=all_results)
        if after != before:
            (output/name).write_text(after)
            changed.append(name)
    if (output/'index.html').read_bytes() != (output/('line'+current_day+'.html')).read_bytes():
        raise ValueError('Compact root/date navigation differs')
    return {'layout':MARKER,'pages':changed,'database_writes':0}
