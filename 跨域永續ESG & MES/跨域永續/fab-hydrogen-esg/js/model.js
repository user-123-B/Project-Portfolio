/* 計算模型與資料：瀏覽器與 Node.js 共用 */
(function (root, f) { if (typeof module === 'object' && module.exports) module.exports = f(); else root.Model = f(); })(typeof self !== 'undefined' ? self : this, function () {
  'use strict';
  // ---- 常數（皆附出處；「假設」者可在介面調整） ----
  const K = {
    H2_DENSITY: 0.0899,      // kg/Nm³，0°C、1 atm 下氫氣密度（= 0.0899 g/L）
    H2_LHV: 33.3,            // kWh/kg，氫氣低位熱值
    GRID_EF: 0.466,          // kg CO2e/kWh，經濟部能源署 114 年度產業電力排碳係數
    GRID_EF_ALL: 0.467,      // kg CO2e/kWh，114 年度公用售電業電力排碳係數
    GREY_H2: 11,             // kg CO2e/kg H2，天然氣製氫 10–12 之中間值（IEA Global Hydrogen Review 2024）
    ELECTROLYSIS_KWH: 55,    // kWh/kg H2，鹼性／PEM 電解槽系統耗電（假設值）
    FC_EFF: 0.5,             // 燃料電池發電效率（假設值，PEM 約 40–60%）
    PURIFY_KWH: 2,           // kWh/kg H2，純化設備耗電（假設值）
  };
  // ---- 各能源生命週期排放（IPCC AR5 WG3 Annex III 中位數，g CO2e/kWh） ----
  const ENERGY = [
    { id: 'coal', name: '燃煤', cat: '非再生', g: 820, min: 740, max: 910 },
    { id: 'gas', name: '天然氣（複循環）', cat: '非再生', g: 490, min: 410, max: 650 },
    { id: 'bio', name: '生物質能（專燒）', cat: '生質', g: 230, min: 130, max: 420 },
    { id: 'pv', name: '太陽光電（地面型）', cat: '再生', g: 48, min: 18, max: 180 },
    { id: 'geo', name: '地熱', cat: '再生', g: 38, min: 6, max: 79 },
    { id: 'ocean', name: '海洋能（潮汐、波浪）', cat: '再生', g: 17, min: 5.6, max: 28 },
    { id: 'nuc', name: '核能', cat: '非再生', g: 12, min: 3.7, max: 110 },
    { id: 'wind', name: '陸域風力', cat: '再生', g: 11, min: 7, max: 56 } ];
  // ---- 製氫途徑排放強度（kg CO2e/kg H2） ----
  const H2PATH = [
    { name: '燃煤氣化（無碳捕捉）', lo: 22, hi: 26, src: 'IEA 2024' },
    { name: '天然氣重組（灰氫）', lo: 10, hi: 12, src: 'IEA 2024' },
    { name: '台灣電網電解', calc: true, src: '本頁計算' },
    { name: '再生能源電解（綠氫）', lo: 0, hi: 0, src: 'IEA 2023，IPHE 方法' } ];

  // 電網電解製氫排放：耗電 × 電力排碳係數
  const electrolysisEF = (gridEF, kwh = K.ELECTROLYSIS_KWH) => gridEF * kwh;
  // 電網排碳係數低於多少時，電解氫才比灰氫低碳
  const breakEvenGrid = (kwh = K.ELECTROLYSIS_KWH, grey = K.GREY_H2) => grey / kwh;

  /* 餘氫回收試算
     p.flowLpm 餘氫流量（標準公升/分）、p.recovery 回收率、p.uptime 年運轉率、
     p.purifyKwh 純化耗電、p.fcEff 燃料電池效率、p.gridEF 電力排碳係數、p.grey 灰氫排放強度 */
  function recovery(p) {
    const minutes = 525600 * p.uptime;
    const kgRaw = p.flowLpm / 1000 * K.H2_DENSITY * minutes;           // 每年產生的餘氫（kg）
    const kg = kgRaw * p.recovery;                                      // 可回收量
    const purifyKwh = kg * p.purifyKwh, purifyCO2 = purifyKwh * p.gridEF;
    const reuseCO2 = kg * p.grey - purifyCO2;                           // 回用製程：少買等量灰氫
    const fcKwh = kg * K.H2_LHV * p.fcEff;
    const powerCO2 = fcKwh * p.gridEF - purifyCO2;                      // 燃料電池發電：替代電網用電
    return { kgRaw, kg, purifyKwh, purifyCO2, reuseCO2, fcKwh, powerCO2 };
  }
  return { K, ENERGY, H2PATH, electrolysisEF, breakEvenGrid, recovery };
});
