from pathlib import Path
from copy import deepcopy
import json
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).parents[1]/'scripts'))
from export_pages import public_html, export
from published_card import materialize_card, page_date
from published_card import parse_page
from rider_details import validate_details

ROOT=Path(__file__).parents[1]


def marks_for(day):
    return json.loads((ROOT/'site'/('line'+day+'.html')/'rakuten-marks.json').read_text()) if day>='20261030' else None


def without_marks(races):
    result=deepcopy(races)
    for race in result:
        for player in race['players']:
            player.pop('mark')
            player.pop('playerId',None)
            player.pop('identityPending',None)
    return result


class PublicPagesTests(unittest.TestCase):
    def test_flat_pages_keep_race_values_and_support_the_project_prefix(self):
        source=(ROOT/'site/index.html').read_text();day=page_date(source)
        identities=json.loads((ROOT/'site'/('line'+day+'.html')/'rider-identities.json').read_text()) if day>='20261102' else None
        result=public_html(source,day,marks_for(day),identities)
        self.assertEqual(without_marks(parse_page(source)),without_marks(parse_page(result)))
        for race in parse_page(result):
            for player in race['players']:
                if player.get('identityPending'):
                    self.assertFalse(player.get('playerId'),'Pending identities must not acquire a fabricated registration')
        self.assertIn('<base href="/keirin-lineup2/data/'+day+'/">',result)
        self.assertIn('src="/keirin-lineup2/'+('comments-passphrase.js' if day>='20261102' else 'comments.js'),result)
        self.assertIn('function webUrl(source){return source;}',result)
        self.assertNotIn('/open-web?',result)
        self.assertNotIn('value="/line',result)

    def test_export_has_identical_root_and_date_and_independent_saved_feed(self):
        with tempfile.TemporaryDirectory() as folder:
            report=export(ROOT/'site',folder)
            root=Path(folder);day=report['target_date'].replace('-','')
            self.assertEqual((root/'index.html').read_bytes(),(root/('line'+day+'.html')).read_bytes())
            self.assertIn('/itaingtr/keirin-lineup2/odds-diagnostics/',(root/'data'/day/'odds-config.json').read_text())
            self.assertTrue((root/'.nojekyll').exists())
            for raw in report['dates']:
                directory=ROOT/'site'/('line'+raw+'.html')
                expected=parse_page((directory/'index.html').read_text())
                details_path=directory/'rider-details.json'
                if details_path.exists():
                    details=json.loads(details_path.read_text())
                    validate_details(details,expected,raw[:4]+'-'+raw[4:6]+'-'+raw[6:])
                    rows={r['source_url']:{p['no']:p for p in r['players']} for r in details['races']}
                    for race in expected:
                        for player in race['players']:
                            profile=rows[race['source']][player['no']]
                            player['prefecture'],player['age']=profile['prefecture'],profile['age']
                self.assertEqual(without_marks(parse_page((root/('line'+raw+'.html')).read_text())),
                                 without_marks(expected))
                if raw<'20261030':
                    self.assertEqual(parse_page((root/('line'+raw+'.html')).read_text()),parse_page((ROOT/'site'/('line'+raw+'.html')/'index.html').read_text()))

    def test_materialization_rejects_date_regression(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'index.html').write_text((ROOT/'site/index.html').read_text())
            older=(ROOT/'site/line20261021.html/index.html').read_text()
            with self.assertRaises(ValueError):
                materialize_card({'target_date':'2026-10-21','html':older,'assets':{}},root)


if __name__=='__main__':unittest.main()
