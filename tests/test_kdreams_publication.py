"""The active card pipeline must not require the unavailable official site."""
from copy import deepcopy
from datetime import date
from pathlib import Path
import json
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parents[1] / 'scripts'))
from kdreams_identity import enrich_cards
from official_publication import build_card, collect_candidate
from test_official_publication import dataset, STAMP


class KDreamsPublicationTests(unittest.TestCase):
    def current(self):
        data = dataset()
        data['target_date'] = '2026-12-31'
        for row in data['races']:
            row['source'] = row['source'].replace('20261017', '20261230')
        for row in data['sources']:
            row['url'] = row['url'].replace('20261017', '20261230')
        data['pending_races'] = {}
        return data

    def test_active_collection_keeps_source_card_without_an_official_session(self):
        data = self.current()
        with patch('kdreams_provider.collect_cards', return_value=data), \
             patch('keirin_jp_provider.OfficialClient', side_effect=AssertionError('Official read')), \
             patch('official_publication.fill_missing_results', side_effect=lambda data, site: data), \
             patch('official_publication.git', return_value='20261230\n20261231'):
            card, races = collect_candidate('ref', date(2026, 12, 31), 'cards', {}, [])
        self.assertEqual(card['summary']['source_policy'], 'kdreams')
        self.assertEqual(card['summary']['source_providers'], ['kdreams'])
        self.assertEqual(len(races), len(data['races']))
        self.assertEqual(card['pending_races'], {})

    def test_unknown_registration_does_not_remove_race_or_create_fake_id(self):
        data = self.current()
        player = data['races'][0]['players'][0]
        player.pop('player_id')
        original = deepcopy(player)
        data = enrich_cards(data, known={})
        data['source_policy'] = 'kdreams'
        card, races = build_card(data, STAMP)
        self.assertEqual(len(races), 1)
        self.assertEqual(races[0]['players'][0]['name'], original['name'])
        self.assertNotIn('playerId', races[0]['players'][0])
        manifest = json.loads(card['assets']['rider-identities.json'])
        self.assertEqual(manifest['schema_version'], 2)
        self.assertIsNone(manifest['races'][0]['players'][0]['player_id'])
        self.assertTrue(manifest['races'][0]['players'][0]['identity_pending'])
        self.assertEqual(card['summary']['pending_identities'], 1)


if __name__ == '__main__':
    unittest.main()
