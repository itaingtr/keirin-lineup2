"""Outage policy uses observed K data while retaining checked official versions."""
from copy import deepcopy
from datetime import datetime,timedelta,timezone
import json,os,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).parents[1]/'scripts'))
import recent_flags
from rider_history import apply_kdreams,context,read_index,read_player,save_player,encode,refresh_subset,ensure,load_snapshot
from rider_history_worker import collect_batch
from test_recent_flags import display,read,record,IDENTIFIER,K
from test_rider_history import card_for,meeting,histories


class KOnlyFlagTests(unittest.TestCase):
    def archive(self,site,identifier='014505'):
        member={'no':4,'name':'雨谷一樹','period':96,'playerId':identifier}
        path=Path(site)/'line20261103.html'/'index.html';path.parent.mkdir()
        path.write_text('const races='+json.dumps([{'source':K['source_url'].split('?')[0],'players':[member]}],ensure_ascii=False)+';\nconst body=')

    @patch.dict(os.environ,{'KEIRIN_SOURCE_POLICY':'kdreams'})
    def test_k_only_reads_k_sources_and_keeps_unknown_h(self):
        with tempfile.TemporaryDirectory() as folder:
            self.archive(folder);calls=[]
            def guarded(url):
                self.assertTrue(url.startswith('https://keirin.kdreams.jp/'));calls.append(url)
                return read(url)
            with patch('recent_flags.OfficialClient',side_effect=AssertionError('No official request')):
                batch=recent_flags.collect(display(),folder,read=guarded)
            self.assertEqual(batch['errors'],[]);self.assertEqual(len(calls),2)
            data=batch['records'][0];player=data['players'][0]
            self.assertEqual((player['start'],player['home'],player['back']),(True,None,False))
            self.assertEqual(player['player_id'],'014505')
            recent_flags.apply(folder,batch)
            self.assertEqual(recent_flags.pending(display(),folder),{})
            day=recent_flags.enrich(display(),folder)['races'][0]['players'][0]['meetings'][0]['days'][0]
            self.assertIsNone(day['home']);self.assertEqual(day['flags_provider'],'kdreams')
            self.assertEqual(day['flag_sources']['back']['url'],K['source_url'])
            with patch.dict(os.environ,{'KEIRIN_SOURCE_POLICY':'official'}):
                later=datetime.fromisoformat(data['checked_at'])+timedelta(hours=1)
                self.assertIn(IDENTIFIER,recent_flags.pending(display(),folder,now=later))

    @patch.dict(os.environ,{'KEIRIN_SOURCE_POLICY':'kdreams'})
    def test_missing_or_changed_historical_identity_is_not_guessed(self):
        for identifier in (None,'014506'):
            with tempfile.TemporaryDirectory() as folder:
                if identifier:self.archive(folder,identifier)
                batch=recent_flags.collect(display(),folder,read=read)
                self.assertEqual(batch['records'],[]);self.assertTrue(batch['errors'])

    @patch.dict(os.environ,{'KEIRIN_SOURCE_POLICY':'kdreams'})
    def test_one_bad_rider_does_not_discard_verified_peer(self):
        with tempfile.TemporaryDirectory() as folder:
            self.archive(folder);data=display();bad=deepcopy(data['races'][0]['players'][0])
            bad.update(name='別人',player_id='014506',no=2)
            bad['meetings'][0]['days'][0]['player_id']='014506';data['races'][0]['players'].append(bad)
            batch=recent_flags.collect(data,folder,read=read)
            self.assertEqual([p['player_id'] for p in batch['records'][0]['players']],['014505'])
            self.assertEqual(len(batch['errors']),1)

    @patch.dict(os.environ,{'KEIRIN_SOURCE_POLICY':'kdreams'})
    def test_real_receipts_are_required_and_h_is_not_inferred(self):
        with tempfile.TemporaryDirectory() as folder:
            self.archive(folder);data=recent_flags.collect(display(),folder,read=read)['records'][0]
            bad=deepcopy(data);bad['players'][0]['home']=False
            bad['players'][0]['flag_sources']['home']=bad['players'][0]['flag_sources']['back']
            with self.assertRaises(ValueError):recent_flags.validate_record(bad)
            bad=deepcopy(data);bad['players'][0]['flag_sources']['back']['url']=K['source_url'].replace('0012','0011')
            with self.assertRaises(ValueError):recent_flags.validate_record(bad)
            bad=deepcopy(data);bad.pop('provider')
            with self.assertRaises(ValueError):recent_flags.validate_record(bad)

    @patch.dict(os.environ,{'KEIRIN_SOURCE_POLICY':'kdreams'})
    def test_supplement_preserves_richer_official_cache_and_immutable_revision(self):
        with tempfile.TemporaryDirectory() as folder:
            old=record()
            target=next(p for p in old['players'] if p['player_id']=='014505')
            target['start']=None;target['flag_sources'].pop('start')
            recent_flags.apply(folder,{'records':[old]})
            entry=deepcopy(recent_flags.read_index(folder)['races'][IDENTIFIER]);payload=(Path(folder)/entry['path']).read_bytes()
            self.archive(folder)
            batch=recent_flags.collect(display(),folder,read=read)
            # The normal hourly retry window protects sources from tight loops.
            if not batch['records']:
                with patch('recent_flags.pending',return_value={IDENTIFIER:recent_flags.wanted(display())[IDENTIFIER]}):
                    batch=recent_flags.collect(display(),folder,read=read)
            recent_flags.apply(folder,batch)
            current=recent_flags.read_record(folder,recent_flags.read_index(folder)['races'][IDENTIFIER])
            actual=next(p for p in current['players'] if p['player_id']=='014505')
            self.assertEqual(len(current['players']),len(old['players']))
            self.assertEqual((actual['start'],actual['home'],actual['back']),(True,False,False))
            self.assertEqual(actual['flag_sources']['back']['provider'],'keirin.jp')
            self.assertEqual((Path(folder)/entry['path']).read_bytes(),payload)


