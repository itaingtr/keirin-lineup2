const {chromium}=require('playwright-core'),fs=require('fs'),{spawnSync}=require('child_process');
const races=JSON.parse(/const races=(.*);\nconst body=/.exec(fs.readFileSync('site/index.html','utf8'))[1]);
const people=[...new Map(races.flatMap(r=>r.players).filter(p=>p.playerId).map(p=>[p.playerId,p])).values()];
const python=(mode,html,person,url,day='')=>{
 const code="import sys,json;sys.path.insert(0,'scripts');from promotions_alpha import parse,score;p=json.loads(sys.argv[1]);print(json.dumps("+(mode==='profile'?'parse(sys.stdin.read(),p,sys.argv[2])':'score(sys.stdin.read(),p,sys.argv[2],sys.argv[3])')+",ensure_ascii=False))";
 const r=spawnSync('python3',['-c',code,JSON.stringify(person),url,day],{input:html,encoding:'utf8',maxBuffer:10000000});if(r.status)throw Error(r.stderr.slice(-240));return JSON.parse(r.stdout);
};
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true}),page=await browser.newPage();const output=[];
 async function read(url){
  const response=await page.goto(url,{waitUntil:'domcontentloaded',timeout:30000});
  if([401,403,429].includes(response.status()))throw Object.assign(Error('Provider denied access; stop'),{denied:true});
  if(response.status()!==200)throw Error('Profile unavailable '+response.status());
  return page.content();
 }
 try{
  for(const p of people){
   try{
    const index=fs.existsSync('site/promotions/current.json')?JSON.parse(fs.readFileSync('site/promotions/current.json','utf8')):{players:{}};
    const entry=index.players[p.playerId];
    if(entry){const prior=JSON.parse(fs.readFileSync('site/'+entry.path,'utf8')),race=races.find(r=>r.players.some(x=>x.playerId===p.playerId)),context=race.venueCode+':'+race.meetingStart;
     const today=new Date().toISOString().slice(0,10),pending=prior.events.some(e=>!e.score&&e.date<=today);
     if(prior.parser_version===2&&prior.provider==='keirin-alpha'&&entry.contexts.includes(context)&&prior.observed_at.slice(0,10)===today){output.push(prior);continue}
     if(prior.parser_version===2&&prior.provider==='keirin-alpha'&&entry.contexts.includes(context)&&!pending&&prior.observed_at.slice(0,7)===today.slice(0,7)){output.push(prior);continue}
    }
    const url='https://keirin-alpha.com/racers/'+p.playerId+'.html',data=python('profile',await read(url),p,url);
    for(const link of data.first_s_links){
     const candidates=data.events.filter(e=>Date.parse(e.date)<=Date.parse(link.date)+86400000).sort((a,b)=>b.date.localeCompare(a.date));
     const e=candidates[0];if(!e||Date.parse(link.date)-Date.parse(e.date)>180*86400000)continue;
     try{const value=python('score',await read(link.url),data,link.url,link.date);Object.assign(e,{score:value,score_status:'first_s_entry',score_source_url:link.url,score_race_date:link.date.replaceAll('-','')});}
     catch(error){if(error.denied)throw error;console.log('PROMOTION SCORE PENDING',p.playerId,error.message)}
    }
    output.push(data);console.log('PROMOTION VERIFIED',p.playerId,'events',data.events.length,'scores',data.events.filter(e=>e.score).length);
   }catch(error){if(error.denied)throw error;console.log('PROMOTION PENDING',p.playerId,error.message)}
   await page.waitForTimeout(500);
  }
  fs.writeFileSync('/tmp/verified-promotions.json',JSON.stringify(output));
 }finally{await browser.close()}
})().catch(e=>{console.error(e.message);process.exit(1)});
