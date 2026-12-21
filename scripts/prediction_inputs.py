"""Notify the prediction worker of new checked inputs. No model or network reads."""
import argparse
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from display_json import encode
from official_odds import ODDS_PREFIX, valid_saved
from published_card import git_read, read_published

JST = ZoneInfo('Asia/Tokyo')


def inputs(races, feed, day, saved_at):
    """Keep pre-race features and confirmed exacta prices in distinct streams."""
    predict, final = {}, {}
    quotes = {item['snapshot']['race_key']: item['snapshot'] for item in feed.get('results', [])
              if item.get('ok') and item.get('snapshot', {}).get('confirmed') is True}
    for race in races:
        key = urlsplit(race['source']).path
        quote = valid_saved(quotes.get(key), race)
        if quote:
            final[key] = {'race_key': key, 'observed_at': quote['observed_at'],
                          'confirmed': True, 'odds': quote['odds']}
            continue
        if race.get('lineupPending') or not race.get('startTime'):
            continue
        start = datetime.fromisoformat(day + 'T' + race['startTime']).replace(tzinfo=JST)
        if start <= saved_at:
            continue
        predict[key] = {
            'race_key': key, 'start_at': start.isoformat(), 'groups': race['groups'],
            'players': [{name: p[name] for name in ('no', 'rawScore', 'mark', 'absent')}
                        for p in race['players']]}
    return predict, final


def snapshot(ref, saved_at):
    card, races, day = read_published(ref)
    path = f"{ODDS_PREFIX}/{day.replace('-', '')}/latest.json"
    raw = git_read(ref, path, optional=True)
    feed = json.loads(raw) if raw else {}
    if feed and (feed.get('target_date') != day or feed.get('provider') != 'kdreams'):
        raise ValueError('Wrong exacta date or provider')
    return day, inputs(races, feed, day, saved_at)


def changes(before, after):
    """Stable IDs ignore observation-only refreshes and repeated final quotes."""
    for key, row in after.items():
        fields = {k: v for k, v in row.items() if k != 'observed_at'}
        if key in before and all(before[key].get(k) == v for k, v in fields.items()):
            continue
        yield {**row, 'input_id': hashlib.sha256(encode(fields).encode()).hexdigest()}


def prepare(commit, output=None):
    if not re.fullmatch('[0-9a-f]{40}', commit):
        raise ValueError('Expected a saved feed commit SHA')
    saved_at = datetime.fromisoformat(subprocess.check_output(
        ['git', 'show', '-s', '--format=%cI', commit], text=True).strip())
    day, current = snapshot(commit, saved_at)
    prior_day, prior = snapshot(commit + '^', saved_at)
    ready = False
    for kind, before, after in zip(('predict', 'final'), prior, current):
        rows = list(changes(before if prior_day == day else {}, after))
        if not rows:
            continue
        ready = True
        print('PREDICTION INPUT', kind, day, len(rows), commit, flush=True)
        if output:
            output.mkdir(parents=True, exist_ok=True)
            data = {'schema_version': 1, 'kind': kind, 'target_date': day, 'feed_commit': commit,
                    'saved_at': saved_at.isoformat(), 'races': rows}
            (output / (kind + '.json')).write_text(encode(data))
    return ready


def notify(report):
    commit = report.get('feed_commit')
    if commit and prepare(commit):
        subprocess.run(['gh', 'workflow', 'run', 'odds-prediction.yml', '--ref', 'main',
                        '-f', 'feed_commit=' + commit], check=True, timeout=30)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--report', type=Path)
    mode.add_argument('--commit')
    parser.add_argument('--output', type=Path, default=Path('prediction-inputs'))
    args = parser.parse_args()
    if args.report:
        notify(json.loads(args.report.read_text()))
    else:
        prepare(args.commit, args.output)
