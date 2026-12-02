/* 自動販賣機：有限狀態機 + 陣列（商品）+ 雜湊（硬幣庫存）+ 動態規劃（找零）+ 環狀佇列（交易紀錄） */
const Vending = (() => {
  const DEN = [50, 20, 10, 5, 1];
  const S = {
    products: [], inv: {}, ins: {}, bill: 0, log: new DS.RingLog(8), seq: 0, flow: null, lastChange: null
  };
  const $ = id => document.getElementById(id);
  const total = () => DEN.reduce((s, d) => s + d * (S.ins[d] || 0), 0) + S.bill;
  const fmt = sol => sol ? Object.entries(sol).sort((a, b) => b[0] - a[0]).map(([d, c]) => `${d}×${c}`).join('、') || '不需找零' : '無解';

  const FLOW = { w: 470, h: 800, nodes: [
    { id: 'n0', type: 'term', x: 200, y: 28, w: 130, h: 34, text: '開始（待機）' },
    { id: 'n1', x: 200, y: 88, w: 170, h: 36, text: '顯示商品與價格' },
    { id: 'n2', x: 200, y: 150, w: 170, h: 36, text: '使用者投入金額' },
    { id: 'n3', x: 200, y: 212, w: 170, h: 36, text: '使用者選擇商品' },
    { id: 'n4', type: 'dia', x: 200, y: 288, w: 170, h: 66, text: '庫存是否足夠' },
    { id: 'n5', type: 'dia', x: 200, y: 384, w: 170, h: 66, text: '金額是否足夠', cls: 'new' },
    { id: 'n6', type: 'dia', x: 200, y: 480, w: 170, h: 66, text: '能否找零\n（DP 檢查）', cls: 'new' },
    { id: 'n11', x: 390, y: 480, w: 120, h: 40, text: '退還投入金額', cls: 'new' },
    { id: 'n7', x: 200, y: 562, w: 170, h: 36, text: '出貨商品' },
    { id: 'n8', x: 200, y: 624, w: 170, h: 36, text: '計算並退還找零' },
    { id: 'n9', x: 200, y: 686, w: 170, h: 36, text: '交易完成（寫入紀錄）' },
    { id: 'n10', type: 'term', x: 200, y: 762, w: 130, h: 34, text: '回到待機' } ],
    edges: [
      { from: 'n0', to: 'n1' }, { from: 'n1', to: 'n2' }, { from: 'n2', to: 'n3' }, { from: 'n3', to: 'n4' },
      { from: 'n4', to: 'n5', label: '是', lx: 214, ly: 336 }, { from: 'n5', to: 'n6', label: '是', lx: 214, ly: 432 },
      { from: 'n6', to: 'n7', label: '是', lx: 214, ly: 528 }, { from: 'n7', to: 'n8' }, { from: 'n8', to: 'n9' }, { from: 'n9', to: 'n10' },
      { from: 'n4.r', to: 'n3.r', via: [[340, 288], [340, 212]], label: '否：售罄，重新選擇', lx: 400, ly: 250 },
      { from: 'n5.l', to: 'n2.l', via: [[40, 384], [40, 150]], label: '否：請再投入', lx: 70, ly: 270 },
      { from: 'n6.r', to: 'n11.l', label: '否', lx: 312, ly: 470 },
      { from: 'n11.b', to: 'n10.r', via: [[390, 762]] } ] };

  function reset(full) {
    if (full) {
      S.products = [
        { name: '礦泉水', price: 20, stock: 5 }, { name: '綠茶', price: 25, stock: 3 }, { name: '紅茶', price: 25, stock: 0 },
        { name: '運動飲料', price: 30, stock: 4 }, { name: '咖啡', price: 40, stock: 2 }, { name: '可樂', price: 35, stock: 6 } ];
      S.inv = { 50: 2, 20: 0, 10: 5, 5: 3, 1: 6 };
    }
    S.ins = {}; S.bill = 0; S.flow.reset(); S.flow.go('n0'); S.flow.go('n1');
  }
  function say(msg) { $('v-lcd').textContent = msg; }
  function insert(v) {
    if (S.done) { S.done = false; S.flow.reset(); S.flow.go('n0'); S.flow.go('n1'); }
    if (v === 100) S.bill += 100; else S.ins[v] = (S.ins[v] || 0) + 1;
    S.flow.go('n2'); say(`已投入 ${total()} 元，請選擇商品`); render();
  }
  function refund(msg, keepFlow) {
    const back = total(); const parts = Object.entries(S.ins).filter(([, c]) => c).map(([d, c]) => `${d}×${c}`);
    if (S.bill) parts.unshift(`100 元紙鈔×${S.bill / 100}`);
    if (keepFlow) { S.ins = {}; S.bill = 0; } else reset(false);
    say(back ? `${msg || '退幣'}：退回 ${back} 元（${parts.join('、')}）` : '尚未投入金額'); render();
  }
  function select(i) {
    const p = S.products[i]; S.flow.go('n3');
    S.flow.go('n4'); if (p.stock <= 0) { say(`${p.name} 已售罄，請重新選擇`); render(); return; }
    S.flow.go('n5'); if (total() < p.price) { say(`${p.name} ${p.price} 元，金額不足，請再投入 ${p.price - total()} 元`); render(); return; }
    // 找零時可用的硬幣 = 機器庫存 + 本次投入的硬幣（紙鈔不能拿來找零）
    const pool = {}; DEN.forEach(d => (pool[d] = (S.inv[d] || 0) + (S.ins[d] || 0)));
    const change = total() - p.price, greedy = DS.changeGreedy(change, pool), dp = DS.changeDP(change, pool);
    S.lastChange = { change, greedy, dp, pool: { ...pool } };
    S.flow.go('n6');
    if (!dp) { S.flow.go('n11'); S.flow.go('n10'); refund('零錢不足無法找零，交易取消', true); S.done = true; return; }
    S.flow.go('n7'); p.stock--;
    S.flow.go('n8'); DEN.forEach(d => (S.inv[d] = pool[d] - (dp[d] || 0)));
    S.flow.go('n9'); S.log.push({ id: ++S.seq, item: p.name, price: p.price, paid: total(), change, coins: fmt(dp) });
    const paid = total(); S.ins = {}; S.bill = 0; S.flow.go('n10');
    S.done = true; say(`出貨：${p.name}。投入 ${paid} 元，找零 ${change} 元（${fmt(dp)}）`); render();
  }
  function demoGreedyFail() {
    reset(true); S.inv = { 50: 1, 20: 3, 10: 0, 5: 0, 1: 0 }; render();
    insert(100); setTimeout(() => select(4), 500);
  }
  function render() {
    $('v-slots').innerHTML = S.products.map((p, i) =>
      `<div class="slot${p.stock ? '' : ' out'}" data-i="${i}"><b>${p.name}</b>${p.price} 元<br><span class="mute">庫存 ${p.stock}</span></div>`).join('');
    $('v-total').textContent = total();
    $('v-inv').innerHTML = '<tr><th>面額</th>' + DEN.map(d => `<th class="n">${d}</th>`).join('') + '</tr><tr><td>庫存枚數</td>' +
      DEN.map(d => `<td class="n"><input type="number" min="0" max="99" value="${S.inv[d] || 0}" data-d="${d}" style="width:52px"></td>`).join('') + '</tr>';
    const c = S.lastChange;
    $('v-change').innerHTML = !c ? '<span class="mute">完成一筆交易後顯示</span>' :
      `<table class="t"><tr><th>找零 ${c.change} 元</th><th>結果</th><th class="n">枚數</th></tr>
       <tr><td>貪婪法（先拿大面額）</td><td>${fmt(c.greedy)}</td><td class="n">${c.greedy ? DS.coinCount(c.greedy) : '—'}</td></tr>
       <tr><td>動態規劃（有限硬幣）</td><td>${fmt(c.dp)}</td><td class="n">${c.dp ? DS.coinCount(c.dp) : '—'}</td></tr></table>
       <p class="mute">${!c.greedy && c.dp ? '貪婪法先拿 50 元後湊不出剩下的金額，但動態規劃找得到解：硬幣數量有限時，貪婪法不保證正確。' :
         !c.dp ? '兩種方法都無解，系統在出貨前就取消交易並退幣。' : '本次兩種方法結果一致。'}</p>`;
    $('v-log').innerHTML = S.log.toArray().slice().reverse().map(r =>
      `<div>#${r.id} ${r.item} ${r.price} 元｜投入 ${r.paid}｜找零 ${r.change}（${r.coins}）</div>`).join('') || '<span class="mute">尚無交易</span>';
  }
  function init() {
    S.flow = Flow.draw($('v-flow'), FLOW); reset(true); say('請投入金額'); render();
    document.querySelectorAll('[data-coin]').forEach(b => (b.onclick = () => insert(+b.dataset.coin)));
    $('v-slots').onclick = e => { const s = e.target.closest('.slot'); if (s) select(+s.dataset.i); };
    $('v-refund').onclick = () => refund();
    $('v-reset').onclick = () => { reset(true); say('已重設'); S.lastChange = null; render(); };
    $('v-demo').onclick = demoGreedyFail;
    $('v-inv').onchange = e => { const d = e.target.dataset.d; if (d) S.inv[d] = Math.max(0, +e.target.value | 0); };
  }
  return { init };
})();
