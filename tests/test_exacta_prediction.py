from datetime import datetime, timedelta
from pathlib import Path
import sys
import json
import tempfile
from unittest.mock import patch
import unittest

sys.path.insert(0, str(Path(__file__).parents[1] / 'scripts'))
from exacta_prediction import JST, calibration, forecast, publish, ratio_label, record, run

NOW = datetime(2026, 12, 21, 22, tzinfo=JST)
BATCH = dict(target_date='2026-12-22', saved_at=NOW.isoformat(), feed_commit='a'*40)


def card(count=7):
    return dict(input_id='p', start_at=(NOW + timedelta(hours=12)).isoformat(),
                players=[dict(no=n, mark='', rawScore=100, absent=False) for n in range(1, count+1)],
                groups=[[dict(type='riders', riders=[1]), dict(type='contest', riders=[2, 3])],
                        [dict(type='riders', riders=list(range(4, count+1)))]])


class ForecastTests(unittest.TestCase):
    def test_pairs(self):
        self.assertEqual(len(forecast(card(9), {})), 72)
        row = card()
        pairs = {(p['first'], p['second']): p for p in forecast(row, {})}
        self.assertEqual(len(pairs), 42)
        self.assertEqual(pairs[2, 3]['category'], 'cross')
        self.assertEqual(pairs[1, 2]['value'], pairs[1, 3]['value'])
        self.assertNotEqual(pairs[1, 2]['value'], pairs[2, 1]['value'])
        row['players'][2]['absent'] = True
        active = forecast(row, {})
        self.assertEqual(len(active), 30)
        self.assertFalse(any(3 in (p['first'], p['second']) for p in active))

    def test_cutoff_and_versions(self):
        race = {}
        for uid in ['a', 'a', 'b']:
            record(race, 'predict', dict(card(), input_id=uid), BATCH, NOW, {})
        record(race, 'predict', card(), BATCH, NOW + timedelta(hours=12), {})
        self.assertEqual([p['input_id'] for p in race['predict']], ['a', 'b'])


class EvaluationTests(unittest.TestCase):
    def test_public_comparisons(self):
        self.assertEqual([ratio_label(x, 1000) for x in (1100, 900, 1000, 1040, 995, 1001)],
                         ['1.1', '0.9', '1.0', '1.04', '<1.0', '>1.0'])
        key = '/kawasaki/racedetail/3420261221020003/'
        race = {}
        record(race, 'predict', card(), BATCH, NOW, {})
        first, second = race['predict'][0]['odds'][:2]
        for uid, factor in [('original', 2), ('corrected', 1)]:
            final = dict(input_id=uid, confirmed=True,
                         odds=[dict(first, value=first['value']*factor), dict(second, value=None)])
            record(race, 'final', final, BATCH, NOW + timedelta(days=1), {})
            row = publish(BATCH['target_date'], {key: race})['races'][key]
            self.assertEqual((row['venue'], row['number']), ('川崎', 3))
            self.assertEqual(row['odds'][0]['ratio'], str(factor) + '.0')
            self.assertIsNone(row['odds'][1]['ratio'])
            self.assertNotIn('actual', first)

    def test_reverted_final_and_out_of_order_retry(self):
        race = {}
        record(race, 'predict', card(), BATCH, NOW, {})
        pair = race['predict'][0]['odds'][0]
        for minute, factor, expected in [(1, 2, 50), (2, 1, 100), (3, 2, 50), (2, 1, 50)]:
            saved = NOW + timedelta(days=1, minutes=minute)
            batch = dict(BATCH, saved_at=saved.isoformat(), feed_commit=str(minute))
            final = dict(input_id=str(factor), confirmed=True, odds=[dict(pair, value=pair['value']*factor)])
            record(race, 'final', final, batch, saved, {})
            self.assertEqual(race['evaluation']['score'], expected)
        self.assertEqual(len(race['final']), 2)
        self.assertEqual(race['evaluation']['final_id'], '2')

    def test_pending(self):
        race = {}
        for flag in [False, True]:
            record(race, 'final', dict(input_id='f', confirmed=flag, odds=[]), BATCH, NOW, {})
            self.assertEqual(len(race['final']), int(flag))
        record(race, 'predict', card(), BATCH, NOW, {})
        self.assertFalse(race['predict'])
        self.assertNotIn('evaluation', race)

    def test_correction_and_feedback(self):
        race = {}
        record(race, 'predict', card(), BATCH, NOW, {})
        original = race['predict'][0]['odds'][0]
        for uid, factor in [('a', .5), ('a', .5), ('b', 1)]:
            final = dict(input_id=uid, confirmed=True,
                         odds=[dict(original, value=original['value']*factor), dict(first=2, second=1, value=None)])
            record(race, 'final', final, BATCH, NOW + timedelta(days=1), {})
            self.assertEqual(race['evaluation']['score'], 100*factor)
            self.assertEqual(len(race['evaluation']['pairs']), 1)
            if uid == 'a':
                self.assertLess(forecast(card(), calibration([race]))[0]['value'], original['value'])
        self.assertEqual(len(race['final']), 2)
        self.assertEqual(len(race['predict']), 1)


class StorageTests(unittest.TestCase):
    def test_isolation_replay_and_training_cutoff(self):
        pair = dict(category='forward', log_error=1)
        with tempfile.TemporaryDirectory() as directory, patch('exacta_prediction.datetime', wraps=datetime) as clock:
            clock.now.return_value = NOW
            root = Path(directory)
            for day in ('2026-12-20', '2026-12-23'):
                (root / (day + '.history.json')).write_text(json.dumps({
                    'prior': {'evaluation': {'pairs': [pair]}}}))
            rows = [dict(card(), race_key='bad', groups=[]), dict(card(), race_key='good')]
            (root / 'predict.json').write_text(json.dumps(dict(BATCH, races=rows)))
            run(root, root)
            path = root / '2026-12-22.history.json'
            first = path.read_bytes()
            run(root, root)
            self.assertEqual(first, path.read_bytes())
            result = json.loads(first)
            self.assertEqual(list(result), ['good'])
            self.assertAlmostEqual(result['good']['predict'][0]['bias']['forward'], .5 / 51)
            published = json.loads((root / '2026-12-22.json').read_text())
            self.assertIsNone(published['races']['good']['score'])
