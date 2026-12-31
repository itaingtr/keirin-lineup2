// Verified class events are presentation slots, never fabricated race results.
(() => {
 'use strict';
 const data=JSON.parse(document.getElementById('promotion-data')?.textContent||'{}');
 window.keirinPromotionSlots=player=>{
  const saved=data[player.player_id];
  if(!saved||saved.name!==player.name||String(saved.period)!==String(player.period)||!saved.events.length)return player.meetings;
  const event=saved.events.at(-1);
  if(!saved.previous_a&&player.meetings.length&&event.date<player.meetings[0].start_date)return player.meetings;
  const meetings=player.meetings.slice(-9);
  const sourceDay=event.score_race_date;
  const boundary=sourceDay&&/^\d{8}$/.test(sourceDay)?[sourceDay.slice(0,4),sourceDay.slice(4,6),sourceDay.slice(6,8)].join('-'):event.date;
  const position=meetings.findIndex(m=>m.start_date>=boundary);
  meetings.splice(position<0?meetings.length:position,0,{promotion_event:event});
  return meetings;
 };
 function paint(){
  const root=document.getElementById('rows');if(!root||typeof races==='undefined')return;
  for(const row of root.children){
   const link=row.querySelector('.race-link'),race=races.find(r=>r.source===(link?.dataset.raceSource||link?.href));if(!race)continue;
   for(const rider of row.querySelectorAll('.lineup .rider')){
    const no=Number(rider.querySelector('.car')?.textContent),person=race.players.find(p=>p.no===no),facts=data[person?.playerId];
    const score=rider.querySelector('.score');if(!score)continue;
    score.classList.toggle('score-a-promotion',facts?.previous_a===true);
    score.classList.toggle('score-a-promotion-recent',facts?.recent_promotion===true);
    if(facts?.previous_a)score.title='前期A級からの昇級選手';
   }
  }
 }
 document.addEventListener('DOMContentLoaded',()=>{
  const root=document.getElementById('rows');if(root)new MutationObserver(paint).observe(root,{childList:true});paint();
 });
})();
