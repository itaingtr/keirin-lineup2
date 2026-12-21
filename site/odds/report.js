(() => {
  'use strict';
  const byId = id => document.getElementById(id);
  const node = (tag, text) => {
    const el = document.createElement(tag);
    el.textContent = text;
    return el;
  };
  const jst = () => new Date(Date.now() + 9 * 3600000).toISOString().slice(0, 10);
  const move = (date, days) => new Date(Date.parse(date) + days * 86400000).toISOString().slice(0, 10);
  const validPrice = x => Number.isFinite(x) && x > 0;
  const scored = race => race.finished && Number.isFinite(race.score) && race.score >= 0 && race.score <= 100;
  const points = race => scored(race) ? race.score.toFixed(1) + '点' : race.finished ? '未評価' : '確定待ち';
  const time = new Intl.DateTimeFormat('ja-JP', {timeZone:'Asia/Tokyo',hour:'2-digit',minute:'2-digit',hourCycle:'h23'});
  let current, request;
  function car(n) {
    const badge = node('b', n);
    badge.className = 'c' + n;
    return badge;
  }
  function draw() {
    const first = Number(byId('first').value);
    const rows = current.odds.filter(p => !first || p.first === first);
    const order = byId('order').value;
    const rank = p => {
      if (order === 'forecast') return p.value;
      if (order === 'actual') return p.actual ?? Infinity;
      if (order === 'error') return p.actual ? -Math.abs(Math.log(p.actual / p.value)) : Infinity;
      return 0;
    };
    rows.sort((a,b) => rank(a) - rank(b) || a.first - b.first || a.second - b.second);
    byId('pairs').replaceChildren(...rows.map(p => {
      const tr = document.createElement('tr');
      tr.insertCell().append(car(p.first), ' → ', car(p.second));
      tr.insertCell().textContent = p.value.toFixed(1);
      const final = tr.insertCell(), ratio = tr.insertCell();
      if (scored(current) && validPrice(p.actual) && p.ratio) {
        final.textContent = p.actual.toFixed(1);
        const mark = node('span', p.ratio);
        mark.className = p.actual === p.value ? 'match' :
          Math.round(p.actual * 100) >= Math.round(p.value * 10) * 11 ? 'up' :
          Math.round(p.actual * 100) <= Math.round(p.value * 10) * 9 ? 'down' : 'neutral';
        ratio.append(mark);
      } else {
        final.textContent = ratio.textContent = '—';
      }
      return tr;
    }));
  }
  function select(race, button) {
    current = race;
    for (const el of byId('races').children) el.setAttribute('aria-pressed', String(el === button));
    byId('heading').textContent = race.venue + ' ' + race.number + 'R　' + points(race);
    byId('timing').textContent = time.format(new Date(race.start_at)) + ' 発走　' +
      (scored(race) ? race.odds.filter(p => validPrice(p.actual)).length + '組を採点' :
       race.finished ? '比較できる組がありません' : '確定後に倍率と点数を表示します');
    const cars = [...new Set(race.odds.map(p => p.first))].sort((a,b) => a-b);
    byId('first').replaceChildren(new Option('全ての1着','0'), ...cars.map(n => new Option('1着 ' + n + '番', n)));
    draw();
  }
  function render(races, previous) {
    const done = races.filter(scored);
    byId('average').textContent = done.length ? (done.reduce((sum,r) => sum + r.score, 0) / done.length).toFixed(1) : '—';
    byId('finished').textContent = done.length + ' / ' + races.length;
    byId('count').textContent = done.reduce((sum,r) => sum + r.odds.filter(p => validPrice(p.actual)).length, 0).toLocaleString('ja-JP');
    const target = races.find(r => previous && r.venue === previous.venue && r.number === previous.number) || done[0] || races[0];
    byId('races').replaceChildren(...races.map(race => {
      const button = node('button', race.venue + ' ' + race.number + 'R');
      button.append(node('small', points(race)));
      button.onclick = () => select(race, button);
      return button;
    }));
    select(target, byId('races').children[races.indexOf(target)]);
    byId('report').hidden = false;
    byId('status').hidden = true;
    const list = byId('races');
    list.scrollTop = list.querySelector('[aria-pressed=true]').getBoundingClientRect().top -
      list.getBoundingClientRect().top + list.scrollTop - 6;
  }
  async function load(day) {
    if (!day || !/^\d{4}-\d{2}-\d{2}$/.test(day)) return;
    const previous = day === byId('date').dataset.loaded ? current : null;
    byId('date').value = day;
    const compact = day.replaceAll('-', '');
    history.replaceState(null, '', '?date=' + compact);
    byId('card').href = '../';
    request?.abort();
    const controller = request = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 12000);
    byId('demo').hidden = true;
    byId('refresh').disabled = true;
    byId('status').hidden = false;
    byId('status').textContent = '成績を読み込み中…';
    byId('report').hidden = true;
    try {
      const url = 'https://raw.githubusercontent.com/itaingtr/keirin-lineup2/exacta-predictions/' + day + '.json?t=' + Date.now();
      const response = await fetch(url, {signal:controller.signal,cache:'no-store'});
      if (request !== controller) return;
      if (response.status === 404) {
        byId('demo').hidden = false;
        byId('status').textContent = 'この日の予想記録はまだありません。';
        return;
      }
      if (!response.ok) throw new Error('fetch');
      const data = await response.json();
      if (request !== controller) return;
      if (data.target_date !== day || data.model !== 'exacta-v1' || !data.races) throw new Error('date');
      const races = Object.values(data.races).filter(r => r?.venue && Number.isInteger(r.number) &&
        r.start_at?.startsWith(day + 'T') && Number.isFinite(Date.parse(r.start_at)) &&
        Array.isArray(r.odds) && r.odds.length && r.odds.every(p => p && validPrice(p.value) &&
          /^[1-9]$/.test(p.first) && /^[1-9]$/.test(p.second) && p.first !== p.second));
      byId('card').href = '../line' + compact + '.html';
      if (!races.length) {
        byId('demo').hidden = false;
        byId('status').textContent = 'この日は比較できる予想記録がありません。';
        return;
      }
      races.sort((a,b) => a.start_at.localeCompare(b.start_at));
      render(races, previous);
      byId('date').dataset.loaded = day;
    } catch {
      if (request !== controller) return;
      byId('status').textContent = '成績を取得できませんでした。「更新」で再試行できます。';
      if (!previous) byId('demo').hidden = false;
      if (previous) {
        byId('card').href = '../line' + compact + '.html';
        byId('report').hidden = false;
      }
    } finally {
      clearTimeout(timeout);
      if (request === controller) byId('refresh').disabled = false;
    }
  }
  byId('demo').onclick = () => {
    const actuals = [11,10.5,10,9.5,9,12];
    const odds = actuals.map((actual,i) => ({
      first:1, second:i+2, value:10, actual,
      ratio:['1.1','1.05','1.0','0.95','0.9','1.2'][i]
    }));
    const error = odds.reduce((sum,p) => sum + Math.abs(Math.log(p.actual/p.value)),0);
    render([{venue:'見本',number:1,start_at:byId('date').value+'T12:00:00+09:00',
      finished:true,score:100*Math.exp(-error/odds.length),odds}]);
    byId('demo').hidden = true;
    byId('status').hidden = false;
    byId('status').textContent = '表示見本にゃ。架空の6組で、実際の成績には含めないにゃ。';
    delete byId('date').dataset.loaded;
  };
  byId('first').onchange = byId('order').onchange = draw;
  byId('prev').onclick = () => load(move(byId('date').value || jst(), -1));
  byId('next').onclick = () => load(move(byId('date').value || jst(), 1));
  byId('today').onclick = () => load(jst());
  byId('yesterday').onclick = () => load(move(jst(), -1));
  byId('refresh').onclick = byId('date').onchange = () => load(byId('date').value || jst());
  const day = new URLSearchParams(location.search).get('date') || '';
  if (/^\d{8}$/.test(day)) byId('date').value = day.replace(/^(....)(..)(..)$/, '$1-$2-$3');
  load(byId('date').value || move(jst(), -1));
})();
