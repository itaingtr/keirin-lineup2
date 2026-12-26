// Current-page reader; historical pages keep their existing odds.js.
(() => {
  'use strict';
  const root = document.getElementById('rows');
  if (!root) return;
  const autoOdds = document.body.dataset.autoOdds === 'true';
  const compactDate = document.body.dataset.allResultsDate;
  const pageDay = /^\d{8}$/.test(compactDate || '') ? compactDate
    : document.querySelector('.eyebrow')?.textContent.match(/(\d{4})\.(\d{2})\.(\d{2})/)?.slice(1).join('');
  // UTC + 9 hours gives JST. Three more hours move the cutoff to 21:00.
  const jstDay = (ahead = 0) => new Date(Date.now() + (9 + ahead) * 3600000).toISOString().slice(0,10).replaceAll('-', '');
  const activeDay = () => pageDay === jstDay() || pageDay === jstDay(3);
  const preview = document.body.dataset.gpPreview === '2026' && document.getElementById('gp-forecast');
  const canShowSaved = () => Boolean(preview) || Boolean(pageDay && pageDay <= jstDay(autoOdds ? 3 : 0));
  const rankColors = Boolean(document.body.dataset.raceCardLayout);
  const openPanels = new WeakMap();
  let savedPayload = null, savedRequest = null, lastFeedAttempt = 0;
  let configPromise;
  const element = (tag, className, content) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (content !== undefined) node.textContent = content;
    return node;
  };
  async function endpoint(signal) {
    if (!configPromise) {
      configPromise = fetch(new URL('odds-config.json', document.baseURI).href, {cache: 'no-store', signal})
        .then(response => { if (!response.ok) throw new Error('config'); return response.json(); })
        .catch(error => { configPromise = null; throw error; });
    }
    const config = await configPromise;
    if (!config.endpoint) return null;
    const url = new URL(config.endpoint, document.baseURI);
    if (url.protocol !== 'https:' && url.origin !== location.origin) throw new Error('endpoint');
    if (url.username || url.password) throw new Error('endpoint');
    return url;
  }
  function validate(data, raceKey, numbers) {
    if (data.race_key !== raceKey || data.bet_type !== 'exacta') throw new Error('race');
    if (!data || !['open', 'snapshot', 'closed', 'unavailable'].includes(data.status)) throw new Error('status');
    if (data.status === 'closed' && data.cancelled === true) {
      if (data.provider !== 'kdreams' || data.parser_version !== 2 ||
          data.rider_numbers?.join() !== numbers.join() ||
          !(Date.parse(data.observed_at) <= Date.now() + 60000)) throw new Error('cancellation');
    }
    if (!['open','snapshot'].includes(data.status)) return data;
    const observed = Date.parse(data.observed_at);
    if (!Number.isFinite(observed) || !/(?:Z|[+-]\d\d:\d\d)$/.test(data.observed_at) || observed > Date.now() + 60000) throw new Error('time');
    if (!Array.isArray(data.odds) || data.odds.length !== numbers.length * (numbers.length - 1)) throw new Error('incomplete');
    const seen = new Set();
    for (const item of data.odds) {
      if (!numbers.includes(item.first) || !numbers.includes(item.second) || item.first === item.second) throw new Error('pair');
      const key = item.first + '-' + item.second;
      if (seen.has(key)) throw new Error('duplicate');
      seen.add(key);
      if (item.value !== null && (typeof item.value !== 'number' || !Number.isFinite(item.value) || item.value <= 0)) throw new Error('odds');
    }
    return data;
  }
  function normalizeSavedSnapshot(data) { return data; }
  function officialSnapshot(payload, raceKey, numbers) {
    const candidate = Array.isArray(payload?.results)
      ? normalizeSavedSnapshot(payload.results.find(item => item.ok && item.snapshot?.race_key === raceKey)?.snapshot)
      : payload;
    return validate(candidate || {race_key:raceKey,bet_type:'exacta',status:'unavailable'}, raceKey, numbers);
  }
  function readSnapshot(payload, raceKey, numbers) {
    const actual = officialSnapshot(payload, raceKey, numbers);
    // Forecasts only fill the gap before the first official price.
    if (!activeDay() || Date.now() >= morning || actual.status === 'closed' || actual.confirmed === true ||
        actual.odds?.some(x => x.value !== null)) return actual;
    const prediction = payload?.forecasts?.[raceKey];
    if (!Array.isArray(prediction?.players) || !Array.isArray(prediction.odds) || typeof races === 'undefined') return actual;
    const race = races.find(r => new URL(r.source).pathname === raceKey);
    if (!race || race.lineupPending || !race.startTime ||
        prediction.start_at !== forecastDay + 'T' + race.startTime + ':00+09:00' ||
        JSON.stringify(race.groups) !== JSON.stringify(prediction.groups) ||
        race.players.length !== prediction.players?.length ||
        !race.players.every(p => prediction.players.some(q => q.no === p.no &&
          p.rawScore === q.rawScore && p.mark === q.mark && p.absent === q.absent))) return actual;
    if (prediction.finished || !(Date.now() < Date.parse(prediction.start_at))) return actual;
    const odds = prediction.odds.slice();
    for (const a of race.players) for (const b of race.players) {
      if (a.no !== b.no && (a.absent || b.absent)) odds.push({first:a.no, second:b.no, value:null});
    }
    return validate({race_key:raceKey, bet_type:'exacta', status:'snapshot', forecast:true,
      observed_at:prediction.recorded_at, odds}, raceKey, numbers);
  }
  const forecastDay = pageDay?.replace(/^(....)(..)(..)$/, '$1-$2-$3');
  const morning = Date.parse(forecastDay + 'T08:00:00+09:00');
  const cancelled = data => data?.status === 'closed' && data.cancelled === true;
  async function forecasts(signal) {
    const response = await fetch('https://raw.githubusercontent.com/itaingtr/keirin-lineup2/exacta-predictions/' +
      forecastDay + '.json?t=' + Date.now(), {cache:'no-store', signal});
    if (!response.ok) throw new Error('forecast');
    const data = await response.json();
    if (data.target_date !== forecastDay || data.model !== 'exacta-v1') throw new Error('identity');
    return data.races;
  }
  function retainConfirmed(payload) {
    if (!Array.isArray(payload?.results)) throw new Error('feed');
    if (!savedPayload) return payload;
    const merged = new Map(payload.results.map(item => [item.snapshot?.race_key || item.race_key, item]));
    const cards = typeof races === 'undefined' ? [] : races;
    for (const race of cards) {
      const key = new URL(race.source).pathname, numbers = race.players.map(player => player.no).sort((a,b) => a-b);
      let prior;
      try { prior = officialSnapshot(savedPayload, key, numbers); } catch (error) { continue; }
      if (!cancelled(prior) && !['open','snapshot'].includes(prior.status)) continue;
      let candidate;
      try { candidate = officialSnapshot(payload, key, numbers); } catch (error) { /* Retain the validated record. */ }
      if (cancelled(candidate) && Date.parse(candidate.observed_at) >= Date.parse(prior.observed_at)) continue;
      if (!candidate || !['open','snapshot'].includes(candidate.status)
          || (prior.confirmed === true && candidate.confirmed !== true)
          || Date.parse(candidate.observed_at) < Date.parse(prior.observed_at)) {
        merged.set(key, {ok:true,snapshot:prior});
      }
    }
    return {...payload, results:[...merged.values()]};
  }
  function renderFeed(payload) {
    root.dispatchEvent(new CustomEvent('keirin-exacta-feed', {detail:payload}));
    for (const row of root.children) openPanels.get(row)?.(payload);
  }
  async function loadSavedFeed(signal, force = false) {
    if (preview) return JSON.parse(preview.textContent);
    if (autoOdds && savedRequest) return savedRequest;
    if (autoOdds && !force && savedPayload && Date.now() - lastFeedAttempt < 60000) return savedPayload;
    const request = (async () => {
      if (autoOdds) lastFeedAttempt = Date.now();
      const url = await endpoint(signal);
      if (!url) return null;
      if (autoOdds) url.searchParams.set('_refresh', String(Date.now()));
      lastFeedAttempt = Date.now();
      const enabled = autoOdds && activeDay() && Date.now() < morning && compactDate >= '20261221' && document.body.dataset.raceCardLayout === '20261212';
      // A slow or absent forecast branch must not block the official feed.
      const pending = enabled ? forecasts(AbortSignal.timeout ? AbortSignal.timeout(3000) : signal)
        .catch(() => savedPayload?.forecasts) : null;
      let received;
      try {
        const response = await fetch(url.href, {cache:'no-store', signal});
        if (!response.ok) throw new Error('fetch');
        received = await response.json();
      } catch (error) {
        if (savedPayload?.results.length || !(await pending)) throw error;
        received = {results:[]};
      }
      const payload = autoOdds ? retainConfirmed(received) : received;
      if (enabled) payload.forecasts = await pending;
      if (autoOdds) {
        savedPayload = payload;
        renderFeed(payload);
      }
      return payload;
    })();
    if (autoOdds) savedRequest = request;
    try { return await request; }
    finally { if (savedRequest === request) savedRequest = null; }
  }
  const formatOdds = value => value >= 100 ? String(Math.floor(value)) : value.toFixed(1);
  const shadeClass = value => value >= 300 ? ' exacta-extreme' : value >= 200 ? ' exacta-very-high' : value >= 100 ? ' exacta-high' : '';
  function topRanks(entries, direction) {
    const sorted = [...entries].filter(([,value]) => Number.isFinite(value))
      .sort((a,b) => direction * (a[1] - b[1]));
    const ranks = new Map();
    let rank = 0;
    for (const [index, [number, value]] of sorted.entries()) {
      if (index === 0 || value !== sorted[index - 1][1]) rank = index + 1;
      if (rank > 3) break;
      ranks.set(number, rank);
    }
    return ranks;
  }
  function matrix(data, numbers, names, scores) {
    const values = new Map(data.odds.map(item => [item.first + '-' + item.second, item.value]));
    const minimums = new Map();
    for (const {first, value} of data.odds) {
      if (value !== null && (!minimums.has(first) || value < minimums.get(first))) minimums.set(first, value);
    }
    const combinedOdds = new Map(numbers.map(first => {
      const prices = numbers.filter(second => second !== first).map(second => values.get(first + '-' + second));
      // Equal payout uses inverse-odds stakes without ticket-unit rounding.
      // A missing quote prevents an all-combinations calculation.
      return [first, prices.every(price => typeof price === 'number')
        ? 1 / prices.reduce((sum, price) => sum + 1 / price, 0) : null];
    }));
    const favorite = Math.min(...[...combinedOdds.values()].filter(value => value !== null));
    const oddsRanks = rankColors ? topRanks(combinedOdds, 1) : new Map();
    const table = element('table', 'exacta-matrix');
    table.dataset.observedAt = data.observed_at;
    if (data.forecast) table.dataset.forecast = 'true';
    table.append(element('caption', '', '二車単 · 列1着／行2着 · 得点／単勝想定'));
    const columns = element('colgroup');
    columns.append(element('col', 'exacta-label-column'));
    for (const number of numbers) columns.append(element('col', 'exacta-value-column'));
    columns.append(element('col', 'exacta-label-column'));
    table.append(columns);
    function rider(number, orientation) {
      const label = element('span', 'exacta-rider exacta-' + orientation + '-rider');
      const name = names.get(number) || '';
      label.title = number + ' ' + name;
      if (orientation === 'column') {
        const originalScore = scores.get(number);
        const score = element('span', 'exacta-score ' + (originalScore?.className || 'score'), originalScore?.value || '—');
        score.title = number + ' ' + name + 'の競走得点（出走表と同じ表示）';
        if (originalScore?.rank) score.dataset.raceMetricRank = originalScore.rank;
        label.append(score);
        const combined = combinedOdds.get(number);
        const summary = element('span', 'exacta-synthetic' + (combined === null ? '' : shadeClass(combined)) +
          (combined === favorite ? ' exacta-favorite' : ''), combined === null ? '—' : formatOdds(combined));
        summary.title = number + ' ' + name + 'の1着固定・2着全通り。払戻金がそろうように賭け金を配分した理論上の合成倍率（100円単位への丸めなし）。' +
          (combined === null ? '未発売・対象外の組合せがあるため計算しません。' : '計算式：1 ÷ Σ(1 ÷ 二車単オッズ)。実売の単勝オッズではありません。');
        summary.setAttribute('aria-label', number + '番の理論合成オッズ ' + (combined === null ? '計算不可' : formatOdds(combined) + '倍'));
        if (oddsRanks.has(number)) summary.dataset.raceMetricRank = oddsRanks.get(number);
        label.append(summary);
      }
      label.append(element('span', 'exacta-number c' + number, number));
      if (orientation === 'column') label.append(element('span', 'exacta-rider-name', [...name].slice(0, 4).join('')));
      else label.setAttribute('aria-label', '2着：' + number + ' ' + name);
      return label;
    }
    const thead = element('thead');
    const heading = element('tr');
    heading.append(element('th', 'exacta-corner', '2着'));
    for (const number of numbers) {
      const th = element('th');
      th.append(rider(number, 'column'));
      heading.append(th);
    }
    const mirrorHeading = element('th', 'exacta-corner', '2着');
    mirrorHeading.setAttribute('aria-hidden', 'true');
    heading.append(mirrorHeading);
    for (const th of heading.children) th.scope = 'col';
    thead.append(heading);
    table.append(thead);
    const tbody = element('tbody');
    for (const second of numbers) {
      const row = element('tr');
      const th = element('th');
      th.scope = 'row';
      th.append(rider(second, 'row'));
      row.append(th);
      for (const first of numbers) {
        const value = values.get(first + '-' + second);
        const text = first === second ? '·' : value === null ? '—' : formatOdds(value);
        const td = element('td', first === second ? 'exacta-diagonal' : 'exacta-value', text);
        if (first !== second) {
          td.dataset.combination = first + '-' + second;
          td.title = first + ' ' + (names.get(first) || '') + ' → ' + second + ' ' + (names.get(second) || '') + '：' + (value === null ? '未発売・対象外' : value.toFixed(1) + '倍');
          if (value === null) td.classList.add('exacta-unavailable');
          else {
            if (value < 10) td.classList.add('exacta-low');
            const shade = shadeClass(value).trim();
            if (shade) td.classList.add(shade);
            if (value === minimums.get(first)) td.classList.add('exacta-minimum');
          }
          if (text.length >= 6) td.classList.add('exacta-long');
        }
        row.append(td);
      }
      const mirror = element('th');
      mirror.setAttribute('aria-hidden', 'true');
      mirror.append(rider(second, 'mirror'));
      row.append(mirror);
      tbody.append(row);
    }
    table.append(tbody);
    return table;
  }

  function raceInfo(row) {
    const link = row.querySelector('td.race .race-link');
    const lineup = row.querySelector('.lineup-cell');
    if (!link || !lineup) return null;
    const raceKey = new URL(link.href).pathname;
    const numbers = [...new Set([...row.querySelectorAll('.car')].map(car => Number(car.textContent)))].sort((a,b) => a-b);
    const race = typeof races === 'undefined' ? null : races.find(race => new URL(race.source).pathname === raceKey);
    const names = new Map(race ? race.players.map(player => [player.no, player.name]) :
      [...row.querySelectorAll('.rider')].map(rider => [Number(rider.querySelector('.car')?.textContent), rider.querySelector('.name')?.textContent || '']));
    const scoreNodes = new Map([...row.querySelectorAll('.lineup .rider')].map(rider =>
      [Number(rider.querySelector('.car')?.textContent), rider.querySelector('.score')]));
    const rawScores = new Map(race?.players.map(player => [player.no, player.rawScore]));
    const scoreRanks = rankColors ? topRanks([...scoreNodes].map(([number, node]) => {
      const displayed = node?.textContent.trim();
      return [number, rawScores.get(number) ?? (displayed ? Number(displayed) : null)];
    }), -1) : new Map();
    const scores = new Map([...scoreNodes].map(([number, score]) => {
      const rank = scoreRanks.get(number);
      if (score && rank) score.dataset.raceMetricRank = rank;
      return [number, {value: score?.textContent, className: score?.className, rank}];
    }));
    return {lineup, raceKey, numbers, names, scores};
  }

  // The initial summary and opened tables share validation, orientation and math.
  window.keirinExacta = Object.freeze({
    loadSavedFeed, canShowSaved,
    matrixForRow(payload, row) {
      const info = raceInfo(row);
      if (!info) return null;
      const data = readSnapshot(payload, info.raceKey, info.numbers);
      const notice = info.lineup.querySelector('.exacta-cancelled');
      if (cancelled(data) && !notice) {
        info.lineup.prepend(element('strong', 'exacta-cancelled', '開催中止'));
      } else if (!cancelled(data)) notice?.remove();
      if (!['open','snapshot'].includes(data.status) || !data.odds.some(item => item.value !== null)) return null;
      return matrix(data, info.numbers, info.names, info.scores);
    }
  });

  function attach(row, index) {
    if (row.querySelector('.odds-toggle')) return;
    const info = raceInfo(row);
    if (!info) return;
    const {lineup, raceKey, numbers, names, scores} = info;
    const clearSummary = () => row.dispatchEvent(new CustomEvent('keirin-exacta-unavailable', {bubbles:true}));
    const button = element('button', 'odds-toggle', '二車単オッズ');
    button.type = 'button';
    button.setAttribute('aria-expanded', 'false');
    const panel = element('td', 'odds-cell');
    panel.id = 'exacta-panel-' + index;
    panel.style.setProperty('--exacta-width', (36 + numbers.length * 30) + 'px');
    panel.hidden = true;
    button.setAttribute('aria-controls', panel.id);
    const heading = element('strong', 'odds-heading', '二車単オッズ');
    const refresh = element('button', 'odds-refresh', '更新');
    refresh.type = 'button';
    refresh.setAttribute('aria-label', '二車単オッズを更新');
    const status = element('p', 'odds-status');
    status.setAttribute('role', 'status');
    const content = element('div', 'odds-content');
    panel.append(heading, refresh, status, content);
    lineup.append(button);
    row.append(panel);
    let loading = false;
    let confirmedAt = 0;
    function display(payload) {
      const data = readSnapshot(payload, raceKey, numbers);
      if (cancelled(data)) confirmedAt = 0;
      if (autoOdds && confirmedAt && (!['open','snapshot'].includes(data.status) || Date.parse(data.observed_at) < confirmedAt)) return;
      content.replaceChildren();
      if (cancelled(data)) status.textContent = status.title = '開催中止のため投票オッズはありません。';
      else if (data.status === 'closed') status.textContent = 'このレースのオッズ発売は終了しているにゃ。';
      else if (data.status === 'unavailable') status.textContent = 'このレースのオッズはまだ取得できないにゃ。';
      else {
        const formatted = new Intl.DateTimeFormat('ja-JP', {month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit', second: '2-digit', timeZone: 'Asia/Tokyo'}).format(new Date(data.observed_at));
        status.textContent = '取得時刻：' + formatted + (data.status === 'snapshot' ? '（保存値）' : '（変動あり）');
        status.title = data.status === 'snapshot' ? '取得時点の保存値です。現在の発売状態は未確認です。' : 'オッズは変動します。';
        content.append(matrix(data, numbers, names, scores));
        confirmedAt = data.forecast ? 0 : Date.parse(data.observed_at);
        if (data.forecast) status.textContent = status.title = '二車単の予想オッズ・計算時刻：' + formatted;
      }
      if (!['open','snapshot'].includes(data.status)) clearSummary();
    }
    openPanels.set(row, payload => {
      if (!panel.hidden) {
        try { display(payload); } catch (error) { /* Keep the last verified prices. */ }
      }
    });
    async function load(force = false) {
      if (loading) return;
      loading = true;
      refresh.disabled = true;
      if (!autoOdds) content.replaceChildren();
      status.textContent = '二車単オッズを確認中にゃ…';
      panel.setAttribute('aria-busy', 'true');
      const controller = new AbortController();
      const timeout = setTimeout(() => controller.abort(), 15000);
      try {
        if (autoOdds) {
          const payload = await loadSavedFeed(controller.signal, force);
          if (!payload) throw new Error('endpoint');
          display(payload);
          return;
        }
        const url = await endpoint(controller.signal);
        if (!url) {
          status.textContent = 'オッズはまだ表示できないにゃ。取得先を確認中にゃ。';
          clearSummary();
          return;
        }
        url.searchParams.set('race_key', raceKey);
        url.searchParams.set('bet_type', 'exacta');
        const response = await fetch(url.href, {cache: 'no-store', signal: controller.signal});
        if (!response.ok) throw new Error('fetch');
        const payload = await response.json();
        display(payload);
      } catch (error) {
        status.textContent = autoOdds && confirmedAt ? '更新できなかったため、前回取得したオッズを表示しているにゃ。' : 'オッズを取得できなかったにゃ。「更新」で再確認してにゃ。';
        if (!autoOdds) clearSummary();
      } finally {
        clearTimeout(timeout);
        loading = false;
        refresh.disabled = false;
        panel.removeAttribute('aria-busy');
      }
    }
    button.addEventListener('click', () => {
      const open = panel.hidden;
      panel.hidden = !open;
      row.classList.toggle('odds-open', open);
      button.setAttribute('aria-expanded', String(open));
      button.textContent = open ? 'オッズを閉じる' : '二車単オッズ';
      if (open) load();
    });
    refresh.addEventListener('click', () => load(true));
  }
  const attachAll = () => [...root.children].forEach(attach);
  attachAll();
  new MutationObserver(attachAll).observe(root, {childList: true});
  if (autoOdds) {
    // Expire the forecast even if the 08:00 JST feed request fails or a tab slept.
    const expireForecast = () => {
      if (Date.now() >= morning && savedPayload?.forecasts) {
        delete savedPayload.forecasts;
        renderFeed(savedPayload);
        lastFeedAttempt = 0;
      }
    };
    async function refreshSaved() {
      expireForecast();
      if (document.visibilityState === 'hidden' || !activeDay() || Date.now() - lastFeedAttempt < 60000) return;
      const controller = new AbortController();
      const timeout = setTimeout(() => controller.abort(), 15000);
      try { await loadSavedFeed(controller.signal, true); }
      catch (error) { /* A failed poll leaves every verified price in place. */ }
      finally { clearTimeout(timeout); }
    }
    // The collector starts at 08:00 and may need a few minutes to publish.
    // Retry the shared saved feed, never the provider, during this transition.
    async function checkMorning() {
      await refreshSaved();
      if (Date.now() < morning + 15 * 60000 && !(Date.parse(savedPayload?.checked_at) >= morning)) {
        setTimeout(checkMorning, 61000);
      }
    }
    const wait = morning - Date.now();
    if (autoOdds && compactDate && wait > -15 * 60000 && wait <= 24 * 3600000) {
      setTimeout(checkMorning, Math.max(0, wait));
    }
    window.addEventListener('pageshow', event => { if (event.persisted) refreshSaved(); });
    setInterval(refreshSaved, 15 * 60 * 1000);
    document.addEventListener('visibilitychange', refreshSaved);
  }
})();
