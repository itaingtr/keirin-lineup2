"""Export only recorded S-class finals, in reverse race-date order."""
from datetime import date
from html import escape
from pathlib import Path
import re
import unicodedata

from published_card import parse_page
from recent_flags import read_index, read_record
from venues import identity

BASE = '/keirin-lineup2/'
FROM_DATE = '20261001'


def _compact(value):
    return re.sub(r'\s+', '', unicodedata.normalize('NFKC', str(value or '')))


def _is_final(race):
    return _compact(race.get('raceType')) == 'S級決勝'


def _check_card_match(race, saved, race_id, day):
    ident = identity(race['source'])
    if (ident['date'] != day or ident['race'] != race['race']
            or ident['code'] != str(race['venueCode'])):
        raise ValueError('Final card identity differs: ' + race_id)
    if saved.get('race_id') != race_id or saved.get('race_date') != (
            day[:4] + '-' + day[4:6] + '-' + day[6:]):
        raise ValueError('Saved final result identity differs: ' + race_id)
    expected = {player['no']: _compact(player['name']) for player in race['players']}
    actual = {player['no']: _compact(player['name']) for player in saved.get('players', [])}
    if len(expected) != len(race['players']) or actual != expected:
        raise ValueError('Saved final result roster differs: ' + race_id)


def _player_line(player):
    order = player['order']
    placing = str(order) + '着' if type(order) is int and 1 <= order <= 9 else (
        player.get('accident') or (player.get('incident_states') or ['記録なし'])[0])
    values = []
    for label, field in (('S', 'start'), ('H', 'home'), ('B', 'back')):
        value = player.get(field)
        values.append(label + '=' + ('1' if value is True else '0' if value is False else '?'))
    time = str(player.get('final_half_record') or '—')
    return (
        '<li class="record-row">'
        '<span class="placing">' + escape(str(placing)) + '</span>'
        '<span class="car c' + str(player['no']) + '">' + str(player['no']) + '</span>'
        '<strong class="rider-name">' + escape(player['name']) + '</strong>'
        '<span class="stored-values">SHB ' + ' '.join(values) + '</span>'
        '<span class="stored-time">上がり ' + escape(time) + '</span>'
        '</li>'
    )


def _race_card(race, saved, day):
    people = sorted(saved['players'], key=lambda player: (
        player['order'] if type(player['order']) is int and 1 <= player['order'] <= 9 else 99,
        player['no']))
    heading = date(int(day[:4]), int(day[4:6]), int(day[6:])).strftime('%Y年%m月%d日')
    title = str(race['race']) + 'R 決勝'
    rows = ''.join(_player_line(player) for player in people)
    return (
        '<article class="race-card">'
        '<h2><time datetime="' + heading[:4] + '-' + heading[5:7] + '-' + heading[8:10] + '">'
        + heading + '</time><span>' + escape(race['venue']) + '</span><small>' + title + '</small></h2>'
        '<ul class="records">' + rows + '</ul></article>'
    )


STYLE = """<style>
:root{color-scheme:light;--ink:#18212f;--muted:#627086;--line:#dbe2ea;--paper:#f4f7fb;--blue:#155eef}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);font-family:system-ui,-apple-system,"Segoe UI",sans-serif}
header{padding:22px clamp(16px,4vw,40px);background:linear-gradient(120deg,#10243c,#1d4978);color:#fff}
header nav{display:flex;gap:8px;flex-wrap:wrap;margin:0 0 14px}
header nav a{padding:6px 10px;border:1px solid #ffffff55;border-radius:8px;color:#fff;text-decoration:none;font-size:13px}
.eyebrow{margin:0;font-size:12px;letter-spacing:.08em;opacity:.82}
h1{margin:6px 0;font-size:clamp(23px,4vw,32px)}
.intro{margin:0;color:#dce8f5;line-height:1.5}
main{max-width:920px;margin:auto;padding:18px 12px 40px}
.summary,.data-note{color:var(--muted);font-size:13px;line-height:1.6}
.summary{margin:0 0 12px;font-weight:700}
.data-note{margin:14px 0}
.race-card{margin:0 0 12px;padding:12px;background:#fff;border:1px solid var(--line);border-radius:11px;box-shadow:0 3px 12px #172b450a}
.race-card h2{display:flex;align-items:baseline;gap:9px;margin:0 0 8px;font-size:17px}
.race-card h2 time{color:var(--muted);font-size:12px;font-weight:600;white-space:nowrap}
.race-card h2 small{margin-left:auto;color:var(--muted);font-size:12px;font-weight:600;white-space:nowrap}
.records{list-style:none;margin:0;padding:0}
.record-row{display:flex;flex-wrap:wrap;align-items:center;gap:5px 9px;padding:5px 0;border-top:1px solid #edf0f4;font-size:13px;line-height:1.35}
.placing{width:3.2em;font-weight:750;font-variant-numeric:tabular-nums}
.car{display:grid;place-items:center;flex:none;width:19px;height:19px;border-radius:50%;font-size:12px;font-weight:800;line-height:1}
.c1{background:#fff;color:#111;border:1px solid #b9c4d0}.c2{background:#252b35;color:#fff}.c3{background:#e53935;color:#fff}.c4{background:#2878d0;color:#fff}.c5{background:#f1d331;color:#302b10}.c6{background:#35a765;color:#fff}.c7{background:#ed8d2c;color:#fff}.c8{background:#e66da5;color:#fff}.c9{background:#8052b8;color:#fff}
.rider-name{font-size:13px}
.stored-values,.stored-time{color:#46556a;font-variant-numeric:tabular-nums}
.stored-values{font-size:11px}
.stored-time{font-size:12px}
@media(max-width:520px){.race-card{padding:10px}.race-card h2{gap:6px}.record-row{gap:5px 7px}.stored-values{margin-left:0}}
</style>"""


