"""Read explicit class-change dates and literal first-S result links."""
from datetime import date,datetime,timezone,timedelta
from urllib.parse import urljoin,urlsplit
import re
from source_http import Document,compact_text,cells
from promotions import require

HOST='keirin-alpha.com'
def parse(html,person,url):
    identifier=person.get('playerId') or person.get('player_id')
    require(url==f'https://{HOST}/racers/{identifier}.html','Wrong class directory source')
    doc=Document(html).root;text=compact_text(doc.visible_text());name=compact_text(person['name'])
    require(any(compact_text(h.text())==name for h in doc.find_all('h1')),'Class directory name differs')
    require('登録番号'+identifier in text and re.search(r'期'+str(person['period'])+'期',text),'Class directory ID/period differs')
    events={}
    for h in doc.find_all():
        if h.tag not in ('h2','h3','h4'):continue
        value=compact_text(h.text())
        m=re.fullmatch(r'(\d{4})年(\d{1,2})月にA級からS級に昇級',value)
        if m and int(m[2]) in (1,7):
            when=date(int(m[1]),int(m[2]),1).isoformat()
            events[when]={'date':when,'kind':'regular','from_class':'A級','to_class':'S級','score':None,'score_status':'unavailable'}
    for m in re.finditer(r'(\d{4})年(\d{1,2})月(\d{1,2})日からS級[12]班です\(A級[12]班から昇級\)',text):
        when=date(int(m[1]),int(m[2]),int(m[3])).isoformat()
        events[when]={'date':when,'kind':'regular' if int(m[2]) in (1,7) and int(m[3])==1 else 'special','from_class':'A級','to_class':'S級','score':None,'score_status':'unavailable'}
    term={}
    for h in doc.find_all('h2'):
        if compact_text(h.text())!='前期の級班':continue
        section=compact_text(h.parent.visible_text())
        dates=re.search(r'前期は(\d{4})年(\d{1,2})[〜~～－-]\d{1,2}月、今期は(\d{4})年(\d{1,2})[〜~～－-]\d{1,2}月',section)
        old=re.search(r'前期([AS])級',section);new=re.search(r'今期([AS])級',section)
        if dates and old and new:
            term={'previous_start':date(int(dates[1]),int(dates[2]),1).isoformat(),'previous_class':old[1],
                  'current_start':date(int(dates[3]),int(dates[4]),1).isoformat(),'current_class':new[1]}
    first=[];first_dates=[]
    for li in doc.find_all('li'):
        value=compact_text(li.visible_text())
        m=re.search(r'(\d{4})/(\d{1,2})/(\d{1,2})S級に上がって初出走',value)
        if not m:continue
        when=date(int(m[1]),int(m[2]),int(m[3])).isoformat()
        venue=value[m.end():]
        if venue:first_dates.append({'date':when,'venue':venue})
        links=[urljoin(url,a.attrs.get('href','')) for a in li.find_all('a') if '/kekka/' in a.attrs.get('href','')]
        if len(set(links))==1:
            when=date(int(m[1]),int(m[2]),int(m[3])).isoformat()
            first.append({'date':when,'url':links[0]})
    return {'schema_version':1,'provider':'keirin-alpha','player_id':identifier,'name':person['name'],'period':str(person['period']),
            'source_url':url,'observed_at':datetime.now(timezone.utc).isoformat(),'class_history':[],
            'parser_version':2,'first_s_dates':first_dates,'term_classes':term,'events':sorted(events.values(),key=lambda e:e['date']),'first_s_links':first}

def score(html,person,url,day):
    p=urlsplit(url);require(p.scheme=='https' and p.hostname==HOST and p.path.startswith('/kekka/'),'Invalid first-S source')
    require(day.replace('-','') in p.path,'First-S source date differs')
    doc=Document(html).root
    require(any('S級' in compact_text(h.text()) for h in doc.find_all() if h.tag in ('h1','h2')),'First-S source class unavailable')
    matches=[]
    for table in doc.find_all('table'):
        headers=[]
        for row in table.find_all('tr'):
            values=cells(row);labels=[compact_text(c.text()) for c in values]
            if '競走得点' in labels:headers=labels;continue
            if not headers or len(values)!=len(headers):continue
            anchors=[a for a in row.find_all('a') if urlsplit(urljoin(url,a.attrs.get('href',''))).path==f"/racers/{person['player_id']}.html"]
            if len(anchors)!=1 or compact_text(anchors[0].text())!=compact_text(person['name']):continue
            if '期' in headers:require(labels[headers.index('期')].removesuffix('期')==str(person['period']),'First-S source period differs')
            value=labels[headers.index('競走得点')]
            require(re.fullmatch(r'\d{2,3}\.\d{2}',value),'First-S score unavailable')
            matches.append(value)
    require(len(matches)==1,'First-S source rider/score is ambiguous')
    return matches[0]

def previous_a(doc,person):
 for table in doc.find_all('table'):
  if not all(label in compact_text(table.text()) for label in ('今場所成績','前場所成績','前々場所成績')):continue
  for row in table.find_all('tr'):
   values=cells(row);indexes=[i for i,c in enumerate(values) if 'rider' in c.attrs.get('class','').split() and compact_text(person['name']) in compact_text(c.text())]
   if len(indexes)!=1:continue
   i=indexes[0]
   if not re.search(r'/\d+/'+re.escape(str(person['period']))+r'(?:\(|$)',compact_text(values[i].text())):continue
   if len(values)<=i+3:continue
   prior=compact_text(values[i+3].text());this=compact_text(values[i+2].text())
   if 'A級' in prior and 'S級' not in prior and not re.search(r'\d{1,2}/\d{1,2}',this):return True
 return False
