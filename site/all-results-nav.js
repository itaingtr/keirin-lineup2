// Keep the current card's verified-date links at the top and bottom.
(() => {
  'use strict';
  const date = document.body.dataset.allResultsDate;
  const nav = document.getElementById('venue-nav');
  if (!nav || !/^\d{8}$/.test(date || '')) return;
  const gp = document.body.dataset.gpPreview === '2026';
  const resultsPage = gp ? '/keirin-lineup2/line%20GP.html' : '/keirin-lineup2/results' + date + '.html';
  if (gp && ['results','all'].includes(new URLSearchParams(location.search).get('view'))) {
    document.body.dataset.raceResultsAll = 'true';
  }
  const showAllAvailable = date >= '20261212';
  const finalsStyle = 'display:inline-flex;align-items:center;justify-content:center;min-height:36px;padding:7px 12px;border:1px solid #c8d2df;border-radius:9px;background:#fff;color:#155eef;font:inherit;font-size:13px;font-weight:700;text-decoration:none;white-space:nowrap';
  function ensure(className, text, href, ariaLabel, style) {
    let link = nav.querySelector('.' + className);
    if (!link) {
      link = document.createElement('a');
      link.className = className === 'finals-button' ? className : 'venue-button ' + className;
      nav.append(link);
    }
    link.textContent = text;
    link.href = href;
    link.setAttribute('aria-label', ariaLabel);
    if (style) link.style.cssText = style;
  }
  function attach() {
    ensure('all-results-button', '全結果', resultsPage + (gp ? '?view=results' : ''),
      date.slice(0,4) + '年' + date.slice(4,6) + '月' + date.slice(6) + '日の全出走表と全結果を開く');
    if (showAllAvailable) ensure('all-display-button', '全表示',
      resultsPage + '?view=all', 'この日の全レースのオッズと結果を開く');
    ensure('finals-button', '決勝', '/keirin-lineup2/finals.html',
      '10月以降の日別ページから決勝の出走表とオッズを探して開く', finalsStyle);
  }
  new MutationObserver(changes => {
    if (changes.some(change => change.target === nav)
      && (!nav.querySelector('.all-results-button') || !nav.querySelector('.finals-button')
        || showAllAvailable && !nav.querySelector('.all-display-button'))) attach();
  }).observe(nav,{childList:true});
  attach();
})();
