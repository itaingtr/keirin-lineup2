"""Show each exact-final card from its original dated page."""
import json
from pathlib import Path

BASE = '/keirin-lineup2/'
FROM_DATE = '20261001'


def export_finals(site, output, dates):
    """Build a page that searches dated pages on open and embeds original cards."""
    days = sorted({str(day) for day in dates if FROM_DATE <= str(day)}, reverse=True)
    encoded_days = json.dumps(days, ensure_ascii=False, separators=(',', ':'))
    page = '''<!doctype html><html lang="ja"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>決勝</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f4f7fb;color:#18212f;font:14px system-ui,-apple-system,sans-serif}
header,main{max-width:1180px;margin:auto;padding:16px}
header a{color:#155eef;text-decoration:none}h1{margin:10px 0 4px;font-size:22px}
#search-status{margin:0;color:#627086;font-size:13px}
section{padding:12px 0;border-bottom:1px solid #dbe2ea}
h2{margin:0 0 8px;font-size:16px}h2 a{color:#155eef;text-decoration:none}
.race-card{display:block;width:100%;min-height:420px;border:0;background:transparent}
#load-more{display:block;margin:16px auto;padding:11px 18px;border:0;border-radius:8px;background:#155eef;color:#fff;font:inherit;cursor:pointer}
#load-more:disabled{opacity:.6}
@media(max-width:640px){header,main{padding:10px}h1{font-size:20px}}
</style></head><body><header><a href="/keirin-lineup2/">トップ</a><h1>決勝</h1>
<p id="search-status">日付ページから決勝を探してるにゃ…</p></header>
<main id="final-list" aria-live="polite"></main><button id="load-more" type="button" hidden>次の20件を表示するにゃ</button>
<script>
const dates=__DATE_LIST__;
const base='/keirin-lineup2/';
const list=document.getElementById('final-list');
const status=document.getElementById('search-status');
const moreButton=document.getElementById('load-more');
function titleOf(race){return String(race.raceType||'').normalize('NFKC').replace(/\\s/g,'');}
function isFinal(race){const title=titleOf(race);return title.endsWith('決勝')&&!title.includes('準決勝');}
function racesFrom(html){
 const match=html.match(/const races=(\\[[\\s\\S]*?\\]);\\s*const body=/);
 return match?JSON.parse(match[1]):[];
}
function fit(frame){
 try{
  const doc=frame.contentDocument;
  const resize=()=>{frame.style.height=Math.max(260,doc.documentElement.scrollHeight,doc.body.scrollHeight)+'px';};
  resize();
  if(window.ResizeObserver){
   const observer=new ResizeObserver(resize);
   observer.observe(doc.documentElement);
   observer.observe(doc.body);
   frame._sizeObserver=observer;
  }
  setTimeout(resize,300);
  setTimeout(resize,1500);
 }catch(_){frame.style.height='900px';}
}
function addCard(day,race,multiple){
 const month=Number(day.slice(4,6)),date=Number(day.slice(6,8));
 const url=base+'line'+day+'.html?finalRace='+encodeURIComponent(String(race.race));
 const label=month+'月'+date+'日　決勝レース'+(multiple?'　'+race.venue+' '+race.race+'R':'');
 const section=document.createElement('section');
 const heading=document.createElement('h2');
 const link=document.createElement('a');
 link.href=url;link.target='_blank';link.rel='noopener';link.textContent=label;
 heading.append(link);
 const frame=document.createElement('iframe');
 frame.className='race-card';frame.title=label+'の出走表・オッズ';
 frame.loading='lazy';frame.src=url;frame.addEventListener('load',()=>fit(frame));
 section.append(heading,frame);list.append(section);
}
const BATCH_SIZE=20;
let nextDate=0,found=0,loading=false,pending=[];
async function loadNextBatch(){
 if(loading)return;
 loading=true;
 const batchEnd=found+BATCH_SIZE;
 moreButton.hidden=false;
 moreButton.disabled=true;
 moreButton.textContent='決勝を探してるにゃ…';
 status.hidden=false;
 status.textContent='日付ページから決勝を探してるにゃ…';
 while(found<batchEnd&&(pending.length||nextDate<dates.length)){
  if(!pending.length){
   const day=dates[nextDate++];
   try{
    const response=await fetch(base+'line'+day+'.html',{cache:'no-cache'});
    if(!response.ok)continue;
    const finals=racesFrom(await response.text()).filter(isFinal);
    pending=finals.map(race=>({day,race,multiple:finals.length>1}));
   }catch(_){continue;}
  }
  if(pending.length){
   const item=pending.shift();
   addCard(item.day,item.race,item.multiple);
   found++;
  }
 }
 loading=false;
 if(found===0&&nextDate>=dates.length&&!pending.length){
  status.textContent='決勝が見つからなかったにゃ。';
  moreButton.hidden=true;
  return;
 }
 if(nextDate>=dates.length&&!pending.length){
  status.textContent='全部見つけたにゃ。';
  moreButton.hidden=true;
  return;
 }
 status.hidden=true;
 moreButton.disabled=false;
 moreButton.textContent='次の20件を表示するにゃ';
}
moreButton.addEventListener('click',loadNextBatch);
loadNextBatch();
</script></body></html>'''.replace('__DATE_LIST__', encoded_days)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    (output / 'finals.html').write_text(page)
    return {'href': BASE + 'finals.html', 'dates': len(days), 'search_on_open': True}
