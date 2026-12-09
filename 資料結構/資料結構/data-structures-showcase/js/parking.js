/* 停車場計費：雜湊表（車牌索引）+ 最小堆積（最近空位）+ 佇列（入口排隊） */
const Parking = (() => {
  const N = 20, $ = id => document.getElementById(id);
  const S = { table: null, members: null, heap: null, queue: null, spots: [], clock: 8 * 60, flow: null, failNext: false, logs: [], hit: null };
  const hhmm = m => `第${Math.floor(m / 1440) + 1}天 ${String(Math.floor(m / 60) % 24).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`;
  const L = 'ABCDEFGHJKLMNPQRSTUVWXYZ';
  const randPlate = () => Array.from({ length: 3 }, () => L[Math.floor(Math.random() * L.length)]).join('') + '-' + String(1000 + Math.floor(Math.random() * 9000));
  const log = s => { S.logs.unshift(`[${hhmm(S.clock)}] ${s}`); S.logs.length = Math.min(S.logs.length, 60); };

  const FLOW = { w: 470, h: 760, nodes: [
    { id: 'p0', type: 'term', x: 200, y: 26, w: 120, h: 32, text: '車輛進入' },
    { id: 'p1', x: 200, y: 88, w: 230, h: 46, text: '系統偵測紀錄\n（堆積取空位、雜湊寫入）' },
    { id: 'p2', x: 200, y: 154, w: 120, h: 34, text: '車輛離場' },
    { id: 'p3', x: 200, y: 212, w: 140, h: 34, text: '車輛再次偵測' },
    { id: 'p4', type: 'dia', x: 200, y: 290, w: 190, h: 72, text: '車牌比對\n（雜湊查詢 O(1)）' },
    { id: 'p5', x: 82, y: 380, w: 130, h: 40, text: '人工處理例外狀況' },
    { id: 'p6', x: 330, y: 380, w: 120, h: 40, text: '計算停車費' },
    { id: 'p7', x: 200, y: 452, w: 140, h: 36, text: '顯示應付金額' },
    { id: 'p8', type: 'dia', x: 200, y: 530, w: 150, h: 62, text: '付款方式' },
    { id: 'p9a', x: 72, y: 620, w: 110, h: 36, text: '人工收費（現金）' },
    { id: 'p9b', x: 200, y: 620, w: 110, h: 36, text: '讀卡機（電子支付）' },
    { id: 'p9c', x: 330, y: 620, w: 110, h: 36, text: '月費（月租車）' },
    { id: 'p10', type: 'term', x: 200, y: 712, w: 250, h: 40, text: '付款結束：開柵欄、釋放車位' } ],
    edges: [
      { from: 'p0', to: 'p1' }, { from: 'p1', to: 'p2' }, { from: 'p2', to: 'p3' }, { from: 'p3', to: 'p4' },
      { from: 'p4.l', to: 'p5.t', via: [[82, 290]], label: '否', lx: 92, ly: 280 },
      { from: 'p4.r', to: 'p6.t', via: [[330, 290]], label: '是', lx: 318, ly: 280 },
      { from: 'p5.b', to: 'p7.l', via: [[82, 452]] }, { from: 'p6.b', to: 'p7.r', via: [[330, 452]] },
      { from: 'p7', to: 'p8' },
      { from: 'p8.l', to: 'p9a.t', via: [[72, 530]], label: '現金', lx: 100, ly: 520 },
      { from: 'p8.b', to: 'p9b.t', label: '電子支付', lx: 240, ly: 578 },
      { from: 'p8.r', to: 'p9c.t', via: [[330, 530]], label: '月租', lx: 300, ly: 520 },
      { from: 'p9a.b', to: 'p10.l', via: [[72, 712]] }, { from: 'p9b', to: 'p10' }, { from: 'p9c.b', to: 'p10.r', via: [[330, 712]] } ] };

  function reset() {
    S.table = new DS.HashTable(11); S.members = new DS.HashTable(7); S.heap = new DS.MinHeap(); S.queue = new DS.Queue(4);
    S.spots = new Array(N).fill(null); for (let i = 0; i < N; i++) S.heap.push(i);
    S.clock = 8 * 60; S.logs = []; S.hit = null; S.flow.reset();
    ['TPE-8888', 'KHH-1688'].forEach(p => S.members.set(p, true));
    log('系統啟動：20 個車位，月租車 TPE-8888、KHH-1688');
    for (let k = 0; k < 9; k++) { S.clock += Math.floor(Math.random() * 25); enter(randPlate(), true); }
  }
  function enter(plate, quiet) {
    plate = plate.toUpperCase();
    if (S.table.has(plate)) { log(`${plate} 已在場內，拒絕重複入場`); return; }
    if (!quiet) { S.flow.reset(); S.flow.go('p0'); }
    if (S.heap.size === 0) { S.queue.enqueue(plate); log(`車位已滿，${plate} 進入入口佇列（第 ${S.queue.size} 位）`); render(); return; }
    const spot = S.heap.pop();                                            // O(log n) 取得最近的空位
    const member = S.members.has(plate);
    S.spots[spot] = plate; S.table.set(plate, { spot, inTime: S.clock, member }); // O(1) 寫入索引
    if (!quiet) { S.flow.go('p1'); S.flash = spot; }
    log(`${plate} 入場 → 堆積取出最近空位 ${spot + 1} 號${member ? '（月租）' : ''}`);
    if (!quiet) render();
  }
  function exit(plate, pay) {
    S.flow.reset(); ['p0', 'p1', 'p2', 'p3', 'p4'].forEach(s => S.flow.go(s));
    let rec = S.table.get(plate), probes = S.table.probes, seen = plate;
    if (S.failNext) {                                                     // 模擬辨識失敗：讀到錯誤車牌，查無資料
      seen = plate.slice(0, 4) + '????'; S.failNext = false; $('p-fail').checked = false;
      S.flow.go('p5'); log(`出口辨識為「${seen}」查無入場紀錄 → 人工核對監視影像，改以 ${plate} 查詢`);
    } else S.flow.go('p6');
    S.hit = { plate, bucket: S.table.indexOf(plate), probes };
    const mins = S.clock - rec.inTime, fee = DS.parkingFee(mins, rec.member);
    S.flow.go('p7'); S.flow.go('p8');
    const method = rec.member ? 'p9c' : pay === 'cash' ? 'p9a' : 'p9b'; S.flow.go(method); S.flow.go('p10');
    S.table.delete(plate); S.spots[rec.spot] = null; S.heap.push(rec.spot);  // 釋放車位、刪除索引
    log(`${plate} 離場：停 ${Math.floor(mins / 60)} 小時 ${mins % 60} 分，${rec.member ? '月租免付' : `應付 ${fee} 元（${pay === 'cash' ? '現金' : '電子支付'}）`}；雜湊桶 ${S.hit.bucket}、比對 ${probes} 次`);
    $('p-fee').innerHTML = `<b>${plate}</b>　入場 ${hhmm(rec.inTime)}　停車 ${Math.floor(mins / 60)} 時 ${mins % 60} 分　<b style="color:var(--red)">${rec.member ? '月租 0' : fee} 元</b>`;
    if (S.queue.size) { const nx = S.queue.dequeue(); log(`入口佇列 dequeue：${nx}`); enter(nx, true); }
    render();
  }
  function render() {
    $('p-clock').textContent = hhmm(S.clock);
    $('p-lot').innerHTML = S.spots.map((p, i) => { const r = p && S.table.get(p);
      return `<div class="spot${p ? ' busy' : ''}${r && r.member ? ' mem' : ''}${S.flash === i ? ' flash' : ''}" data-p="${p || ''}">
        <span class="no">${i + 1}</span>${p ? `<span class="pl">${p}</span>${Math.floor((S.clock - r.inTime) / 60)}h${(S.clock - r.inTime) % 60}m` : ''}</div>`; }).join('');
    S.flash = null;
    $('p-heap').innerHTML = S.heap.toArray().map(i => `<span>${i + 1}</span>`).join('') || '<span class="mute">（空）車位已滿</span>';
    $('p-queue').textContent = S.queue.toArray().join(' ← ') || '（無）';
    const hit = S.hit;
    $('p-hash').innerHTML = `<div class="mute">桶數 ${S.table.b.length}，資料 ${S.table.count} 筆，負載因子 ${S.table.loadFactor.toFixed(2)}（> 0.75 自動擴充）</div>` +
      '<div class="bks">' + S.table.b.map((bk, i) => `<div class="bk${hit && hit.bucket === i ? ' hit' : ''}"><span class="i">${i}</span>${bk.map(([k, v]) =>
        `<span class="e">${k}→${v.spot + 1}</span>`).join('→') || '<span class="mute">·</span>'}${hit && hit.bucket === i ? `<span class="mute">← ${hit.plate} 比對 ${hit.probes} 次後刪除</span>` : ''}</div>`).join('');
    $('p-log').innerHTML = S.logs.map(s => `<div>${s}</div>`).join('');
    $('p-free').textContent = S.heap.size;
  }
  function bench() {
    const out = $('p-bench'); out.innerHTML = '<span class="mute">測試中…</span>';
    setTimeout(() => {
      const rows = [];
      for (const n of [1000, 10000, 100000]) {
        const plates = Array.from({ length: n }, (_, i) => 'P' + (i * 7919 % 1000003)), arr = plates.map(p => ({ plate: p }));
        const ht = new DS.HashTable(11); plates.forEach((p, i) => ht.set(p, i));
        const qs = Array.from({ length: 2000 }, () => plates[Math.floor(Math.random() * n)]);
        let cmp = 0, t0 = performance.now();
        for (const q of qs) { for (let i = 0; i < arr.length; i++) { cmp++; if (arr[i].plate === q) break; } }
        const tLin = performance.now() - t0; let pr = 0; t0 = performance.now();
        for (const q of qs) { ht.get(q); pr += ht.probes; }
        const tHash = performance.now() - t0;
        rows.push(`<tr><td class="n">${n.toLocaleString()}</td><td class="n">${(cmp / qs.length).toFixed(0)}</td><td class="n">${(tLin / qs.length * 1000).toFixed(2)}</td>
          <td class="n">${(pr / qs.length).toFixed(2)}</td><td class="n">${(tHash / qs.length * 1000).toFixed(2)}</td></tr>`);
      }
      out.innerHTML = `<table class="t"><tr><th class="n">車輛數 n</th><th class="n">循序搜尋 平均比對</th><th class="n">μs／次</th>
        <th class="n">雜湊表 平均比對</th><th class="n">μs／次</th></tr>${rows.join('')}</table>
        <p class="mute">每種規模隨機查詢 2,000 次。循序搜尋的比對次數約為 n/2，隨 n 線性成長；雜湊表維持約 1 次，與 n 無關。時間受瀏覽器 JIT 影響，以比對次數為準。</p>`;
    }, 30);
  }
  function init() {
    S.flow = Flow.draw($('p-flow'), FLOW); reset(); render();
    $('p-in').onclick = () => { const v = $('p-plate').value.trim(); enter(v || randPlate()); $('p-plate').value = ''; };
    $('p-rand').onclick = () => enter(randPlate());
    $('p-lot').onclick = e => { const s = e.target.closest('.spot'); if (s && s.dataset.p) exit(s.dataset.p, $('p-pay').value); };
    document.querySelectorAll('[data-adv]').forEach(b => (b.onclick = () => { S.clock += +b.dataset.adv; log(`時間快轉 ${b.textContent}`); render(); }));
    $('p-fail').onchange = e => (S.failNext = e.target.checked);
    $('p-reset').onclick = () => { reset(); $('p-fee').textContent = '點選場內車輛即可離場計費'; render(); };
    $('p-bench-btn').onclick = bench;
  }
  return { init };
})();
