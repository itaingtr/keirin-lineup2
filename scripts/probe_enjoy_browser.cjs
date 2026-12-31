// Ordinary public rendering check; no login, evasion, or challenge handling.
const {chromium}=require('playwright-core');
(async()=>{const browser=await chromium.launch({channel:'chrome',headless:true});try{
 const page=await browser.newPage();let denied=false;
 page.on('response',r=>{if(new URL(r.url()).hostname.endsWith('yen-joy.net')&&[401,403,429].includes(r.status()))denied=true});
 const response=await page.goto('https://www.yen-joy.net/kaisai/race/result/detail/202701/38/20261231/20261231/8',{waitUntil:'networkidle',timeout:35000});
 console.log('ENJOY BROWSER STATUS',response.status());if(response.status()!==200||denied)throw Error('Public provider unavailable; stop');
 console.log(JSON.stringify(await page.evaluate(()=>({title:document.title,fields:Object.fromEntries(['勝因','敗因','勝敗因','上り','上がり','ログイン','会員'].map(x=>[x,document.body.innerText.includes(x)])),tables:[...document.querySelectorAll('table')].map(t=>({headings:[...t.querySelectorAll('th')].map(n=>n.innerText),rows:[...t.querySelectorAll('tr')].slice(0,4).map(n=>n.innerText)}))})),null,2));
}finally{await browser.close()}})().catch(e=>{console.error(e.message);process.exit(1)});
