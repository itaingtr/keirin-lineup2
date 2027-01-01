"""Read the browser download independently with Python's ZIP/XML readers."""
import json,sys,zipfile,xml.etree.ElementTree as ET
file,source,order=sys.argv[1:]
data={p['player_id']:p for p in json.load(open(source))['players']};order=json.loads(order)
ns={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
with zipfile.ZipFile(file) as z:
 assert z.testzip() is None
 for name in z.namelist():ET.fromstring(z.read(name))
 sheet=ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
 rows={}
 for row in sheet.findall('s:sheetData/s:row',ns):
  values=[]
  for cell in row.findall('s:c',ns):
   if cell.attrib.get('t')=='inlineStr':values.append(cell.find('s:is/s:t',ns).text or '')
   else:
    value=cell.find('s:v',ns);values.append(float(value.text) if value is not None else None)
  assert len(values)==len(order)+1
  rows[values[0]]=values[1:]
 assert rows['名前']==[data[id]['name'] for id in order]
 assert rows['県名']==[data[id]['prefecture'] for id in order]
 assert rows['登録番号']==order
 assert rows['得点差']==[data[id]['score_difference'] for id in order]
 assert rows['現在_競走得点']==[(data[id].get('latest_s') or {}).get('score') for id in order]
 assert rows['昇級時_競走得点']==[data[id]['promotion_stats']['score'] for id in order]
 assert sheet.find('s:sheetViews/s:sheetView/s:pane',ns).attrib['state']=='frozen'
print('XLSX columns, source values, numeric differences and ZIP integrity verified')
