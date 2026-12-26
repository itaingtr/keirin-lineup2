"""Independent GP preview using the regular card renderer and exacta model."""
from copy import deepcopy
import json
from pathlib import Path
from urllib.parse import urlsplit

from compact_navigation import apply as navigation
from direct_replay import history_asset
from exacta_prediction import forecast
from history_refinements import apply as refine
from prepare_next_card import display_card
from public_assets import publish_asset
from race_results_page import apply as results
from render_races import script_json, validate
from rider_history import known_histories, _eligible

PAGE = 'line GP.html'
DAY = '20261230'
# Use the event key for the same comments, replay, result and condition controls.
SOURCE = 'https://keirin.kdreams.jp/iwakitaira/racedetail/1320261228030011/'


def preview():
    info = json.loads(Path(__file__).with_name('gp2026.json').read_text())
    players = [dict(p, mark='', absent=False) for p in info['players']]
    race = dict(venue=info['venue'], race=info['race'], start_time=info['start_time'],
                grade_code=6, race_type='Ｓ級グランプリ', source=SOURCE, players=players,
                lineup=info['lineup'].replace(' ', '/'))
    dataset = dict(schema_version=1, provider='kdreams', target_date=info['target_date'],
                   expected_races=1, races=[race])
    _, races, _ = validate(dataset)
    return info, dataset, races[0]


def saved_meetings(site, race, info):
    """Add the last entered meeting and times missing from the ten-meeting index."""
    import re
    from published_card import parse_page
    from recent_flags import read_index, read_record
    cache = known_histories(site, [race])
    index = read_index(site)['races']
    records = {}
    def result(key, rider):
        if key not in index:
            return None
        if key not in records:
            records[key] = read_record(site, index[key])['players']
        return next((p for p in records[key] if p['player_id'] == rider['player_id']
                     and p['name'] == rider['name'] and int(p['period']) == rider['period']), None)

    for rider in info['players']:
        identifier, raw = rider['player_id'], rider['stats_date']
        meetings = cache.setdefault(identifier, [])
        try:
            html = (site / f'line{raw}.html' / 'index.html').read_text()
            entry, member = next((r,p) for r in parse_page(html) for p in r['players']
                                 if p.get('playerId') == identifier and p['name'] == rider['name'])
            code, number = entry['venueCode'], entry['race']
            key = f'{number:02}{code}{raw}'
            finish = result(key, rider)
            if finish and not any(d.get('race_id') == key for m in meetings for d in m['days']):
                start = entry['meetingStart']
                grade = int(json.loads(re.search(r'const videoGrades=(.*);',html)[1])[code+start])
                days = deepcopy(member['meetingResults'])
                days.append(dict(race_id=key, race_number=number, race_type=entry['raceType'],
                                 race_date=f'{raw[:4]}-{raw[4:6]}-{raw[6:]}', meeting_day=entry['meetingDay'],
                                 player_id=identifier, order=finish['order'], accident=finish['accident']))
                for day in days:
                    day['video_url'] = ('https://keirin.kdreams.jp/stadium/digest/?kyogijoCd='+code+
                        '&kaisaiDate='+day['race_date'].replace('-','')+'&gradeCd='+str(grade)+'&raceNo='+str(day['race_number']))
                if not meetings or meetings[-1]['days'][-1]['race_date'] < days[0]['race_date']:
                    meetings.append(dict(start_date=f'{start[:4]}-{start[4:6]}-{start[6:]}',
                                         grade_code=grade, venue_code=code, venue=entry['venue'], days=days))
            for meeting in meetings[-2:]:
                for day in meeting['days']:
                    row = result(day.get('race_id'), rider)
                    if row and row['order'] == day.get('order'):
                        for field in ('final_half_record', 'start', 'home', 'back'):
                            if row.get(field) is not None:
                                day[field] = row[field]
        except (OSError, ValueError, KeyError, IndexError, StopIteration, TypeError) as error:
            print('GP history unavailable', identifier, str(error)[:90])
    return cache


