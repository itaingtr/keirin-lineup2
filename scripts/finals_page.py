"""List saved exact-final race matches from the dated pages."""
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


def is_final(race):
    title = unicodedata.normalize('NFKC', str(race.get('raceType', '')))
    return re.sub(r'\s+', '', title) == 'S級決勝'


def result_line(player):
    order = player.get('order')
    placing = str(order) + '着' if type(order) is int and 1 <= order <= 9 else (
        player.get('accident') or '記録なし')
    flags = ' '.join(label + '=' + ('?' if player.get(key) is None else
                                    '1' if player.get(key) else '0')
                     for label, key in (('S', 'start'), ('H', 'home'), ('B', 'back')))
    values = ['着順=' + placing, '車番=' + str(player['no']), player['name'], flags]
    time = player.get('final_half_record')
    if time is not None:
        values.append('上がり=' + str(time))
    return '<li>' + escape('　'.join(values)) + '</li>'


def source_link(race, saved):
    for player in saved.get('players', []):
        source = player.get('flag_sources', {}).get('start', {}).get('url')
        if isinstance(source, str) and source.startswith('https://keirin.kdreams.jp/'):
            return source
    return race['source']


def export_finals(site, output, dates):
    site, output = Path(site), Path(output)
    pointer = read_index(site)
    sections, seen = [], set()
    for day in sorted((value for value in dates if FROM_DATE <= value), reverse=True):
        page = site / ('line' + day + '.html') / 'index.html'
        if not page.is_file():
            continue
        for race in parse_page(page.read_text()):
            if not is_final(race):
                continue
            ident = identity(race['source'])
            if (ident['date'] != day or ident['race'] != race['race']
                    or ident['code'] != str(race['venueCode'])):
                raise ValueError('Final link identity differs from its dated page')
            race_id = f"{race['race']:02d}{ident['code']}{day}"
            if race_id in seen:
                continue
            seen.add(race_id)
            entry = pointer['races'].get(race_id)
            if entry is None:
                continue
            saved = read_record(site, entry)
            if saved.get('race_id') != race_id:
                raise ValueError('Final result link differs from its saved record')
            month, day_of_month = int(day[4:6]), int(day[6:])
            heading = str(month) + '月' + str(day_of_month) + '日　決勝レース'
            href = escape(source_link(race, saved), quote=True)
            rows = ''.join(result_line(player) for player in saved['players'])
            sections.append(
                '<section><h2><a href="' + href + '" target="_blank" rel="noopener">'
                + heading + '</a></h2><ul>' + rows + '</ul></section>'
            )
    html = '''<!doctype html><html lang="ja"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>決勝</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f4f7fb;color:#18212f;font:14px system-ui,-apple-system,sans-serif}
header,main{max-width:760px;margin:auto;padding:16px}
header a{color:#155eef;text-decoration:none}h1{margin:10px 0 0;font-size:22px}
section{padding:10px 0;border-bottom:1px solid #dbe2ea}
h2{margin:0 0 6px;font-size:16px}h2 a{color:#155eef;text-decoration:none}
ul{list-style:none;margin:0;padding:0}li{padding:3px 0;font-variant-numeric:tabular-nums}
</style></head><body><header><a href="/keirin-lineup2/">トップ</a><h1>決勝</h1></header>
<main>''' + ''.join(sections) + '''</main></body></html>'''
    output.mkdir(parents=True, exist_ok=True)
    (output / 'finals.html').write_text(html)
    return {'href': BASE + 'finals.html', 'races': len(sections), 'saved_records_only': True}
