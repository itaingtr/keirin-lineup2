from pathlib import Path
import sys,unittest
sys.path.insert(0,str(Path(__file__).parents[1]/'scripts'))
from promotions import parse,profile_url,merge_supplement,within_promotion_months
from datetime import date
from source_http import Document
class PromotionTests(unittest.TestCase):
 def profile(self,history,score='93.25'):
  return Document('<h1>確認選手選手のプロフィール</h1><dl>登録番号 015365 期別 115期</dl><ul>'+history+'</ul><section><a href="/keirin/nagoya/racecard/2026123042/1/12">12/30</a>競走得点 '+score+'</section><section><a href="/keirin/kawasaki/racecard/2026121934/4/11">12/22</a>競走得点 92.00</section>').root
 def read(self,history):return parse(self.profile(history),{'playerId':'015365','name':'確認選手','period':'115'},profile_url('015365'),'2026-12-31T00:00:00Z')
 def test_special_and_future_renewal_make_one_event(self):
  data=self.read('<li>S級2班 (2027年1月1日)</li><li>S級2班 (2026年12月23日) 特別昇級</li><li>A級1班 (2026年7月1日)</li>')
  self.assertEqual(len(data['events']),1);e=data['events'][0]
  self.assertEqual((e['date'],e['kind'],e['score']),('2026-12-23','special','93.25'))
 def test_regular_january_and_july(self):
  for year,month in [(2027,1),(2026,7)]:
   data=self.read(f'<li>S級2班 ({year}年{month}月1日)</li><li>A級1班 (2025年7月1日)</li>')
   self.assertEqual(data['events'][0]['date'],f'{year}-{month:02}-01')
 def test_no_fake_score_or_downgrade_event(self):
  data=self.read('<li>A級1班 (2026年7月1日)</li><li>S級2班 (2026年1月1日)</li>');self.assertEqual(data['events'],[])
  data=self.read('<li>S級2班 (2026年1月1日)</li><li>A級1班 (2025年7月1日)</li>');self.assertIsNone(data['events'][0]['score'])
 def test_identity_mismatch_rejected(self):
  with self.assertRaises(ValueError):parse(self.profile('<li>A級1班 (2026年7月1日)</li>'),{'playerId':'015365','name':'別人','period':'115'},profile_url('015365'),'2026-12-31T00:00:00Z')
 def test_special_supplement_supersedes_forecast_without_erasing_entry_score(self):
  row={'name':'確認選手','period':'115','events':[{'date':'2026-12-23','kind':'special','score':'97.40','score_status':'first_s_entry','score_source_url':'https://example.test/card','score_race_date':'20261230'},{'date':'2027-01-01','kind':'regular','score':None}]}
  extra={'name':'確認選手','period':'115','supersedes':['2027-01-01'],'events':[{'date':'2026-12-23','kind':'special','score':None,'score_status':'unavailable'}]}
  result=merge_supplement(row,extra)
  self.assertEqual(len(result['events']),1)
  self.assertEqual(result['events'][0]['score'],'97.40')
  self.assertEqual(result['events'][0]['score_status'],'first_s_entry')
  self.assertEqual(len(row['events']),2)
 def test_three_calendar_month_color_window(self):
  event=[{'date':'2026-12-23','score_race_date':'20261230'}]
  self.assertTrue(within_promotion_months(event,date(2027,3,22)))
  self.assertFalse(within_promotion_months(event,date(2027,3,23)))
  self.assertFalse(within_promotion_months(event,date(2026,12,22)))
  self.assertTrue(within_promotion_months([{'date':'2027-01-01','score_race_date':'20261231'}],date(2026,12,31)))
  self.assertTrue(within_promotion_months([{'date':'2026-11-30'}],date(2027,2,27)))
  self.assertFalse(within_promotion_months([{'date':'2026-11-30'}],date(2027,2,28)))
  self.assertFalse(within_promotion_months([],date(2027,1,1)))
if __name__=='__main__':unittest.main()
