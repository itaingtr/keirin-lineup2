"""Independent exacta forecasts. Only previous race days calibrate new prices."""
from collections import defaultdict
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
import json
from math import exp, log, isfinite
from pathlib import Path
import sys
from zoneinfo import ZoneInfo

from display_json import encode
from venues import VENUES, identity

JST = ZoneInfo('Asia/Tokyo')
MODEL = 'exacta-v1'
MARK = {'◎': 1.05, '○': .72, '▲': .43, '△': .28, '×': .2, '注': .12}


def forecast(row, bias):
    players = {p['no']: p for p in row['players'] if not p['absent']}
    positions = {}
    for line, group in enumerate(row['groups']):
        slot = 0
        for unit in group:
            contest = unit['type'] == 'contest'
            for n in unit['riders']:
                if n in positions:
                    raise ValueError('Repeated rider')
                positions[n] = line, slot
                if not contest:
                    slot += 1
            if contest:
                slot += 1
    if len(players) < 2 or not players.keys() <= positions.keys():
        raise ValueError('Incomplete lineup')
    strength = {n: .135 * float(p['rawScore']) + MARK.get(p['mark'], 0)
                for n, p in players.items()}
    weights = {}
    for a, (line, slot) in positions.items():
        if a not in players:
            continue
        for b in players:
            if a == b:
                continue
            other, place = positions[b]
            delta = place - slot
            kind = ('cross' if line != other or not delta else
                    'forward' if delta == 1 else 'reverse' if delta == -1 else 'line')
            bonus = {'forward': 1.25, 'reverse': 1, 'line': .35, 'cross': 0}[kind]
            weights[a, b, kind] = exp(strength[a] + .68 * strength[b] + bonus + bias.get(kind, 0))
    pool = .75 * sum(weights.values())
    if not isfinite(pool) or pool <= 0:
        raise ValueError('Invalid weights')
    return [dict(first=a, second=b, category=k, value=max(1., round(pool/w, 1)))
            for (a, b, k), w in weights.items()]


def evaluate(prediction, final):
    actual = {(x['first'], x['second']): x['value'] for x in final['odds']}
    errors = []
    for pair in prediction['odds']:
        value = actual.get((pair['first'], pair['second']))
        if value is None:
            continue
        error = log(pair['value'] / value)
        errors.append(dict(**pair, actual=value, log_error=error))
    if errors:
        mae = sum(abs(x['log_error']) for x in errors) / len(errors)
        return dict(score=round(100 * exp(-mae), 1), log_mae=mae, pairs=errors,
                    prediction_id=prediction['input_id'], final_id=final['input_id'], model=MODEL)


def calibration(history):
    samples = defaultdict(list)
    for race in history:
        for pair in (race.get('evaluation') or {}).get('pairs', []):
            samples[pair['category']].append(pair['log_error'])
    # Higher predicted prices mean underweighted bets. Shrink sparse samples.
    return {k: max(-.6, min(.6, .5 * sum(v)/(50 + len(v)))) for k, v in samples.items()}


def selected(race, kind):
    # Older histories have no pointer and used the newest distinct version.
    index = race.get('selected', {}).get(kind, {}).get('index', -1)
    return race[kind][index]