def histories(page, site, output, race, info):
    """Reuse saved meetings without writing to the regular daily card or rider index."""
    cache = saved_meetings(site, race, info)
    target = info['target_date']
    folder = output / 'data' / 'gp2026'
    folder.mkdir(parents=True, exist_ok=True)
    for kind, filename in [('ten-meetings', 'ten-meetings.json'), ('previous-meetings', 'previous-daily.json')]:
        members = []
        for p in race['players']:
            meetings = _eligible(cache.get(p['playerId'], []), race)
            if kind == 'previous-meetings':
                meetings = deepcopy(meetings[-2:])
                for meeting in meetings:
                    meeting.pop('position', None)
                    for slot, day in enumerate(meeting['days'], 1):
                        day.update(slot=slot, player_id=p['playerId'])
                        if day.get('final_half_record') in ('-', '—'):
                            day['final_half_record'] = None
                        if not day.get('video_url'):
                            day['result_url'] = None
            members.append(dict(no=p['no'], name=p['name'], player_id=p['playerId'],
                                period=p['period'], meetings=meetings))
        data = dict(schema_version=1, provider='mixed', target_date=target,
                    races=[dict(source_url=race['source'], players=members)])
        (folder / filename).write_text(script_json(data))
        page = page.replace('<body ', f'<body data-{kind}="true" data-{kind}-src="{filename}" ', 1)
        for ext in ('css', 'js'):
            name = kind + '.' + ext
            asset, raw = history_asset(name, (site/name).read_bytes(), DAY)
            url = publish_asset(output, asset, raw)
            end, tag = ('</head>', f'<link rel="stylesheet" href="{url}">') if ext == 'css' else (
                '</body>', f'<script src="{url}"></script>')
            page = page.replace(end, tag + end, 1)
    return page


def export_gp(site, output, dates):
    from export_pages import public_html, BASE
    info, dataset, race = preview()
    stamp = info['observed_at']
    target = info['target_date']
    card = display_card(dataset, {'checked_at':stamp})
    # Adapt the preview to the shared renderer in memory. No collected feed is created.
    def fields(*names, **extra):
        players = [{k:p[k] for k in names} for p in info['players']]
        for data, p in zip(players, info['players']):
            data.update(no=p['no'], name=p['name'], period=str(p['period']))
        return dict(schema_version=1, target_date=target, provider='kdreams', checked_at=stamp,
                    races=[dict(source_url=SOURCE, observed_at=stamp, players=players, **extra)])
    marks = fields(prediction_source_url=SOURCE)
    for p in marks['races'][0]['players']:
        p['mark'] = ''
    page = public_html(card['html'], DAY, marks, fields('player_id'), fields('prefecture','age'))
    page = histories(page, site, output, race, info)
    page = refine(results(page, site, output, DAY), site, output, DAY)
    page = navigation(page, site, output, DAY, sorted(set(dates) | {DAY}))
    page = page.replace('href="'+BASE+'line%20GP.html" aria-label="グランプリの出走表と予想オッズ">GP</a>', 'href="'+BASE+'" aria-label="トップへ">戻る</a>')
    page = page.replace(BASE + 'data/'+DAY+'/', BASE+'data/gp2026/')
    page = page.replace('12月30日 全1レース・9人', '12月30日 KEIRINグランプリ2026')
    page = page.replace('function rakutenRaceUrl(r){return r.source;}',
                        'function rakutenRaceUrl(r){return '+script_json(info['entry'])+';}')
    page = page.replace('value="'+BASE+'line'+DAY+'.html" selected', 'value="'+BASE+'line%20GP.html" selected')
    snapshot = dict(race_key=urlsplit(SOURCE).path, status='snapshot', bet_type='exacta',
                    forecast=True, observed_at=stamp, odds=forecast(race, {}))
    payload = script_json(dict(results=[dict(ok=True, snapshot=snapshot)]))
    page = page.replace('</head>', '<script type="application/json" id="gp-forecast">'+payload+'</script></head>', 1)
    page = page.replace('<body ', '<body data-gp-preview="2026" ', 1)
    page = page.replace(BASE+'odds/index.html?date='+DAY, '#gp-odds')
    page = page.replace('<body ', '<body id="gp-odds" ', 1)
    page = page.replace('</body>', '''<script>
    document.addEventListener('click',event=>{
      if (event.target.closest('.odds-page-button')) {
        event.preventDefault();
        const row=document.querySelector('#rows .odds-toggle');
        if (row && row.getAttribute('aria-expanded') !== 'true') row.click();
        document.querySelector('.odds-cell')?.scrollIntoView({block:'start'});
      }
    });
    </script></body>''',1)
    note = (f'<p class="gp-note"><strong>二車単予想</strong>　{info["lineup"].replace(" ", " • ")}'
            '　ライン上の倍率を押すと全72通りを見られるにゃ。<br>'
            f'<a href="{info["official"]}">公式車番</a>・<a href="{info["entry"]}">競走得点</a>と指定の並びで計算した参考値にゃ。'
            '印は未反映、S・B・決まり手は11/18〜12/14の保存値にゃ。</p>')
    page = page.replace('</head>', '<style>.gp-note{font-size:12px;line-height:1.6;margin:10px 0;color:#455368}.gp-note a{color:#1759a5}</style></head>', 1)
    page = page.replace('<section class="compact-page-footer"', note+'<section class="compact-page-footer"', 1)
    (output / PAGE).write_text(page)
