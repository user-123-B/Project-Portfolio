/* 各分頁：能源比較、生質氫氣原理、餘氫回收試算 */
const $ = id => document.getElementById(id);
const fmt = (v, d = 0) => Number(v).toLocaleString('zh-TW', { maximumFractionDigits: d, minimumFractionDigits: d });

/* ---------- 能源比較（原報告內容 + IPCC 數據） ---------- */
const REPORT = {
  bio: { pros: ['可再生：有機材料可持續取得', '廢物利用：農業廢棄物、城市垃圾可轉為能源'], cons: ['大規模生產可能與糧食爭地', '燃燒時可能產生煙霧與污染物'] },
  geo: { pros: ['供電穩定，不受天氣影響', '發電過程碳排放低'], cons: ['資源集中在特定地區', '鑽探與建廠初期成本高'] },
  ocean: { pros: ['潮汐可預測，電力穩定', '發電過程幾乎無污染'], cons: ['建設成本高且需特定地形', '可能影響海洋生態'] },
  pv: { pros: ['可再生', '技術進步，成本逐年下降'], cons: ['間歇性，受天氣與日照影響', '需要儲能系統平衡供電'] },
  wind: { pros: ['可再生且不產生污染', '建置後運轉維護成本低'], cons: ['間歇性，依賴風速', '噪音與視覺影響'] },
  coal: { pros: ['技術成熟、基礎設施完善', '能量密度高，便於儲運'], cons: ['燃燒排放大量二氧化碳與污染物', '資源有限、價格與地緣政治風險'] },
  gas: { pros: ['技術成熟、可調度', '能量密度高'], cons: ['仍為化石燃料，排放約為燃煤六成', '資源有限、依賴進口'] },
  nuc: { pros: ['能量密度極高，可穩定供電', '運轉時幾乎不排放二氧化碳'], cons: ['核廢料處理困難', '事故與輻射風險'] } };
function initCompare() {
  const rows = Model.ENERGY.map(e => ({ name: e.name, v: e.g, min: e.min, max: e.max, color: { 非再生: '#9aa5b1', 生質: '#b45309', 再生: '#0f766e' }[e.cat], id: e.id }));
  Charts.hbar($('c-chart'), rows, { unit: 'g CO2e/kWh（IPCC 中位數，線段為最小–最大）', left: 150, w: 700, refs: [{ v: Model.K.GRID_EF_ALL * 1000, label: '台電 114 年 467' }] });
  const show = id => { const e = Model.ENERGY.find(x => x.id === id), r = REPORT[id];
    $('c-detail').innerHTML = `<h3 style="margin-top:0">${e.name}<span class="pill" style="margin-left:8px">${e.cat}</span></h3>
      <div class="kv"><b>生命週期排放</b><span>${e.g} g CO2e/kWh（範圍 ${e.min}–${e.max}）</span><b>相對燃煤</b><span>${(e.g / 820 * 100).toFixed(1)}%</span></div>
      <div class="pc"><div><b>優點（原報告）</b><ul>${r.pros.map(x => `<li>${x}</li>`).join('')}</ul></div><div><b>缺點（原報告）</b><ul>${r.cons.map(x => `<li>${x}</li>`).join('')}</ul></div></div>`; };
  $('c-pick').innerHTML = Model.ENERGY.map(e => `<button class="btn" data-id="${e.id}">${e.name}</button>`).join('');
  $('c-pick').onclick = ev => ev.target.dataset.id && show(ev.target.dataset.id); show('pv');
  const drawH2 = () => {
    const g = +$('h-grid').value; $('h-grid-o').textContent = g.toFixed(3);
    const rows2 = Model.H2PATH.map(p => p.calc ? { name: p.name, v: Model.electrolysisEF(g), label: Model.electrolysisEF(g).toFixed(1), color: '#1d64c8' }
      : { name: p.name, v: (p.lo + p.hi) / 2, min: p.lo, max: p.hi, label: p.lo === p.hi ? '0' : `${p.lo}–${p.hi}`, color: p.lo ? '#9aa5b1' : '#0f766e' });
    Charts.hbar($('h-chart'), rows2, { unit: 'kg CO2e / kg H2', left: 150, w: 560, max: 44 });
    $('h-note').innerHTML = `以台灣電網電解製氫（耗電 ${Model.K.ELECTROLYSIS_KWH} kWh/kg）時，排放為 <b>${Model.electrolysisEF(g).toFixed(1)}</b> kg CO2e/kg，`
      + (Model.electrolysisEF(g) > Model.K.GREY_H2 ? '<b class="alarm">高於灰氫</b>。' : '已低於灰氫。')
      + `電力排碳係數需低於 <b>${Model.breakEvenGrid().toFixed(2)}</b> kg/kWh，電解氫才比灰氫低碳。這也呼應原報告「再生能源電解太耗能」的結論：氫氣是否低碳，取決於電力來源。`; };
  $('h-grid').oninput = drawH2; drawH2();
}

