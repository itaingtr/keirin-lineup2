// Daily report uses only paired results from the independent forecast branch.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const {JSDOM} = require('jsdom');
const dom = new JSDOM(fs.readFileSync('site/odds/index.html', 'utf8'), {
  url:'https://example.org/odds/index.html?date=20261221',runScripts:'outside-only'
});
const w = dom.window, d = w.document;
const race = {
  start_at:'2026-12-21T13:00:00+09:00',venue:'川崎',number:1,finished:true,score:92.1,
  odds:[
    {first:1,second:2,value:10,actual:11,ratio:'1.1'},
    {first:2,second:1,value:10,actual:9,ratio:'0.9'},
    {first:1,second:3,value:13,actual:13,ratio:'1.0'},
    {first:3,second:1,value:15,actual:null,ratio:null}
  ]
};
const data = {target_date:'2026-12-21',model:'exacta-v1',races:{
  a:race,b:{...race,number:2,finished:false,score:null},c:{...race,number:3,score:81.3}
}};
let requested;
w.fetch=async url=>{
  requested=url;
  return url.includes('2026-12-21.json') ? {ok:true,json:async()=>data} : {status:404};
};
const wait=()=>new Promise(resolve=>setImmediate(resolve));
const get=id=>d.getElementById(id);
(async()=>{
  w.eval(fs.readFileSync('site/odds/report.js','utf8'));
  await wait();
  assert.match(requested,/exacta-predictions\/2026-12-21.json/);
  assert.match(get('card').href,/line20261221.html$/);
  assert.equal(get('average').textContent,'86.7');
  assert.equal(get('finished').textContent,'2 / 3');
  assert.equal(get('count').textContent,'6');
  const cells=get('pairs').rows;
  assert.equal(cells[0].querySelector('.up').textContent,'1.1');
  assert.equal(cells[1].querySelector('.match').textContent,'1.0');
  assert.equal(cells[2].querySelector('.down').textContent,'0.9');
  assert.equal(cells[3].cells[3].textContent,'—');
  get('order').value='error';get('order').onchange();
  assert.equal(cells[0].cells[2].textContent,'9.0');
  get('first').value='1';get('first').onchange();
  assert.equal(cells.length,2);
  get('races').children[1].click();
  assert.equal(get('pairs').querySelector('span'),null);
  assert.match(get('heading').textContent,/確定待ち/);
  get('prev').click();await wait();
  assert.equal(get('report').hidden,true);
  assert.match(get('status').textContent,/まだありません/);
  assert.equal(get('card').href,'https://example.org/');
  get('order').value='number';
  get('demo').click();
  assert.deepEqual([...get('pairs').querySelectorAll('span')].map(x=>x.className),
    ['up','neutral','match','neutral','down','up']);
})().finally(()=>w.close());
