from copy import deepcopy
from datetime import date, timedelta
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).parents[1]/'scripts'))
from kdreams_provider import parse_card,parse_schedule,parse_exacta,collect_cards,collect_quote,race_identity,public_structure,MissingLineup,parse_result_flags,collect_result_flags,parse_lineup
from source_http import Document

URL='https://keirin.kdreams.jp/kochi/racedetail/7420261017020006/'
ODDS=URL+'?pageType=odds'
STAMP='2026-10-18T00:00:00+00:00'
MEETING={'venue':'高知','grade_code':2,'night':False}


def card(lineup=True,absent=False):
    title='<title>高知競輪 レース詳細 | テスト杯 6R Ｓ級予選 | 2026年10月18日</title>'
    header='<tr><th>直近4ヶ月の成績</th></tr><tr>'+''.join('<th>'+s+'</th>' for s in ['競走得点','S','B','逃','捲','差','マ'])+'</tr>'
    rows=''
    for n in (1,2,3):
        values=['A1','逃','3.92','101.25',str(n),'12','4','3','2','1']
        rows+='<tr'+(' class="absent"' if absent and n==3 else '')+'><td class="num">'+str(n)+'</td><td class="tip">'+('◎' if n==1 else '')+'</td><td class="rider"><a href="https://keirin.kdreams.jp/athlete/detail/01510'+str(n)+'/">選手'+str(n)+'</a>高知/30/10'+str(n)+'</td>'+''.join('<td>'+x+'</td>' for x in values)+'</tr>'
    lines='<div class="line_position"><span class="icon_p"><i class="p001"></i></span><span class="icon_p"><i class="p002"></i></span><span class="space"></span><span class="icon_p"><i class="p003"></i></span></div>' if lineup else ''
    return title+'<link rel="canonical" href="'+URL+'"><p>発走予定 15:23</p><table class="racecard_table">'+header+rows+'</table>'+lines


def matrix():
    head='<tr><th></th>'+''.join('<th class="n'+str(n)+'">'+str(n)+'</th>' for n in (1,2,3))+'</tr>'
    rows=''.join('<tr><th class="n'+str(second)+'">'+str(second)+'</th>'+''.join('<td>'+('-' if first==second else str(first*10+second+.125))+'</td>' for first in (1,2,3))+'</tr>' for second in (1,2,3))
    return '<div id="JS_ODDSCONTENTS_2shatan"><table class="odds_table">'+head+rows+'</table></div>'


def calendar():
    return '<div class="raceinfo_table"><table><tr><td>高知競輪</td><td><i class="gr2"></i><a href="'+URL+'">6R</a></td></tr></table></div>'


def festival_card(number=12, kind='ダイヤモンドレース', day=4, rider_classes=('SS','S1','S2')):
    # Source title/URL structure observed on Kokura 2026-11-21 12R. Keep
    # synthetic identities/statistics rather than committing collected data.
    source=f'https://keirin.kdreams.jp/kokura/racedetail/8120261118{day:02}{number:04}/'
    actual=date(2026,11,18)+timedelta(days=day-1)
    title=f'小倉競輪 レース詳細 | 朝日新聞社杯競輪祭 {number}R {kind} | {actual.year}年{actual.month}月{actual.day}日'
    markup=card().replace(URL,source).replace(
        '高知競輪 レース詳細 | テスト杯 6R Ｓ級予選 | 2026年10月18日',title)
    for rider_class in rider_classes:
        markup=markup.replace('<td>A1</td>','<td>'+rider_class+'</td>',1)
    return source,markup


def result_table():
    labels=['予想','着順','車番','選手名','着差','上り','決まり手','S／B','勝敗因']
    rows='<tr>'+''.join('<th>'+value+'</th>' for value in labels)+'</tr>'
    for n,rank,flags in [(1,2,'S'),(2,1,'B'),(3,3,'')]:
        rows+='<tr>'+''.join('<td>'+value+'</td>' for value in ['',str(rank),str(n),'選手'+str(n),'','11.'+str(n),'',flags,''])+'</tr>'
    return '<table class="result_table">'+rows+'</table>'


