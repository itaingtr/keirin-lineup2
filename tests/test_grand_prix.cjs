const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {chromium, webkit} = require('playwright-core');
const dir = path.resolve(process.argv[2] || 'public');
const engine = process.env.LAYOUT_BROWSER || 'chromium';
const prefix = 'https://itaingtr.github.io/keirin-lineup2/';
async function check() {
  if (!fs.existsSync(path.join(dir, 'line GP.html'))) return;
  const browser = engine === 'webkit' ? await webkit.launch() :
    await chromium.launch(process.env.CHROME_PATH ? {executablePath:process.env.CHROME_PATH} : {channel:'chrome'})
      .catch(()=>chromium.launch({executablePath:'/usr/bin/chromium'}));
  try {
    const page = await browser.newPage({viewport:{width:414,height:736},isMobile:true,hasTouch:true});
    await page.route('**/*', route => {
      const url = route.request().url();
      if (!url.startsWith(prefix)) return route.abort();
      const file = path.resolve(dir, decodeURIComponent(url.slice(prefix.length).split('?')[0]));
      if (!file.startsWith(dir + path.sep) || !fs.existsSync(file)) return route.abort();
      return route.fulfill({path:file});
    });
    await page.goto(prefix + 'line%20GP.html');
    await page.waitForFunction(()=>document.querySelector('.rider-odds[data-forecast]') &&
      document.body.dataset.tenMeetingsStatus && document.body.dataset.previousMeetingsStatus);
    const result = await page.evaluate(()=>({
      lineup: [...document.querySelectorAll('#rows .line-group')].map(g=>
        [...g.querySelectorAll('.car')].map(c=>c.textContent).join('')).join(' '),
      history:document.body.dataset.tenMeetingsStatus,
      previous:document.body.dataset.previousMeetingsStatus
    }));
    assert.deepEqual(result,{lineup:'91 526 3 47 8',history:'ready',previous:'ready'});
    await page.locator('.rider-odds[data-forecast]').first().click();
    await page.locator('.odds-cell table[data-forecast]').first().waitFor({state:'attached'});
    assert.equal(await page.locator('.odds-cell table[data-forecast]').first().locator('td[data-combination]').count(),72);
    console.log('GP', engine, result.lineup, '72 exacta predictions', result.history, result.previous);
  } finally { await browser.close(); }
}
check().catch(error=>{ console.error(error); process.exitCode=1; });
