const assert=require('node:assert/strict'),fs=require('fs'),{JSDOM}=require('jsdom');
const pause=()=>new Promise(r=>setTimeout(r,10));
(async()=>{for(const view of ['results','odds','all']){
 const dom=new JSDOM('<body data-all-results-date="20261231" data-race-results-all="true"><nav id="venue-nav"></nav><div id="rows">'+['one','two'].map(source=>'<section>'+['ten','previous'].map(kind=>Array.from({length:2},()=>'<button disabled class="'+kind+'-toggle" data-'+(kind==='ten'?'ten':'previous')+'-source="'+source+'" aria-expanded="false"></button>').join('')).join('')+'</section>').join('')+'</div></body>',{url:'https://example.test/results20261231.html?view='+view,runScripts:'outside-only'});
 const d=dom.window.document,clicks=[];
 d.addEventListener('click',e=>{const b=e.target;if(!b.matches('button'))return;clicks.push(b.className+':'+(b.dataset.tenSource||b.dataset.previousSource));for(const other of b.parentNode.querySelectorAll('.'+b.className))other.setAttribute('aria-expanded','true')});
 dom.window.eval(fs.readFileSync('site/all-results-nav.js','utf8'));
 assert.deepEqual([...d.querySelectorAll('#venue-nav a')].map(n=>n.textContent),['全結果','オッズ','全表示','決勝']);
 assert.match(d.querySelector('.all-odds-button').href,/\?view=odds$/);assert.match(d.querySelector('.all-display-button').href,/\?view=all$/);
 assert.equal(clicks.length,0);
 d.querySelectorAll('button').forEach(b=>b.disabled=false);await pause();
 assert.equal(clicks.length,view==='all'?4:0);
 const b=d.querySelector('button');b.setAttribute('aria-expanded','false');d.querySelector('#rows').append(d.createElement('span'));await pause();assert.equal(clicks.length,view==='all'?4:0,'Manual closing is respected');
 dom.window.close();
}console.log('ALL DISPLAY NAV PASS ordering, odds route, ready histories once per race and manual controls');})().catch(e=>{console.error(e);process.exit(1)});
