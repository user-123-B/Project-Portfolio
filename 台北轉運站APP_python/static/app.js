// 台北轉運站 APP：前端（邊界類別的畫面），透過 /api 呼叫 Python 控制類別
'use strict';
const $ = (s, el = document) => el.querySelector(s);
const view = $('#view');
const store = {
  get(k, d) { try { const v = localStorage.getItem('tbs_' + k); return v === null ? d : JSON.parse(v); } catch (e) { return d; } },
  set(k, v) { try { localStorage.setItem('tbs_' + k, JSON.stringify(v)); } catch (e) { /* 預覽環境可能不支援 */ } },
};
const S = { lang: store.get('lang', 'zh'), token: store.get('token', null), me: null, meta: null, picks: [], q: null,
            pickup: 'qr', method: 'card', tseg: 'up', timers: [] };

// ---------------------------------------------------------------- 工具
function t(key, p = {}) {
  let s = (I18N[S.lang] && I18N[S.lang][key]) || I18N.zh[key] || key;
  return s.replace(/\{(\w+)\}/g, (_, k) => (p[k] !== undefined ? p[k] : ''));
}
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const nm = (o, base) => o[`${base}_${S.lang}`] || o[`${base}_zh`];
const st = (id) => S.meta.stations.find((x) => x.id === id) || { name_zh: id };
const hm = (iso) => iso.slice(11, 16);
const money = (n) => 'NT$ ' + Number(n).toLocaleString();
function dayLabel(iso) {
  const d = new Date(iso.slice(0, 10) + 'T00:00'), today = new Date(S.meta.now.slice(0, 10) + 'T00:00');
  const diff = Math.round((d - today) / 864e5);
  const w = { zh: '日一二三四五六', ja: '日月火水木金土', en: null }[S.lang];
  const wd = w ? w[d.getDay()] : d.toLocaleDateString('en', { weekday: 'short' });
  return { md: `${d.getMonth() + 1}/${d.getDate()}`, wd: diff === 0 ? t('today') : diff === 1 ? t('tomorrow') : wd };
}
function toast(msg, cls = '') {
  const el = $('#toast'); el.textContent = msg; el.className = 'on ' + cls;
  clearTimeout(toast.h); toast.h = setTimeout(() => (el.className = ''), cls === 'sms' ? 6000 : 2600);
}
function errText(e) { return e.code ? t('e_' + e.code, e.params) : t('e_network'); }
async function api(method, url, data) {
  let r;
  try {
    r = await fetch(url, { method, headers: { 'Content-Type': 'application/json', 'X-Token': S.token || '' },
                           body: data ? JSON.stringify(data) : undefined });
  } catch (e) { throw { code: null }; }
  const j = await r.json().catch(() => ({}));
  if (!r.ok) {
    if (j.error === 'login_required') { S.token = null; S.me = null; store.set('token', null); }
    throw { code: j.error, params: j.params || {} };
  }
  return j;
}
function go(h) { location.hash = h; }
function setTitle(s, back) { $('#title').textContent = s; $('#back').style.visibility = back ? 'visible' : 'hidden'; }
function clearTimers() { S.timers.forEach(clearInterval); S.timers = []; }
function needLogin() { if (S.token) return false; toast(t('need_login')); go('#/login?next=' + encodeURIComponent(location.hash)); return true; }
function statusTag(tr) {
  if (tr.status === 'cancelled') return `<span class="tag bad">${t('status_cancelled')}</span>`;
  if (tr.status === 'delayed') return `<span class="tag warn">${t('status_delayed', { n: tr.delay_min })}</span>`;
  return '';
}
function countdown(el, until) {
  const tick = () => {
    const s = Math.max(0, Math.round((new Date(until) - new Date()) / 1000));
    el.textContent = `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
  };
  tick(); S.timers.push(setInterval(tick, 1000));
}

// ---------------------------------------------------------------- 查班次資訊
function viewSearch() {
  setTitle(t('app'));
  const q = S.q;
  const days = [...Array(8)].map((_, i) => { const d = new Date(S.meta.now.slice(0, 10) + 'T00:00'); d.setDate(d.getDate() + i);
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; });
  const opt = (sel) => S.meta.stations.map((s) => `<option value="${s.id}" ${s.id === sel ? 'selected' : ''}>${esc(nm(s, 'name'))}</option>`).join('');
  view.innerHTML = `
    <div class="hero"><h2>${t('app')}</h2><p>${t('tagline')}</p></div>
    <div class="card">
      <div class="row">
        <div><label>${t('from')}</label><select class="f" id="o">${opt(q.origin)}</select></div>
        <button class="swap" id="sw" title="${t('swap')}">⇄</button>
        <div><label>${t('to')}</label><select class="f" id="d">${opt(q.dest)}</select></div>
      </div>
      <label>${t('date')}</label>
      <div class="chips" id="days">${days.map((d) => { const l = dayLabel(d);
        return `<div class="chip ${d === q.date ? 'on' : ''}" data-d="${d}">${l.md}<small>${l.wd}</small></div>`; }).join('')}</div>
      <button class="btn" id="go">${t('search')}</button>
    </div>
    <div class="card"><b>🕘 ${t('tab_tickets')}</b><div id="next" class="muted small" style="margin-top:6px">—</div></div>`;
  $('#sw').onclick = () => { const o = $('#o').value; $('#o').value = $('#d').value; $('#d').value = o; };
  $('#days').onclick = (e) => { const c = e.target.closest('.chip'); if (!c) return;
    [...$('#days').children].forEach((x) => x.classList.toggle('on', x === c)); q.date = c.dataset.d; };
  $('#go').onclick = () => { q.origin = $('#o').value; q.dest = $('#d').value; store.set('q', q); go('#/results'); };
  if (S.token) api('GET', '/api/tickets').then((ks) => {
    const up = ks.filter((k) => k.upcoming).sort((a, b) => a.depart.localeCompare(b.depart))[0];
    $('#next').innerHTML = up ? `<a href="#/ticket/${up.ticket_id}">${dayLabel(up.depart).md} ${hm(up.depart)}　${esc(nm(up, 'origin'))} → ${esc(nm(up, 'dest'))}　${up.seat_no}</a>`
                              : t('no_tickets');
  }).catch(() => {});
  else $('#next').textContent = t('need_login');
}

async function viewResults() {
  const q = S.q;
  setTitle(`${nm(st(q.origin), 'name')} → ${nm(st(q.dest), 'name')}`, true);
  view.innerHTML = `
    <div class="chips" id="sort" style="margin-bottom:8px">${['time', 'price', 'seats'].map((k) =>
      `<div class="chip ${q.sort === k ? 'on' : ''}" data-k="${k}">${t('sort_' + k)}</div>`).join('')}</div>
    <div class="chips" id="car" style="margin-bottom:10px"><div class="chip ${q.carriers.length ? '' : 'on'}" data-c="">${t('all')}</div>
      ${S.meta.carriers.map((c) => `<div class="chip ${q.carriers.includes(c.id) ? 'on' : ''}" data-c="${c.id}">${esc(nm(c, 'name'))}</div>`).join('')}</div>
    <div id="list"><div class="empty">…</div></div>`;
  $('#sort').onclick = (e) => { const c = e.target.closest('.chip'); if (c) { q.sort = c.dataset.k; store.set('q', q); viewResults(); } };
  $('#car').onclick = (e) => { const c = e.target.closest('.chip'); if (!c) return;
    const id = c.dataset.c; q.carriers = !id ? [] : q.carriers.includes(id) ? q.carriers.filter((x) => x !== id) : [...q.carriers, id];
    store.set('q', q); viewResults(); };
  try {
    const rows = await api('GET', `/api/trips?origin=${q.origin}&dest=${q.dest}&date=${q.date}&sort=${q.sort}&carriers=${q.carriers.join(',')}`);
    const l = dayLabel(q.date);
    $('#list').innerHTML = !rows.length
      ? `<div class="empty"><div class="big">🔍</div><b>${t('no_trips')}</b><p>${t('no_trips_hint')}</p></div>`   // 替代流程 2a
      : `<div class="muted small" style="margin-bottom:8px">${l.md}（${l.wd}）　${t('results', { n: rows.length })}</div>` +
        rows.map((r) => {
          const mins = Math.round((new Date(r.arrive) - new Date(r.depart)) / 6e4);
          const cls = r.free === 0 || r.status === 'cancelled' ? 'none' : r.free <= 5 ? 'low' : '';
          return `<div class="card trip" data-id="${r.id}">
            <div class="time">${hm(r.depart)}<small>${hm(r.arrive)} ${t('arrive')}</small></div>
            <div class="mid"><span class="tag" style="background:${r.color}">${esc(nm(r, 'carrier'))}</span>${statusTag(r)}
              <div class="muted small" style="margin-top:4px">${t('minutes', { n: mins })}・${t('platform')} ${esc(r.platform)}</div></div>
            <div class="price">${money(r.price)}<small class="${cls}">${r.status === 'cancelled' ? t('status_cancelled') : r.free ? t('seats_left', { n: r.free }) : t('full')}</small></div>
          </div>`; }).join('');
    $('#list').onclick = (e) => { const c = e.target.closest('.trip'); if (c) { S.picks = []; go('#/trip/' + c.dataset.id); } };
  } catch (e) { $('#list').innerHTML = `<div class="empty">${esc(errText(e))}</div>`; }
}

// ---------------------------------------------------------------- 預約座位
function seatMap(tr, picks, onPick) {
  const cols = tr.seat_cols, letters = 'ABCD'.slice(0, cols);
  const by = Object.fromEntries(tr.seats.map((s) => [s.no, s.state]));
  let h = `<div class="bus"><div class="front"><span>🛞 ${t('driver')}</span><span>${t('door')} 🚪</span></div>`;
  for (let r = 1; r <= tr.seat_rows; r++) {
    h += '<div class="seatrow">';
    [...letters].forEach((c, i) => {
      if (i === cols - (cols === 4 ? 2 : 1)) h += `<span class="aisle">${r}</span>`;
      const no = `${r}${c}`, s = by[no];
      const cls = picks.includes(no) ? 'pick' : s;
      h += `<button class="seat ${cls}" data-no="${no}" ${s === 'sold' || s === 'locked' ? 'disabled' : ''}>${no}</button>`;
    });
    h += '</div>';
  }
  h += '</div><div class="legend">' + ['free', 'sold', 'locked', 'mine'].map((k) => `<span class="l-${k}">${t('seat_' + k)}</span>`).join('') + '</div>';
  const wrap = document.createElement('div'); wrap.innerHTML = h;
  wrap.onclick = (e) => { const b = e.target.closest('.seat'); if (b && !b.disabled) onPick(b.dataset.no, b); };
  return wrap;
}

async function viewTrip(id) {
  setTitle(t('choose_seats'), true);
  try {
    const tr = await api('GET', '/api/trips/' + id);
    const mins = Math.round((new Date(tr.arrive) - new Date(tr.depart)) / 6e4);
    view.innerHTML = `<div class="card">
        <div class="row" style="align-items:flex-start"><div><span class="tag" style="background:${tr.color}">${esc(nm(tr, 'carrier'))}</span>${statusTag(tr)}
          <div style="font-size:20px;font-weight:bold;margin-top:6px">${hm(tr.depart)} → ${hm(tr.arrive)}</div>
          <div class="muted small">${esc(nm(tr, 'origin'))} → ${esc(nm(tr, 'dest'))}・${t('minutes', { n: mins })}・${t('platform')} ${esc(tr.platform)}</div></div>
          <div style="text-align:right;flex:0 0 auto;white-space:nowrap"><b style="font-size:18px">${money(tr.price)}</b><div class="muted small">${t('seats_left', { n: tr.free })}</div></div></div>
      </div><div class="muted small" style="text-align:center;margin-bottom:8px">${t('select_hint')}</div><div id="map"></div>
      <div class="sticky"><button class="btn" id="add" disabled></button></div>`;
    const upd = () => { $('#add').disabled = !S.picks.length || tr.status === 'cancelled';
      $('#add').textContent = t('add_cart', { n: S.picks.length }) + (S.picks.length ? '　' + money(tr.price * S.picks.length) : ''); };
    $('#map').appendChild(seatMap(tr, S.picks, (no, b) => {
      if (S.picks.includes(no)) S.picks = S.picks.filter((x) => x !== no);
      else if (S.picks.length < 6) S.picks.push(no);
      b.className = 'seat ' + (S.picks.includes(no) ? 'pick' : 'free'); upd();
    }));
    upd();
    $('#add').onclick = async () => {
      if (needLogin()) return;
      try { await api('POST', '/api/cart', { trip_id: tr.id, seats: S.picks }); S.picks = []; toast(t('added')); go('#/cart'); }
      catch (e) { toast(errText(e)); viewTrip(id); }
    };
  } catch (e) { view.innerHTML = `<div class="empty">${esc(errText(e))}</div>`; }
}

async function viewCart() {
  setTitle(t('cart'), true);
  if (needLogin()) return;
  const [c, me] = await Promise.all([api('GET', '/api/cart'), api('GET', '/api/me')]);
  if (!c.items.length) { view.innerHTML = `<div class="empty"><div class="big">🛒</div>${t('cart_empty')}<button class="btn ghost" onclick="go('#/search')">${t('search')}</button></div>`; return; }
  const pax = me.passengers.map((p) => `<option>${esc(p.name)}</option>`).join('');
  view.innerHTML = `<div class="hint">⏱ ${t('hold_left', { t: '<span class="timer" id="cd"></span>' })}</div>` +
    c.items.map((i, n) => `<div class="card"><div class="line"><b>${dayLabel(i.depart).md} ${hm(i.depart)}　${esc(nm(i, 'origin'))} → ${esc(nm(i, 'dest'))}</b>
        <button class="btn sm danger" data-rm="${i.id}|${i.seat_no}">${t('remove')}</button></div>
      <div class="line"><span><span class="tag" style="background:${i.color}">${esc(nm(i, 'carrier'))}</span> ${i.seat_no}</span><b>${money(i.price)}</b></div>
      <label>${t('passenger')}</label><select class="f pax" data-n="${n}">${pax}</select></div>`).join('') +
    `<div class="card line"><b>${t('total')}</b><b style="font-size:20px">${money(c.total)}</b></div>
     <button class="btn ghost" onclick="go('#/results')">${t('continue_shop')}</button><button class="btn" id="co">${t('checkout')}</button>`;
  countdown($('#cd'), c.expires);
  view.onclick = async (e) => { const b = e.target.closest('[data-rm]'); if (!b) return; const [tid, seat] = b.dataset.rm.split('|');
    await api('DELETE', `/api/cart/${tid}/${seat}`); viewCart(); };
  $('#co').onclick = async () => {
    try { const o = await api('POST', '/api/orders', { passengers: [...document.querySelectorAll('.pax')].map((s) => s.value) }); go('#/pay/' + o.id); }
    catch (e) { toast(errText(e)); viewCart(); }
  };
}

// ---------------------------------------------------------------- 執行付款交易
async function viewPay(oid) {
  setTitle(t('pay'), true);
  view.onclick = null;
  let o;
  try { o = await api('GET', '/api/orders/' + oid); } catch (e) { view.innerHTML = `<div class="empty">${esc(errText(e))}</div>`; return; }
  if (o.status === 'paid') return payResult(true, oid);
  if (o.status === 'awaiting_cvs') return payCvs(o);
  if (o.status === 'cancelled') { view.innerHTML = `<div class="empty"><div class="big">🚫</div>${t('o_cancelled')}</div>`; return; }
  const m = S.method;
  view.innerHTML = `<div class="card"><div class="line"><span class="muted">${t('order_no')}</span><b>${o.id}</b></div>
      ${o.tickets.map((k) => `<div class="line"><span>${dayLabel(k.depart).md} ${hm(k.depart)} ${esc(nm(k, 'dest'))}・${k.seat_no}・${esc(k.passenger)}</span><span>${money(k.ticket_price)}</span></div>`).join('')}
      <div class="line"><b>${t('total')}</b><b>${money(o.amount)}</b></div>
      <div class="hint">⏱ <span class="timer" id="cd"></span></div></div>
    ${o.status === 'failed' ? `<div class="hint" style="border-color:#fca5a5;color:#b91c1c">${t('pay_fail')}</div>` : ''}
    <div class="seg" id="mseg">${['card', 'cvs', 'wallet'].map((k) => `<button data-m="${k}" class="${m === k ? 'on' : ''}">${t(k)}</button>`).join('')}</div>
    <div class="card" id="form"></div>
    <div class="card"><label style="margin-top:0">${t('pickup')}</label><div class="seg" id="pseg" style="margin:0">
      ${['qr', 'cvs'].map((k) => `<button data-p="${k}" class="${S.pickup === k ? 'on' : ''}">${t('pickup_' + k)}</button>`).join('')}</div></div>
    <button class="btn" id="paybtn">${t('pay_now', { n: o.amount.toLocaleString() })}</button>
    <button class="btn danger" id="cxl">${t('cancel_order')}</button>`;
  countdown($('#cd'), o.expires);
  const form = $('#form');
  if (m === 'card') form.innerHTML = `<label style="margin-top:0">${t('card_no')}</label><input id="cn" inputmode="numeric" placeholder="4111 1111 1111 1111" maxlength="19">
      <div class="row"><div><label>${t('exp')}</label><input id="ex" placeholder="12/28" maxlength="5"></div><div><label>${t('cvv')}</label><input id="cv" placeholder="123" maxlength="4"></div></div>
      <label>${t('installments')}</label><select class="f" id="ins"><option value="1">${t('once')}</option><option value="3">${t('inst_n', { n: 3 })}</option><option value="6">${t('inst_n', { n: 6 })}</option></select>
      <div class="hint">${t('demo_card')}</div>`;
  else if (m === 'cvs') form.innerHTML = `<b>🏪 ${t('cvs')}</b><p class="muted small">${t('cvs_desc')}</p>`;
  else form.innerHTML = `<label style="margin-top:0">${t('wallet')}</label><div class="seg" id="wseg" style="margin:0">
      ${[['linepay', 'LINE Pay'], ['applepay', 'Apple Pay'], ['jkopay', '街口支付']].map(([k, n], i) => `<button data-w="${k}" class="${i ? '' : 'on'}">${n}</button>`).join('')}</div>`;
  $('#mseg').onclick = (e) => { const b = e.target.closest('button'); if (b) { S.method = b.dataset.m; viewPay(oid); } };
  $('#pseg').onclick = (e) => { const b = e.target.closest('button'); if (!b) return; S.pickup = b.dataset.p;
    [...$('#pseg').children].forEach((x) => x.classList.toggle('on', x === b)); };
  if ($('#wseg')) $('#wseg').onclick = (e) => { const b = e.target.closest('button'); if (b) [...$('#wseg').children].forEach((x) => x.classList.toggle('on', x === b)); };
  if ($('#cn')) $('#cn').oninput = (e) => { e.target.value = e.target.value.replace(/\D/g, '').replace(/(\d{4})(?=\d)/g, '$1 '); };
  $('#cxl').onclick = async () => { await api('POST', `/api/orders/${oid}/cancel`); toast(t('o_cancelled')); go('#/search'); };
  $('#paybtn').onclick = async () => {
    $('#paybtn').disabled = true;
    try {
      if (m === 'card') {
        const r = await api('POST', `/api/orders/${oid}/pay`, { method: 'card', card_no: $('#cn').value, exp: $('#ex').value, cvv: $('#cv').value,
                                                                 installments: +$('#ins').value, pickup: S.pickup });
        return r.ok ? payResult(true, oid) : payResult(false, oid, r.reason);     // 替代流程 4a：交易失敗
      }
      if (m === 'cvs') return payCvs(Object.assign(o, await api('POST', `/api/orders/${oid}/pay`, { method: 'cvs', pickup: S.pickup }), { status: 'awaiting_cvs' }));
      const w = $('#wseg .on').dataset.w;
      const s = await api('POST', `/api/orders/${oid}/pay`, { method: w });
      payWallet(oid, s);
    } catch (e) { toast(errText(e)); $('#paybtn').disabled = false; if (e.code === 'order_expired') go('#/search'); }
  };
}

function payWallet(oid, s) {
  clearTimers();
  const names = { linepay: ['LINE Pay', '#06c755'], applepay: [' Pay', '#111'], jkopay: ['街口支付 JKOPAY', '#d0021b'] };
  const [n, c] = names[s.provider];
  view.innerHTML = `<div class="card wallet"><div class="logo" style="color:${c}">${n}</div><b>${t('wallet_title', { p: n })}</b>
    <p class="muted">${t('wallet_desc', { n: s.amount.toLocaleString() })}</p><p class="small muted">${s.session}</p>
    <button class="btn" style="background:${c}" id="ap">${t('approve')}</button><button class="btn ghost" id="rj">${t('reject')}</button></div>`;
  const send = async (ok) => { const r = await api('POST', `/api/orders/${oid}/wallet`, { approve: ok, pickup: S.pickup });
    r.ok ? payResult(true, oid) : payResult(false, oid, r.reason); };
  $('#ap').onclick = () => send(true); $('#rj').onclick = () => send(false);
}

function payCvs(o) {
  clearTimers();
  view.innerHTML = `<div class="card result"><div class="big">🏪</div><h3>${t('cvs_title')}</h3><div class="code">${o.cvs_code}</div>
    <p class="muted small">${t('cvs_desc')}</p><p>${t('total')} <b>${money(o.amount)}</b></p>
    <button class="btn ghost" id="sim">${t('cvs_demo')}</button><button class="btn danger" id="cx">${t('cancel_order')}</button></div>`;
  $('#sim').onclick = async () => { await api('POST', `/api/orders/${o.id}/cvs-paid`); payResult(true, o.id); };
  $('#cx').onclick = async () => { await api('POST', `/api/orders/${o.id}/cancel`); go('#/search'); };
}

function payResult(ok, oid, reason) {
  clearTimers();
  view.innerHTML = ok
    ? `<div class="card result"><div class="big">✅</div><h2>${t('pay_ok')}</h2><p class="muted">${t('order_no')} ${oid}</p>
        <button class="btn" onclick="go('#/tickets')">${t('view_tickets')}</button></div>`
    : `<div class="card result"><div class="big">⚠️</div><h2>${t('pay_fail')}</h2><p style="color:#b91c1c">${t('r_' + reason)}</p>
        <button class="btn" onclick="viewPay('${oid}')">${t('retry')}</button>
        <button class="btn danger" id="cx">${t('cancel_order')}</button></div>`;
  if (!ok) $('#cx').onclick = async () => { await api('POST', `/api/orders/${oid}/cancel`); go('#/search'); };
  refreshBadge();
}

// ---------------------------------------------------------------- 我的車票、退改票
async function viewTickets() {
  setTitle(t('tab_tickets'));
  if (needLogin()) return;
  const ks = await api('GET', '/api/tickets');
  const up = ks.filter((k) => k.upcoming).sort((a, b) => a.depart.localeCompare(b.depart)), his = ks.filter((k) => !k.upcoming);
  const list = S.tseg === 'up' ? up : his;
  view.innerHTML = `<div class="seg" id="ts"><button data-s="up" class="${S.tseg === 'up' ? 'on' : ''}">${t('upcoming')} (${up.length})</button>
      <button data-s="his" class="${S.tseg === 'his' ? 'on' : ''}">${t('history')} (${his.length})</button></div>` +
    (list.length ? list.map((k) => `<div class="ticket ${k.upcoming ? '' : 'dim'}" data-id="${k.ticket_id}">
        <div class="top" style="background:${k.color}"><span>${esc(nm(k, 'carrier'))}</span><span>${t('t_' + k.ticket_status)}</span></div>
        <div class="body"><div><div class="route">${esc(nm(k, 'origin'))} → ${esc(nm(k, 'dest'))}</div>
          <div class="muted small">${dayLabel(k.depart).md}（${dayLabel(k.depart).wd}）${hm(k.depart)}・${t('platform')} ${esc(k.platform)} ${statusTag(k)}</div></div>
          <div style="text-align:right"><b style="font-size:20px">${k.seat_no}</b><div class="muted small">${esc(k.passenger)}</div></div></div></div>`).join('')
      : `<div class="empty"><div class="big">🎫</div>${t('no_tickets')}</div>`);
  $('#ts').onclick = (e) => { const b = e.target.closest('button'); if (b) { S.tseg = b.dataset.s; viewTickets(); } };
  view.onclick = (e) => { const c = e.target.closest('.ticket'); if (c) go('#/ticket/' + c.dataset.id); };
}

async function viewTicket(id) {
  setTitle(t('tab_tickets'), true);
  view.onclick = null;
  const k = (await api('GET', '/api/tickets')).find((x) => x.ticket_id === id);
  if (!k) { view.innerHTML = `<div class="empty">${t('e_ticket_not_found')}</div>`; return; }
  const valid = k.ticket_status === 'valid';
  view.innerHTML = `<div class="ticket"><div class="top" style="background:${k.color}"><span>${esc(nm(k, 'carrier'))}</span><span>${t('t_' + k.ticket_status)}</span></div>
    <div style="padding:14px"><div class="route" style="font-size:20px;font-weight:bold">${esc(nm(k, 'origin'))} → ${esc(nm(k, 'dest'))} ${statusTag(k)}</div>
      <dl class="kv" style="margin-top:10px"><dt>${t('date')}</dt><dd>${k.depart.slice(0, 10)}（${dayLabel(k.depart).wd}）</dd>
        <dt>${t('depart')}／${t('arrive')}</dt><dd>${hm(k.depart)} → ${hm(k.arrive)}</dd><dt>${t('platform')}</dt><dd>${esc(k.platform)}</dd>
        <dt>${t('choose_seats')}</dt><dd><b>${k.seat_no}</b></dd><dt>${t('passenger')}</dt><dd>${esc(k.passenger)}</dd>
        <dt>${t('total')}</dt><dd>${money(k.ticket_price)}</dd><dt>${t('order_no')}</dt><dd class="small">${k.ticket_id}</dd></dl></div></div>
    ${valid ? (k.pickup === 'cvs' && k.pickup_code
      ? `<div class="card"><label style="margin-top:0">${t('pickup_code')}</label><div class="code">${k.pickup_code}</div></div>`
      : `<div class="card qr"><img alt="QR" src="/api/tickets/${encodeURIComponent(k.ticket_id)}/qr.svg?t=${encodeURIComponent(S.token)}"><p class="muted small">${t('show_qr')}</p></div>`)
      : k.ticket_status === 'refunded' ? `<div class="hint">${t('refunded_note', { a: k.refund_amount, f: k.refund_fee })}</div>` : ''}
    ${valid && k.upcoming ? `<div class="row"><button class="btn ghost" id="chg">${t('change')}</button><button class="btn danger" id="rf">${t('refund')}</button></div><div id="rq"></div>` : ''}`;
  if (!valid || !k.upcoming) return;
  $('#rf').onclick = async () => {
    try {
      const q = await api('GET', `/api/tickets/${id}/refund`);
      $('#rq').innerHTML = `<div class="card"><b>${t('refund_title')}</b><div class="line"><span>${t('total')}</span><span>${money(q.price)}</span></div>
        <div class="line"><span>${t('fee')}（${Math.round(q.rate * 100)}%）</span><span>− ${money(q.fee)}</span></div>
        <div class="line"><b>${t('refund_amt')}</b><b>${money(q.refund)}</b></div><button class="btn danger" id="cf">${t('confirm_refund')}</button></div>`;
      $('#cf').onclick = async () => { await api('POST', `/api/tickets/${id}/refund`); toast(t('t_refunded')); viewTicket(id); refreshBadge(); };
    } catch (e) { toast(errText(e)); }
  };
  $('#chg').onclick = () => go('#/change/' + id);
}

async function viewChange(id) {
  setTitle(t('change_title'), true);
  const k = (await api('GET', '/api/tickets')).find((x) => x.ticket_id === id);
  if (!k) return;
  S.chg = S.chg && S.chg.id === id ? S.chg : { id, date: k.depart.slice(0, 10), trip: null, seat: null };
  const c = S.chg;
  const days = [...Array(5)].map((_, i) => { const d = new Date(k.depart.slice(0, 10) + 'T00:00'); d.setDate(d.getDate() + i - 1);
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; })
    .filter((d) => d >= S.meta.now.slice(0, 10));
  let rows = [];
  try { rows = (await api('GET', `/api/trips?origin=${k.origin}&dest=${k.dest}&date=${c.date}`)).filter((r) => r.id !== k.trip_id && r.status !== 'cancelled'); } catch (e) { /* */ }
  view.innerHTML = `<div class="hint" style="margin-top:0">${t('change_hint')}</div>
    <div class="chips" id="cd" style="margin:10px 0">${days.map((d) => `<div class="chip ${d === c.date ? 'on' : ''}" data-d="${d}">${dayLabel(d).md}<small>${dayLabel(d).wd}</small></div>`).join('')}</div>
    <div id="ct">${(c.trip ? rows.filter((r) => r.id === c.trip) : rows).map((r) => `<div class="card trip ${c.trip === r.id ? '' : ''}" data-id="${r.id}" style="${c.trip === r.id ? 'outline:2px solid var(--teal)' : ''}">
      <div class="time">${hm(r.depart)}</div><div class="mid"><span class="tag" style="background:${r.color}">${esc(nm(r, 'carrier'))}</span></div>
      <div class="price">${money(r.price)}<small>${r.price - k.ticket_price ? (r.price > k.ticket_price ? '+' : '') + (r.price - k.ticket_price) : '±0'}</small></div></div>`).join('') ||
      `<div class="empty">${t('no_trips')}</div>`}</div><div id="cm"></div>`;
  $('#cd').onclick = (e) => { const ch = e.target.closest('.chip'); if (ch) { c.date = ch.dataset.d; c.trip = null; viewChange(id); } };
  $('#ct').onclick = (e) => { const tr = e.target.closest('.trip'); if (tr) { c.trip = c.trip ? null : +tr.dataset.id; c.seat = null; viewChange(id); } };
  if (c.trip) {
    const tr = await api('GET', '/api/trips/' + c.trip);
    const box = $('#cm');
    box.appendChild(seatMap(tr, c.seat ? [c.seat] : [], (no) => { c.seat = no; viewChange(id); }));
    const b = document.createElement('button'); b.className = 'btn'; b.disabled = !c.seat; b.textContent = `${t('change')} ${c.seat || ''}`;
    b.onclick = async () => { try { const r = await api('POST', `/api/tickets/${id}/change`, { trip_id: c.trip, seat: c.seat });
      S.chg = null; toast(t('t_changed')); go('#/ticket/' + r.ticket); } catch (e) { toast(errText(e)); viewChange(id); } };
    box.appendChild(b);
  }
}

// ---------------------------------------------------------------- 通知
const NICON = { paid: '💳', refunded: '↩️', changed: '🔁', delayed: '⏰', cancelled: '🚫', platform: '📍', reminder: '🔔' };
async function viewNotes() {
  setTitle(t('notes'));
  if (needLogin()) return;
  const r = await api('GET', '/api/notifications');
  view.innerHTML = (r.unread ? `<button class="btn sm ghost" id="mr" style="float:right">${t('mark_read')}</button><div style="clear:both;height:6px"></div>` : '') +
    (r.items.length ? `<div class="card">${r.items.map((n) => { const p = Object.assign({}, n.params);
      if (p.depart) p.depart = `${dayLabel(p.depart).md} ${hm(p.depart)}`;
      return `<div class="note ${n.read ? '' : 'unread'}"><div class="dot">${NICON[n.kind] || '•'}</div><div><b>${esc(t('n_' + n.kind, p))}</b>
        <small>${n.created.replace('T', ' ').slice(0, 16)}</small></div></div>`; }).join('')}</div>` : `<div class="empty"><div class="big">🔔</div>${t('no_notes')}</div>`);
  if ($('#mr')) $('#mr').onclick = async () => { await api('POST', '/api/notifications/read'); refreshBadge(); viewNotes(); };
}
async function refreshBadge() {
  const b = $('#badge');
  if (!S.token) { b.style.display = 'none'; return; }
  try { const r = await api('GET', '/api/notifications'); b.textContent = r.unread; b.style.display = r.unread ? 'block' : 'none'; } catch (e) { b.style.display = 'none'; }
}

// ---------------------------------------------------------------- 會員
function viewLogin(next) {
  setTitle(t('login'), true);
  view.innerHTML = `<div class="hero"><h2>${t('login')}</h2><p>${t('tagline')}</p></div><div class="card">
    <label style="margin-top:0">${t('phone')}</label><input id="ph" inputmode="tel" placeholder="0912345678" maxlength="10">
    <label>${t('password')}</label><input id="pw" type="password">
    <button class="btn" id="lg">${t('login')}</button><p style="text-align:center"><a href="#/register">${t('no_account')}</a></p></div>`;
  $('#lg').onclick = async () => {
    try { const r = await api('POST', '/api/login', { phone: $('#ph').value, password: $('#pw').value }); signedIn(r); go(next || '#/search'); }
    catch (e) { toast(errText(e)); }
  };
}
function viewRegister() {
  setTitle(t('register'), true);
  view.innerHTML = `<div class="card"><label style="margin-top:0">${t('name')}</label><input id="nm" maxlength="30">
    <label>${t('phone')}</label><div class="row"><input id="ph" inputmode="tel" placeholder="0912345678" maxlength="10">
      <button class="btn sm ghost" id="sc" style="flex:0 0 auto">${t('send_code')}</button></div>
    <label>${t('code')}</label><input id="cd" inputmode="numeric" maxlength="6">
    <label>${t('email')}</label><input id="em" type="email">
    <label>${t('password')}</label><input id="pw" type="password" placeholder="${t('pw_rule')}">
    <button class="btn" id="rg">${t('register')}</button><p style="text-align:center"><a href="#/login">${t('have_account')}</a></p></div>`;
  $('#sc').onclick = async () => {
    try { const r = await api('POST', '/api/sms', { phone: $('#ph').value }); if (r.demo_code) toast(t('sms_demo', { c: r.demo_code }), 'sms'); }
    catch (e) { toast(errText(e)); }
  };
  $('#rg').onclick = async () => {
    try { const r = await api('POST', '/api/register', { name: $('#nm').value, phone: $('#ph').value, code: $('#cd').value, email: $('#em').value,
                                                          password: $('#pw').value }); signedIn(r); go('#/search'); }
    catch (e) { toast(errText(e)); }
  };
}
function signedIn(r) {
  S.token = r.token; S.me = r.member; store.set('token', r.token);
  if (r.member.lang && r.member.lang !== S.lang) setLang(r.member.lang, false);
  toast(t('welcome', { n: r.member.name })); refreshBadge();
}
async function viewMe() {
  setTitle(t('tab_me'));
  if (!S.token) return viewLogin('#/me');
  let me;
  try { me = S.me = await api('GET', '/api/me'); } catch (e) { return viewLogin('#/me'); }
  view.innerHTML = `<div class="hero"><h2>${t('welcome', { n: esc(me.name) })}</h2><p>${me.phone}・${esc(me.email || '')}</p></div>
    <div class="card"><b>${t('profile')}</b><label>${t('name')}</label><input id="nm" value="${esc(me.name)}">
      <label>${t('email')}</label><input id="em" value="${esc(me.email || '')}"><button class="btn sm" id="sv" style="margin-top:10px">${t('save')}</button></div>
    <div class="card"><b>${t('passengers')}</b>${me.passengers.map((p) => `<div class="line"><span>${esc(p.name)}</span>
      <button class="btn sm danger" data-del="${p.id}">${t('remove')}</button></div>`).join('')}
      <div class="row" style="margin-top:8px"><input id="np" placeholder="${t('name')}"><button class="btn sm" id="ap" style="flex:0 0 auto">${t('add')}</button></div></div>
    <div class="card menu"><a href="#/cart"><span>🛒 ${t('cart')}</span><span>›</span></a><a href="#/orders"><span>🧾 ${t('orders')}</span><span>›</span></a>
      <a href="#/feedback"><span>💬 ${t('feedback')}</span><span>›</span></a><a href="/operator" target="_blank"><span>🏢 ${t('operator')}</span><span>›</span></a></div>
    <button class="btn danger" id="lo">${t('logout')}</button>`;
  $('#sv').onclick = async () => { try { await api('PATCH', '/api/me', { name: $('#nm').value, email: $('#em').value }); toast(t('saved')); viewMe(); } catch (e) { toast(errText(e)); } };
  $('#ap').onclick = async () => { try { await api('POST', '/api/passengers', { name: $('#np').value }); viewMe(); } catch (e) { toast(errText(e)); } };
  view.onclick = async (e) => { const b = e.target.closest('[data-del]'); if (b) { await api('DELETE', '/api/passengers/' + b.dataset.del); viewMe(); } };
  $('#lo').onclick = async () => { await api('POST', '/api/logout').catch(() => {}); S.token = null; S.me = null; store.set('token', null); refreshBadge(); viewMe(); };
}
async function viewOrders() {
  setTitle(t('orders'), true);
  if (needLogin()) return;
  const os = await api('GET', '/api/orders');
  view.innerHTML = os.length ? `<div class="card">${os.map((o) => `<div class="line" ${['pending', 'failed', 'awaiting_cvs'].includes(o.status) ? `onclick="go('#/pay/${o.id}')" style="cursor:pointer"` : ''}>
      <span><b>${o.id}</b><br><small class="muted">${o.created.replace('T', ' ').slice(0, 16)}</small></span>
      <span style="text-align:right">${money(o.amount)}<br><span class="tag ${o.status === 'paid' ? 'ok' : o.status === 'cancelled' ? 'gray' : 'warn'}">${t('o_' + o.status)}</span></span></div>`).join('')}</div>`
    : `<div class="empty">—</div>`;
}
async function viewFeedback() {
  setTitle(t('feedback'), true);
  if (needLogin()) return;
  const list = await api('GET', '/api/feedback');
  view.innerHTML = `<div class="card"><label style="margin-top:0">${t('fb_cat')}</label><select class="f" id="cat">
      ${['ticket', 'refund', 'app', 'service', 'other'].map((c) => `<option value="${c}">${t('cat_' + c)}</option>`).join('')}</select>
    <label>${t('fb_content')}</label><textarea id="ct" rows="5"></textarea><button class="btn" id="sb">${t('submit')}</button></div>
    ${list.map((f) => `<div class="card"><span class="tag ok">${t('cat_' + f.category)}</span> <small class="muted">${f.created.replace('T', ' ').slice(0, 16)}</small><p style="margin:6px 0 0">${esc(f.content)}</p></div>`).join('')}`;
  $('#sb').onclick = async () => { try { await api('POST', '/api/feedback', { category: $('#cat').value, content: $('#ct').value }); toast(t('fb_sent')); viewFeedback(); }
    catch (e) { toast(errText(e)); } };
}

// ---------------------------------------------------------------- 路由與語言
function setLang(l, save = true) {
  S.lang = l; store.set('lang', l); $('#lang').value = l;
  document.documentElement.lang = { zh: 'zh-Hant', en: 'en', ja: 'ja' }[l];
  document.querySelectorAll('[data-t]').forEach((el) => (el.textContent = t(el.dataset.t)));
  if (save && S.token) api('PATCH', '/api/me', { lang: l }).catch(() => {});
}
async function route() {
  clearTimers(); view.onclick = null; view.scrollTop = 0;
  const [path, qs] = location.hash.slice(1).split('?');
  const p = (path || '/search').split('/').filter(Boolean);
  const tab = { search: 'search', results: 'search', trip: 'search', cart: 'search', pay: 'search', tickets: 'tickets', ticket: 'tickets',
                change: 'tickets', notes: 'notes', me: 'me', login: 'me', register: 'me', orders: 'me', feedback: 'me' }[p[0]] || 'search';
  document.querySelectorAll('.tabs a').forEach((a) => a.classList.toggle('on', a.dataset.tab === tab));
  const next = new URLSearchParams(qs || '').get('next');
  try {
    switch (p[0]) {
      case 'results': return await viewResults();
      case 'trip': return await viewTrip(p[1]);
      case 'cart': return await viewCart();
      case 'pay': return await viewPay(p[1]);
      case 'tickets': return await viewTickets();
      case 'ticket': return await viewTicket(decodeURIComponent(p[1]));
      case 'change': return await viewChange(decodeURIComponent(p[1]));
      case 'notes': return await viewNotes();
      case 'me': return await viewMe();
      case 'login': return viewLogin(next);
      case 'register': return viewRegister();
      case 'orders': return await viewOrders();
      case 'feedback': return await viewFeedback();
      default: return viewSearch();
    }
  } catch (e) { if (e.code === 'login_required') return viewLogin(location.hash); view.innerHTML = `<div class="empty">${esc(errText(e))}</div>`; }
}
(async function init() {
  $('#lang').onchange = (e) => { setLang(e.target.value); route(); };
  $('#back').onclick = () => history.back();
  setLang(S.lang, false);
  try { S.meta = await api('GET', '/api/meta'); } catch (e) { view.innerHTML = `<div class="empty">${t('e_network')}</div>`; return; }
  S.q = store.get('q', null);
  if (!S.q || S.q.date < S.meta.now.slice(0, 10)) S.q = { origin: 'TPE', dest: 'TXG', date: S.meta.now.slice(0, 10), sort: 'time', carriers: [] };
  window.addEventListener('hashchange', route);
  route(); refreshBadge(); setInterval(refreshBadge, 20000);
})();
