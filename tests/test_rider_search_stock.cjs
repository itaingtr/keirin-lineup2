const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const {JSDOM}=require('jsdom');
const root=path.resolve(__dirname,'..'),pause=()=>new Promise(resolve=>setTimeout(resolve,10));
const id='015101',person={player_id:id,name:'確認選手',period:111};
const source='https://keirin.kdreams.jp/kochi/racedetail/7420261231010006/';
const record=count=>({schema_version:1,...person,meetings:[{venue:'高知',venue_code:'74',grade_code:2,start_date:'2026-12-01',
  days:Array.from({length:count},(_,i)=>({order:i+1,accident:'',final_half_record:'11.5',player_id:id,race_number:null,race_id:null,video_url:null}))}]});
const version=count=>{const payload=Buffer.from(JSON.stringify(record(count))),sha=crypto.createHash('sha256').update(payload).digest('hex');
  return {payload,ref:{path:'rider-history/'+id+'/'+sha+'.json',sha256:sha}};};
async function until(test){for(let i=0;i<100;i++){if(test())return;await pause();}assert.fail('Search state did not settle');}

(async()=>{
  let current=version(2),fail=false;const calls=[],errors=[];
  const dom=new JSDOM(fs.readFileSync(path.join(root,'site/daily-results/search.html'),'utf8'),{
    url:'https://itaingtr.github.io/keirin-lineup2/daily-results/index.html?player_id='+id,runScripts:'outside-only',
    beforeParse(w){
      w.setInterval=()=>0;w.AbortSignal=AbortSignal;w.TextDecoder=TextDecoder;
      Object.defineProperty(w,'crypto',{value:crypto.webcrypto});
      w.addEventListener('error',event=>errors.push(event.message));
      w.fetch=async value=>{
        const url=new URL(value);calls.push(url.href);
        assert.equal(url.origin,'https://itaingtr.github.io','K source policy must not request another origin');
        let data;
        if(url.pathname.endsWith('/profile-config.json'))data=Buffer.from('{"source_policy":"kdreams"}');
        else if(url.pathname.endsWith('/riders.json')){
          if(fail)return {ok:false};
          data=Buffer.from(JSON.stringify({schema_version:1,kind:'rider_search',players:[{...person,history_ref:current.ref,
            last_card:{source_url:source,date:'2026-12-31',score_raw:101,stats:[1,2,3,4,5,6]}}]}));
        }else{
          assert.equal(url.pathname,'/keirin-lineup2/'+current.ref.path);data=current.payload;
        }
        return {ok:true,arrayBuffer:async()=>data.buffer.slice(data.byteOffset,data.byteOffset+data.byteLength)};
      };
    }});
  try{
    for(const file of ['model.js','search-model.js','search.js'])dom.window.eval(fs.readFileSync(path.join(root,'site/daily-results',file),'utf8'));
    const doc=dom.window.document;
    await until(()=>doc.getElementById('profile-status').textContent.includes('公開後に反映'));
    assert.equal(doc.getElementById('rider-name').textContent,person.name);
    assert.equal(doc.querySelectorAll('.run').length,2);
    assert.equal(doc.getElementById('profile-refresh').textContent,'保存済みを再読込');
    assert.equal(doc.querySelector('#techniques [data-stat=s]').dataset.value,'1','Saved K counts remain visible');
    current=version(3);doc.getElementById('profile-refresh').click();
    await until(()=>doc.querySelectorAll('.run').length===3);
    const before=doc.getElementById('rider-meetings').textContent;fail=true;
    doc.getElementById('profile-refresh').click();
    await until(()=>doc.getElementById('profile-status').textContent.includes('失敗'));
    assert.equal(doc.getElementById('rider-meetings').textContent,before,'Unavailable stock refresh preserves checked history');
    assert.ok(calls.length>=7);assert.ok(calls.every(url=>!url.includes('/functions/v1/')&&!url.includes('keirin.jp')));
    assert.deepEqual(errors,[]);
    console.log('RIDER SEARCH K STOCK PASS: no official/API requests, checked refresh and failure preservation');
  }finally{dom.window.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