def record(race, kind, row, batch, now, bias):
    versions = race.setdefault(kind, [])
    saved = datetime.fromisoformat(batch['saved_at'])
    if versions:
        latest = race.get('selected', {}).get(kind, versions[-1])
        if saved < datetime.fromisoformat(latest['saved_at']):
            return
    if kind == 'predict':
        start = datetime.fromisoformat(row['start_at'])
        if (start.astimezone(JST).date().isoformat() != batch['target_date']
                or now >= start or saved >= start or race.get('final')):
            return
    elif row.get('confirmed') is not True:
        return

    # A correction can restore a previous value (A → B → A). Select the
    # existing version without duplicating it or recalculating its forecast.
    index = next((i for i, x in enumerate(versions)
                  if x['input_id'] == row['input_id'] and x['model'] == MODEL), None)
    if index is None:
        item = dict(row, model=MODEL, feed_commit=batch['feed_commit'], saved_at=batch['saved_at'],
                    recorded_at=now.isoformat())
        if kind == 'predict':
            item.update(odds=forecast(row, bias), bias=bias)
        index = len(versions)
        versions.append(item)
    elif versions[index] is selected(race, kind) or saved == datetime.fromisoformat(latest['saved_at']):
        return
    race.setdefault('selected', {})[kind] = dict(index=index, saved_at=batch['saved_at'],
                                                 feed_commit=batch['feed_commit'])
    if race.get('predict') and race.get('final'):
        race['evaluation'] = evaluate(selected(race, 'predict'), selected(race, 'final'))


def ratio_label(actual, predicted):
    """Reserve yellow 1.0 for exact matches, even close to rounding boundaries."""
    if actual == predicted:
        return '1.0'
    ratio = Decimal(str(actual)) / Decimal(str(predicted))
    for precision in ('0.1', '0.01'):
        rounded = ratio.quantize(Decimal(precision), rounding=ROUND_HALF_UP)
        if Decimal('0.9') < ratio < Decimal('1.1') and rounded in (Decimal('0.9'), Decimal('1.1')):
            if precision == '0.01':
                return '>0.9' if ratio < 1 else '<1.1'
            continue
        if rounded not in (0, 1):
            return str(rounded)
    if ratio < 1:
        return '<0.01' if ratio < Decimal('0.01') else '<1.0'
    return '>1.0'


def publish(day, races):
    result = {}
    for key, race in races.items():
        if not race.get('predict'):
            continue
        p = selected(race, 'predict')
        entry = {k: p[k] for k in ('groups', 'players', 'start_at', 'recorded_at')}
        try:
            event = identity('https://keirin.kdreams.jp' + key)
            entry.update(venue=VENUES[event['code']][0], number=event['race'])
        except ValueError:
            # Keep an unrecognized record isolated from named races.
            entry.update(venue='', number=None)
        evaluation = race.get('evaluation') or {}
        actuals = {(x['first'], x['second']): x['actual'] for x in evaluation.get('pairs', [])}
        entry.update(score=evaluation.get('score'), finished=bool(race.get('final')), odds=[])
        for pair in p['odds']:
            actual = actuals.get((pair['first'], pair['second']))
            entry['odds'].append(dict(pair, actual=actual,
                                      ratio=ratio_label(actual, pair['value']) if actual else None))
        result[key] = entry
    return dict(target_date=day, model=MODEL, races=result)


def run(inputs, store):
    for kind in ('predict', 'final'):
        source = inputs / (kind + '.json')
        if not source.exists():
            continue
        batch = json.loads(source.read_text())
        day = date.fromisoformat(batch['target_date']).isoformat()
        path = store / (day + '.history.json')
        races = json.loads(path.read_text()) if path.exists() else {}
        previous = sorted(f for f in store.glob('*.history.json') if f.name[:10] < day)
        bias = {}
        if kind == 'predict':
            bias = calibration(r for f in previous[-30:] for r in json.loads(f.read_text()).values())
        for row in batch['races']:
            if not isinstance(row, dict):
                print('::warning::Skipped malformed race')
                continue
            try:
                key = row['race_key']
                race = json.loads(json.dumps(races.get(key, {})))
                record(race, kind, row, batch, datetime.now(JST), bias)
                if race.get(kind):
                    races[key] = race
            except (KeyError, ValueError, TypeError, ArithmeticError) as exc:
                print('::warning::Skipped', row.get('race_key'), exc)
        if races:
            path.write_text(encode(races))
            (store / (day + '.json')).write_text(encode(publish(day, races)))


if __name__ == '__main__':
    run(Path('prediction-inputs'), Path(sys.argv[1]))
