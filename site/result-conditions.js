// Bind results to the same verified race/rider condition keys as the entry card.
(() => {
 'use strict';
 const root=document.getElementById('rows');
 if(!root||typeof races==='undefined')return;
 const bySource=new Map(races.map(r=>[r.source,r]));
 function attach(){
  let changed=false;
  for(const row of root.children){
   const link=row.querySelector('.race-link'),race=bySource.get(link?.dataset.raceSource||link?.href);
   if(!race)continue;
   const badges=row.querySelectorAll('.race-result-car:not([data-condition-bound])');
   for(const badge of badges){
    const no=Number(badge.textContent),p=race.players.find(p=>p.no===no);
    const original=[...row.querySelectorAll('.lineup .condition-car')].find(n=>n.dataset.playerId===p?.playerId);
    if(!original)continue;
    const button=document.createElement('button');button.type='button';
    button.className=badge.className+' condition-car';button.textContent=String(no);
    for(const [key,value] of Object.entries(original.dataset))button.dataset[key]=value;
    button.dataset.conditionBound='true';button.title=original.title;
    button.setAttribute('aria-label',original.getAttribute('aria-label'));
    badge.replaceWith(button);changed=true;
   }
   for(const table of row.querySelectorAll('.race-result-table:not([data-condition-columns])')){
    table.dataset.conditionColumns='true';
    const rankHead=table.querySelector('.race-result-head-rank');if(rankHead)rankHead.textContent='着';
    const col=document.createElement('col');col.className='race-result-col-condition';
    table.querySelector('.race-result-col-name')?.after(col);
    const head=document.createElement('th');head.className='race-result-head-condition';head.textContent='調';head.title='共有の調子';
    table.querySelector('.race-result-head-name')?.after(head);
    for(const result of table.querySelectorAll('tbody tr[data-car-number]')){
     const original=result.querySelector('.condition-car'),cell=document.createElement('td');cell.className='race-result-condition';
     if(original){
      const value=document.createElement('span');value.className='condition-today';
      for(const key of ['raceDate','raceId','playerId'])value.dataset[key]=original.dataset[key];
      value.setAttribute('aria-label','今日の調子');value.setAttribute('role','status');cell.append(value);
     }
     result.querySelector('.race-result-name')?.after(cell);
    }
    changed=true;
   }
  }
  if(changed)window.dispatchEvent(new Event('keirin-condition-bindings'));
 }
 new MutationObserver(attach).observe(root,{childList:true,subtree:true});attach();
})();
