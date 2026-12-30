from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).parents[1] / 'scripts'))
from rider_identities import collect_identities, validate_identities
from collect_sources import parse_card
from render_races import validate
from test_sources import fixture, doc, URL, OBSERVED


class RiderIdentityTests(unittest.TestCase):
    def setUp(self):
        self.card,self.odds=fixture()
        parsed,_=parse_card(doc(self.card,self.odds),URL,OBSERVED)
        self.races=validate({'schema_version':1,'provider':'winticket','target_date':'2026-10-22',
                             'expected_races':1,'races':[parsed]})[1]

    def test_existing_official_ids_do_not_need_new_reads(self):
        def blocked(*args):self.fail('Existing verified IDs must not be recollected')
        result=collect_identities(self.races,'2026-10-22',OBSERVED,blocked)
        self.assertEqual([p['player_id'] for p in result['races'][0]['players']],['1','2','3'])

    def test_first_day_ids_are_checked_against_all_cars_names_and_periods(self):
        for p in self.races[0]['players']:p.pop('playerId')
        race_id='128720261022'
        self.card['race']['id']=race_id
        for entry in self.card['entries']:entry['raceId']=race_id
        reader=lambda *args:(doc(self.card,self.odds),OBSERVED)
        result=collect_identities(self.races,'2026-10-22',OBSERVED,reader)
        self.assertEqual(result['races'][0]['players'][0]['player_id'],'1')
        for edit in [lambda c:c['players'][0].update(name='違う選手'),
                     lambda c:c['players'][0].update(term=999),
                     lambda c:c['entries'][0].update(number=4),
                     lambda c:c['schedule'].update(date='20261023')]:
            original=deepcopy(self.card);edit(self.card)
            with self.assertRaises(ValueError):collect_identities(self.races,'2026-10-22',OBSERVED,reader)
            self.card=original

    def test_saved_ids_cannot_move_to_another_rider_or_history(self):
        data=collect_identities(self.races,'2026-10-22',OBSERVED)
        for edit in [lambda d:d['races'][0]['players'][0].update(player_id='2'),
                     lambda d:d['races'][0]['players'][0].update(name='違う選手'),
                     lambda d:d.update(target_date='2026-10-23')]:
            changed=deepcopy(data);edit(changed)
            with self.assertRaises(ValueError):validate_identities(changed,self.races,'2026-10-22')

    def optional_races(self):
        source='https://keirin.kdreams.jp/kochi/racedetail/7420261231010006/'
        race=deepcopy(self.races[0])
        race.update(source=source,venue='高知',venueCode='74',meetingStart='20261231',meetingDay=1,race=6)
        for player in race['players']:
            player['meetingResults']=[]
            player.pop('playerId',None)
        race['players'][0]['playerId']='015101'
        return [race]

    def test_optional_registration_keeps_complete_roster_without_source_reads(self):
        races=self.optional_races()
        def blocked(*args):self.fail('An optional JKA registration must not trigger another provider')
        data=collect_identities(races,'2026-12-31',OBSERVED,blocked,allow_unidentified=True)
        self.assertEqual(data['schema_version'],2)
        self.assertEqual([p['player_id'] for p in data['races'][0]['players']],['015101',None,None])
        self.assertTrue(data['races'][0]['players'][1]['identity_pending'])
        self.assertEqual(len(data['races'][0]['players']),3)

    def test_optional_registration_cannot_downgrade_a_known_identity_or_weakly_match(self):
        races=self.optional_races()
        data=collect_identities(races,'2026-12-31',OBSERVED,allow_unidentified=True)
        for edit in [lambda d:d['races'][0]['players'][0].update(player_id=None,identity_pending=True),
                     lambda d:d['races'][0]['players'][1].update(identity_pending=False),
                     lambda d:d['races'][0]['players'][1].update(name='別人'),
                     lambda d:d['races'][0]['players'][1].update(period='999'),
                     lambda d:d.update(schema_version=1),
                     lambda d:d.pop('identity_policy')]:
            changed=deepcopy(data);edit(changed)
            with self.assertRaises(ValueError):validate_identities(changed,races,'2026-12-31')

    def test_optional_registration_is_not_available_to_legacy_cards(self):
        with self.assertRaises(ValueError):
            collect_identities(self.races,'2026-10-22',OBSERVED,allow_unidentified=True)
        races=self.optional_races()
        races[0]['source']=races[0]['source'].replace('20261231','20261230')
        with self.assertRaises(ValueError):
            collect_identities(races,'2026-12-30',OBSERVED,allow_unidentified=True)


if __name__=='__main__':unittest.main()
