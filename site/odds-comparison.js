// One fetched snapshot, shown as car-number order and lineup order side by side.
(() => {
  'use strict';
  const root = document.getElementById('rows');
  if (!root) return;
  const numberFirst = root.dataset.oddsPrimary === 'number';
  const contestOdds = document.body.dataset.contestOdds === 'true';
  const panelStatuses = new WeakMap();
  const initialRows = new WeakSet(), summaryTimes = new WeakMap();
  const initialEnabled = root.hasAttribute('data-initial-odds') && Boolean(window.keirinExacta);
  const canShowInitial = () => initialEnabled && window.keirinExacta.canShowSaved();
  const autoOdds = document.body.dataset.autoOdds === 'true';
  let initialPayload = null;

  function lineRelationships(raceRow) {
    if (raceRow.querySelector('[data-lineup-pending]')) return [];
    const relationships = [];
    const number = node => Number(node.querySelector('.car')?.textContent);
    for (const group of raceRow.querySelectorAll('.lineup .line-group')) {
      if (!contestOdds) {
        // Archived pages retain their original rule for uncertain neighbors.
        const cars = [...group.querySelectorAll('.car')];
        for (let index = 0; index < cars.length - 1; index++) {
          if (cars[index].closest('.contest-pair') || cars[index + 1].closest('.contest-pair')) continue;
          const first = Number(cars[index].textContent), second = Number(cars[index + 1].textContent);
          relationships.push({first, second, owner: first});
        }
        continue;
      }
      let previous = null;
      for (const unit of group.children) {
        if (unit.classList.contains('contest-pair')) {
          const contenders = [...unit.querySelectorAll('.rider')].map(number);
          if (previous !== null) {
            // Both contenders follow the same rider. Place each alternative
            // at the next visible boundary without inventing a relation
            // between the contenders themselves: 1(73) => 1-7, then 1-3.
            let owner = previous;
            for (const second of contenders) {
              relationships.push({first: previous, second, owner});
              owner = second;
            }
          }
          // A rider after a contested position has no unique predecessor.
          previous = null;
        } else if (unit.classList.contains('rider')) {
          const second = number(unit);
          if (previous !== null) relationships.push({first: previous, second, owner: previous});
          previous = second;
        }
      }
    }
    return relationships;
  }

  function linePairs(raceRow, normal) {
    const quotes = new Map([...normal.querySelectorAll('td[data-combination]')]
      .map(cell => [cell.dataset.combination, cell]));
    const pairs = [];
    for (const {first, second, owner} of lineRelationships(raceRow)) {
        const pair = document.createElement('span');
        pair.className = 'exacta-line-pair';
        pair.dataset.linePair = first + '-' + second;
        for (const combination of [first + '-' + second, second + '-' + first]) {
          const source = quotes.get(combination);
          if (!source) continue;
          const value = document.createElement('span');
          value.className = source.className + ' exacta-pair-value';
          value.textContent = source.firstChild.textContent;
          const ratio = source.querySelector('.exacta-ratio');
          if (ratio) value.append(ratio.cloneNode(true));
          value.title = source.title;
          value.dataset.pairCombination = combination;
          pair.append(value);
        }
        if (pair.children.length === 2) pairs.push({first, owner, pair});
    }
    return pairs;
  }

  function clearSummary(row) {
    row.querySelectorAll('.rider-odds').forEach(node => node.remove());
    row.querySelector('.lineup')?.classList.remove('lineup-odds-visible', 'exacta-compared');
  }

  function showSummary(row, normal) {
    if (!canShowInitial()) return;
    const observed = Date.parse(normal.dataset.observedAt);
    if (!Number.isFinite(observed) || observed < (summaryTimes.get(row) || 0)) return;
    summaryTimes.set(row, normal.dataset.forecast ? 0 : observed);
    initialRows.add(row);
    clearSummary(row);
    if (![...normal.querySelectorAll('td[data-combination]')].some(cell => !cell.classList.contains('exacta-unavailable'))) return;
    const label = normal.dataset.forecast ? ' 予想：' : ' 保存値：';
    const savedAt = new Intl.DateTimeFormat('ja-JP', {timeZone:'Asia/Tokyo',month:'numeric',day:'numeric',hour:'2-digit',minute:'2-digit',second:'2-digit'}).format(new Date(observed));
    const summaries = new Map([...normal.querySelectorAll('.exacta-column-rider')]
      .map(header => [Number(header.querySelector('.exacta-number').textContent), header.querySelector('.exacta-synthetic')]));
    const bands = new Map();
    for (const rider of row.querySelectorAll('.lineup .rider')) {
      const number = Number(rider.querySelector('.car').textContent);
      const band = document.createElement('span');
      band.className = 'rider-odds';
      if (normal.dataset.forecast) band.dataset.forecast = 'true';
      if (!bands.size && (normal.dataset.forecast || normal.dataset.score)) {
        const badge = document.createElement('span');
        badge.className = 'exacta-grade';
        badge.textContent = normal.dataset.forecast ? '予想' : normal.dataset.score + '点';
        badge.title = normal.dataset.forecast ? '二車単の予想オッズ' : '最終オッズとの一致度（100点満点）';
        band.append(badge);
      }
      band.dataset.observedAt = normal.dataset.observedAt;
      const summary = summaries.get(number)?.cloneNode(true);
      if (summary) {
        summary.classList.add('rider-win-odds');
        summary.dataset.car = number;
        if (summary.textContent === '—') summary.textContent = '';
        summary.title += label + savedAt;
        band.append(summary);
      }
      rider.prepend(band);
      bands.set(number, band);
    }
    for (const {owner, pair} of linePairs(row, normal)) {
      if ([...pair.children].every(value => value.classList.contains('exacta-unavailable'))) continue;
      for (const value of pair.children) {
        if (value.classList.contains('exacta-unavailable')) value.textContent = '';
        value.title += label + savedAt;
      }
      bands.get(owner)?.append(pair);
    }
    row.querySelector('.lineup')?.classList.add('lineup-odds-visible');
    row.querySelector('.lineup')?.classList.toggle('exacta-compared', normal.classList.contains('exacta-compared'));
  }

  function applyInitial() {
    if (!initialPayload || !canShowInitial()) return;
    for (const row of root.children) {
      if (initialRows.has(row)) continue;
      initialRows.add(row);
      try {
        const normal = window.keirinExacta.matrixForRow(initialPayload, row);
        if (normal) showSummary(row, normal);
        else if (row.querySelector('.exacta-cancelled,.rider-odds[data-forecast]')) clearSummary(row);
      } catch (error) {
        // Missing or invalid saved quotes leave the original lineup untouched.
      }
    }
  }

  function addComparison(normal) {
    const panel = normal.closest('.odds-cell');
    const raceRow = panel?.parentElement;
    if (!raceRow) return;
    showSummary(raceRow, normal);
    const order = [...raceRow.querySelectorAll('.lineup .car')].map(car => Number(car.textContent));
    const lineup = normal.cloneNode(true);
    const heading = lineup.tHead?.rows[0], body = lineup.tBodies[0];
    if (!heading || !body || !order.length || new Set(order).size !== order.length) return;
    const headers = [...heading.cells];
    const numbers = headers.slice(1, -1).map(cell => Number(cell.querySelector('.exacta-number')?.textContent));
    if (numbers.length !== order.length || !order.every(number => numbers.includes(number))) return;
    const headerByCar = new Map(numbers.map((number, index) => [number, headers[index + 1]]));
    const rows = new Map(), cells = new Map();
    for (const row of body.rows) {
      const second = Number(row.cells[0].querySelector('.exacta-number')?.textContent);
      if (!order.includes(second) || rows.has(second) || row.cells.length !== order.length + 2) return;
      rows.set(second, row);
      cells.set(second, [...row.cells]);
    }
    if (rows.size !== order.length) return;
    heading.append(headers[0], ...order.map(number => headerByCar.get(number)), headers.at(-1));
    for (const second of order) {
      const original = cells.get(second);
      const byFirst = new Map(numbers.map((first, index) => [first, original[index + 1]]));
      rows.get(second).append(original[0], ...order.map(first => byFirst.get(first)), original.at(-1));
    }
    body.append(...order.map(number => rows.get(number)));
    const groups = [...raceRow.querySelectorAll('.lineup .line-group')];
    const gap = 2, columnWidth = 28;
    const starts = new Set(groups.slice(1)
      .map(group => Number(group.querySelector('.car')?.textContent)));
    const columns = [...lineup.querySelectorAll('col')];
    order.forEach((number, index) => {
      const boundary = starts.has(number);
      columns[index + 1].style.width = (columnWidth + (boundary ? gap : 0)) + 'px';
      if (boundary) {
        heading.cells[index + 1].classList.add('exacta-line-start');
        for (const row of body.rows) row.cells[index + 1].classList.add('exacta-line-start');
      }
      if (boundary) rows.get(number).classList.add('exacta-line-row-start');
    });
    // Keep both sets of scores aligned beneath the two new quote rows.
    for (const table of [normal, lineup]) {
      for (const cell of [...table.tHead.rows[0].cells].slice(1, -1)) {
        cell.classList.add('exacta-pair-heading');
      }
    }
    for (const {owner, pair} of linePairs(raceRow, normal)) headerByCar.get(owner).append(pair);
    normal.dataset.oddsOrder = 'number';
    lineup.dataset.oddsOrder = 'lineup';
    lineup.dataset.axisOrder = order.join('-');
    normal.caption.textContent = '車番順 · 列1着／行2着 · 得点／単勝想定';
    lineup.caption.textContent = 'ライン順 · 列1着／行2着 · 得点／単勝想定';
    normal.setAttribute('aria-label', '車番順の二車単オッズ');
    lineup.setAttribute('aria-label', 'ライン順の二車単オッズ');
    const pair = document.createElement('div');
    pair.className = 'odds-comparison';
    const left = document.createElement('figure'), right = document.createElement('figure');
    left.className = right.className = 'odds-comparison-view';
    const baseWidth = 36 + order.length * 30;
    const lineupWidth = 36 + order.length * columnWidth + starts.size * gap;
    const lineupFigure = numberFirst ? right : left;
    const numberFigure = numberFirst ? left : right;
    lineupFigure.style.setProperty('--exacta-width', lineupWidth + 'px');
    panel.style.setProperty('--exacta-lineup-width', lineupWidth + 'px');
    const outer = root.closest('table');
    const requiredWidth = baseWidth + lineupWidth + 12 + 26;
    outer.style.setProperty('--odds-pair-width', Math.max(requiredWidth,
      Number.parseFloat(outer.style.getPropertyValue('--odds-pair-width')) || 0) + 'px');
    normal.replaceWith(pair);
    lineupFigure.append(lineup);
    numberFigure.append(normal);
    const status = panelStatuses.get(panel);
    if (status) numberFigure.append(status);
    pair.append(left, right);
  }

  const update = () => {
    for (const panel of root.querySelectorAll('.odds-cell')) {
      const status = panelStatuses.get(panel) || panel.querySelector('.odds-status');
      if (!status) continue;
      panelStatuses.set(panel, status);
      // The shared reader clears content on refresh. Restore its original live
      // status node even after the old numeric figure has been detached.
      if (!panel.querySelector('.odds-comparison') && panel.lastElementChild !== status) panel.append(status);
    }
    root.querySelectorAll('.odds-content > .exacta-matrix').forEach(addComparison);
    applyInitial();
  };
  root.addEventListener('keirin-exacta-unavailable', event => {
    initialRows.add(event.target);
    clearSummary(event.target);
  });
  if (autoOdds) root.addEventListener('keirin-exacta-feed', event => {
    initialPayload = event.detail;
    for (const row of root.children) initialRows.delete(row);
    applyInitial();
  });
  update();
  new MutationObserver(update).observe(root, {childList: true, subtree: true});
  if (canShowInitial()) {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 15000);
    window.keirinExacta.loadSavedFeed(controller.signal).then(payload => {
      initialPayload = payload;
      applyInitial();
    }).catch(() => {}).finally(() => clearTimeout(timeout));
  }
})();
