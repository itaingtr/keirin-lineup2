from copy import deepcopy
import hashlib,json,sys,tempfile,unittest
from datetime import date
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parents[1]/'scripts'))
from promotion_cohort import export_cohort,immutable,read_checked,CUTOFF
from compact_navigation import _quick_links

class PromotionCohortTests(unittest.TestCase):
 def test_fixed_baseline_survives_new_s_entry_and_tampering_is_rejected(self):
  with tempfile.TemporaryDirectory() as directory:
   site=Path(directory)/'site';output=Path(directory)/'public';site.mkdir();output.mkdir();(site/'promotion-cohorts/202701').mkdir(parents=True)
   original=Path(__file__).parents[1]/'site/promotion-riders';(site/'promotion-riders').mkdir()
   for file in original.iterdir():(site/'promotion-riders'/file.name).write_bytes(file.read_bytes())
   row={'player_id':'015421','name':'秋本耀太郎','period':117,'prefecture':'栃木県','identity_verified':True,'identity_source_url':'https://keirin-alpha.com/racers/015421.html','promotion':{'date':'2027-01-01','kind':'regular'},'baseline':{'as_of':CUTOFF,'source_date':'2026-12-27','stats':[1,2,3,4,5,6],'score':88.04},'a_meetings':[],'pre_meetings':[]}
   ref=immutable(site,'promotion-cohorts/202701/players/015421',row)
   pointer={'term':'2027-01-01','roster_source':'https://keirin-alpha.com/kyuhan/a-to-s.html','players':[{'player_id':row['player_id'],'name':row['name'],'period':117,**ref}]};(site/'promotion-cohorts/202701/current.json').write_text(json.dumps(pointer))
   dated=site/'line20270101.html';dated.mkdir();race={'source':'https://keirin.kdreams.jp/toride/racedetail/2320270101010009/','raceType':'S級予選','players':[{'no':6,'name':row['name'],'period':'117','stats':[8,7,6,5,4,3],'rawScore':98.0}]}
   def write(): (dated/'index.html').write_text('const races='+json.dumps([race])+';\nconst body=')
   write();export_cohort(site,output,today=date(2027,1,1));first=json.loads((output/'promotion-riders/202701.json').read_text())['players'][0]
   self.assertEqual(first['baseline']['stats'],[1,2,3,4,5,6]);self.assertEqual(first['latest_s']['score'],98.0)
   race['players'][0]['rawScore']=101.25;write();export_cohort(site,output,today=date(2027,1,1));second=json.loads((output/'promotion-riders/202701.json').read_text())['players'][0]
   self.assertEqual(first['baseline'],second['baseline']);self.assertEqual(second['latest_s']['score'],101.25)
   # A later S-class entry must not change the previous semester's final page.
   july=site/'line20270701.html';july.mkdir();future=deepcopy(race);future['source']=future['source'].replace('2320270101010009','2320270701010009');future['players'][0]['rawScore']=120.0
   (july/'index.html').write_text('const races='+json.dumps([future])+';\nconst body=')
   export_cohort(site,output,today=date(2027,7,1))
   archived=json.loads((output/'promotion-riders/202701.json').read_text())
   self.assertEqual(archived['phase'],'previous');self.assertEqual(archived['players'][0]['latest_s']['score'],101.25)
   self.assertEqual(archived['players'][0]['baseline'],first['baseline'])
   self.assertIn('data-term="2027-07-01"',(output/'promotion-riders/index.html').read_text())
   self.assertTrue((output/'promotion-riders/202701/index.html').exists())
   self.assertEqual(json.loads((output/'promotion-riders/202707.json').read_text())['players'],[])
   (site/ref['path']).write_text('{}')
   with self.assertRaisesRegex(ValueError,'checksum'):read_checked(site,ref)

 def test_new_link_is_beside_all_riders_and_archived_menu_is_unchanged(self):
  old=_quick_links('20261231');self.assertNotIn('昇級選手',old)
  new=_quick_links('20270101');self.assertRegex(new,r'全選手成績</a><a[^>]+promotion-riders/index.html[^>]*>昇級選手</a>')
if __name__=='__main__':unittest.main()