/* ---------- 生質氫氣原理（原報告：厭氧消化四階段、熱化學轉化） ---------- */
const STAGES = [
  ['水解', '微生物分泌酵素，把碳水化合物、蛋白質、脂質等大分子有機物分解為糖、胺基酸等小分子。', '有機廢棄物 → 小分子'],
  ['酸化', '酸化菌把小分子轉化為揮發性脂肪酸，同時產生氫氣與二氧化碳。', 'C6H12O6 + 2H2O → 2CH3COOH + 2CO2 + 4H2'],
  ['產氫', '在無氧環境下，特定產氫菌（如梭菌屬）持續產生氫氣，這是暗醱酵產氫的主要階段。', '控制 pH 約 5.5、短停留時間以利產氫'],
  ['產甲烷', '產甲烷菌會把氫氣和二氧化碳轉為甲烷。生質氫氣製程通常以低 pH、熱處理菌種或縮短停留時間來抑制此階段，提高氫氣產量。', '4H2 + CO2 → CH4 + 2H2O（需抑制）'] ];
function initBio() {
  const svg = $('b-svg'); const X = [80, 250, 420, 590], col = ['#a7f3d0', '#fde68a', '#bfdbfe', '#e5e7eb'];
  svg.setAttribute('viewBox', '0 0 680 170');
  svg.innerHTML = '<defs><marker id="ba" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0L10,5L0,10z" fill="#52606d"/></marker></defs>' +
    STAGES.map((s, i) => `<g data-i="${i}" style="cursor:pointer"><rect x="${X[i] - 70}" y="40" width="140" height="60" rx="6" fill="${col[i]}" stroke="#52606d" ${i === 3 ? 'stroke-dasharray="5 3"' : ''}/>
      <text x="${X[i]}" y="66" text-anchor="middle" font-size="15" font-weight="700">${i + 1}. ${s[0]}</text>
      <text x="${X[i]}" y="88" text-anchor="middle" font-size="11.5" fill="#52606d">${['有機物 → 小分子', '→ 脂肪酸 + H2', '產氫菌產生 H2', 'H2 → CH4（抑制）'][i]}</text></g>` +
      (i < 3 ? `<line x1="${X[i] + 72}" y1="70" x2="${X[i + 1] - 74}" y2="70" stroke="#52606d" stroke-width="1.5" marker-end="url(#ba)"/>` : '')).join('') +
    `<text x="420" y="130" text-anchor="middle" font-size="12.5" fill="#0f766e" font-weight="700">↓ 收集氫氣：在第 3 階段取出，避免進入第 4 階段</text>
     <text x="20" y="22" font-size="12.5" fill="#52606d">厭氧消化（暗醱酵）流程，點選各階段查看說明</text>`;
  const show = i => { svg.querySelectorAll('g[data-i] rect').forEach((r, k) => r.setAttribute('stroke-width', k === i ? 3 : 1));
    $('b-detail').innerHTML = `<h3 style="margin-top:0">${i + 1}. ${STAGES[i][0]}</h3><p>${STAGES[i][1]}</p><p class="mono">${STAGES[i][2]}</p>`; };
  svg.onclick = e => { const g = e.target.closest('g[data-i]'); if (g) show(+g.dataset.i); }; show(2);
}

