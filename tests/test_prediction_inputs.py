from copy import deepcopy
from datetime import datetime
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parents[1] / 'scripts'))
from prediction_inputs import changes, inputs, notify, prepare
from test_official_odds import quote, race

DAY = '2026-10-18'
SAVED = datetime.fromisoformat('2026-10-17T21:00:00+09:00')
COMMIT = 'a' * 40


def card():
    row = race()
    row.update(startTime='13:00', groups=[[{'type': 'riders', 'riders': [1, 2, 3]}]])
    for p in row['players']:
        p.update(mark='◎', rawScore=101.5, absent=False, meetingResults=[{'order': 1}])
    return row


class PredictionInputsTests(unittest.TestCase):
    def test_only_prerace_features_and_no_outcomes(self):
        r = card()
        early = {'results': [{'ok': True, 'snapshot': quote()}]}
        predict, final = inputs([r], early, DAY, SAVED)
        self.assertFalse(final)
        item = next(iter(predict.values()))
        self.assertEqual(set(item), {'groups', 'players', 'race_key', 'start_at'})
        self.assertEqual(set(item['players'][0]), {'no', 'rawScore', 'absent', 'mark'})
        for change in [{'lineupPending': True}, {'startTime': ''}]:
            self.assertFalse(inputs([{**r, **change}], {}, DAY, SAVED)[0])
        self.assertFalse(inputs([r], {}, DAY, datetime.fromisoformat(item['start_at']))[0])
        r['players'][0]['mark'] = '▲'
        later, _ = inputs([r], {}, DAY, SAVED)
        self.assertEqual(len(list(changes(predict, later))), 1)

    def test_final_prices_only_preserve_order_and_ignore_repeated_time(self):
        q = dict(quote(), confirmed=True)
        def seen(snapshot):
            return inputs([card()], {'results': [{'ok': True, 'snapshot': snapshot}]}, DAY, SAVED)
        predict, final = seen(q)
        self.assertFalse(predict)
        rows = list(changes({}, final))
        self.assertEqual(rows[0]['odds'], q['odds'])
        self.assertNotIn('players', rows[0])
        self.assertFalse(seen(dict(q, odds=q['odds'][:-1]))[1])
        _, repeated = seen(dict(q, observed_at='2026-10-18T09:00:00+00:00'))
        self.assertEqual(list(changes(final, repeated)), [])
        corrected = deepcopy(q)
        corrected['odds'][0]['value'] += 1
        self.assertEqual(len(list(changes(final, seen(corrected)[1]))), 1)

    def test_dispatch_only_for_new_inputs_and_replay_same_commit(self):
        pair = inputs([card()], {}, DAY, SAVED)
        with patch('prediction_inputs.subprocess.check_output', return_value=SAVED.isoformat()), \
             patch('prediction_inputs.snapshot', return_value=(DAY, pair)) as snap, \
             patch('prediction_inputs.subprocess.run') as send, tempfile.TemporaryDirectory() as tmp:
            notify({'mode': 'frontend'})
            snap.assert_not_called()
            notify({'feed_commit': COMMIT})
            send.assert_not_called()
            snap.side_effect = [(DAY, pair), (DAY, ({}, {}))] * 2
            notify({'feed_commit': COMMIT})
            send.assert_called_once()
            self.assertEqual(send.call_args.args[0][-1], 'feed_commit=' + COMMIT)
            self.assertTrue(prepare(COMMIT, Path(tmp)))
            output = json.loads((Path(tmp) / 'predict.json').read_text())
            self.assertEqual(output['feed_commit'], COMMIT)
            self.assertEqual(len(output['races']), 1)
            self.assertFalse((Path(tmp) / 'final.json').exists())
