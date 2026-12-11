// On-demand public race results. No result, comment or media is saved by this reader.
(() => {
  'use strict';
  const root = document.getElementById('rows');
  if (!root || document.body.dataset.raceResults !== 'true' || typeof races === 'undefined') return;
  const all = document.body.dataset.raceResultsAll === 'true';
  const compactResults = all || document.body.dataset.raceCardLayout === '20261211';
  const current = new Map(races.map(race => [race.source,race]));
  const states = new Map();
  const queue = [];
  let active = 0, configRequest;
  const normalize = value => String(value).normalize('NFKC').replace(/\s+/g,'');
  const element = (tag,className,text) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  };
  const require = (value,message) => { if (!value) throw new Error(message); };
  function state(source) {
    if (!states.has(source)) states.set(source,{open:all,loading:false,value:null,error:false});
    return states.get(source);
  }
  function sourceFor(row) {
    const link = row.querySelector('.race-link');
    return link?.dataset.raceSource || link?.href;
  }
  function validate(payload,race) {
    const source = new URL(race.source);
    const m = /^\/[a-z]+\/racedetail\/(\d{2})(\d{8})(\d{2})(\d{4})\/$/.exec(source.pathname);
    require(m,'result source identity');
    const date = new Date(m[2].slice(0,4)+'-'+m[2].slice(4,6)+'-'+m[2].slice(6)+'T00:00:00Z');
    date.setUTCDate(date.getUTCDate()+Number(m[3])-1);
    const day = date.toISOString().slice(0,10), id = String(+m[4]).padStart(2,'0')+m[1]+day.replaceAll('-','');
    require(payload?.schema_version === 1 && payload.source_url === 'https://keirin.kdreams.jp'+source.pathname
      && payload.race_id === id && payload.race_date === day && payload.race_number === race.race,'result race differs');
    require(typeof payload.observed_at === 'string' && Number.isFinite(Date.parse(payload.observed_at))
      && Date.parse(payload.observed_at) <= Date.now()+60000,'result observation differs');
    require(['pending','payouts','results'].includes(payload.state) && Array.isArray(payload.rows)
      && payload.rows.length <= race.players.length,'result rows differ');
    const seen = new Set();
    for (const row of payload.rows) {
      const player = race.players.find(player => player.no === row.no);
      require(player && !seen.has(row.no) && normalize(player.name) === normalize(row.name),'result rider differs');
      seen.add(row.no);
      for (const field of ['rank','name','margin','time','finish','shb','reason']) require(typeof row[field] === 'string' && row[field].length <= 160,'result text differs');
      require(/^[SHB]*$/.test(row.shb) && new Set(row.shb).size === row.shb.length,'result flags differ');
    }
    require(payload.payouts && typeof payload.payouts === 'object','payouts missing');
    const payments = {};
    for (const type of ['exacta','trifecta','quinella','wide']) {
      const values = payload.payouts[type] === undefined && ['quinella','wide'].includes(type) ? [] : payload.payouts[type];
      require(Array.isArray(values) && values.length <= (type === 'wide' ? 36 : 12),'payout count differs');
      payments[type] = values;
      for (const item of values) require(typeof item.combination === 'string' && item.combination.length <= 20
        && Number.isSafeInteger(item.yen) && item.yen > 0 && item.yen <= 1_000_000_000,'payout differs');
    }
    require(payload.state === (payload.rows.length?'results':Object.values(payments).some(rows=>rows.length)?'payouts':'pending'),'result state differs');
    return {...payload,payouts:payments};
  }
  function resultTable(payload) {
    const table = element('table','race-result-table');
    table.setAttribute('aria-label','着順順のレース結果');
    const columns = [['rank','着順'],['no','車番'],['name','選手名'],['time','あがり'],['reason','勝敗因'],['finish','決'],['shb','SHB'],['margin','着差']];
    const widths = element('colgroup');
    for (const [field] of columns) widths.append(element('col','race-result-col-'+field));
    table.append(widths);
    const head = element('thead'), headings = element('tr');
    for (const [field,label] of columns) headings.append(element('th','race-result-head-'+field,label));
    head.append(headings);table.append(head);
    const body = element('tbody');
    const sorted = [...payload.rows].sort((a,b)=>(/^[1-9]$/.test(a.rank)?Number(a.rank):99)-(/^[1-9]$/.test(b.rank)?Number(b.rank):99));
    for (const result of sorted) {
      const row = element('tr');row.dataset.carNumber = String(result.no);
      for (const [field] of columns) {
        const cell = element('td','race-result-'+field);
        if (field === 'no') cell.append(element('span','race-result-car c'+result.no,String(result.no)));
        else if (field === 'shb' && compactResults) {
          const slots = element('span','race-result-shb-slots');
          for (const flag of 'SHB') slots.append(element('span','',result.shb.includes(flag) ? flag : ''));
          cell.append(slots);
        }
        else if (field === 'margin') {
          cell.textContent = result.margin.normalize('NFKC').replace(/\s+/g,'').replace(/車身(?:差)?/g,'B').replace(/車輪(?:差)?/g,'W').replace(/タイヤ(?:差)?/g,'ﾀｲﾔ');
          cell.title = result.margin;
        } else cell.textContent = result[field];
        row.append(cell);
      }
      body.append(row);
    }
    table.append(body);return table;
  }
  function resultLineup(race, rows) {
    const lineup = element('div','race-result-lineup');
    lineup.setAttribute('role','group');
    lineup.setAttribute('aria-label','並び順の予想印と着順と車番');
    const ranks = new Map(rows.map(row => [row.no,row.rank]));
    const marks = new Map(race.players.map(player => [player.no,player.absent ? '欠' : player.mark || '']));
    for (const line of race.groups) {
      const group = element('div','race-result-line');
      for (const unit of line) {
        const contest = unit.type === 'contest' ? element('div','race-result-contest') : null;
        if (contest) {
          contest.setAttribute('aria-label','競り');
          group.append(contest);
        }
        for (const number of unit.riders) {
          const rider = element('div','race-result-lineup-rider');
          const rank = ranks.get(number) || '';
          const placing = element('span','race-result-lineup-rank',rank);
          if (/^[123]$/.test(rank)) placing.classList.add('race-result-podium');
          rider.append(element('span','race-result-lineup-mark',marks.get(number) || ''),
            placing,element('span','race-result-car c'+number,String(number)));
          (contest || group).append(rider);
        }
      }
      lineup.append(group);
    }
    return lineup;
  }
  function payoutTable(payments) {
    if (!Object.values(payments).some(items=>items.length)) return null;
    const table = element('table','race-result-payout-table');
    table.setAttribute('aria-label','レースの払戻金');
    const body = element('tbody');
    const labels = {exacta:'2車単',quinella:'2車複',trifecta:'3連単',wide:'ワイド'};
    function cells(row,type,item,showLabel,withLabel=true) {
      const combination = item?.combination.replaceAll('=','-') || '';
      if (withLabel) row.append(element('td','race-result-bet',item && showLabel ? labels[type] : ''));
      const pair = element('td','race-result-combination',combination);
      const amount = element('td','race-result-yen',item ? String(item.yen)+'円' : '');
      pair.dataset.betType = amount.dataset.betType = type;
      if (item) {
        pair.dataset.sourceCombination = item.combination;
        amount.setAttribute('aria-label',labels[type]+' '+combination+' '+item.yen+'円');
      }
      row.append(pair,amount);
    }
    for (const [first,second,slots] of [['exacta','quinella',1],['trifecta','wide',3]]) {
      const count = Math.max(payments[first].length,Math.ceil(payments[second].length/slots));
      for (let index=0;index<count;index++) {
        const row = element('tr','race-result-payout');
        row.dataset.payoutBand = first;
        cells(row,first,payments[first][index],index===0);
        for (let slot=0;slot<3;slot++) {
          const item = slot<slots ? payments[second][index*slots+slot] : undefined;
          cells(row,second,item,index===0,slot===0);
        }
        body.append(row);
      }
    }
    table.append(body);return table;
  }
  function compactPayoutTable(payments) {
    if (!Object.values(payments).some(items => items.length)) return null;
    const table = element('table','race-result-payout-table race-result-payout-compact');
    table.setAttribute('aria-label','レースの払戻金');
    const body = element('tbody');
    const labels = {exacta:'2車単',quinella:'2車複',trifecta:'3連単',wide:'ワイド'};
    const wideKey = ({combination}) => {
      const pair = /^([1-9])[=-]([1-9])$/.exec(combination);
      return pair ? 10*Math.min(+pair[1],+pair[2])+Math.max(+pair[1],+pair[2]) : 100;
    };
    const wide = [...payments.wide].sort((a,b) => wideKey(a)-wideKey(b));
    function amount(type, item) {
      const cell = element('td','race-result-yen',item ? item.yen+'円' : '');
      cell.dataset.betType = type;
      if (item) cell.setAttribute('aria-label',labels[type]+' '+item.yen+'円');
      return cell;
    }
    for (const [first,second,other,slots] of [
      ['exacta','quinella',payments.quinella,1], ['trifecta','wide',wide,3],
    ]) {
      const count = Math.max(payments[first].length,Math.ceil(other.length/slots));
      for (let index=0;index<count;index++) {
        const row = element('tr','race-result-payout');
        row.dataset.payoutBand = first;
        const item = payments[first][index];
        const popularity = item?.popularity;
        const popular = Number.isInteger(popularity) && popularity >= 1 && popularity <= (first === 'exacta' ? 72 : 504);
        row.append(element('td','race-result-combination',item?.combination || ''),amount(first,item),
          element('td','race-result-popularity',popular ? popularity+'番人気' : ''));
        for (let slot=0;slot<3;slot++) {
          row.append(amount(second,slot<slots ? other[index*slots+slot] : undefined));
        }
        body.append(row);
      }
    }
    table.append(body);
    return table;
  }
  function paint(row) {
    const source = sourceFor(row), value = states.get(source), cell = row.querySelector('.race-results-cell');
    if (!value || !cell) return;
    const button = cell.querySelector('.race-result-toggle'), panel = cell.querySelector('.race-result-panel');
    button.setAttribute('aria-expanded',String(value.open));
    panel.hidden = !value.open;
    if (!value.open) return;
    panel.setAttribute('aria-busy',String(value.loading));panel.replaceChildren();
    if (value.value) {
      const payload = value.value;
      panel.title = '楽天Kドリームス '+payload.observed_at;
      if (payload.rows.length) panel.append(resultTable(payload));
      if (compactResults || document.body.dataset.resultPayouts === 'aligned-20261122') {
        const payouts = compactResults ? compactPayoutTable(payload.payouts) : payoutTable(payload.payouts);
        if (payouts) panel.append(payouts);
      } else {
        for (const [type,label] of [['exacta','2車単'],['trifecta','3連単']]) {
          for (const payout of payload.payouts[type]) {
            const line = element('div','race-result-payout');
            line.append(element('span','race-result-bet',label),element('span','race-result-combination',payout.combination),
              element('span','race-result-yen',payout.yen.toLocaleString('ja-JP')+'円'));
            panel.append(line);
          }
        }
      }
      const race = current.get(source);
      if (compactResults && payload.rows.length && race.groups?.length) panel.append(resultLineup(race,payload.rows));
      if (payload.state === 'pending') panel.append(element('span','race-result-pending','未定にゃ！'));
    } else if (!value.error) panel.append(element('span','race-result-loading','読み込み中にゃ…'));
    if (value.error) panel.append(element('span','race-result-error','結果を取得できなかったにゃ。もう一度「結果」を押してにゃ。'));
    cell.dataset.resultState = value.error?'error':value.value?.state || 'loading';
  }
  function paintAll(source) {
    for (const row of root.children) if (sourceFor(row) === source) paint(row);
  }
  async function config() {
    if (!configRequest) configRequest = (async () => {
      const controller=new AbortController(),timeout=setTimeout(()=>controller.abort(),10000);
      try {
        const response = await fetch(document.body.dataset.raceResultsConfig,{cache:'no-store',signal:controller.signal});
        if (!response.ok) throw new Error('result configuration unavailable');
        const value = await response.json();
        require(value.endpoint === 'https://ritinxywblgsccjvqoeh.supabase.co/functions/v1/race-results'
          && typeof value.anon_key === 'string' && value.anon_key.startsWith('eyJ'),'result configuration differs');
        return value;
      } finally { clearTimeout(timeout); }
    })().catch(error => { configRequest=null;throw error; });
    return configRequest;
  }
  async function read(source) {
    const value = state(source);
    let timer;
    try {
      const settings = await config(), controller = new AbortController();
      timer = setTimeout(()=>controller.abort(),18000);
      const response = await fetch(settings.endpoint+'?source='+encodeURIComponent(source),{
        method:'GET',cache:'no-store',credentials:'omit',signal:controller.signal,
        headers:{'Authorization':'Bearer '+settings.anon_key,'apikey':settings.anon_key},
      });
      if (!response.ok) throw new Error('result unavailable');
      value.value = validate(await response.json(),current.get(source));
      value.error = false;
    } catch { value.error=true; }
    finally {
      clearTimeout(timer);value.loading=false;paintAll(source);
      window.dispatchEvent(new CustomEvent('keirin-race-result',{detail:{source,state:value.error?'error':value.value.state}}));
    }
  }
  function pump() {
    while (active<3 && queue.length) {
      const source = queue.shift();active++;
      read(source).finally(()=>{active--;pump();});
    }
  }
  function load(source) {
    const value=state(source);
    if (value.loading) return;
    value.loading=true;value.error=false;paintAll(source);queue.push(source);pump();
  }
  function attach() {
    for (const row of root.children) {
      const source = sourceFor(row), race = current.get(source);
      if (!race) continue;
      const value = state(source);
      if (!row.querySelector('.race-results-cell')) {
        const cell = element('div','race-results-cell');
        const button = element('button','race-result-toggle','結果');button.type='button';
        const panel = element('div','race-result-panel');panel.id='race-result-'+race.venueCode+'-'+race.race;
        panel.setAttribute('role','region');panel.setAttribute('aria-label',race.venue+' '+race.race+'R 結果');
        button.setAttribute('aria-controls',panel.id);button.setAttribute('aria-label',race.venue+' '+race.race+'Rの結果を開閉');
        button.addEventListener('click',()=>{value.open=!value.open;paint(row);if(value.open)load(source);});
        const actions = element('div','race-result-actions');actions.append(button);
        const replay = row.querySelector('.video-actions .video-link');
        if (replay) {
          const video = element('a','race-result-video','映像');
          video.href = replay.href;video.target = '_self';
          video.setAttribute('aria-label',race.venue+' '+race.race+'Rのレース映像を開く');
          actions.append(video);
        }
        cell.append(actions,panel);
        const lineup = row.querySelector('.lineup');
        if (lineup) lineup.after(cell);else row.querySelector('.lineup-cell')?.append(cell);
      }
      paint(row);
      if (all && !value.loading && !value.value && !value.error) load(source);
    }
  }
  new MutationObserver(changes=>{if(changes.some(change=>change.target===root))attach();}).observe(root,{childList:true});
  attach();
})();
