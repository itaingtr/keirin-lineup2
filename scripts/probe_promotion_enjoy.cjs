const {chromium}=require('playwright-core');
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true});
 const page=await browser.newPage();const denied=[];
 page.on('response',r=>{if([401,403,429].includes(r.status())&&new URL(r.url()).hostname==='www.yen-joy.net')denied.push(r.status())});
 try{
  const response=await page.goto('https://www.yen-joy.net/racer/data/015365',{waitUntil:'networkidle',timeout:45000});
  if(response.status()!==200||denied.length)throw Error('Provider unavailable/denied; stop');
  const button=page.getByRole('button',{name:'年度、期別・級班履歴',exact:false}).first();
  if(await button.count())await button.click();
  await page.waitForTimeout(2000);
  if(denied.length)throw Error('Provider denied metadata; stop');
  console.log(JSON.stringify(await page.evaluate(()=>({title:document.title,
   rows:[...document.querySelectorAll('table')].map(t=>t.innerText).filter(t=>/級班|昇級|年度/.test(t)).map(t=>t.slice(0,5000)),
   sections:[...document.querySelectorAll('h2,h3,h4')].map(h=>({title:h.textContent,text:h.parentElement.innerText.slice(0,2000)})).filter(h=>/級班履歴/.test(h.title))})),null,2));
 }finally{await browser.close()}
})().catch(e=>{console.error(e.message);process.exit(1)});
