from pathlib import Path
import json
import re
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from grand_prix import PAGE, export_gp
from published_card import parse_page


class GrandPrixTests(unittest.TestCase):
    def test_isolated_preview(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            export_gp(Path(__file__).resolve().parents[1] / 'site', out, ['20261227'])
            page = (out/PAGE).read_text()
            race, = parse_page(page)
            self.assertEqual((race['venue'],race['race'],race['startTime']), ('いわき平',11,'16:30'))
            self.assertEqual([group[0]['riders'] for group in race['groups']], [[9,1],[5,2,6],[3],[4,7],[8]])
            data = json.loads(re.search(r'id="gp-forecast">(.*?)</script>', page)[1])
            quote = data['results'][0]['snapshot']
            self.assertTrue(quote['forecast'])
            self.assertEqual(len({(p['first'],p['second']) for p in quote['odds'] if p['first']!=p['second'] and p['value']>0}),72)
            self.assertFalse((out/'data/20261230').exists())
            self.assertIn('/keirin-lineup2/data/gp2026/',page)
            for name in ['ten-meetings.json','previous-daily.json']:
                self.assertEqual(len(json.loads((out/'data/gp2026'/name).read_text())['races'][0]['players']),9)
