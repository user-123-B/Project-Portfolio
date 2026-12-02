/* 簡易 SVG 圖表：水平長條圖（可含範圍線與參考線） */
const Charts = (() => {
  const NS = 'http://www.w3.org/2000/svg';
  const mk = (tag, at, par) => { const e = document.createElementNS(NS, tag); for (const k in at) e.setAttribute(k, at[k]); par.appendChild(e); return e; };
  function hbar(svg, rows, opt = {}) {
    const W = opt.w || 640, rowH = opt.rowH || 30, L = opt.left || 150, R = 60, T = 26, H = T + rows.length * rowH + 46;
    svg.innerHTML = ''; svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
    const raw = opt.max || Math.max(1e-9, ...rows.map(r => Math.max(r.v, r.max || 0)));
    const mag = 10 ** Math.floor(Math.log10(raw / 4)), step = [1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10].map(k => k * mag).find(k => k * 4 >= raw);
    const max = step * 4, x = v => L + (W - L - R) * v / max, B = H - 42;
    for (let i = 0; i <= 4; i++) { const v = step * i, X = x(v);
      mk('line', { x1: X, y1: T - 6, x2: X, y2: B, stroke: '#e5e7eb' }, svg);
      const t = mk('text', { x: X, y: B + 16, 'font-size': 11, 'text-anchor': 'middle', fill: '#616e7c' }, svg); t.textContent = (+v.toFixed(2)).toLocaleString('zh-TW'); }
    if (opt.unit) { const t = mk('text', { x: L + (W - L - R) / 2, y: H - 6, 'font-size': 11.5, 'text-anchor': 'middle', fill: '#616e7c' }, svg); t.textContent = opt.unit; }
    rows.forEach((r, i) => { const y = T + i * rowH;
      const lb = mk('text', { x: L - 8, y: y + rowH / 2 + 4, 'font-size': 12.5, 'text-anchor': 'end', fill: '#1f2933' }, svg); lb.textContent = r.name;
      mk('rect', { x: L, y: y + 6, width: Math.max(1, x(r.v) - L), height: rowH - 12, fill: r.color || '#0f766e', rx: 2 }, svg);
      if (r.min !== undefined) { mk('line', { x1: x(r.min), x2: x(r.max), y1: y + rowH / 2, y2: y + rowH / 2, stroke: '#1f2933', 'stroke-width': 1.2 }, svg);
        [r.min, r.max].forEach(v => mk('line', { x1: x(v), x2: x(v), y1: y + rowH / 2 - 5, y2: y + rowH / 2 + 5, stroke: '#1f2933', 'stroke-width': 1.2 }, svg)); }
      const vt = mk('text', { x: x(Math.max(r.v, r.max || 0)) + 6, y: y + rowH / 2 + 4, 'font-size': 12, fill: '#1f2933' }, svg); vt.textContent = r.label ?? r.v; });
    for (const ref of opt.refs || []) { const X = x(ref.v);
      mk('line', { x1: X, x2: X, y1: T - 10, y2: B, stroke: ref.color || '#c81e1e', 'stroke-dasharray': '5 3', 'stroke-width': 1.5 }, svg);
      const t = mk('text', { x: X + 4, y: T - 12, 'font-size': 11.5, fill: ref.color || '#c81e1e' }, svg); t.textContent = ref.label; }
  }
  // 即時折線圖（canvas）
  function line(cv, series, opt = {}) {
    const dpr = window.devicePixelRatio || 1, W = cv.clientWidth, H = cv.clientHeight;
    if (cv.width !== W * dpr) { cv.width = W * dpr; cv.height = H * dpr; }
    const g = cv.getContext('2d'); g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, W, H);
    const L = 44, B = 20, T = 10, n = opt.n || 60;
    const max = Math.max(1, ...series.flatMap(s => s.data)) * 1.15;
    g.font = '11px sans-serif'; g.fillStyle = '#616e7c'; g.strokeStyle = '#e5e7eb';
    for (let i = 0; i <= 4; i++) { const y = T + (H - T - B) * (1 - i / 4); g.beginPath(); g.moveTo(L, y); g.lineTo(W - 6, y); g.stroke(); g.fillText((max * i / 4).toFixed(0), 4, y + 4); }
    g.fillText(opt.xlabel || '', W - 120, H - 4);
    for (const s of series) { g.strokeStyle = s.color; g.lineWidth = 2; g.beginPath();
      s.data.forEach((v, i) => { const X = L + (W - L - 6) * (i + n - s.data.length) / (n - 1), Y = T + (H - T - B) * (1 - v / max); i ? g.lineTo(X, Y) : g.moveTo(X, Y); }); g.stroke(); }
    let lx = L + 8; for (const s of series) { g.fillStyle = s.color; g.fillRect(lx, T + 2, 10, 3); g.fillStyle = '#1f2933'; g.fillText(s.name, lx + 14, T + 7); lx += g.measureText(s.name).width + 34; }
  }
  return { hbar, line };
})();