class KOnlyHistoryTests(unittest.TestCase):
    @patch.dict(os.environ,{'KEIRIN_SOURCE_POLICY':'kdreams'})
    def test_official_entry_points_fail_before_a_source_session_is_created(self):
        from ten_meetings import collect,repair_high_grades
        with (patch('ten_meetings.OfficialClient',side_effect=AssertionError('No official session')),
              patch('ten_meetings.ProfileReader',side_effect=AssertionError('No official profile session'))):
            with self.assertRaisesRegex(ValueError,'K-only source policy'):collect([],'2026-11-13')
            with self.assertRaisesRegex(ValueError,'K-only source policy'):repair_high_grades({},[],'2026-11-13')
        with self.assertRaisesRegex(ValueError,'K-only source policy'):
            collect_batch(Path('.'),{},[],provider='keirin.jp')

    @patch.dict(os.environ,{'KEIRIN_SOURCE_POLICY':'kdreams'})
    def test_k_previous_meetings_merge_without_claiming_ten_official_checks(self):
        with tempfile.TemporaryDirectory() as folder:
            site=Path(folder);card,races=card_for();player=races[0]['players'][0]
            index=read_index(site);save_player(site,index,player,histories(),checked=['27:20260801'])
            (site/'rider-history/current.json').write_text(encode(index))
            before={p:p.read_bytes() for p in (site/'rider-history').glob('*/*.json')}
            groups=[meeting('2026-11-01',provider='kdreams'),meeting('2026-11-05',provider='kdreams')]
            receipt={'provider':'kdreams','url':races[0]['source'],'observed_at':'2026-11-12T12:00:00+00:00','kind':'previous_meetings'}
            data={'schema_version':1,'provider':'kdreams','target_date':card['target_date'],'sources':[receipt],
                  'races':[{'source_url':races[0]['source'],'players':[{'no':1,'name':player['name'],'period':int(player['period']),
                            'player_id':player['playerId'],'meetings':groups}]}]}
            with (patch('rider_history_worker.collect',side_effect=AssertionError('No official profile read')),
                  patch('previous_meetings.collect',return_value=data)):
                batch=collect_batch(site,card,races)
            self.assertEqual(batch['data']['provider'],'kdreams')
            apply_kdreams(site,batch['data'],batch['races'])
            entry=read_index(site)['players'][player['playerId']];saved=read_player(site,entry)
            self.assertEqual(len(saved['meetings']),10)
            self.assertEqual([m['start_date'] for m in saved['meetings'][-2:]],['2026-11-01','2026-11-05'])
            self.assertNotIn(context(races[0]),entry['checked_contexts'])
            self.assertIn(context(races[0]),entry['pending_contexts'])
            self.assertIn(context(races[0]),entry['kdreams_contexts'])
            self.assertEqual(refresh_subset(site,races,provider='kdreams'),[])
            self.assertEqual(before,{p:p.read_bytes() for p in before})
            self.assertEqual(saved['meetings'][-1]['rank_source'],receipt)
            official_checks=deepcopy(entry['checked_contexts']);official_pending=deepcopy(entry['pending_contexts'])
            status=ensure(site,card,races,'run-101-1',allow_missing_previous=True)
            self.assertEqual(status['pending'],0)
            self.assertFalse(load_snapshot(site,'20261113',card['html'])['races'][0]['players'][0]['pending'])
            entry=read_index(site)['players'][player['playerId']]
            self.assertEqual(entry['checked_contexts'],official_checks)
            self.assertEqual(entry['pending_contexts'],official_pending)
            with patch.dict(os.environ,{'KEIRIN_SOURCE_POLICY':'official'}):
                self.assertEqual(ensure(site,card,races,'run-102-1',allow_missing_previous=True)['pending'],1)

    @patch.dict(os.environ,{'KEIRIN_SOURCE_POLICY':'kdreams'})
    def test_complete_saved_k_previous_snapshot_is_reused_without_source_reads(self):
        from previous_daily import ensure_daily
        with tempfile.TemporaryDirectory() as folder:
            site=Path(folder);card,races=card_for();player=races[0]['players'][0]
            source={'provider':'kdreams','url':races[0]['source'],'observed_at':'2026-11-12T12:00:00+00:00','kind':'previous_meetings'}
            data={'schema_version':1,'provider':'kdreams','target_date':card['target_date'],'sources':[source],
                  'races':[{'source_url':races[0]['source'],'players':[{'no':1,'name':player['name'],'period':int(player['period']),
                            'player_id':player['playerId'],'meetings':[meeting('2026-11-05',provider='kdreams')]}]}]}
            ensure_daily(card,races,'run-100-1',site,collector=lambda *_:data)
            with patch('previous_meetings.collect',side_effect=AssertionError('Checked snapshot must not be fetched again')):
                batch=collect_batch(site,card,races)
            self.assertEqual(batch['data']['sources'],[source])
            self.assertEqual(batch['data']['races'],data['races'])

    @patch.dict(os.environ,{'KEIRIN_SOURCE_POLICY':'kdreams'})
    def test_unknown_identity_race_does_not_block_known_race(self):
        with tempfile.TemporaryDirectory() as folder:
            card,races=card_for();bad=deepcopy(races[0]);bad['source']=bad['source'].replace('0006/','0007/')
            bad['players'][0].pop('playerId');races.append(bad)
            player=races[0]['players'][0]
            data={'schema_version':1,'provider':'kdreams','target_date':card['target_date'],
                  'sources':[{'provider':'kdreams','url':races[0]['source'],'observed_at':'2026-11-12T12:00:00+00:00','kind':'previous_meetings'}],
                  'races':[{'source_url':races[0]['source'],'players':[{'no':1,'name':player['name'],'period':int(player['period']),
                            'player_id':player['playerId'],'meetings':[]}]}]}
            with patch('previous_meetings.collect',return_value=data) as collect:
                batch=collect_batch(Path(folder),card,races)
            self.assertEqual(batch['races'],[races[0]])
            collect.assert_called_once()

if __name__=='__main__':unittest.main()