# Public lineup structure observed on Aomori 2026-11-05 12R. Parentheses
# are separate sibling icons, not a wrapper around the two competing cars.
CONTEST_OPEN='<span class="icon_p bracket_open">(</span>'
CONTEST_CLOSE='<span class="icon_p bracket_close">)</span>'
CONTEST_SEVEN='<span class="icon_p"><span class="p007">7</span><span class="p113">競り</span></span>'
CONTEST_THREE='<span class="icon_p"><span class="p003">3</span><span class="p113">競り</span></span>'
LINE_SPACE='<span class="icon_p space"></span>'


def contested_lineup():
    def rider(number,role):
        return '<span class="icon_p"><span class="p00'+str(number)+'">'+str(number)+'</span><span class="'+role+'"></span></span>'
    return '<div class="line_position"><span class="icon_p"><span class="p000">←</span></span>'+rider(1,'p201')+CONTEST_OPEN+CONTEST_SEVEN+CONTEST_THREE+CONTEST_CLOSE+LINE_SPACE+rider(2,'p202')+rider(6,'p105')+LINE_SPACE+rider(5,'p206')+rider(4,'p105')+LINE_SPACE*4+'</div>'


class KdreamsProviderTests(unittest.TestCase):
    def test_gp_titles_without_class(self):
        meeting = {'venue':'いわき平','grade_code':6}
        for label in ['予選（仁王賞）', '初日特選（韋駄天賞）', 'ヤンググランプリ']:
            old, html = festival_card(1, label, 1)
            url = 'https://keirin.kdreams.jp/iwakitaira/racedetail/1320261228010001/'
            html = html.replace(old,url).replace('朝日新聞社杯競輪祭','KEIRINグランプリ２０２６').replace('11月18日','12月28日')
            self.assertEqual(parse_card(Document(html).root,url,meeting)['race_type'],'Ｓ級'+label)
            with self.assertRaises(ValueError):
                parse_card(Document(html.replace('<td>S2</td>','<td>A2</td>')).root,url,meeting)

    def test_diamond_race_is_normalized_only_after_current_s_class_verification(self):
        meeting={'venue':'小倉','grade_code':5,'night':True}
        for grades in [('SS','S1','S2'),('ＳＳ','Ｓ１','Ｓ２')]:
            with self.subTest(grades=grades):
                source,markup=festival_card(rider_classes=grades)
                result=parse_card(Document(markup).root,source,meeting)
                self.assertEqual(result['race'],12)
                self.assertEqual(result['race_type'],'Ｓ級ダイヤモンドレース')
                self.assertEqual(result['source'],source)
                self.assertEqual(result['lineup'],'12/3')
                self.assertEqual([p['stats'] for p in result['players']],
                                 [[n,12,4,3,2,1] for n in (1,2,3)])
                self.assertEqual(race_identity(source)['date'],'20261121')
                # The normalized label stays inside the existing S-class
                # renderer contract; rider sidecars keep their old schema.
                from render_races import validate
                validate({'schema_version':1,'target_date':'2026-11-21',
                          'expected_races':1,'races':[result]})
                self.assertNotIn('class',result['players'][0])

    def test_special_race_never_infers_class_from_grade_name_or_another_table(self):
        meeting={'venue':'小倉','grade_code':5,'night':True}
        for grades in [('SS','A1','S2'),('SS','L1','S2'),('SS','','S2'),
                       ('SS','S3','S2'),('SS','S1/A1','S2')]:
            with self.subTest(grades=grades):
                source,markup=festival_card(rider_classes=grades)
                # An unrelated hidden S-class table cannot validate a bad
                # entrant in the one visible current-statistics table.
                _,hidden=festival_card()
                hidden=hidden[hidden.index('<table'):hidden.index('</table>')+8]
                hidden=hidden.replace('racecard_table','racecard_table none')
                with self.assertRaisesRegex(ValueError,'rider class differs'):
                    parse_card(Document(markup+hidden).root,source,meeting)
        source,markup=festival_card()
        for grade in (1,2,3,4,6):
            with self.subTest(grade=grade),self.assertRaisesRegex(ValueError,'Unrecognized'):
                parse_card(Document(markup).root,source,{**meeting,'grade_code':grade})
        with self.assertRaisesRegex(ValueError,'Unrecognized'):
            parse_card(Document(markup).root,source,{**meeting,'venue':'高知'})
        other_source=source.replace('/kokura/racedetail/81','/kochi/racedetail/74')
        other_markup=markup.replace(source,other_source).replace('小倉競輪','高知競輪')
        for venue in ('高知','小倉'):
            with self.subTest(venue=venue),self.assertRaisesRegex(ValueError,'Unrecognized'):
                parse_card(Document(other_markup).root,other_source,{**meeting,'venue':venue})
        for kind in ('未知特別競走','ダイヤモンドレース（予選）','ダイヤモンドレース Ｓ級予選'):
            source,markup=festival_card(kind=kind)
            with self.subTest(kind=kind),self.assertRaisesRegex(ValueError,'Unrecognized'):
                parse_card(Document(markup).root,source,meeting)
        source,markup=festival_card()
        duplicate=markup[markup.index('<table'):markup.index('</table>')+8]
        with self.assertRaisesRegex(ValueError,'Ambiguous'):
            parse_card(Document(markup+duplicate).root,source,meeting)

    def test_six_day_meeting_uses_calendar_day_without_a_four_day_limit(self):
        meeting={'venue':'小倉','grade_code':5,'night':True}
        for day in range(1,7):
            with self.subTest(day=day):
                source,markup=festival_card(kind='Ｓ級選抜',day=day)
                result=parse_card(Document(markup).root,source,meeting)
                target=date(2026,11,18)+timedelta(days=day-1)
                self.assertEqual(race_identity(result['source'])['date'],target.strftime('%Y%m%d'))
                schedule='<div class="raceinfo_table"><table><tr><td>小倉競輪</td><td><i class="gr5"></i><a href="'+source+'">12R</a></td></tr></table></div>'
                self.assertEqual(parse_schedule(Document(schedule).root,
                                 'https://keirin.kdreams.jp/',target)[0]['urls'],[source])

    def test_collect_festival_keeps_all_twelve_races_including_diamond(self):
        cards={}
        for number in range(1,13):
            source,markup=festival_card(number,kind='ダイヤモンドレース' if number==12 else 'Ｓ級選抜')
            cards[source]=markup
        schedule='<div class="raceinfo_table"><table><tr><td>小倉競輪</td><td><i class="gr5"></i><i class="s2"></i>'+''.join(
            '<a href="'+source+'">'+str(number)+'R</a>' for number,source in enumerate(cards,1))+'</td></tr></table></div>'
        calls=[]
        def read(url):
            calls.append(url)
            return Document(schedule if '/racecard/' in url else cards[url]).root,STAMP
        dataset=collect_cards('2026-11-21',read)
        self.assertEqual(dataset['expected_races'],12)
        self.assertEqual([r['race'] for r in dataset['races']],list(range(1,13)))
        self.assertEqual(dataset['races'][-1]['race_type'],'Ｓ級ダイヤモンドレース')
        self.assertEqual(dataset['excluded_meetings'],{})
        self.assertEqual(len(calls),13)
        self.assertFalse(any('pageType=odds' in url for url in calls))

    def test_empty_withdrawn_rows_and_columns_keep_active_exacta_prices(self):
        from source_http import cells
        doc=Document(matrix()).root
        table=next(doc.find_all('table'))
        rows=list(table.find_all('tr'))
        for row in rows[1:]:
            second=int(cells(row)[0].text())
            for first,cell in enumerate(cells(row)[1:],1):
                if first==2 or second==2:cell.children=[]
        # Empty active prices still fail; only an independently observed
        # withdrawal makes the empty row/column a cancelled combination.
        with self.assertRaises(ValueError):parse_exacta(doc,ODDS,STAMP)
        quote=parse_exacta(doc,ODDS,STAMP,withdrawn={2})
        prices={(p['first'],p['second']):p['value'] for p in quote['odds']}
        self.assertEqual(prices[1,3],13.125);self.assertEqual(prices[3,1],31.125)
        self.assertTrue(all(v is None for pair,v in prices.items() if 2 in pair))
        self.assertEqual(len(prices),6)

    def test_calendar_without_the_wrapper_still_requires_verified_race_date_and_venue(self):
        from datetime import date
        markup=calendar().replace('class="raceinfo_table"','class="raceinfo_new"')
        self.assertEqual(parse_schedule(Document(markup).root,'https://keirin.kdreams.jp/racecard/2026/10/18/',date(2026,10,18))[0]['urls'],[URL])
        with self.assertRaises(ValueError):
            parse_schedule(Document(markup).root,'https://keirin.kdreams.jp/racecard/2026/10/19/',date(2026,10,19))

    def test_published_withdrawal_suffix_preserves_identity_stats_and_absence(self):
        from kdreams_provider import parse_players
        from kdreams_history import parse_result_flags as history_flags
        markup=card().replace('高知/30/101','高知/30/101(欠車)')
        players=parse_players(Document(markup).root)
        self.assertTrue(players[0]['absent'])
        self.assertEqual((players[0]['name'],players[0]['period'],players[0]['stats']),
                         ('選手1',101,[1,12,4,3,2,1]))
        self.assertFalse(players[1]['absent'])
        # One withdrawn member of a historical race must not block verified
        # S/B results for the other riders in that same race.
        table=result_table().replace('<td>1</td><td>選手1</td>',
                                     '<td class="num">1</td><td>選手1</td>')
        rows=history_flags(Document(markup+table).root,URL+'?pageType=showResult')
        self.assertTrue(rows[1]['start'])
        for invalid in ['(不明)','(欠車)extra']:
            with self.assertRaises(ValueError):
                parse_players(Document(card().replace('高知/30/101','高知/30/101'+invalid)).root)

    def test_actual_competing_sibling_icons_preserve_one_position_and_source_order(self):
        value=parse_lineup(Document(contested_lineup()).root,list(range(1,8)))
        self.assertEqual(value,'1(73)/26/54')
        from render_races import parse_lineup as normalize_lineup
        self.assertEqual(normalize_lineup(value,list(range(1,8)))[0],
                         [{'type':'riders','riders':[1]},{'type':'contest','riders':[7,3]}])

    def test_legacy_multi_car_icon_still_represents_a_competing_position(self):
        old='<span class="icon_p"><span class="p007">7</span><span class="p003">3</span></span>'
        markup=contested_lineup().replace(CONTEST_OPEN+CONTEST_SEVEN+CONTEST_THREE+CONTEST_CLOSE,old)
        self.assertEqual(parse_lineup(Document(markup).root,list(range(1,8))),'1(73)/26/54')

    def test_toyohashi_single_role_on_only_follower(self):
        def rider(n):
            return f'<span class="icon_p"><span class="p00{n}">{n}</span></span>'
        lineup = LINE_SPACE.join([rider(1)+rider(6), rider(2)+rider(7),
                                  rider(5)+CONTEST_THREE, rider(4)])
        markup = '<div class="line_position">'+lineup+'</div>'
        self.assertEqual(parse_lineup(Document(markup).root, list(range(1,8))), '16/27/53/4')
        with self.assertRaises(ValueError):
            parse_lineup(Document(markup.replace(LINE_SPACE+rider(4),rider(4))).root, list(range(1,8)))

    def test_broken_competing_markers_are_rejected_instead_of_flattened(self):
        source=contested_lineup()
        malformed=[source.replace(CONTEST_OPEN,''),source.replace(CONTEST_CLOSE,''),
                   source.replace(CONTEST_OPEN,CONTEST_OPEN*2),source.replace(CONTEST_CLOSE,CONTEST_CLOSE*2),
                   source.replace(CONTEST_OPEN,CONTEST_CLOSE+CONTEST_OPEN),
                   source.replace(CONTEST_OPEN,'').replace(CONTEST_CLOSE,''),
                   source.replace(CONTEST_THREE,LINE_SPACE+CONTEST_THREE),
                   source.replace(CONTEST_THREE,CONTEST_SEVEN)]
        for markup in malformed:
            with self.subTest(markup=markup),self.assertRaises(ValueError):
                parse_lineup(Document(markup).root,list(range(1,8)))
        with self.assertRaisesRegex(ValueError,'at least two'):
            parse_lineup(Document(source.replace(CONTEST_THREE,'')).root,[1,2,4,5,6,7])
        with self.assertRaisesRegex(ValueError,'at least two'):
            parse_lineup(Document(source.replace(CONTEST_SEVEN,'').replace(CONTEST_THREE,'')).root,[1,2,4,5,6])

    def test_venue_spellings_and_tottori_are_not_relabelled(self):
        ident=race_identity('https://keirin.kdreams.jp/iwakitaira/racedetail/1320261017010001/')
        self.assertEqual(ident['code'],'13')
        with self.assertRaises(ValueError):race_identity('https://keirin.kdreams.jp/iwakidaira/racedetail/1320261017010001/')
        parsed=parse_card(Document(card().replace('選手1</a>高知','選手1</a>鳥取')).root,URL,MEETING)
        self.assertEqual(parsed['players'][0]['name'],'選手1')

    def test_postponed_opening_keeps_original_rakuten_links_and_actual_date(self):
        from venues import identity
        from render_races import validate
        for slug,code,venue in [('toride','23','取手'), ('hiratsuka','35','平塚')]:
            url=f'https://keirin.kdreams.jp/{slug}/racedetail/{code}20261225010112/'
            for reader in (identity,race_identity):
                item=reader(url)
                self.assertEqual((item['start'],item['date'],item['race']),('20261226','20261226',12))
            markup=card().replace(URL,url).replace('10月18日','12月26日').replace('6R','12R')
            race=parse_card(Document(markup).root,url,{**MEETING,'venue':venue})
            _, rows, _ = validate({'schema_version':1,'target_date':'2026-12-26','expected_races':1,'races':[race]})
            self.assertEqual(rows[0]['meetingDay'],1)
            self.assertEqual('https://keirin.kdreams.jp'+rows[0]['commentKey'],url)
            self.assertEqual(identity(url.replace('010112/','020112/'))['date'],'20261227')

    def test_invalid_calendar_link_does_not_block_remaining_races(self):
        markup = calendar().replace('<a href=', '<a href="'+URL.replace('0006/','9999/')+'">?</a><a href=')
        self.assertEqual(parse_schedule(Document(markup).root,URL,'2026-10-18')[0]['urls'],[URL])

    def test_calendar_tracking_query_is_removed_before_reading(self):
        schedule=parse_schedule(Document(calendar().replace(URL,URL+'?l-id=calendar_link')).root,'https://keirin.kdreams.jp/racecard/2026/10/18/','2026-10-18')
        self.assertEqual(schedule[0]['urls'],[URL])

    def test_structural_probe_contains_no_raw_source(self):
        report=public_structure(URL,lambda url:(Document(card()+matrix()).root,STAMP))
        self.assertEqual(report['provider'],'kdreams');self.assertTrue(report['tables']);self.assertTrue(report['athlete_links'])
        self.assertNotIn('raw_html',report);self.assertEqual(report['lineups'][0]['class'],'line_position')

    def test_card_preserves_car_identity_score_marks_statistics_and_single_line(self):
        result=parse_card(Document(card(absent=True)).root,URL,MEETING)
        self.assertEqual(result['lineup'],'12/3')
        self.assertEqual(result['players'][0],{'no':1,'name':'選手1','score':101.25,'period':101,'mark':'◎','stats':[1,12,4,3,2,1],'absent':False,'meeting_results':[],'player_id':'015101','prefecture':'高知','age':30,'style':'逃'})
        self.assertTrue(result['players'][2]['absent'])
        self.assertEqual(race_identity(URL)['date'],'20261018')

    def test_title_calendar_and_rider_statistics_cannot_be_relabelled(self):
        for wrong in [card().replace('10月18日','10月19日'),card().replace('6R','7R'),card().replace('>101.25<','>欠測<'),card().replace('>S<','>H<')]:
            with self.assertRaises(ValueError):parse_card(Document(wrong).root,URL,MEETING)
        with self.assertRaises(ValueError):parse_schedule(Document(calendar()).root,'https://keirin.kdreams.jp/racecard/2026/10/19/','2026-10-19')
        with self.assertRaises(MissingLineup):parse_card(Document(card(False)).root,URL,MEETING)

    def test_known_non_s_classes_skip_before_rider_or_lineup_parsing(self):
        for kind in ('Ａ級予選','A級特選','Ｌ級予選','L級予選','ガールズ一般','チャレンジ一般'):
            markup=card(False).replace('Ｓ級予選',kind).replace('racecard_table','not_a_card')
            self.assertIsNone(parse_card(Document(markup).root,URL,MEETING))

    def test_collect_cards_keeps_the_riders_when_lineup_is_unpublished(self):
        calls=[]
        def read(url):
            calls.append(url)
            return Document(calendar() if '/racecard/' in url else card()).root,STAMP
        data=collect_cards('2026-10-18',read)
        self.assertEqual(data['provider'],'kdreams');self.assertEqual(data['expected_races'],1)
        self.assertFalse(any('pageType=odds' in url for url in calls))
        def unpublished(url):return Document(calendar() if '/racecard/' in url else card(False)).root,STAMP
        race=collect_cards('2026-10-18',unpublished)['races'][0]
        self.assertIsNone(race['lineup'])
        self.assertEqual(len(race['players']),3)

    def test_broken_race_or_competition_does_not_stop_later_races(self):
        from render_races import validate
        cards = dict(festival_card(n,kind='Ｓ級予選') for n in range(1,5))
        urls = list(cards)
        cards[urls[1]] = cards[urls[1]].replace('p002','p001')
        cards[urls[2]] = cards[urls[2]].replace('>◎<','>未知<').replace('15:23','未定')
        schedule = calendar().replace('高知','小倉').replace('gr2','gr5').replace(
            '<a href="'+URL+'">6R</a>',''.join('<a href="'+url+'">R</a>' for url in urls))
        def read(url):
            if url == urls[0]:
                raise TimeoutError('unavailable')
            return Document(cards.get(url,schedule)).root,STAMP
        dataset = collect_cards('2026-11-21',read)
        self.assertEqual(list(dataset['pending_races']),urls[:1])
        races = validate(dataset)[1]
        self.assertEqual([r['race'] for r in races],[2,3,4])
        self.assertTrue(races[0]['lineupPending'])
        self.assertEqual(races[0]['groups'][0][0]['riders'],[1,2,3])
        self.assertEqual(races[1]['players'][0]['mark'],'')
        self.assertEqual(races[1]['startTime'],'')
        self.assertNotIn('lineupPending',races[2])

    def test_exacta_columns_are_first_place_rows_second_and_precision_is_retained(self):
        quote=parse_exacta(Document(card()+matrix()).root,ODDS,STAMP)
        self.assertNotIn('confirmed',quote)
        final=parse_exacta(card()+'<span class="icon_confirmed">確定オッズ</span>'+matrix(),ODDS,STAMP)
        self.assertTrue(final['confirmed'])
        prices={(q['first'],q['second']):q['value'] for q in quote['odds']}
        self.assertEqual(prices[1,2],12.125);self.assertEqual(prices[2,1],21.125)
        self.assertEqual(quote['provider'],'kdreams');self.assertEqual(quote['parser_version'],2)
        self.assertEqual(quote['observed_at'],STAMP);self.assertEqual(len(prices),6)

    def test_invalid_or_missing_prices_stop_and_explicit_unavailable_is_not_invented(self):
        for wrong in [matrix().replace('12.125','0'),matrix().replace('12.125','不明'),matrix().replace('<td>12.125</td>','')]:
            with self.assertRaises(ValueError):parse_exacta(Document(wrong).root,ODDS,STAMP)
        missing=matrix()
        import re
        missing=re.sub(r'\d+\.125','-',missing)
        quote=parse_exacta(Document(missing).root,ODDS,STAMP)
        self.assertEqual(quote['status'],'unavailable');self.assertTrue(all(q['value'] is None for q in quote['odds']))

    def test_explicit_cancellation_requires_result_and_verified_card(self):
        race = parse_card(Document(card()).root, URL, MEETING)
        result = '<div id="JS_CONTENTS_RESULT"><p class="yosou-odds-result_error">中止になりました。</p></div>'
        def read(url):
            return Document(card() + result).root, STAMP
        quote = collect_quote(race, read)
        self.assertTrue(quote['cancelled'])
        self.assertEqual(quote['status'], 'closed')
        self.assertNotIn('odds', quote)
        with self.assertRaises(ValueError):
            collect_quote(race, lambda url: (Document(card() + result.replace('中止になりました。', 'オッズ情報がありません。')).root, STAMP))
        race['players'][0]['name'] = '別人'
        with self.assertRaises(ValueError):
            collect_quote(race, read)

    def test_collect_quote_verifies_names_periods_ids_before_accepting_matrix(self):
        race=parse_card(Document(card()).root,URL,MEETING)
        def read(url):return Document(card()+matrix()).root,STAMP
        self.assertEqual(collect_quote(race,read)['rider_numbers'],[1,2,3])
        for field,value in [('name','別人'),('period',999),('player_id','015999')]:
            wrong=deepcopy(race);wrong['players'][0][field]=value
            with self.assertRaises(ValueError):collect_quote(wrong,read)

    def test_external_verified_rider_id_does_not_require_an_id_on_odds_markup(self):
        race=parse_card(Document(card()).root,URL,MEETING)
        markup=card().replace('href="https://keirin.kdreams.jp/athlete/detail/015101/"','').replace('href="https://keirin.kdreams.jp/athlete/detail/015102/"','').replace('href="https://keirin.kdreams.jp/athlete/detail/015103/"','')+matrix()
        quote=collect_quote(race,lambda url:(Document(markup).root,STAMP))
        self.assertEqual(quote['status'],'snapshot')

    def test_result_s_b_flags_match_the_source_card_rider_and_keep_observation(self):
        url=URL+'?pageType=showResult'
        report=collect_result_flags(URL,lambda requested:(Document(card()+result_table()).root,STAMP))
        self.assertEqual(report['source_url'],url);self.assertEqual(report['observed_at'],STAMP)
        self.assertEqual(report['results'][0],{'no':1,'name':'選手1','period':101,'rank':2,'agari':'11.1','s':True,'b':False,'player_id':'015101'})
        self.assertTrue(report['results'][1]['b']);self.assertFalse(report['results'][2]['s'])
        for wrong in [result_table().replace('>選手1<','>別人<'),result_table().replace('>S<','>H<'),result_table().replace('>11.1<','>不明<')]:
            with self.assertRaises(ValueError):parse_result_flags(Document(card()+wrong).root,url)


if __name__=='__main__':unittest.main()
