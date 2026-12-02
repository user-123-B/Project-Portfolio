/* 智慧工廠監測模擬：機台 → 資料收集器 → MES／雲端服務 → ESG 儀表板
   每個 tick 代表 1 分鐘；收集器每 5 分鐘批次上傳一次（對應運作腳本 A、B） */
const Monitor = (() => {
  const MACH = [
    { id: 'CVD-01', type: '製程機台（CVD）', kw: 85, h2: 420, col: 1 }, { id: 'CVD-02', type: '製程機台（CVD）', kw: 85, h2: 420, col: 1 },
    { id: 'MET-01', type: '量測機台', kw: 15, h2: 0, col: 1 }, { id: 'EPI-01', type: '製程機台（磊晶）', kw: 120, h2: 900, col: 2 },
    { id: 'MET-02', type: '量測機台', kw: 15, h2: 0, col: 2 } ];
  const S = { t: 8 * 60, q: { 1: [], 2: [] }, mes: 0, db: 0, kwh: 0, h2in: 0, h2rec: 0, h2burn: 0, avoided: 0,
              purity: 99.999, fault: 0, hist: { kw: [], h2: [], rec: [] }, log: [], timer: null, speed: 1, mode: 'reuse', down: {} };
  const EF = () => Model.K.GRID_EF, GREY = () => Model.K.GREY_H2, RHO = Model.K.H2_DENSITY;
  const clock = m => `${String(Math.floor(m / 60) % 24).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`;
  const log = (code, s, cls = '') => { S.log.unshift(`<div class="${cls}">[${clock(S.t)}] <b>${code}</b> ${s}</div>`); S.log.length = Math.min(S.log.length, 80); };
  const noise = (v, r) => v * (1 + (Math.random() - 0.5) * r);

  function tick() {
    S.t++; let kw = 0, h2 = 0;
    for (const m of MACH) {
      const run = !S.down[m.id], rec = { t: S.t, id: m.id, kw: run ? noise(m.kw, 0.12) : 2, h2: run ? noise(m.h2, 0.15) : 0 };
      m.last = rec; kw += rec.kw; h2 += rec.h2; S.q[m.col].push(rec);                       // B.0／A.0 機台資料進入收集器佇列
    }
    // 純化器：故障時純度下降，不合格的氫氣改送焚燒
    if (S.fault > 0) { S.fault--; S.purity = 99.95 + Math.random() * 0.02; if (!S.fault) log('A.0', '純化器恢復正常，純度回到 99.999%'); }
    else S.purity = 99.999 - Math.random() * 0.0005;
    const ok = S.purity >= 99.99, kgIn = h2 / 1000 * RHO, kgRec = kgIn * 0.8;
    S.kwh += kw / 60; S.h2in += kgIn;
    if (ok) { S.h2rec += kgRec;
      S.avoided += S.mode === 'reuse' ? kgRec * GREY() : kgRec * Model.K.H2_LHV * Model.K.FC_EFF * EF(); }
    else S.h2burn += kgIn;
    S.hist.kw.push(kw); S.hist.h2.push(h2); S.hist.rec.push(ok ? h2 * 0.8 : 0);
    for (const k in S.hist) if (S.hist[k].length > 60) S.hist[k].shift();
    if (S.t % 5 === 0) {                                                                    // 每 5 分鐘批次上傳
      const n1 = S.q[1].length, n2 = S.q[2].length; S.q[1] = []; S.q[2] = []; S.mes += n1 + n2; S.db += n1 + n2;
      log('B.1', `資料收集器1 上傳 ${n1} 筆機台用電資料到 MES`);
      log('A.1', `資料收集器2 上傳 ${n2} 筆磊晶機台與純化器資料到雲端服務 3`);
      log('A.2', `雲端服務 3 計算回收量：近 5 分鐘 ${(S.hist.rec.slice(-5).reduce((a, b) => a + b, 0) / 1000 * RHO).toFixed(2)} kg，寫入資料庫 7`);
      log('B.2', `雲端服務 1 計算範疇二排放：近 5 分鐘 ${(S.hist.kw.slice(-5).reduce((a, b) => a + b, 0) / 60 * EF()).toFixed(1)} kg CO2e，寫入資料庫 6`);
      if (S.t % 15 === 0) log('B.3', '雲端服務 2 彙整 ESG 指標；B.4 更新操作介面儀表板');
    }
    if (!ok && S.fault % 5 === 4) log('A.3', `純度 ${S.purity.toFixed(3)}% 低於 99.99%，回收氫氣改送焚燒；服務 4 發出告警，A.4 通知操作介面`, 'alarm');
    render();
  }
  function render() {
    const $ = id => document.getElementById(id), f = (v, d = 0) => v.toLocaleString('zh-TW', { maximumFractionDigits: d, minimumFractionDigits: d });
    $('m-clock').textContent = clock(S.t);
    $('m-kpi').innerHTML = `<div><span>累計用電</span><b>${f(S.kwh, 0)} kWh</b></div><div><span>範疇二排放（× ${EF()}）</span><b>${f(S.kwh * EF(), 0)} kg</b></div>
      <div><span>回收氫氣</span><b>${f(S.h2rec, 1)} kg</b></div><div><span>${S.mode === 'reuse' ? '回用製程' : '燃料電池發電'} 避免排放</span><b style="color:var(--pri)">${f(S.avoided, 0)} kg</b></div>`;
    $('m-pur').innerHTML = `純化器純度 <b class="${S.purity < 99.99 ? 'alarm' : ''}">${S.purity.toFixed(4)}%</b>　送焚燒 ${f(S.h2burn, 1)} kg　｜　收集器佇列 ${S.q[1].length} / ${S.q[2].length} 筆　MES 已接收 ${f(S.mes)} 筆`;
    $('m-tab').innerHTML = '<tr><th>機台</th><th>類型</th><th>收集器</th><th class="n">功率 kW</th><th class="n">餘氫 L/min</th><th>狀態</th></tr>' +
      MACH.map(m => `<tr><td class="mono">${m.id}</td><td>${m.type}</td><td>收集器${m.col}</td><td class="n">${m.last ? m.last.kw.toFixed(1) : '-'}</td>
        <td class="n">${m.last ? m.last.h2.toFixed(0) : '-'}</td><td>${S.down[m.id] ? '<span class="alarm">保養停機</span>' : '運轉中'}</td></tr>`).join('');
    Charts.line($('m-c1'), [{ name: '總功率 kW', color: '#1d64c8', data: S.hist.kw }], { xlabel: '最近 60 分鐘' });
    Charts.line($('m-c2'), [{ name: '餘氫流量 L/min', color: '#9aa5b1', data: S.hist.h2 }, { name: '回收量 L/min', color: '#0f766e', data: S.hist.rec }], { xlabel: '最近 60 分鐘' });
    $('m-log').innerHTML = S.log.join('');
  }
  function setSpeed(n) { clearInterval(S.timer); S.speed = n; if (n) S.timer = setInterval(() => { for (let i = 0; i < n; i++) tick(); }, 400); }
  function init() {
    const $ = id => document.getElementById(id);
    for (let i = 0; i < 30; i++) tick(); S.log = []; log('系統', '模擬開始：5 台機台、2 個資料收集器、1 台氫氣純化器');
    document.querySelectorAll('[data-speed]').forEach(b => (b.onclick = () => { setSpeed(+b.dataset.speed);
      document.querySelectorAll('[data-speed]').forEach(x => x.classList.toggle('pri', x === b)); }));
    $('m-fault').onclick = () => { S.fault = 15; log('A.0', '注入故障：純化器吸附塔飽和，純度下降', 'alarm'); };
    $('m-down').onclick = () => { S.down['EPI-01'] = !S.down['EPI-01']; log('B.0', S.down['EPI-01'] ? 'EPI-01 進入保養停機' : 'EPI-01 恢復運轉'); render(); };
    $('m-mode').onchange = e => { S.mode = e.target.value; log('設定', `回收氫氣用途改為「${e.target.selectedOptions[0].text}」`); };
    setSpeed(1);
  }
  return { init, stop: () => setSpeed(0) };
})();
