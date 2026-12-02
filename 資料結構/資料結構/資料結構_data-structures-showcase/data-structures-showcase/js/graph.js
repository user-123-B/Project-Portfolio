/* 資料結構知識圖譜：依原作業圖譜建立節點，力導向排版，可拖曳、點選跳到對應實作 */
const KGraph = (() => {
  const C = { root: '#1e3a8a', base: '#67e8f9', lin: '#86efac', lim: '#fdba74', app: '#c4b5fd', ext: '#fde68a' };
  // [id, 名稱, 群組, 父節點]
  const T = [
    ['ds', 'Data Structure', 'root'],
    ['base', '基礎理論', 'base', 'ds'], ['lin', '線性結構', 'lin', 'ds'], ['lim', '限制存取結構', 'lim', 'ds'], ['app', '應用與轉換', 'app', 'ds'],
    ['intro', '資料結構導論', 'base', 'base'], ['adt', 'ADT 概念', 'base', 'intro'], ['abs', '資料抽象化', 'base', 'intro'], ['cls', '分類體系', 'base', 'intro'],
    ['ana', '演算法分析', 'base', 'base'], ['time', '時間複雜度', 'base', 'ana'], ['space', '空間複雜度', 'base', 'ana'], ['atype', '演算法類型', 'base', 'ana'],
    ['o1', 'O(1)', 'base', 'time'], ['ologn', 'O(log n)', 'base', 'time'], ['on', 'O(n)', 'base', 'time'], ['onlogn', 'O(n log n)', 'base', 'time'], ['on2', 'O(n²)', 'base', 'time'], ['onf', 'O(n!)', 'base', 'time'],
    ['srch', '搜尋', 'base', 'atype'], ['sort', '排序', 'base', 'atype'], ['bub', '氣泡', 'base', 'atype'], ['sel', '選擇', 'base', 'atype'],
    ['arr', '陣列結構', 'lin', 'lin'], ['a1', '一維陣列', 'lin', 'arr'], ['a2', '二維陣列', 'lin', 'arr'], ['mem', '記憶體連續', 'lin', 'arr'],
    ['mat', '矩陣處理', 'lin', 'lin'], ['mop', '基本運算', 'lin', 'mat'], ['sparse', '稀疏矩陣', 'lin', 'mat'], ['mapp', '應用領域', 'lin', 'mat'],
    ['ll', '鏈結串列', 'lin', 'lin'], ['sll', '單向鏈結', 'lin', 'll'], ['dll', '雙向鏈結', 'lin', 'll'], ['cll', '環狀鏈結', 'lin', 'll'], ['dyn', '動態記憶體', 'lin', 'll'],
    ['stk', '堆疊 Stack', 'lim', 'lim'], ['sop', '操作', 'lim', 'stk'], ['push', 'Push', 'lim', 'sop'], ['pop', 'Pop', 'lim', 'sop'], ['peek', 'Peek', 'lim', 'sop'],
    ['lifo', 'LIFO 原則', 'lim', 'stk'], ['simp', '實作方式', 'lim', 'stk'], ['sarr', '陣列實作', 'lim', 'simp'], ['slink', '鏈結實作', 'lim', 'simp'],
    ['suse', '應用場景', 'lim', 'stk'], ['i2p', '中序轉後序', 'lim', 'suse'],
    ['que', '佇列 Queue', 'lim', 'lim'], ['fifo', 'FIFO 原則', 'lim', 'que'], ['qimp', '實作方式', 'lim', 'que'], ['qvar', '佇列變形', 'lim', 'que'],
    ['cq', '環狀佇列', 'lim', 'qvar'], ['pq', '優先佇列', 'lim', 'qvar'], ['dq', '雙向佇列', 'lim', 'qvar'],
    ['expr', '算術運算式', 'app', 'app'], ['inf', '中序 Infix', 'app', 'expr'], ['pre', '前序 Prefix', 'app', 'expr'], ['post', '後序 Postfix', 'app', 'expr'], ['conv', '轉換與求值', 'app', 'expr'],
    // 延伸節點：本作品實作用到、原圖譜尚未涵蓋的結構
    ['hash', '雜湊表 Hash', 'ext', 'srch'], ['heap', '堆積 Heap', 'ext', 'pq'], ['fsm', '有限狀態機', 'ext', 'app'], ['dp', '動態規劃', 'ext', 'atype'] ];
  // 原圖譜中有方向與說明的關聯
  const R = [['adt', 'stk', '抽象範例'], ['adt', 'que', '抽象範例'], ['ana', 'lin', '效率影響'], ['ana', 'lim', '效率影響'],
             ['arr', 'mat', '基礎實現'], ['ll', 'que', '動態實作'], ['stk', 'expr', '核心應用']];
  const INFO = {
    stk: ['後進先出。本作品用於運算式轉換：運算子依優先序推入與彈出。', 'expr'], i2p: ['調度場演算法逐步動畫。', 'expr'],
    conv: ['中序轉後序／前序，並以堆疊求值。', 'expr'], post: ['後序式不需括號，可直接用堆疊求值。', 'expr'],
    que: ['先進先出。本作品用於停車場入口排隊：車位滿時車輛 enqueue，有車離場時 dequeue。', 'parking'],
    cq: ['環狀佇列以 head 與 size 計算位置，enqueue／dequeue 皆 O(1)；販賣機的交易紀錄即是固定長度的環狀佇列。', 'vending'],
    pq: ['優先佇列常以堆積實作。停車場用最小堆積取得離入口最近的空車位。', 'parking'], heap: ['最小堆積：push／pop 皆 O(log n)。', 'parking'],
    hash: ['以車牌為鍵的雜湊表，出口查詢平均 O(1)，並與循序搜尋做效能比較。', 'parking'], srch: ['循序搜尋 O(n) 與雜湊查詢 O(1) 的實測比較。', 'parking'],
    o1: ['雜湊表查詢的平均時間複雜度。', 'parking'], on: ['循序搜尋的時間複雜度。', 'parking'], ologn: ['堆積插入與刪除的時間複雜度。', 'parking'],
    fsm: ['販賣機以狀態機描述：待機 → 投幣 → 選擇 → 檢查 → 出貨 → 找零。', 'vending'],
    dp: ['有限硬幣找零：貪婪法可能失敗，動態規劃保證找到最少枚數的解。', 'vending'], arr: ['販賣機商品以陣列儲存，依編號 O(1) 取得。', 'vending'] };

  // 放射狀樹狀排版：依葉節點數分配扇形角度，同一層節點落在同一圓周上，子樹不會互相交錯
  function layout(nodes, M, rad) {
    const kids = id => nodes.filter(n => n.p === id);
    const leaves = n => { const k = kids(n.id); return k.length ? k.reduce((s, c) => s + leaves(c), 0) : 1; };
    const R = [0, 150, 255, 345, 425, 495, 555];
    const place = (n, a0, a1, d) => {
      const mid = (a0 + a1) / 2; n.x = Math.cos(mid) * R[d]; n.y = Math.sin(mid) * R[d];
      let a = a0; const tot = leaves(n);
      for (const c of kids(n.id)) { const w = (a1 - a0) * leaves(c) / tot; place(c, a, a + w, d + 1); a += w; }
    };
    // 依原圖譜方位排列四大主軸：基礎理論（左上）→ 線性結構（右上）→ 應用與轉換（下）→ 限制存取結構（左）
    M.ds.x = M.ds.y = 0; const order = ['base', 'lin', 'app', 'lim'].map(id => M[id]), tot = order.reduce((s, n) => s + leaves(n), 0);
    let a = -Math.PI * 0.95;
    for (const n of order) { const w = 2 * Math.PI * leaves(n) / tot; place(n, a, a + w, 1); a += w; }
    for (let it = 0; it < 200; it++) for (let i = 0; i < nodes.length; i++) for (let j = i + 1; j < nodes.length; j++) {
      const p = nodes[i], q = nodes[j], dx = q.x - p.x, dy = q.y - p.y, d = Math.hypot(dx, dy) || 1, need = rad(p) + rad(q) + 6;
      if (d < need) { const f = (need - d) / 2, ux = dx / d, uy = dy / d;
        if (p.id !== 'ds') { p.x -= ux * f; p.y -= uy * f; } if (q.id !== 'ds') { q.x += ux * f; q.y += uy * f; } } }
  }
  function init(goTab) {
    const svg = document.getElementById('g-svg'), NS = 'http://www.w3.org/2000/svg';
    const nodes = T.map(([id, name, g, p]) => ({ id, name, g, p })), M = {}; nodes.forEach(n => (M[n.id] = n));
    const edges = nodes.filter(n => n.p).map(n => ({ s: M[n.p], t: n, tree: true })).concat(R.map(([a, b, l]) => ({ s: M[a], t: M[b], l })));
    const depth = n => (n.p ? 1 + depth(M[n.p]) : 0); nodes.forEach(n => (n.d = depth(n)));
    const rad = n => [42, 36, 30][n.d] || 25;
    layout(nodes, M, rad);
    const xs = nodes.map(n => n.x), ys = nodes.map(n => n.y), pad = 40;
    svg.setAttribute('viewBox', `${Math.min(...xs) - pad} ${Math.min(...ys) - pad} ${Math.max(...xs) - Math.min(...xs) + 2 * pad} ${Math.max(...ys) - Math.min(...ys) + 2 * pad}`);
    const mk = (tag, at, par) => { const e = document.createElementNS(NS, tag); for (const k in at) e.setAttribute(k, at[k]); (par || svg).appendChild(e); return e; };
    svg.innerHTML = '<defs><marker id="ga" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0L10,5L0,10z" fill="#334155"/></marker></defs>';
    const draw = () => {
      svg.querySelectorAll('.e,.n').forEach(x => x.remove());
      const said = new Set();
      for (const e of edges) { const g = mk('g', { class: 'e' });
        const dx = e.t.x - e.s.x, dy = e.t.y - e.s.y, d = Math.hypot(dx, dy) || 1, r = rad(e.t) + 2;
        mk('line', { x1: e.s.x, y1: e.s.y, x2: e.tree ? e.t.x : e.t.x - dx / d * r, y2: e.tree ? e.t.y : e.t.y - dy / d * r,
          stroke: e.tree ? '#b6bec9' : '#334155', 'stroke-width': e.tree ? 1 : 1.3, 'stroke-dasharray': e.t.g === 'ext' ? '4 3' : '', 'marker-end': e.tree ? '' : 'url(#ga)' }, g);
        if (e.l && !said.has(e.s.id + e.l)) { said.add(e.s.id + e.l); const t = mk('text', { x: (e.s.x + e.t.x) / 2, y: (e.s.y + e.t.y) / 2 - 4, 'font-size': 12, 'text-anchor': 'middle', fill: '#334155' }, g); t.textContent = e.l; } }
      for (const n of nodes) { const g = mk('g', { class: 'n', style: 'cursor:pointer' }); n.el = g;
        mk('circle', { cx: n.x, cy: n.y, r: rad(n), fill: C[n.g], stroke: n.g === 'ext' ? '#b45309' : '#334155', 'stroke-width': INFO[n.id] ? 2 : 1, 'stroke-dasharray': n.g === 'ext' ? '4 3' : '' }, g);
        const cjk = /[\u4e00-\u9fff]/.test(n.name), i0 = n.name.indexOf(' ');
        const words = cjk && i0 > 0 ? [n.name.slice(0, i0), n.name.slice(i0 + 1)] : n.name === 'Data Structure' ? ['Data', 'Structure'] : [n.name];
        const wlen = w => [...w].reduce((s, ch) => s + (/[\u4e00-\u9fff]/.test(ch) ? 1 : 0.56), 0);
        const fs = Math.min(n.p === 'ds' || n.id === 'ds' ? 13 : 11.5, 1.75 * rad(n) / Math.max(...words.map(wlen)));
        words.forEach((w, i) => { const t = mk('text', { x: n.x, y: n.y + (i - (words.length - 1) / 2) * (fs + 2) + fs * 0.36, 'text-anchor': 'middle',
          'font-size': fs.toFixed(1), 'font-weight': n.p === 'ds' || n.id === 'ds' ? 700 : 400, fill: n.id === 'ds' ? '#fff' : '#111827' }, g); t.textContent = w; });
        g.onclick = () => show(n); g.onmousedown = ev => drag(ev, n); }
    };
    const show = n => { const info = INFO[n.id], par = n.p ? M[n.p].name : '—';
      document.getElementById('g-info').innerHTML = `<h3 style="margin-top:0">${n.name}</h3><div class="kv"><b>上層概念</b><span>${par}</span></div>
        <p>${info ? info[0] : n.g === 'ext' ? '延伸節點。' : '原圖譜節點。'}</p>${info ? `<button class="btn pri" id="g-go">前往互動實作 →</button>` : ''}`;
      if (info) document.getElementById('g-go').onclick = () => goTab(info[1]); };
    const drag = (ev, n) => { ev.preventDefault(); const pt = svg.createSVGPoint();
      const mv = e => { pt.x = e.clientX; pt.y = e.clientY; const p = pt.matrixTransform(svg.getScreenCTM().inverse()); n.x = p.x; n.y = p.y; draw(); };
      const up = () => { removeEventListener('mousemove', mv); removeEventListener('mouseup', up); };
      addEventListener('mousemove', mv); addEventListener('mouseup', up); };
    draw(); show(M.ds);
  }
  return { init };
})();
