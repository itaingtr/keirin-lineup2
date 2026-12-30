from copy import deepcopy
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).parents[1] / 'scripts'))
from kdreams_identity import enrich_cards, saved_riders
from rider_history import save_player


class KDreamsIdentityTests(unittest.TestCase):
    def dataset(self):
        players = [{'no': no, 'name': name, 'period': period, 'score': 100.25,
                    'stats': [1, 2, 3, 4, 5, 6], 'mark': '', 'meeting_results': []}
                   for no, name, period in ((1, '山崎将幸', 92), (2, '巴直也', 101))]
        return {'schema_version': 1, 'provider': 'kdreams', 'target_date': '2026-12-31',
                'expected_races': 1, 'pending_races': {}, 'sources': [], 'races': [{
                    'venue': '静岡', 'race': 8, 'grade_code': 2, 'race_type': 'Ｓ級予選',
                    'start_time': '14:00', 'lineup': '1/2', 'players': players,
                    'source': 'https://keirin.kdreams.jp/shizuoka/racedetail/3820261231010008/'}]}

    def test_unknown_registration_keeps_the_entire_source_card(self):
        original = self.dataset()
        before = deepcopy(original)
        result = enrich_cards(original, known={('山崎将幸', 92): '014212'})
        self.assertEqual(original, before)
        self.assertEqual(len(result['races'][0]['players']), 2)
        self.assertEqual(result['races'][0]['players'][0]['player_id'], '014212')
        unknown = result['races'][0]['players'][1]
        self.assertNotIn('player_id', unknown)
        self.assertTrue(unknown['identity_pending'])
        self.assertEqual(unknown['stats'], before['races'][0]['players'][1]['stats'])
        self.assertEqual(result['pending_races'], {})
        self.assertEqual([(p['name'], p['period']) for p in result['pending_identities']], [('巴直也', 101)])

    def test_public_registration_can_identify_a_new_rider_but_cannot_remap_a_known_one(self):
        data = self.dataset()
        data['races'][0]['players'][1]['player_id'] = '014867'
        result = enrich_cards(data, known={('山崎将幸', 92): '014212'})
        self.assertEqual(result['pending_identities'], [])
        self.assertEqual(result['registration_bindings'][1]['basis'], 'kdreams_public_id')
        conflict = enrich_cards(data, known={('山崎将幸', 92): '014212', ('巴直也', 101): '014999'})
        self.assertEqual(conflict['races'][0]['players'][0]['player_id'], '014212')
        self.assertNotIn('player_id', conflict['races'][0]['players'][1])
        self.assertEqual(conflict['pending_identities'][0]['reason'], 'registration_conflict')

    def test_ambiguity_and_different_periods_never_acquire_a_guessed_id(self):
        data = self.dataset()
        result = enrich_cards(data, known={('山崎将幸', 91): '014212', ('巴直也', 101): None})
        self.assertEqual(len(result['pending_identities']), 2)
        self.assertTrue(all('player_id' not in p for p in result['races'][0]['players']))

    def test_withdrawal_lineup_and_statistics_are_preserved_without_a_new_identity(self):
        data = self.dataset()
        players = data['races'][0]['players']
        players[0]['absent'] = True
        players[1]['absent'] = False
        original = deepcopy(data)
        result = enrich_cards(data, known={('山崎将幸', 92): '014212'})
        self.assertEqual(data, original)
        self.assertEqual(result['races'][0]['source'], original['races'][0]['source'])
        self.assertEqual(result['races'][0]['lineup'], original['races'][0]['lineup'])
        for before, after in zip(original['races'][0]['players'], result['races'][0]['players']):
            for field, value in before.items():
                self.assertEqual(after[field], value)
        self.assertTrue(result['races'][0]['players'][0]['absent'])
        self.assertNotIn('player_id', result['races'][0]['players'][1])

    def test_wrong_provider_is_rejected_but_invalid_registration_is_isolated(self):
        data = self.dataset()
        data['provider'] = 'keirin.jp'
        with self.assertRaisesRegex(ValueError, 'requires K Dreams'):
            enrich_cards(data, known={})
        data = self.dataset()
        data['races'][0]['players'][0]['player_id'] = 'local-1'
        result = enrich_cards(data, known={('巴直也', 101): '014867'})
        self.assertNotIn('player_id', result['races'][0]['players'][0])
        self.assertEqual(result['races'][0]['players'][1]['player_id'], '014867')
        self.assertEqual(result['pending_identities'][0]['reason'], 'invalid_public_registration')

    def test_duplicate_candidates_are_both_pending_and_other_races_remain_bound(self):
        data = self.dataset()
        other = deepcopy(data['races'][0])
        other.update(race=10, source='https://keirin.kdreams.jp/shizuoka/racedetail/3820261231010010/',
                     lineup='1', players=[{**other['players'][0], 'name': '別選手', 'period': 102}])
        data['races'].append(other)
        data['expected_races'] = 2
        before = deepcopy(data)
        known = {('山崎将幸', 92): '014212', ('巴直也', 101): '014212', ('別選手', 102): '015100'}
        result = enrich_cards(data, known=known)
        self.assertEqual(data, before)
        self.assertEqual(len(result['races']), 2)
        self.assertEqual(sum(len(r['players']) for r in result['races']), 3)
        self.assertTrue(all('player_id' not in p for p in result['races'][0]['players']))
        self.assertEqual(result['races'][1]['players'][0]['player_id'], '015100')
        self.assertEqual([p['reason'] for p in result['pending_identities']], ['duplicate_registration'] * 2)

    def test_a_conflicting_candidate_also_invalidates_its_duplicate_claim(self):
        data = self.dataset()
        data['races'][0]['players'][0]['player_id'] = '014867'
        result = enrich_cards(data, known={('山崎将幸', 92): '014212', ('巴直也', 101): '014867'})
        self.assertTrue(all('player_id' not in p for p in result['races'][0]['players']))
        self.assertEqual([p['reason'] for p in result['pending_identities']], ['duplicate_registration'] * 2)

    def test_disputed_binding_never_silently_detaches_checked_meeting_history(self):
        data = self.dataset()
        data['races'][0]['players'][0].update(player_id='014212', meeting_results=[{'player_id': '014212'}])
        before = deepcopy(data)
        with self.assertRaisesRegex(ValueError, 'Cannot unbind registration from checked meeting history'):
            enrich_cards(data, known={('山崎将幸', 92): '014999'})
        self.assertEqual(data, before)

    def test_saved_ids_are_checksum_checked_and_source_mapping_preserves_ambiguity(self):
        with tempfile.TemporaryDirectory() as directory:
            site = Path(directory)
            index = {'schema_version': 1, 'players': {}}
            save_player(site, index, {'player_id': '014212', 'name': '山崎将幸', 'period': 92}, [])
            (site / 'rider-history/current.json').write_text(json.dumps(index))
            registration = {'name': '巴直也', 'period': 101, 'player_id': '014867',
                            'source': 'https://www.chariloto.com/keirin_athletes/14867'}
            actual = saved_riders(site, [registration])
            self.assertEqual(actual, {('山崎将幸', 92): '014212', ('巴直也', 101): '014867'})
            conflict = {**registration, 'player_id': '014868',
                        'source': 'https://www.chariloto.com/keirin_athletes/14868'}
            self.assertIsNone(saved_riders(site, [registration, conflict])[('巴直也', 101)])
            with self.assertRaisesRegex(ValueError, 'source differs'):
                saved_riders(site, [{**registration, 'source': 'https://example.com/14867'}])
            path = site / index['players']['014212']['path']
            path.write_text(path.read_text() + ' ')
            with self.assertRaisesRegex(ValueError, 'checksum differs'):
                saved_riders(site, [])


if __name__ == '__main__':
    unittest.main()
