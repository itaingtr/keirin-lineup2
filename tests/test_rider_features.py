from copy import deepcopy
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest

sys.path.insert(0,str(Path(__file__).parents[1]/'scripts'))
from export_pages import public_html
from published_card import parse_page
from rider_features import rider_appearance
from rider_features import rider_features
from rider_identities import collect_identities
from render_races import render,validate

ROOT=Path(__file__).parents[1]


class RiderFeaturesTests(unittest.TestCase):
    def optional_page(self,known=True):
        dataset={'schema_version':1,'provider':'kdreams','target_date':'2026-12-31','expected_races':1,
                 'races':[{'venue':'高知','race':6,'source':'https://keirin.kdreams.jp/kochi/racedetail/7420261231010006/',
                           'race_type':'Ｓ級予選','grade_code':2,'start_time':'15:23','lineup':'12/3',
                           'players':[{'no':number,'name':'選手'+str(number),'score':100.25,'period':110+number,
                                       'mark':'','stats':[1,2,3,4,5,6],
                                       **({'player_id':'015101'} if number==1 and known else {})}
                                      for number in (1,2,3)]}]}
        identities=collect_identities(validate(dataset)[1],'2026-12-31','2026-12-30T12:00:00+00:00',allow_unidentified=True)
        return rider_features(render(dataset),'20261231',identities)

    def test_unregistered_rider_has_normal_car_and_no_shared_condition_key(self):
        page,races=self.optional_page()
        self.assertEqual(len(races[0]['players']),3)
        self.assertEqual(races[0]['players'][0]['playerId'],'015101')
        self.assertNotIn('playerId',races[0]['players'][1])
        self.assertTrue(races[0]['players'][1]['identityPending'])
        functions='\n'.join(re.search(r'function '+name+r'\([^\n]*\{[\s\S]*?\n\}',page)[0]
                            for name in ('meetingMarkup','riderMarkup'))
        code=r'''
const vm=require('node:vm'),input=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
const context={escapeHtml:String,conditionRaceId:()=> '067420261231',conditionDate:'2026-12-31'};
vm.createContext(context);vm.runInContext(input.functions,context);
process.stdout.write(JSON.stringify(input.race.players.map(p=>context.riderMarkup(p.no,input.race))));
'''
        result=subprocess.run(['node','-e',code],input=json.dumps({'functions':functions,'race':races[0]}),
                              text=True,capture_output=True,check=True,timeout=10)
        known,unknown,_=json.loads(result.stdout)
        self.assertIn('condition-car',known)
        self.assertIn('data-player-id="015101"',known)
        self.assertIn('class="car c2"',unknown)
        self.assertNotIn('condition-car',unknown)
        self.assertNotIn('data-player-id',unknown)
        self.assertNotIn('condition-today',unknown)

    def test_all_unregistered_roster_omits_empty_condition_reader(self):
        page,races=self.optional_page(known=False)
        self.assertEqual(len(races[0]['players']),3)
        self.assertNotRegex(page,r'<script[^>]+rider-condition\.js')

    def test_s_moves_only_for_new_appearance_without_changing_race_data(self):
        directory=ROOT/'site/line20261102.html'
        source=(directory/'index.html').read_text()
        marks=json.loads((directory/'rakuten-marks.json').read_text())
        identities=json.loads((directory/'rider-identities.json').read_text())
        archived=public_html(source,'20261102',marks,identities)
        self.assertNotIn('rider-appearance-style',archived)
        self.assertIn('''<div class="rider"><span class="recent-s">''',archived)
        updated=rider_appearance(archived)
        self.assertIn('''<span class="period">'+p.period+'</span><span class="recent-s">'+p.stats[0]+'</span><div class="stats">''',updated)
        self.assertEqual(parse_page(archived),parse_page(updated))
        self.assertIn('top:27px',updated);self.assertIn('top:62px',updated)

    def test_new_controls_preserve_results_and_add_verified_official_ids(self):
        directory=ROOT/'site/line20261102.html'
        source=(directory/'index.html').read_text()
        marks=json.loads((directory/'rakuten-marks.json').read_text())
        identities=json.loads((directory/'rider-identities.json').read_text())
        output=public_html(source,'20261102',marks,identities)
        before,after=parse_page(source),parse_page(output)
        for original,published in zip(before,after):
            for old,new in zip(original['players'],published['players']):
                self.assertRegex(new['playerId'],r'^\d{1,12}$')
                self.assertEqual(old['meetingResults'],new['meetingResults'])
                for field in ('no','name','period','score','rawScore','stats'):self.assertEqual(old[field],new[field])
        self.assertIn('class="video-link result-link"',output)
        self.assertIn('class="car condition-car c',output)
        self.assertIn('/keirin-lineup2/comments-passphrase.js',output)
        self.assertNotIn('▶ 映像を見る',output)

    def test_wrong_player_identity_cannot_enable_condition_writes(self):
        directory=ROOT/'site/line20261102.html'
        source=(directory/'index.html').read_text()
        marks=json.loads((directory/'rakuten-marks.json').read_text())
        identities=json.loads((directory/'rider-identities.json').read_text())
        wrong=deepcopy(identities);wrong['races'][0]['players'][0]['name']='別の選手'
        with self.assertRaises(ValueError):public_html(source,'20261102',marks,wrong)

    def test_earlier_pages_keep_their_existing_controls_and_auth(self):
        directory=ROOT/'site/line20261101.html'
        source=(directory/'index.html').read_text()
        marks=json.loads((directory/'rakuten-marks.json').read_text())
        output=public_html(source,'20261101',marks)
        self.assertIn('▶ 映像を見る',output)
        self.assertIn('https://www.winticket.jp/keirin/',output)
        self.assertNotIn('condition-car',output)
        self.assertIn('/keirin-lineup2/comments.js',output)
        self.assertNotIn('/keirin-lineup2/comments-passphrase.js',output)


if __name__=='__main__':unittest.main()
