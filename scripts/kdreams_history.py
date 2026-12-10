"""Join K Dreams' published S/B result column to official registration IDs."""
from copy import deepcopy
from urllib.parse import urlsplit

from kdreams_provider import _doc_read, _title, classes, compact, fetch, parse_players, require
from source_http import cells
from venues import identity


def parse_result_flags(doc,url):
    _title(doc,url)
    players={p['no']:p for p in parse_players(doc)}
    tables=[t for t in doc.find_all('table') if 'result_table' in classes(t)]
    require(len(tables)==1,'K Dreams official result table unavailable')
    expected=['予想','着順','車番','選手名','着差','上り','決まり手','S/B','勝敗因']
    require(any([compact(c.text()) for c in cells(r)]==expected for r in tables[0].find_all('tr')),
            'K Dreams result column meanings differ')
    output={}
    for row in tables[0].find_all('tr'):
        values=cells(row)
        if not any('num' in classes(c) for c in values):continue
        require(len(values)==len(expected),'K Dreams result dimensions differ')
        number=compact(values[2].text())
        require(number.isdigit() and int(number) in players and int(number) not in output,'K Dreams result car differs')
        number=int(number);p=players[number]
        require(compact(values[3].text())==compact(p['name']),'K Dreams result name differs')
        flags=compact(values[7].text())
        require(flags in ('','S','B','SB','BS','S/B','B/S'),'Unknown K Dreams S/B value')
        output[number]={'no':number,'name':p['name'],'period':p['period'],'rank':compact(values[1].text()),
                        'time':compact(values[5].text()),'start':'S' in flags,'back':'B' in flags}
    require(bool(output),'K Dreams result riders unavailable')
    return output


def enrich_start_flags(dataset,read=fetch):
    """Never infer S from H/B; match race, car, name, period, rank and time."""
    require(dataset.get('provider')=='kdreams','Result flags require a fresh K Dreams card')
    result=deepcopy(dataset);cache={}
    for race in result['races']:
        ident=identity(race['source']);slug=urlsplit(race['source']).path.split('/')[1]
        for player in race['players']:
            for history in player.get('meeting_results',[]):
                day,number=history['meeting_day'],history['race_number']
                url=f'https://keirin.kdreams.jp/{slug}/racedetail/{ident["code"]}{ident["start"]}{day:02}{number:04}/?pageType=showResult'
                if url not in cache:
                    try:
                        doc,observed=_doc_read(url,read)
                        cache[url]=(parse_result_flags(doc,url),observed)
                        result.setdefault('history_sources',[]).append({'provider':'kdreams','url':url,'observed_at':observed,'kind':'result_start_flags'})
                    except Exception as error:
                        # K Dreams is supplemental; its outage or changed page
                        # must not prevent official JKA results from publishing.
                        cache[url]=(None,None)
                        print('K DREAMS SUPPLEMENT UNAVAILABLE; OFFICIAL RESULTS KEPT',url,
                              type(error).__name__,str(error)[:160],flush=True)
                rows,observed=cache[url]
                if rows is None:
                    history.pop('start',None)
                    history.pop('start_source_url',None)
                    history.pop('start_observed_at',None)
                    continue
                matching=[r for r in rows.values() if compact(r['name'])==compact(player['name']) and r['period']==player['period']]
                if len(matching)!=1:
                    history.pop('start',None)
                    history.pop('start_source_url',None)
                    history.pop('start_observed_at',None)
                    print('K DREAMS RIDER DIFFERS; OFFICIAL RESULT KEPT',url,history.get('car_number',''),flush=True)
                    continue
                row=matching[0]
                official_time=history['final_half_record'] or ''
                official_finish_matches=(
                    row['rank']==str(history['order']) if history['order'] else
                    bool(history.get('accident') and row['rank'] and row['rank'][0]==history['accident'][0]))
                official_fields_match=(official_finish_matches
                    and row['no']==history['car_number']
                    and history.get('player_id')==player.get('player_id')
                    and row['back']==history['back']
                    and (row['time']==official_time or row['time'] in ('','-','—')
                         and official_time in ('','-','—')))
                if not official_fields_match:
                    # Keep official rank, accident, B and time; omit only K's S mark.
                    history.pop('start',None)
                    history.pop('start_source_url',None)
                    history.pop('start_observed_at',None)
                    print('K DREAMS RESULT DIFFERS; OFFICIAL RESULT KEPT; S FLAG OMITTED',
                          url,history.get('car_number',''),flush=True)
                    continue
                history['start']=row['start']
                history['start_source_url']=url
                history['start_observed_at']=observed
    print('K DREAMS SUPPLEMENTAL RESULT PAGES CHECKED',len(cache),'official results kept',flush=True)
    return result
