/* 流程圖繪製：節點 + 正交連線，可標示目前執行到的步驟 */
const Flow = (() => {
  const NS = 'http://www.w3.org/2000/svg';
  const el = (tag, attrs, parent) => { const e = document.createElementNS(NS, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]); if (parent) parent.appendChild(e); return e; };
  function draw(svg, spec) {
    svg.innerHTML = ''; svg.classList.add('fc');
    svg.setAttribute('viewBox', `0 0 ${spec.w} ${spec.h}`);
    const defs = el('defs', {}, svg), mk = el('marker', { id: 'arr', viewBox: '0 0 10 10', refX: 9, refY: 5, markerWidth: 7, markerHeight: 7, orient: 'auto-start-reverse' }, defs);
    el('path', { d: 'M0,0 L10,5 L0,10 z', fill: '#52606d', stroke: 'none' }, mk);
    const N = {}; spec.nodes.forEach(n => (N[n.id] = n));
    const port = (n, side) => { const hw = n.w / 2, hh = n.h / 2;
      return { t: [n.x, n.y - hh], b: [n.x, n.y + hh], l: [n.x - hw, n.y], r: [n.x + hw, n.y] }[side]; };
    for (const e of spec.edges) {
      const [a, as] = e.from.split('.'), [b, bs] = e.to.split('.');
      const p = [port(N[a], as || 'b'), ...(e.via || []), port(N[b], bs || 't')];
      el('path', { d: 'M' + p.map(q => q.join(',')).join(' L') }, svg);
      if (e.label) { const t = el('text', { x: e.lx, y: e.ly, class: 'lbl' }, svg); t.textContent = e.label; }
    }
    const G = {};
    for (const n of spec.nodes) {
      const g = el('g', { class: n.cls || '' }, svg); G[n.id] = g;
      if (n.type === 'dia') el('polygon', { points: `${n.x},${n.y - n.h / 2} ${n.x + n.w / 2},${n.y} ${n.x},${n.y + n.h / 2} ${n.x - n.w / 2},${n.y}` }, g);
      else el('rect', { x: n.x - n.w / 2, y: n.y - n.h / 2, width: n.w, height: n.h, rx: n.type === 'term' ? n.h / 2 : 3 }, g);
      const lines = n.text.split('\n');
      lines.forEach((s, i) => { const t = el('text', { x: n.x, y: n.y + (i - (lines.length - 1) / 2) * 15 }, g); t.textContent = s; });
    }
    let trail = [];
    return {
      go(id) { if (!G[id]) return; trail.forEach(t => G[t].classList.replace('on', 'done'));
        G[id].classList.remove('done'); G[id].classList.add('on'); trail.push(id); },
      reset() { trail.forEach(t => G[t].classList.remove('on', 'done')); trail = []; }
    };
  }
  return { draw };
})();
