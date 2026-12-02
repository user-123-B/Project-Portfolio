/* 運算式轉換：中序 → 後序（調度場演算法）逐步動畫，並以堆疊求值 */
const Expr = (() => {
  const $ = id => document.getElementById(id); let st = null, k = 0, timer = null;
  function parseVars(s) { const v = {}; s.split(/[,，\s]+/).filter(Boolean).forEach(p => { const [a, b] = p.split('='); if (a && b !== undefined) v[a.trim()] = Number(b); }); return v; }
  function run() {
    clearInterval(timer);
    try {
      const e = $('x-in').value, r = DS.infixToPostfix(e), pre = DS.infixToPrefix(e), vars = parseVars($('x-vars').value);
      let ev = null, err = ''; try { ev = DS.evalPostfix(r.postfix, vars); } catch (x) { err = x.message; }
      st = { r, pre, ev }; k = 0;
      $('x-post').textContent = r.postfix.join(' '); $('x-pre').textContent = pre.join(' ');
      $('x-val').textContent = ev ? +ev.value.toFixed(6) : err;
      $('x-steps').innerHTML = '<tr><th>#</th><th>讀入</th><th>動作</th><th>堆疊（底→頂）</th><th>輸出</th></tr>' +
        r.steps.map((s, i) => `<tr data-i="${i}"><td>${i + 1}</td><td class="mono">${s.token}</td><td>${s.action}</td><td class="mono">${s.stack.join(' ')}</td><td class="mono">${s.output.join(' ')}</td></tr>`).join('');
      $('x-evsteps').innerHTML = ev ? '<tr><th>讀入</th><th>動作</th><th>堆疊</th></tr>' + ev.steps.map(s =>
        `<tr><td class="mono">${s.token}</td><td>${s.action}</td><td class="mono">${s.stack.map(v => +(+v).toFixed(4)).join(' ')}</td></tr>`).join('') : '';
      step(0);
    } catch (x) { $('x-post').textContent = '錯誤：' + x.message; $('x-pre').textContent = $('x-val').textContent = ''; $('x-steps').innerHTML = $('x-evsteps').innerHTML = ''; }
  }
  function step(i) {
    if (!st) return; k = Math.max(0, Math.min(i, st.r.steps.length - 1)); const s = st.r.steps[k];
    document.querySelectorAll('#x-steps tr').forEach(tr => tr.classList.toggle('cur', +tr.dataset.i === k));
    $('x-stack').innerHTML = s.stack.map(t => `<div>${t}</div>`).join(''); $('x-now').textContent = `第 ${k + 1}／${st.r.steps.length} 步：讀入 ${s.token}，${s.action}`;
  }
  function init() {
    $('x-run').onclick = run; $('x-prev').onclick = () => step(k - 1); $('x-next').onclick = () => step(k + 1);
    $('x-play').onclick = () => { clearInterval(timer); step(0); timer = setInterval(() => { if (k >= st.r.steps.length - 1) clearInterval(timer); else step(k + 1); }, 700); };
    document.querySelectorAll('[data-ex]').forEach(b => (b.onclick = () => { $('x-in').value = b.dataset.ex; $('x-vars').value = b.dataset.v || ''; run(); }));
    run();
  }
  return { init };
})();
