const assert=require('node:assert/strict'),fs=require('fs'),{JSDOM}=require('jsdom');
const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));
(async()=>{
 const dom=new JSDOM('<body><div class="table-wrap"><table><tbody id="rows"><tr><td><a class="race-link" href="https://keirin.kdreams.jp/aomori/racedetail/1220261231010001/">1R</a></td><td class="lineup"><div class="rider"><button class="car condition-car" data-player-id="015365" data-race-id="011220261231" data-race-date="2026-12-31" data-player-name="確認選手">1</button><span class="condition-today" data-player-id="015365" data-race-id="011220261231" data-race-date="2026-12-31"></span></div></td><td class="race-results-cell"></td></tr></tbody></table></div></body>',{runScripts:'outside-only',url:'https://itaingtr.github.io/keirin-lineup2/'});
 const w=dom.window,d=w.document,posts=[];let fail=false;
 const api={
  select(){const q={like(){return q},gte(){return q},lt(){return q},order(){return q},range:async()=>({data:[],error:null})};return q;},
  insert(value){return {select(){return {single:async()=>{posts.push(value);return fail?{error:{}}:{data:{...value,id:'1',created_at:'2026-12-31T00:00:00Z'}};}};}};}
 };
 w.keirinBoard={requestLogin(){},ready:true,canWrite:true,user:{id:'writer'},client:{from:()=>api}};
 w.eval("var conditionDate='2026-12-31'; var races=[{source:'https://keirin.kdreams.jp/aomori/racedetail/1220261231010001/',race:1,venueCode:'12',players:[{no:1,playerId:'015365',name:'確認選手',period:'115',meetingResults:[]}]}];");
 let reader=fs.readFileSync('site/rider-condition.js','utf8').replace('  paint();\n  load();',"  window.addEventListener('keirin-condition-bindings', paint);\n  paint();\n  load();");
 w.eval(reader);await pause(30);w.eval(fs.readFileSync('site/result-conditions.js','utf8'));
 const panel=d.querySelector('.race-results-cell');
 panel.innerHTML='<table class="race-result-table"><colgroup><col class="race-result-col-name"><col class="race-result-col-time"></colgroup><thead><tr><th class="race-result-head-name">名前</th><th>あがり</th></tr></thead><tbody><tr data-car-number="1"><td><span class="race-result-car c1">1</span></td><td class="race-result-name">確認選手</td><td>11.2</td></tr></tbody></table><div class="race-result-lineup"><span class="race-result-car c1">1</span></div>';
 await pause(30);
 const main=d.querySelector('.lineup .condition-car'),result=d.querySelector('.race-result-table .condition-car'),value=d.querySelector('.race-result-condition .condition-today');
 assert.ok(result);result.click();assert.equal(value.textContent,'1');assert.equal(d.querySelector('.lineup .condition-today').textContent,'1');
 main.click();assert.equal(value.textContent,'2');assert.equal(d.querySelector('.race-result-condition').previousElementSibling.className,'race-result-name');
 await pause(720);assert.equal(posts.length,1);assert.equal(posts[0].race_key,'condition:v1:2026-12-31:011220261231:015365');assert.equal(posts[0].body,'2');
 fail=true;result.click();assert.equal(value.textContent,'3');await pause(720);assert.equal(value.textContent,'2');
 for(let i=0;i<6;i++)result.click();assert.equal(value.textContent,'');
 await pause(720);w.keirinBoard.canWrite=false;result.click();assert.match(d.querySelector('.condition-message').textContent,/ログイン/);
 fail=false;w.keirinBoard.canWrite=true;d.body.dataset.raceResultsAll='true';w.history.replaceState(null,'','?view=all');w.eval(fs.readFileSync('site/desktop-view.js','utf8'));await pause(20);
 const right=d.querySelector('.desktop-condition-cell .condition-car');assert.ok(right);assert.equal(right.dataset.playerId,main.dataset.playerId);right.click();assert.equal(value.textContent,'3');assert.equal(d.querySelector('.lineup .condition-today').textContent,'3');assert.equal(d.querySelector('.desktop-condition-cell .condition-today').textContent,'3');await pause(720);assert.equal(posts.at(-1).race_key,'condition:v1:2026-12-31:011220261231:015365');
 dom.window.close();console.log('RESULT CONDITIONS PASS synchronized controls, one key, zero, failure and authentication');
})().catch(e=>{console.error(e);process.exit(1)});
