"""One normal public source check; stop on refusal, no alternate access route."""
from urllib.request import urlopen,Request
from urllib.error import HTTPError
from urllib.parse import urljoin
from source_http import Document,compact_text,cells
url='https://www.yen-joy.net/kaisai/race/result/detail/202701/56/20261231/20261231/6'
try:
 with urlopen(Request(url,headers={'Accept':'text/html'}),timeout=25) as response:
  print('ENJOY STATUS',response.status,flush=True);doc=Document(response.read().decode('utf-8')).root
except HTTPError as error:
 print('ENJOY UNAVAILABLE',error.code,'STOP; no alternate route',flush=True);raise SystemExit(1)
print('ENJOY TITLE',[compact_text(x.text()) for x in doc.find_all('title')],flush=True)
print('ENJOY RESULT LINKS',list(dict.fromkeys(urljoin(url,a.attrs.get('href','')) for a in doc.find_all('a') if '/race/result/' in a.attrs.get('href',''))),flush=True)
print('ENJOY TABLE HEADINGS',[[compact_text(x.text()) for x in row.find_all('th')] for row in doc.find_all('tr') if list(row.find_all('th'))][:15],flush=True)

print('ENJOY FIELDS',{key:compact_text(doc.visible_text()).count(key) for key in ('勝因','敗因','勝敗因','上り','上がり','ログイン','会員')},flush=True)
print('ENJOY TABLES',[[[compact_text(c.text()) for c in cells(row)] for row in list(t.find_all('tr'))[:4]] for t in doc.find_all('table')],flush=True)
