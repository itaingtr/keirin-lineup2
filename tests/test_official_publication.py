from copy import deepcopy
from datetime import date, datetime
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parents[1] / 'scripts'))
from official_publication import build_card, can_replace, main, stage_card, card_fingerprint, reuse_results
from test_kdreams_provider import URL, STAMP, MEETING, card
from kdreams_provider import parse_card
from source_http import Document


def dataset():
    race = parse_card(Document(card()).root, URL, MEETING)
    return {'schema_version': 1, 'provider': 'kdreams', 'target_date': '2026-10-18',
            'expected_races': 1, 'races': [race],
            'sources': [{'url': URL, 'provider': 'kdreams', 'observed_at': STAMP}]}


class OfficialPublicationTests(unittest.TestCase):
    def test_program_outage_keeps_rakuten_card_and_uses_saved_registrations(self):
        from keirin_jp_provider import enrich_cards
        original = dataset()
        original['pending_races'] = {}
        player = original['races'][0]['players'][0]
        identifier = player.pop('player_id')
        class Offline:
            receipts = []
            def cards(self, code, day):
                raise ValueError('Program unavailable')
        with patch('keirin_jp_provider.saved_riders', return_value={(player['name'], player['period']): identifier}):
            data = enrich_cards(original, Offline(), include_history=False)
        payload, races = build_card(data, STAMP)
        self.assertEqual(races[0]['players'][0]['playerId'], identifier)
        self.assertNotIn('identitySource', races[0]['players'][0])
        self.assertEqual(payload['pending_races'], {})

    def test_pending_links_survive_race_identity_failure_and_change_the_export(self):
        from keirin_jp_provider import enrich_cards
        original = dataset()
        bad = deepcopy(original['races'][0])
        bad.update(race=7,source=URL.replace('0006/', '0007/'))
        original.update(expected_races=2, pending_races={})
        original['races'].insert(0, bad)
        class Client:
            receipts = [{'provider':'keirin.jp', 'url':'https://keirin.jp/pc/dfw/dataplaza/guest/raceprogram?KCD=74&KST=20261018', 'observed_at':STAMP}]
            def cards(self, code, day):
                players = {p['no']: {**p, 'entry_status':''} for p in bad['players']}
                return {6: {'race_type':'S級予選', 'players':players}}, STAMP
        data = enrich_cards(original, Client(), include_history=False)
        self.assertEqual(data['expected_races'], 1)
        self.assertIn(bad['source'], data['pending_races'])
        payload, races = build_card(data, STAMP)
        self.assertEqual([r['race'] for r in races], [6])
        self.assertIn('高知 7R</a>', payload['html'])
        self.assertIn('1 選手1', payload['html'])
        self.assertIn('href="'+bad['source']+'"', payload['html'])
        resolved = deepcopy(payload)
        resolved['pending_races'] = {}
        self.assertNotEqual(card_fingerprint(resolved), card_fingerprint(payload))

    def test_history_refresh_retains_cached_day_when_another_day_is_refreshed(self):
        fresh = dataset()
        race = fresh['races'][0]
        player = race['players'][0]
        player['player_id'] = '015101'
        player['meeting_results'] = [{'meeting_day': 2, 'order': 5}]
        saved = deepcopy(player)
        saved['no'] = 9
        saved['playerId'] = saved.pop('player_id')
        saved['meetingResults'] = [{'meeting_day': 1, 'order': 2}, {'meeting_day': 2, 'order': 4}]
        reuse_results(fresh, {}, [{'source': race['source'], 'players': [saved]}])
        self.assertEqual(player['meeting_results'], [
            {'meeting_day': 1, 'order': 2}, {'meeting_day': 2, 'order': 5},
        ])

    def test_authorized_hourly_refresh_updates_today_but_never_an_archive_or_regresses(self):
        now=datetime.fromisoformat('2026-11-09T05:47:00+00:00')
        self.assertTrue(can_replace(date(2026,11,9),now,'2026-11-09',refresh_card=True))
        self.assertFalse(can_replace(date(2026,11,8),now,'2026-11-08',refresh_card=True))
        self.assertFalse(can_replace(date(2026,11,9),now,'2026-11-10',refresh_card=True))
        self.assertFalse(can_replace(date(2026,11,11),now,'2026-11-09',refresh_card=True))

    def test_change_detection_ignores_receipts_but_detects_actual_prediction_change(self):
        payload,_=build_card(dataset(),STAMP)
        updated=deepcopy(payload)
        marks=json.loads(updated['assets']['rakuten-marks.json'])
        marks['checked_at']='2026-10-18T01:00:00+00:00'
        for race in marks['races']:race['observed_at']=marks['checked_at']
        updated['assets']['rakuten-marks.json']=json.dumps(marks)
        self.assertEqual(card_fingerprint(payload),card_fingerprint(updated))
        marks['races'][0]['players'][0]['mark']='注'
        updated['assets']['rakuten-marks.json']=json.dumps(marks)
        self.assertNotEqual(card_fingerprint(payload),card_fingerprint(updated))

    def test_late_recovery_adds_only_unpublished_today_without_regressing(self):
        now=datetime.fromisoformat('2026-11-08T05:47:00+00:00')
        today=date(2026,11,8)
        self.assertTrue(can_replace(today,now,'2026-11-07'))
        for previous in (None,'2026-11-08','2026-11-09'):
            self.assertFalse(can_replace(today,now,previous))
        self.assertFalse(can_replace(date(2026,11,7),now,'2026-11-06'))
        self.assertTrue(can_replace(date(2026,11,9),now,'2026-11-08'))

    def test_provider_migration_requires_the_same_current_or_future_date(self):
        now = datetime.fromisoformat('2026-11-04T05:00:00+00:00')
        self.assertTrue(can_replace(date(2026, 11, 4), now, '2026-11-04', migration=True))
        self.assertFalse(can_replace(date(2026, 11, 4), now, '2026-11-04'))
        self.assertFalse(can_replace(date(2026, 11, 3), now, '2026-11-03', migration=True))
        self.assertFalse(can_replace(date(2026, 11, 4), now, '2026-11-05', migration=True))
        self.assertFalse(can_replace(date(2026, 11, 6), now, '2026-11-06', migration=True))
        self.assertTrue(can_replace(date(2026, 11, 5), now, '2026-11-04'))

    def test_failed_hourly_card_check_still_publishes_saved_card_odds_and_reports_failure(self):
        from official_odds import blank_feed
        payload,races=build_card(dataset(),STAMP)
        fresh=blank_feed(races,'2026-10-18',STAMP)
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            args=['official_publication.py','--event','workflow_dispatch','--mode','cards',
                  '--date','2026-10-18','--run-key','run-123-1','--work',str(root/'work')]
            with patch('official_publication.ROOT',root),patch.object(sys,'argv',args), \
                 patch('official_publication.datetime',wraps=datetime) as clock, \
                 patch('official_publication.git',return_value='test-ref'), \
                 patch('official_publication.git_read',return_value=None), \
                 patch('official_publication.read_published',return_value=(payload,races,'2026-10-18')), \
                 patch('official_publication.saved_odds',return_value=None), \
                 patch('official_publication.is_confirmed',return_value=True), \
                 patch('kdreams_provider.collect_cards',side_effect=ValueError('calendar unavailable')), \
                 patch('official_publication.refresh',return_value=(fresh,{'observations':1})) as quotes, \
                 patch('official_publication.publish_feed',return_value='verified-odds-commit') as publish, \
                 patch('frontend.export') as export_page:
                clock.now.return_value=datetime.fromisoformat('2026-10-18T05:00:00+00:00')
                main()
                quotes.assert_called_once_with(races,None)
                publish.assert_called_once()
                export_page.assert_not_called()
                report=json.loads((root/'work/report.json').read_text())
                self.assertIn('calendar unavailable',report['card_check_error'])
                self.assertFalse(report['card_changed'])
                self.assertEqual(report['feed_commit'],'verified-odds-commit')

    def test_new_card_marks_ids_and_blank_quotes_share_actual_official_sources(self):
        payload, races = build_card(dataset(), '2026-10-18T00:10:00+00:00')
        self.assertEqual(payload['provider'], 'kdreams')
        marks = json.loads(payload['assets']['rakuten-marks.json'])
        ids = json.loads(payload['assets']['rider-identities.json'])
        self.assertEqual(marks['races'][0]['prediction_source_url'], URL)
        self.assertEqual(marks['races'][0]['observed_at'], STAMP)
        self.assertEqual(ids['races'][0]['players'][0]['player_id'], '015101')
        self.assertEqual(ids['races'][0]['observed_at'], STAMP)
        self.assertEqual(ids['provider'], 'kdreams')
        self.assertEqual(races[0]['players'][0]['playerId'], '015101')
        self.assertNotIn('odds', json.loads(payload['assets']['odds.json'])['results'][0]['snapshot'])
        self.assertFalse(payload['summary']['odds_collected'])

    def test_wrong_provider_missing_receipts_and_missing_ids_fail_before_publication(self):
        original = dataset()
        variants = []
        wrong = deepcopy(original);wrong['provider'] = 'winticket';variants.append(wrong)
        wrong = deepcopy(original);wrong['sources'] = [];variants.append(wrong)
        wrong = deepcopy(original);wrong['races'][0]['players'][0].pop('player_id');variants.append(wrong)
        for wrong in variants:
            with self.assertRaises(ValueError):
                build_card(wrong, STAMP)

    def test_card_pointer_is_checksummed_new_run_and_does_not_modify_archives(self):
        payload, _ = build_card(dataset(), STAMP)
        with tempfile.TemporaryDirectory() as folder:
            old = Path(folder) / 'fallback/cards/20261017/runs/old.json'
            old.parent.mkdir(parents=True);old.write_bytes(b'preserve previous source records')
            pointer = stage_card(payload, 'run-123-1', folder, 'ref', reader=lambda *a, **k: None)
            saved = (Path(folder) / pointer['path']).read_bytes()
            self.assertEqual(hashlib.sha256(saved).hexdigest(), pointer['sha256'])
            self.assertEqual(pointer['provider'], 'kdreams')
            self.assertEqual(old.read_bytes(), b'preserve previous source records')
            with self.assertRaises(ValueError):
                stage_card(payload, 'run-124-1', folder, 'ref', reader=lambda *a, **k: b'existing run')
            self.assertFalse((Path(folder) / 'fallback/cards/20261018/runs/run-124-1.json').exists())

    def test_invalid_export_never_advances_shared_feed_or_main(self):
        payload, races = build_card(dataset(), STAMP)
        fresh_dataset = dataset()
        fresh_dataset['races'][0]['players'][0]['mark']='注'
        fresh_dataset['sources'][0]['observed_at'] = '2026-10-17T22:00:00+00:00'
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'site').mkdir()
            (root / 'site/index.html').write_text(payload['html'])
            args = ['official_publication.py', '--event', 'workflow_dispatch', '--mode', 'cards',
                    '--date', '2026-10-18', '--run-key', 'run-123-1', '--work', str(root / 'work')]
            def fake_git(*arguments, **kwargs):
                return 'feed-base' if arguments[:2] == ('rev-parse', 'FETCH_HEAD') else ''
            with patch('official_publication.ROOT', root), patch.object(sys, 'argv', args), \
                 patch('official_publication.datetime', wraps=datetime) as clock, \
                 patch('official_publication.git', side_effect=fake_git) as git_call, \
                 patch('official_publication.read_published', return_value=(payload, races, '2026-10-18')), \
                 patch('official_publication.git_read', return_value=None), \
                 patch('official_publication.saved_odds', return_value=None), \
                 patch('official_publication.refresh',return_value=({}, {'observations':0})) as quotes, \
                 patch('kdreams_provider.collect_cards', return_value=fresh_dataset), \
                 patch('official_publication.enrich_cards', side_effect=lambda dataset,**kwargs:dataset), \
                 patch('official_publication.enrich_start_flags', side_effect=lambda dataset,**kwargs:dataset), \
                 patch('frontend.export', side_effect=ValueError('invalid public layout')), \
                 patch('official_publication.publish_feed') as shared_publication:
                clock.now.return_value = datetime.fromisoformat('2026-10-17T23:10:00+00:00')
                with self.assertRaisesRegex(ValueError, 'invalid public layout'):
                    main()
                quotes.assert_called_once()
                shared_publication.assert_not_called()
                self.assertFalse(any(call.args[0] in ('commit', 'push') for call in git_call.call_args_list))


if __name__ == '__main__':
    unittest.main()
