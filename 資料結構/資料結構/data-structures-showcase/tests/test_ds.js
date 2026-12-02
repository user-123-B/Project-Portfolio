// 執行：node tests/test_ds.js
const assert = require('assert');
const D = require('../js/ds.js');
let n = 0; const ok = (name, f) => { f(); n++; console.log('  ✓', name); };

ok('Queue 環狀陣列 FIFO 與自動擴充', () => {
  const q = new D.Queue(2); for (let i = 0; i < 5; i++) q.enqueue(i);
  assert.deepStrictEqual([q.dequeue(), q.dequeue()], [0, 1]); q.enqueue(5);
  assert.deepStrictEqual(q.toArray(), [2, 3, 4, 5]);
});
ok('RingLog 只保留最近 n 筆', () => { const r = new D.RingLog(3); [1, 2, 3, 4, 5].forEach(x => r.push(x)); assert.deepStrictEqual(r.toArray(), [3, 4, 5]); });
ok('MinHeap 隨機資料排序正確', () => {
  const h = new D.MinHeap(), a = Array.from({ length: 500 }, () => Math.floor(Math.random() * 1000));
  a.forEach(x => h.push(x)); const out = []; while (h.size) out.push(h.pop());
  assert.deepStrictEqual(out, a.slice().sort((x, y) => x - y));
});
ok('HashTable 插入、查詢、刪除與 rehash', () => {
  const t = new D.HashTable(5); for (let i = 0; i < 200; i++) t.set('P' + i, i);
  assert.strictEqual(t.count, 200); assert.ok(t.loadFactor <= 0.75);
  for (let i = 0; i < 200; i++) assert.strictEqual(t.get('P' + i), i);
  assert.ok(t.delete('P7')); assert.strictEqual(t.get('P7'), undefined); assert.strictEqual(t.count, 199);
});
ok('找零 DP 與暴力搜尋結果一致（2,000 組隨機庫存）', () => {
  const den = [50, 20, 10, 5, 1];
  const brute = (amt, inv) => { let best = Infinity;
    const rec = (i, rest, cnt) => { if (rest === 0) { best = Math.min(best, cnt); return; } if (i === den.length) return;
      for (let c = 0; c <= inv[den[i]] && c * den[i] <= rest; c++) rec(i + 1, rest - c * den[i], cnt + c); };
    rec(0, amt, 0); return best; };
  for (let k = 0; k < 2000; k++) {
    const inv = {}; den.forEach(d => (inv[d] = Math.floor(Math.random() * 4))); const amt = 1 + Math.floor(Math.random() * 120);
    const dp = D.changeDP(amt, inv), b = brute(amt, inv);
    if (b === Infinity) assert.strictEqual(dp, null);
    else { assert.strictEqual(D.coinSum(dp), amt); assert.strictEqual(D.coinCount(dp), b);
      for (const d in dp) assert.ok(dp[d] <= inv[d]); }
  }
});
ok('貪婪法在有限硬幣下可能失敗（60 元、僅 50×1 與 20×3）', () => {
  const inv = { 50: 1, 20: 3, 10: 0, 5: 0, 1: 0 };
  assert.strictEqual(D.changeGreedy(60, inv), null); assert.deepStrictEqual(D.changeDP(60, inv), { 20: 3 });
});
ok('中序轉後序／前序', () => {
  assert.strictEqual(D.infixToPostfix('A+B*(C-D)/E^F^G').postfix.join(' '), 'A B C D - * E F G ^ ^ / +');
  assert.strictEqual(D.infixToPrefix('A+B*(C-D)/E^F^G').join(' '), '+ A / * B - C D ^ E ^ F G');
  assert.strictEqual(D.infixToPostfix('A-B-C').postfix.join(' '), 'A B - C -');
});
ok('後序求值', () => {
  for (const e of ['3+4*(2-1)/2^2', '(1+2)*(3+4)-5', '2^3^2', '100/(4*5)-1']) {
    const js = Function('return ' + e.replace(/\^/g, '**'))();
    assert.strictEqual(D.evalPostfix(D.infixToPostfix(e).postfix).value, js);
  }
  assert.throws(() => D.infixToPostfix('(1+2'));
});
ok('停車費規則', () => {
  assert.deepStrictEqual([0, 15, 16, 30, 31, 600, 1440, 1500].map(m => D.parkingFee(m)), [0, 0, 20, 20, 40, 300, 300, 340]);
  assert.strictEqual(D.parkingFee(500, true), 0);
});
console.log(`\n${n} 項測試全部通過`);
