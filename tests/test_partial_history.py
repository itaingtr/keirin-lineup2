"""An unresolved new rider must not suppress verified neighbours' histories."""
from copy import deepcopy
import json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parents[1]/'scripts'))
from previous_daily import seed_daily,load_daily,identity_digest
from rider_history import ensure,hydrate,load_snapshot,read_index,save_player,encode,apply_kdreams
from test_rider_history import card_for,histories,context
from partial_history import reader_asset
from verify_pages import verification_files

class PartialHistoryTests(unittest.TestCase):
    def example(self):
        card,races=card_for('20270101','20270101',3)
        for p in races[0]['players'][1:]:p.pop('playerId')
        card['html']='const races='+json.dumps(races,ensure_ascii=False)+';\nconst body='
        return card,races

    def test_known_history_survives_two_unknown_riders_without_fake_ids(self):
        card,races=self.example()
        with tempfile.TemporaryDirectory() as directory:
            site=Path(directory);index=read_index(site);known=races[0]['players'][0]
            save_player(site,index,known,histories(),checked=[context(races[0])])
            (site/'rider-history/current.json').write_text(encode(index))
            seed_daily(card,races,'run-100-1',site)
            result=ensure(site,card,races,'run-100-1')
            data=hydrate(site,load_snapshot(site,'20270101',card['html']),card['html'])
            self.assertEqual([len(p['meetings']) for p in data['races'][0]['players']],[10,0,0])
            self.assertEqual(result['pending'],2)
            self.assertFalse(ensure(site,card,races,'run-101-1')['changed'])
            self.assertEqual(len(read_index(site)['players']),1)
            for p in data['races'][0]['players'][1:]:
                self.assertIsNone(p['player_id']);self.assertNotIn('history_ref',p)
            # Background worker keeps the same unresolved placeholders empty.
            previous=load_daily(site,'20270101',card['html'])
            previous['sources']=[{'provider':'kdreams','kind':'previous_meetings','url':races[0]['source']}]
            apply_kdreams(site,previous,races)
            self.assertEqual(len(read_index(site)['players']),1)
            previous['races'][0]['players'][1]['meetings']=[{'invented':True}]
            with self.assertRaises(ValueError):identity_digest(previous['races'],history=True)

    def test_archives_still_reject_missing_registration(self):
        _,races=self.example()
        races[0]['source']=races[0]['source'].replace('20270101','20261113')
        with self.assertRaises(ValueError):identity_digest(races)

    def test_publication_checks_skip_only_empty_unresolved_references(self):
        with tempfile.TemporaryDirectory() as directory:
            site=Path(directory);(site/'data/20270101').mkdir(parents=True)
            (site/'index.html').write_text(self.example()[0]['html']+'<body data-ten-meetings="true"><p>2027.01.01</p><script src="/keirin-lineup2/ten-meetings-mp4-promotion-partial.js?v=test"></script>')
            data={'history_storage':'rider-master','races':[{'players':[{'player_id':None,'identity_pending':True,'meetings':[]},{'history_ref':{'path':'rider-history/015101/verified.json'}}]}]}
            (site/'data/20270101/ten-meetings.json').write_text(json.dumps(data))
            checks=verification_files(site)
            self.assertIn('rider-history/015101/verified.json',checks)
            self.assertIn('ten-meetings-mp4-promotion-partial.js',checks)

    def test_reader_derivation_preserves_archived_bytes(self):
        site=Path(__file__).parents[1]/'site'
        for name in ('previous-meetings.js','ten-meetings.js'):
            raw=(site/name).read_bytes()
            self.assertEqual(reader_asset(name,raw,'20261231'),(name,raw))
            derived,script=reader_asset(name,raw,'20270101')
            self.assertIn('-partial.js',derived)
            self.assertIn(b'identity_pending',script)

if __name__=='__main__':unittest.main()