/* ---------- 餘氫回收試算 ---------- */
function initCalc() {
  const F = [['flow', '餘氫流量', 100, 300000, 280000, 'L/min'], ['rec', '回收率', 50, 98, 80, '%'], ['up', '年運轉率', 50, 100, 95, '%'],
             ['pk', '純化耗電（假設）', 0, 10, 2, 'kWh/kg'], ['fc', '燃料電池效率（假設）', 30, 65, 50, '%'], ['ef', '電力排碳係數', 0, 0.8, 0.466, 'kg/kWh']];
  $('r-form').innerHTML = F.map(([id, n, a, b, v, u]) => `<div class="field"><label for="r-${id}">${n}</label>
    <input type="range" id="r-${id}" min="${a}" max="${b}" step="${id === 'ef' ? 0.001 : id === 'pk' ? 0.1 : 1}" value="${v}"><output id="r-${id}-o"></output></div>`).join('');
  const calc = () => {
    const g = id => +$('r-' + id).value;
    F.forEach(([id, , , , , u]) => ($('r-' + id + '-o').textContent = `${fmt(g(id), id === 'ef' ? 3 : id === 'pk' ? 1 : 0)} ${u}`));
    const r = Model.recovery({ flowLpm: g('flow'), recovery: g('rec') / 100, uptime: g('up') / 100, purifyKwh: g('pk'), fcEff: g('fc') / 100, gridEF: g('ef'), grey: Model.K.GREY_H2 });
    $('r-kpi').innerHTML = `<div><span>每年產生餘氫（公噸）</span><b>${fmt(r.kgRaw / 1000, 0)}</b></div><div><span>可回收氫氣（公噸）</span><b>${fmt(r.kg / 1000, 0)}</b></div>
      <div><span>回用製程 淨減碳（公噸）</span><b style="color:var(--pri)">${fmt(r.reuseCO2 / 1000, 0)}</b></div><div><span>燃料電池 淨減碳（公噸）</span><b>${fmt(r.powerCO2 / 1000, 0)}</b></div>`;
    Charts.hbar($('r-chart'), [
      { name: '焚燒處理（現況）', v: 0, label: '0', color: '#9aa5b1' },
      { name: '純化後回用製程', v: Math.max(0, r.reuseCO2 / 1000), label: fmt(r.reuseCO2 / 1000), color: '#0f766e' },
      { name: '燃料電池發電', v: Math.max(0, r.powerCO2 / 1000), label: fmt(r.powerCO2 / 1000), color: '#1d64c8' }], { unit: '每年淨減碳（公噸 CO2e）', left: 130, w: 560 });
    const ratio = r.reuseCO2 / Math.max(1, r.powerCO2);
    $('r-explain').innerHTML = `<table class="t"><tr><th>項目</th><th>回用製程</th><th>燃料電池發電</th></tr>
      <tr><td>減碳來源</td><td>少購買 ${fmt(r.kg / 1000)} 公噸灰氫 × ${Model.K.GREY_H2} kg CO2e/kg</td><td>發電 ${fmt(r.fcKwh / 1e6, 1)} GWh × 電力排碳係數</td></tr>
      <tr><td>毛減碳（公噸）</td><td>${fmt(r.reuseCO2 / 1000 + r.purifyCO2 / 1000)}</td><td>${fmt(r.powerCO2 / 1000 + r.purifyCO2 / 1000)}</td></tr>
      <tr><td>扣除純化用電排放（公噸）</td><td>−${fmt(r.purifyCO2 / 1000)}</td><td>−${fmt(r.purifyCO2 / 1000)}</td></tr>
      <tr><td><b>淨減碳（公噸）</b></td><td><b>${fmt(r.reuseCO2 / 1000)}</b></td><td><b>${fmt(r.powerCO2 / 1000)}</b></td></tr></table>
      <p>在目前參數下，回用製程的減碳量約為發電的 <b>${ratio.toFixed(2)}</b> 倍：每公斤氫回用可避免 ${Model.K.GREY_H2} kg CO2e，
      拿去發電只能產生 ${fmt(Model.K.H2_LHV * g('fc') / 100, 1)} 度電、避免 ${fmt(Model.K.H2_LHV * g('fc') / 100 * g('ef'), 2)} kg CO2e。
      這與經濟部「再利用優於燃燒發電」的說法一致。若電網排碳係數提高，或燃料電池效率提升，兩者差距會縮小，可拉動滑桿觀察。</p>`;
  };
  $('r-form').oninput = calc;
  document.querySelectorAll('[data-preset]').forEach(b => (b.onclick = () => { $('r-flow').value = b.dataset.preset; calc(); }));
  calc();
}
