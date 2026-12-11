(() => {
  'use strict';
  const root = document.getElementById('rows');
  if (!root || typeof races === 'undefined') return;
  const PREFIX = 'condition:v1:';
  const LEVELS = [1, 2, 3, 4, 5, -2, -1, 0];
  const validBodies = new Set(LEVELS.map(String));
  const nextValue = value => LEVELS[(LEVELS.indexOf(value) + 1) % LEVELS.length];
  const expected = new Map();
  const dates = new Set();
  const saved = new Map();
  const drafts = new Map();
  const queues = new Map();
  let loading = false;
  let loaded = false;
  let revision = 0;
  let acknowledgement = 0;

  const note = document.createElement('p');
  note.className = 'condition-note';
  const appearance = document.body.dataset.raceCardLayout === '20261212' ? 'プラスはピンク。' :
    document.body.dataset.raceCardLayout === '20261211' ? '調子の数字は紫。' :
    document.body.dataset.riderAppearance === 'red' ? '調子の数字は赤。' : 'プラスは緑、マイナスは黄色。';
  note.append('車番を押すと調子が ', Object.assign(document.createElement('strong'), {textContent: '1 → 2 → 3 → 4 → 5'}), ' → ', Object.assign(document.createElement('strong'), {className: 'condition-negative', textContent: '-2 → -1'}), ' → 0 → 1。' + appearance + '0は当日も翌日以降も空欄にゃ。数字は皆で共有するにゃ。');
  const status = document.createElement('span');
  status.className = 'condition-message';
  status.setAttribute('role', 'status');
  note.append(status);
  root.closest('.table-wrap').before(note);

  const keyFor = (date, raceId, playerId) => PREFIX + date + ':' + raceId + ':' + playerId;
  for (const race of races) for (const player of race.players) {
    if (!/^\d{1,12}$/.test(player.playerId || '')) continue;
    const id = String(race.race).padStart(2, '0') + race.venueCode + conditionDate.replaceAll('-', '');
    expected.set(keyFor(conditionDate, id, player.playerId), {race, player});
    dates.add(conditionDate);
    for (const result of player.meetingResults || []) {
      expected.set(keyFor(result.race_date, result.race_id, player.playerId), {race, player});
      dates.add(result.race_date);
    }
  }
  const sortedDates = [...dates].sort();
  const lastDay = new Date(sortedDates[sortedDates.length - 1] + 'T00:00:00Z');
  lastDay.setUTCDate(lastDay.getUTCDate() + 1);
  const upperDate = lastDay.toISOString().slice(0, 10);
  const board = () => window.keirinBoard;
  const valueFor = key => drafts.get(key)?.value ?? saved.get(key)?.value;

  function message(text, error = false, value = null) {
    status.textContent = text;
    status.classList.toggle('is-error', error);
    status.classList.toggle('is-negative', !error && value < 0);
    status.classList.toggle('is-positive', !error && value > 0);
  }

  function paint() {
    for (const element of root.querySelectorAll('.condition-today, .condition-history')) {
      const key = keyFor(element.dataset.raceDate, element.dataset.raceId, element.dataset.playerId);
      const value = expected.has(key) ? valueFor(key) : undefined;
      const visible = Number.isInteger(value) && value !== 0;
      element.textContent = visible ? String(value) : '';
      element.title = visible ? '調子 ' + value + '（-2〜5）' : '未表示';
      element.setAttribute('aria-label', visible ? '調子 ' + value + '（-2〜5）' : '調子は未表示');
      element.classList.toggle('is-negative', visible && value < 0);
      element.classList.toggle('is-positive', visible && value > 0);
      element.classList.toggle('is-saving', drafts.has(key));
    }
    for (const car of root.querySelectorAll('.condition-car')) {
      const key = keyFor(car.dataset.raceDate, car.dataset.raceId, car.dataset.playerId);
      const value = valueFor(key);
      car.setAttribute('aria-label', car.dataset.playerName + 'の調子 ' + (value || '未表示') + '。押すと' + nextValue(value));
    }
  }

  async function load() {
    const connection = board();
    if (!connection?.ready || loading) return;
    loading = true;
    const startedAtAcknowledgement = acknowledgement;
    try {
      const values = new Map();
      for (let offset = 0; ; offset += 1000) {
        const {data, error} = await connection.client.from('race_comments')
          .select('id, race_key, body, created_at')
          .like('race_key', PREFIX + '%')
          .gte('race_key', PREFIX + sortedDates[0] + ':')
          .lt('race_key', PREFIX + upperDate + ':')
          .order('created_at', {ascending: false}).order('id', {ascending: false})
          .range(offset, offset + 999);
        if (error) throw error;
        for (const item of data || []) {
          if (!expected.has(item.race_key) || values.has(item.race_key) || !validBodies.has(item.body)) continue;
          values.set(item.race_key, {value: Number(item.body), createdAt: item.created_at});
        }
        if (!data || data.length < 1000) break;
      }
      for (const [key, value] of saved) {
        if ((value.acknowledgement || 0) > startedAtAcknowledgement) values.set(key, value);
      }
      saved.clear();
      for (const [key, value] of values) saved.set(key, value);
      loaded = true;
      paint();
    } catch (_) {
      message('調子を読み込めなかったにゃ。再読み込みしてにゃ', true);
    } finally {
      loading = false;
    }
  }

  function flush(key, sentRevision) {
    const previous = queues.get(key) || Promise.resolve();
    const queued = previous.catch(() => {}).then(async () => {
      const draft = drafts.get(key);
      if (!draft || draft.revision !== sentRevision) return;
      const connection = board();
      if (!connection?.canWrite || !connection.user || connection.user.id !== draft.userId) {
        drafts.delete(key); paint(); return;
      }
      const value = draft.value;
      try {
        const {data, error} = await connection.client.from('race_comments').insert({
          race_key: key, body: String(value), user_id: connection.user.id,
        }).select('id, race_key, body, created_at').single();
        if (error || !data || data.race_key !== key || data.body !== String(value)) throw error || new Error('Save was not confirmed');
        saved.set(key, {value, createdAt: data.created_at, acknowledgement: ++acknowledgement});
        if (drafts.get(key)?.revision === sentRevision) drafts.delete(key);
        paint();
        message(value === 0 ? '調子の数字を非表示にしたにゃ' : '調子 ' + value + ' を保存したにゃ', false, value);
      } catch (_) {
        if (drafts.get(key)?.revision === sentRevision) drafts.delete(key);
        paint();
        message('保存できなかったにゃ。接続を確認して、もう一度押してにゃ', true);
      }
    });
    queues.set(key, queued);
    queued.finally(() => { if (queues.get(key) === queued) queues.delete(key); });
  }

  root.addEventListener('click', event => {
    const car = event.target.closest('.condition-car');
    if (!car || !root.contains(car)) return;
    event.preventDefault();
    const connection = board();
    if (!connection?.canWrite || !connection.user) {
      message('合言葉でログインすると、調子を付けられるにゃ');
      connection?.requestLogin();
      return;
    }
    if (!loaded) { message('調子を読み込み中にゃ。少し待ってから押してにゃ'); return; }
    const key = keyFor(car.dataset.raceDate, car.dataset.raceId, car.dataset.playerId);
    if (!expected.has(key)) return;
    const prior = drafts.get(key);
    if (prior) clearTimeout(prior.timer);
    const draft = {value: nextValue(valueFor(key)), revision: ++revision, userId: connection.user.id};
    draft.timer = setTimeout(() => flush(key, draft.revision), 650);
    drafts.set(key, draft);
    message('調子を保存中にゃ…');
    paint();
  });
  new MutationObserver(paint).observe(root, {childList: true});
  window.addEventListener('keirin-board-state', () => {
    if (!board()?.canWrite) {
      for (const draft of drafts.values()) clearTimeout(draft.timer);
      drafts.clear();
      paint();
    }
    load();
  });
  document.addEventListener('visibilitychange', () => { if (!document.hidden) load(); });
  setInterval(() => { if (!document.hidden) load(); }, 30000);
  paint();
  load();
})();
