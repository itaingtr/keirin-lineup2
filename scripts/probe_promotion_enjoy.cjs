const {chromium}=require('playwright-core');
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true});
 const page=await browser.newPage();const denied=[];
 page.on('response',r=>{if([401,403,429].includes(r.status())&&new URL(r.url()).hostname==='keirin-alpha.com')denied.push(r.status())});
 try{
  const response=await page.goto('https://keirin-alpha.com/racers/015365.html',{waitUntil:'networkidle',timeout:45000});
  if(response.status()!==200||denied.length)throw Error('Provider unavailable/denied; stop');
  if(denied.length)throw Error('Provider denied metadata; stop');
  console.log(JSON.stringify(await page.evaluate(()=>({title:document.title, first:[...document.querySelectorAll('li')].filter(x=>/S級に上がって初出走/.test(x.textContent)).map(x=>({text:x.textContent,links:[...x.querySelectorAll('a')].map(a=>a.getAttribute('href'))})), sample:[...document.querySelectorAll('table a')].slice(0,12).map(a=>({text:a.textContent,href:a.getAttribute('href')})),
   rows:[...document.querySelectorAll('table')].map(t=>t.innerText).filter(t=>/級班|昇級|年度|競走得点/.test(t)).map(t=>t.slice(0,5000)),
   sections:[...document.querySelectorAll('h2,h3,h4')].map(h=>({title:h.textContent,text:h.parentElement.innerText.slice(0,2000)})).filter(h=>/級班|昇級|出来事/.test(h.title))})),null,2));
 }finally{await browser.close()}
})().catch(e=>{console.error(e.message);process.exit(1)});
