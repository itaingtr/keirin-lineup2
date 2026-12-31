// Desktop presentation only; existing entry/result condition controls are retained.
(() => {
 'use strict';
 document.body.dataset.desktopView='20261231';
 if(document.body.dataset.raceResultsAll!=='true'||new URLSearchParams(location.search).get('view')!=='all')return;
 document.body.dataset.desktopAll='true';
 if(window.matchMedia('(min-width:641px)').matches)requestAnimationFrame(()=>window.dispatchEvent(new Event('resize')));
})();
