from pathlib import Path
import sys,unittest
sys.path.insert(0,str(Path(__file__).parents[1]/'scripts'))
from promotions_alpha import parse
class AlphaTests(unittest.TestCase):
 def test_explicit_dates_and_identity(self):
  person={'playerId':'015365','name':'確認選手','period':'115'}
  html='<h1>確認 選手</h1><table><tr><td>登録番号</td><td>015365</td></tr><tr><td>期</td><td>115期</td></tr></table><h3>2026年7月にA級からS級に昇級</h3><li>2026/6/30S級に上がって初出走 岸和田</li>'
  row=parse(html,person,'https://keirin-alpha.com/racers/015365.html')
  self.assertEqual(row['events'][0]['date'],'2026-07-01')
  self.assertIsNone(row['events'][0]['score'])
  self.assertEqual(row['first_s_dates'],[{'date':'2026-06-30','venue':'岸和田'}])
  with self.assertRaises(ValueError):parse(html,dict(person,period='117'),row['source_url'])
if __name__=='__main__':unittest.main()
