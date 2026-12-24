// Exercise the real compact readers through first publication and final scoring.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const {JSDOM} = require('jsdom');
const key = '/aomori/racedetail/1220261221010001/';
const players = [1,2,3].map(no => ({no, name:'選手'+no, rawScore:100, mark:'', absent:false}));
const groups = [[{type:'riders',riders:[1,2,3]}]];
const race = {source:'https://keirin.kdreams.jp'+key, players, groups, startTime:'13:00'};
const riders = players.map(p => '<span class="rider"><span class="car">'+p.no+'</span><span class="score">100</span></span>').join('');
const dom = new JSDOM(`<body data-race-card-layout="20261212" data-odds-overlay="up-20261116"
 data-auto-odds="true" data-all-results-date="20261221"><table><tbody id="rows" data-initial-odds data-odds-primary="number">
 <tr><td class="race"><a class="race-link" href="${race.source}">1R</a></td>
 <td class="lineup-cell"><div class="lineup"><div class="line-group">${riders}</div></div></td></tr></tbody></table>`,
 {runScripts:'outside-only',url:'https://example.org/',pretendToBeVisual:true});
const w = dom.window;
w.races = [race];
w.Date.now = () => Date.parse('2026-12-21T06:00:00+09:00');
const prices = offset => players.flatMap(a => players.filter(b => a!==b).map(b =>
  ({first:a.no,second:b.no,value:a.no*10+b.no+offset})));
const forecast = {players,groups,start_at:'2026-12-21T13:00:00+09:00',recorded_at:'2026-12-20T22:00:00+09:00',odds:prices(0)};
const feed = {results:[]};
w.fetch = async url => ({ok:true,json:async()=>url.includes('config') ? {endpoint:'/latest.json'} :
  url.includes('exacta-predictions') ? {model:'exacta-v1',target_date:'2026-12-21',races:{[key]:forecast}} : feed});
const wait = () => new Promise(resolve => setTimeout(resolve,50));
const find = selector => w.document.querySelector(selector);
(async()=>{
  let transition;
  const timer = w.setTimeout.bind(w);
  w.setTimeout = (fn, ms) => {
    if (ms === 7200000) { transition=fn; return 1; }
    return timer(fn,ms);
  };
  for (const name of ['odds-overlay','odds-current','odds-comparison']) w.eval(fs.readFileSync('site/'+name+'.js','utf8'));
  await wait();
  assert.equal(find('.exacta-grade').textContent,'予想');
  find('.rider-odds').click();
  await wait();
  assert.ok(find('.exacta-corner-tools').textContent.startsWith('予想'));
  assert.equal(find('.odds-refresh'),null);
  assert.equal(find('[data-combination="1-2"]').textContent,'12.0');
  w.Date.now = () => Date.parse('2026-12-21T08:00:00+09:00');
  const originalFetch = w.fetch;
  w.fetch = async () => { throw new Error('offline'); };
  await transition();
  await wait();
  assert.equal(find('.rider-odds,.exacta-matrix,.exacta-grade'),null);
  w.fetch = originalFetch;
  feed.results.push({ok:true,snapshot:{race_key:key,bet_type:'exacta',status:'snapshot',
    observed_at:'2026-12-21T05:59:00+09:00',odds:prices(5)}});
  await w.keirinExacta.loadSavedFeed(null,true);
  await wait();
  assert.equal(find('.exacta-grade'),null);
  assert.equal(find('.odds-refresh').textContent,'更新');
  assert.equal(find('[data-combination="1-2"]').textContent,'17.0');
  forecast.score=83.4;
  forecast.finished=true;
  w.Date.now = () => Date.parse('2026-12-22T06:00:00+09:00');
  const finals = prices(5);
  forecast.odds.forEach((p,i)=>{
    p.actual=finals[i].value;
    p.ratio=(p.actual/p.value).toFixed(1);
  });
  await w.keirinExacta.loadSavedFeed(null,true);
  await wait();
  assert.equal(find('.exacta-grade'),null);
  assert.equal(find('.exacta-ratio'),null);
  feed.results[0].snapshot.confirmed=true;
  await w.keirinExacta.loadSavedFeed(null,true);
  await wait();
  assert.equal(find('.exacta-grade,.exacta-grade-score,.exacta-ratio,[data-forecast]'),null);
  assert.equal(find('[data-combination="1-2"]').textContent,'17.0');
  feed.results[0].snapshot.odds=prices(7);
  await w.keirinExacta.loadSavedFeed(null,true);
  await wait();
  assert.equal(find('.exacta-grade'),null);
  assert.equal(find('.exacta-ratio'),null);
  feed.results[0].snapshot = {provider:'kdreams',parser_version:2,race_key:key,bet_type:'exacta',
    status:'closed',cancelled:true,rider_numbers:[1,2,3],observed_at:'2026-12-21T09:00:00+09:00'};
  await w.keirinExacta.loadSavedFeed(null,true);
  await wait();
  assert.equal(find('.rider-odds,.exacta-matrix'),null);
  assert.equal(find('.exacta-cancelled').textContent,'開催中止');
})().finally(()=>w.close());
