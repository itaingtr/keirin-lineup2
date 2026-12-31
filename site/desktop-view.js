// Desktop presentation only; all controls retain their existing shared keys.
(() => {
 'use strict';
 document.body.dataset.desktopView='20261231';
 if(document.body.dataset.raceResultsAll!=='true'||new URLSearchParams(location.search).get('view')!=='all')return;
 document.body.dataset.desktopAll='true';
 const root=document.getElementById('rows');if(!root)return;
 function attach(){
  let added=false;
  for(const row of root.children){
   if(row.querySelector('.desktop-condition-cell'))continue;
   const originals=[...row.querySelectorAll('.lineup .condition-car')];if(!originals.length)continue;
   const cell=document.createElement('td');cell.className='desktop-condition-cell';
   const label=document.createElement('span');label.textContent='調子';cell.append(label);
   for(const original of originals.sort((a,b)=>Number(a.textContent)-Number(b.textContent))){
    const member=document.createElement('span');member.className='desktop-condition-rider';
    const button=original.cloneNode(false);button.removeAttribute('id');button.textContent=original.textContent;
    const value=document.createElement('span');value.className='condition-today';value.setAttribute('role','status');
    for(const key of ['raceDate','raceId','playerId'])value.dataset[key]=original.dataset[key];
    member.append(button,value);cell.append(member);
   }
   row.append(cell);added=true;
  }
  if(added)window.dispatchEvent(new Event('keirin-condition-bindings'));
 }
 new MutationObserver(attach).observe(root,{childList:true,subtree:true});attach();
})();
