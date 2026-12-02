// 執行：node tests/test_model.js
const assert = require('assert'); const M = require('../js/model.js');
const close = (a, b, tol = 1e-6) => assert.ok(Math.abs(a - b) <= tol * Math.max(1, Math.abs(b)), `${a} != ${b}`);
const base = { flowLpm: 1000, recovery: 1, uptime: 1, purifyKwh: 0, fcEff: 0.5, gridEF: 0.466, grey: 11 };
let r = M.recovery(base);
close(r.kgRaw, 1000 / 1000 * 0.0899 * 525600);                 // 1,000 L/min 全年 = 47,251 kg
close(r.reuseCO2, r.kg * 11);
close(r.fcKwh, r.kg * 33.3 * 0.5); close(r.powerCO2, r.fcKwh * 0.466);
r = M.recovery({ ...base, recovery: 0.8, purifyKwh: 2 });
close(r.reuseCO2, r.kg * 11 - r.kg * 2 * 0.466);
close(M.electrolysisEF(0.466), 25.63); close(M.breakEvenGrid(), 0.2);
// 單調性：流量加倍，減碳量加倍
close(M.recovery({ ...base, flowLpm: 2000 }).reuseCO2, 2 * M.recovery(base).reuseCO2);
// 在預設參數下，回用製程的減碳量大於燃料電池發電
const d = M.recovery({ ...base, recovery: 0.8, uptime: 0.95, purifyKwh: 2 }); assert.ok(d.reuseCO2 > d.powerCO2);
// IPCC 資料依排放量由高到低排列
assert.deepStrictEqual(M.ENERGY.map(e => e.g), M.ENERGY.map(e => e.g).sort((a, b) => b - a));
console.log('全部測試通過');