def _page(records, riders):
    cards = ''.join(_race_card(race, saved, day) for day, race, saved in records)
    date_range = ''
    if records:
        newest = records[0][0]
        oldest = records[-1][0]
        date_range = '対象 ' + oldest[:4] + '/' + oldest[4:6] + '/' + oldest[6:] + '〜' + newest[:4] + '/' + newest[4:6] + '/' + newest[6:]
    return '''<!doctype html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="10月以降に記録済みの決勝結果だけを、新しい順に並べた一覧にゃ。">
<title>決勝</title>''' + STYLE + '''</head><body>
<header><nav aria-label="ページ移動">
<a href="/keirin-lineup2/">トップ</a><a href="/keirin-lineup2/calendar/index.html">日程</a><a href="/keirin-lineup2/daily-results/index.html">全選手成績</a>
</nav><p class="eyebrow">KEIRIN / 決勝記録にゃ</p><h1>決勝</h1>
<p class="intro">10月以降の保存済み決勝を、新しい日付から並べたにゃ。</p></header>
<main><p class="summary">''' + escape(str(len(records))) + 'レース・' + escape(str(riders)) + '人' + (('　' + escape(date_range)) if date_range else '') + '''</p>
<p class="data-note">記録にある着順・SHB・上がりだけをそのまま表示するにゃ。準決勝、結果が未記録のレース、未記録の値は載せないにゃ。SHBは1=あり、0=なし、?=未記録にゃ。</p>
''' + (cards or '<p class="race-card">記録済みの決勝はまだないにゃ。</p>') + '''
</main></body></html>'''


def export_finals(site, output, dates):
    site, output = Path(site), Path(output)
    pointer = read_index(site)
    records = []
    seen = set()
    for day in sorted((day for day in dates if FROM_DATE <= day), reverse=True):
        source_page = site / ('line' + day + '.html') / 'index.html'
        if not source_page.is_file():
            raise ValueError('Final archive card is missing: ' + day)
        for race in parse_page(source_page.read_text()):
            if not _is_final(race):
                continue
            ident = identity(race['source'])
            if ident['date'] != day or ident['race'] != race['race'] or ident['code'] != str(race['venueCode']):
                raise ValueError('Final race source differs from its displayed card')
            race_id = f"{race['race']:02d}{ident['code']}{day}"
            if race_id in seen:
                raise ValueError('Duplicate final race: ' + race_id)
            seen.add(race_id)
            entry = pointer['races'].get(race_id)
            if entry is None:
                continue
            saved = read_record(site, entry)
            _check_card_match(race, saved, race_id, day)
            records.append((day, race, saved))
    output.mkdir(parents=True, exist_ok=True)
    riders = sum(len(saved['players']) for _, _, saved in records)
    (output / 'finals.html').write_text(_page(records, riders))
    return {
        'href': BASE + 'finals.html',
        'races': len(records),
        'riders': riders,
        'oldest_date': records[-1][0] if records else None,
        'newest_date': records[0][0] if records else None,
        'saved_records_only': True,
    }
