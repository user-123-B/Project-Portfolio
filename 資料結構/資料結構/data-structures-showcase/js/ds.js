/* 資料結構核心函式庫：瀏覽器與 Node.js 共用（UMD） */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.DS = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  /* ---------- 佇列：環狀陣列實作，enqueue / dequeue 皆 O(1) ---------- */
  class Queue {
    constructor(capacity = 8) { this.buf = new Array(capacity); this.head = 0; this.size = 0; }
    get capacity() { return this.buf.length; }
    isEmpty() { return this.size === 0; }
    enqueue(x) {
      if (this.size === this.buf.length) this._grow();
      this.buf[(this.head + this.size) % this.buf.length] = x; this.size++;
    }
    dequeue() {
      if (this.size === 0) throw new Error('queue underflow');
      const x = this.buf[this.head]; this.buf[this.head] = undefined;
      this.head = (this.head + 1) % this.buf.length; this.size--; return x;
    }
    peek() { return this.size ? this.buf[this.head] : undefined; }
    toArray() { const a = []; for (let i = 0; i < this.size; i++) a.push(this.buf[(this.head + i) % this.buf.length]); return a; }
    _grow() { const a = this.toArray(); this.buf = new Array(this.buf.length * 2); a.forEach((x, i) => (this.buf[i] = x)); this.head = 0; }
  }

  /* 固定長度環狀紀錄（滿了就覆蓋最舊的一筆），用於交易紀錄 */
  class RingLog {
    constructor(n) { this.q = new Queue(n); this.n = n; }
    push(x) { if (this.q.size === this.n) this.q.dequeue(); this.q.enqueue(x); }
    toArray() { return this.q.toArray(); }
  }

  /* ---------- 堆疊 ---------- */
  class Stack {
    constructor() { this.a = []; }
    push(x) { this.a.push(x); } pop() { if (!this.a.length) throw new Error('stack underflow'); return this.a.pop(); }
    peek() { return this.a[this.a.length - 1]; } isEmpty() { return this.a.length === 0; }
    get size() { return this.a.length; } toArray() { return this.a.slice(); }
  }

  /* ---------- 最小堆積：取得離入口最近的空車位，O(log n) ---------- */
  class MinHeap {
    constructor(cmp = (a, b) => a - b) { this.h = []; this.cmp = cmp; }
    get size() { return this.h.length; }
    peek() { return this.h[0]; }
    push(x) { const h = this.h; h.push(x); let i = h.length - 1;
      while (i > 0) { const p = (i - 1) >> 1; if (this.cmp(h[i], h[p]) >= 0) break; [h[i], h[p]] = [h[p], h[i]]; i = p; } }
    pop() { const h = this.h; if (!h.length) return undefined; const top = h[0], last = h.pop();
      if (h.length) { h[0] = last; let i = 0;
        for (;;) { const l = 2 * i + 1, r = l + 1; let m = i;
          if (l < h.length && this.cmp(h[l], h[m]) < 0) m = l;
          if (r < h.length && this.cmp(h[r], h[m]) < 0) m = r;
          if (m === i) break; [h[i], h[m]] = [h[m], h[i]]; i = m; } }
      return top; }
    toArray() { return this.h.slice(); }
  }

  /* ---------- 雜湊表：鏈結法（separate chaining），平均 O(1) ---------- */
  class HashTable {
    constructor(buckets = 11) { this.b = Array.from({ length: buckets }, () => []); this.count = 0; this.probes = 0; }
    static hash(key, m) { let h = 0; for (const ch of String(key)) h = (h * 31 + ch.codePointAt(0)) >>> 0; return h % m; }
    indexOf(key) { return HashTable.hash(key, this.b.length); }
    get loadFactor() { return this.count / this.b.length; }
    set(key, val) { const bk = this.b[this.indexOf(key)];
      for (const e of bk) if (e[0] === key) { e[1] = val; return; }
      bk.push([key, val]); this.count++;
      if (this.loadFactor > 0.75) this._rehash(this.b.length * 2 + 1); }
    get(key) { const bk = this.b[this.indexOf(key)]; this.probes = 0;
      for (const e of bk) { this.probes++; if (e[0] === key) return e[1]; } return undefined; }
    has(key) { return this.get(key) !== undefined; }
    delete(key) { const bk = this.b[this.indexOf(key)]; const i = bk.findIndex(e => e[0] === key);
      if (i < 0) return false; bk.splice(i, 1); this.count--; return true; }
    entries() { return this.b.flat(); }
    _rehash(m) { const old = this.entries(); this.b = Array.from({ length: m }, () => []); this.count = 0; for (const [k, v] of old) this.set(k, v); }
  }

  /* ---------- 找零：貪婪法 vs. 有限硬幣動態規劃 ---------- */
  // inv: { 面額: 數量 }，回傳 { 面額: 枚數 } 或 null（無法找零）
  function changeGreedy(amount, inv) {
    const out = {}; let rest = amount;
    for (const d of Object.keys(inv).map(Number).sort((a, b) => b - a)) {
      const k = Math.min(Math.floor(rest / d), inv[d]); if (k) { out[d] = k; rest -= k * d; }
    }
    return rest === 0 ? out : null;
  }
  // 有限硬幣找零（bounded coin change），dp[v] = 湊出 v 的最少枚數，O(amount × Σ數量)
  function changeDP(amount, inv) {
    const INF = 1e9; let dp = new Array(amount + 1).fill(INF); dp[0] = 0;
    const choice = [];
    for (const d of Object.keys(inv).map(Number)) {
      const nd = dp.slice(), used = new Array(amount + 1).fill(0);
      // 逐枚展開：硬幣數量小，O(amount × 總枚數) 已足夠
      for (let c = 1; c <= inv[d]; c++)
        for (let v = amount; v >= d * c; v--) if (dp[v - d * c] + c < nd[v]) { nd[v] = dp[v - d * c] + c; used[v] = c; }
      choice.push([d, used]); dp = nd;   // 每一層保存自己的選擇，供回溯
    }
    if (dp[amount] >= INF) return null;
    const out = {}; let v = amount;
    for (let i = choice.length - 1; i >= 0; i--) { const [d, used] = choice[i]; const c = used[v]; if (c) { out[d] = c; v -= d * c; } }
    return out;
  }
  function coinCount(sol) { return sol ? Object.values(sol).reduce((s, x) => s + x, 0) : Infinity; }
  function coinSum(sol) { return sol ? Object.entries(sol).reduce((s, [d, c]) => s + d * c, 0) : 0; }

  /* ---------- 運算式：中序 → 後序（調度場演算法）並記錄每一步 ---------- */
  const PREC = { '+': 1, '-': 1, '*': 2, '/': 2, '%': 2, '^': 3 };
  const RIGHT = { '^': true };
  function tokenize(s) {
    const t = []; const re = /\s*(\d+\.?\d*|[A-Za-z]\w*|[-+*/%^()])/y; let m; re.lastIndex = 0;
    s = s.trim();
    while (re.lastIndex < s.length) { m = re.exec(s); if (!m) throw new Error('無法辨識的字元：' + s.slice(re.lastIndex)); t.push(m[1]); }
    return t;
  }
  function infixToPostfix(expr) {
    const tokens = tokenize(expr), st = new Stack(), out = [], steps = [];
    const log = (tok, act) => steps.push({ token: tok, action: act, stack: st.toArray(), output: out.slice() });
    for (const tk of tokens) {
      if (/^[\dA-Za-z]/.test(tk)) { out.push(tk); log(tk, '運算元直接輸出'); }
      else if (tk === '(') { st.push(tk); log(tk, '左括號推入堆疊'); }
      else if (tk === ')') { const popped = [];
        while (!st.isEmpty() && st.peek() !== '(') { popped.push(st.peek()); out.push(st.pop()); }
        if (st.isEmpty()) throw new Error('括號不成對'); st.pop();
        log(tk, popped.length ? `彈出 ${popped.join(' ')}，並移除左括號` : '移除左括號'); }
      else { const popped = [];
        while (!st.isEmpty() && st.peek() !== '(' &&
               (PREC[st.peek()] > PREC[tk] || (PREC[st.peek()] === PREC[tk] && !RIGHT[tk]))) { popped.push(st.peek()); out.push(st.pop()); }
        st.push(tk); log(tk, popped.length ? `彈出優先序不低於 ${tk} 的 ${popped.join(' ')}，再推入 ${tk}` : `推入 ${tk}`); }
    }
    while (!st.isEmpty()) { const x = st.pop(); if (x === '(') throw new Error('括號不成對'); out.push(x); }
    log('結束', '清空堆疊'); return { postfix: out, steps };
  }
  function evalPostfix(post, vars = {}) {
    const st = new Stack(), steps = [];
    for (const tk of post) {
      if (tk in PREC) { const b = st.pop(), a = st.pop(); let r;
        switch (tk) { case '+': r = a + b; break; case '-': r = a - b; break; case '*': r = a * b; break;
          case '/': r = a / b; break; case '%': r = a % b; break; case '^': r = a ** b; break; }
        st.push(r); steps.push({ token: tk, action: `${a} ${tk} ${b} = ${+r.toFixed(6)}`, stack: st.toArray() }); }
      else { const v = /^\d/.test(tk) ? Number(tk) : vars[tk]; if (v === undefined) throw new Error('變數未給值：' + tk);
        st.push(v); steps.push({ token: tk, action: '推入', stack: st.toArray() }); }
    }
    if (st.size !== 1) throw new Error('運算式不完整'); return { value: st.pop(), steps };
  }
  function infixToPrefix(expr) {
    // 反轉 → 交換括號 → 求後序（右結合規則對調）→ 再反轉
    const tk = tokenize(expr).reverse().map(t => (t === '(' ? ')' : t === ')' ? '(' : t));
    const st = new Stack(), out = [];
    for (const t of tk) {
      if (/^[\dA-Za-z]/.test(t)) out.push(t);
      else if (t === '(') st.push(t);
      else if (t === ')') { while (st.peek() !== '(') out.push(st.pop()); st.pop(); }
      else { while (!st.isEmpty() && st.peek() !== '(' && (PREC[st.peek()] > PREC[t] || (PREC[st.peek()] === PREC[t] && RIGHT[t]))) out.push(st.pop()); st.push(t); }
    }
    while (!st.isEmpty()) out.push(st.pop());
    return out.reverse();
  }

  /* ---------- 停車費：前 15 分免費，之後每 30 分鐘 20 元，每 24 小時上限 300 元 ---------- */
  const FEE = { free: 15, unit: 30, price: 20, dayCap: 300 };
  function parkingFee(minutes, member = false) {
    if (member || minutes <= FEE.free) return 0;
    const days = Math.floor(minutes / 1440), rest = minutes - days * 1440;
    const restFee = rest <= 0 ? 0 : Math.min(Math.ceil(rest / FEE.unit) * FEE.price, FEE.dayCap);
    return days * FEE.dayCap + restFee;
  }

  return { Queue, RingLog, Stack, MinHeap, HashTable, changeGreedy, changeDP, coinCount, coinSum,
           tokenize, infixToPostfix, infixToPrefix, evalPostfix, parkingFee, FEE, PREC };
});
