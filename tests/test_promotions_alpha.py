from pathlib import Path
import sys,unittest
sys.path.insert(0,str(Path(__file__).parents[1]/'scripts'))
from promotions_alpha import parse,previous_a
from source_http import Document
class AlphaTests(unittest.TestCase):
 def test_explicit_dates_and_identity(self):
  person={'playerId':'015365','name':'確認選手','period':'115'}
  html='<h1>確認 選手</h1><table><tr><td>登録番号</td><td>015365</td></tr><tr><td>期</td><td>115期</td></tr></table><h3>2026年7月にA級からS級に昇級</h3><li>2026/6/30S級に上がって初出走 岸和田</li>'
  row=parse(html,person,'https://keirin-alpha.com/racers/015365.html')
  self.assertEqual(row['events'][0]['date'],'2026-07-01')
  self.assertIsNone(row['events'][0]['score'])
  self.assertEqual(row['first_s_dates'],[{'date':'2026-06-30','venue':'岸和田'}])
  with self.assertRaises(ValueError):parse(html,dict(person,period='117'),row['source_url'])
 def test_first_s_entry_requires_an_a_previous_meeting_and_no_current_start(self):
  def fixture(current,prior):
   return Document('<table><tr><th>今場所成績</th><th>前場所成績</th><th>前々場所成績</th></tr><tr><td class="rider">確認選手和歌山/35/115</td><td>97.40</td><td>'+current+'</td><td>'+prior+'</td><td>前々</td></tr></table>').root
  p={'name':'確認選手','period':'115'}
  self.assertTrue(previous_a(fixture('<ul><li></li></ul>','12/22Ａ級決勝'),p))
  self.assertFalse(previous_a(fixture('12/30Ｓ級予選','12/22Ａ級決勝'),p))
  self.assertFalse(previous_a(fixture('','12/22Ｓ級特選'),p))
if __name__=='__main__':unittest.main()
