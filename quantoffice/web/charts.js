/* Diagramme für die Akten: Linie, Punktwolke, Kursbild eines Trades. SVG, Farben aus dem Stylesheet,
   überall mit Fadenkreuz oder Hinweis, und jede Figur hat die Zahlen zusätzlich als Text oder Tabelle. */
(function () {
  'use strict';
  const NS = 'http://www.w3.org/2000/svg';
  const el = (tag, attrs = {}, ...kids) => { const e = document.createElementNS(NS, tag); for (const k in attrs) if (attrs[k] !== undefined) e.setAttribute(k, attrs[k]); e.append(...kids); return e; };
  const glue = k => typeof k === 'string' ? k.replace(/(\d) (?=[%$])/g, '$1\u00a0') : k;             // „6 %“ bricht nie um
  const h = (tag, cls, ...kids) => { const e = document.createElement(tag); if (cls) e.className = cls; e.append(...kids.filter(k => k !== null && k !== undefined).map(glue)); return e; };
  const ticks = (lo, hi, n = 3) => { const raw = (hi - lo) / n, p = 10 ** Math.floor(Math.log10(raw)), s = [1, 2, 2.5, 5, 10].map(k => k * p).find(s => s >= raw) || raw, out = []; for (let v = Math.ceil(lo / s) * s; v <= hi + 1e-9; v += s) out.push(Math.abs(v) < s / 1e6 ? 0 : v); return out; };

  /** series: [{ name, cls, x: [], y: [], area }], bands: [{ from, to, cls, label }], marks: [{ x, y, cls, label }] */
  function line({ series, bands = [], marks = [], height = 150, yText, xText, xTicks = [], zero, width = 352, right = 8, label, tip }) {
    const box = h('div', 'chart'), top = bands.some(b => b.label) ? 20 : 8, bottom = 20; let left = 0;
    const X0 = Math.min(...series.map(s => s.x[0])), X1 = Math.max(...series.map(s => s.x[s.x.length - 1])); let lo = Infinity, hi = -Infinity;
    for (const s of series) for (const v of s.y) { if (v < lo) lo = v; if (v > hi) hi = v; } if (zero !== undefined) { lo = Math.min(lo, zero); hi = Math.max(hi, zero); } const pad = (hi - lo) * 0.06 || Math.abs(hi) * 0.01 || 1; lo -= pad; hi += pad;
    const grid = ticks(lo, hi).map(v => [v, yText(v)]); left = Math.max(...grid.map(g => g[1].length)) * 6.7 + 8;   // eigener Rand für die Zahlen, damit keine Linie darüberläuft
    const W = width, H = height, X = v => left + (W - left - right) * (v - X0) / (X1 - X0 || 1), Y = v => top + (H - top - bottom) * (1 - (v - lo) / (hi - lo)), svg = el('svg', { viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': label });
    for (const b of bands) { svg.append(el('rect', { x: X(Math.max(X0, b.from)), y: top, width: Math.max(0, X(Math.min(X1, b.to)) - X(Math.max(X0, b.from))), height: H - top - bottom, class: 'band ' + b.cls })); if (b.label) { const t = el('text', { x: X(Math.max(X0, b.from)) + 3, y: 13, class: 'tick' }); t.textContent = b.label; svg.append(t); } }
    for (const [v, name] of grid) { const t = el('text', { x: left - 7, y: Y(v) + 4, class: 'tick', 'text-anchor': 'end' }); t.textContent = name; svg.append(el('line', { x1: left, x2: W - right, y1: Y(v), y2: Y(v), class: v === zero ? 'grid base' : 'grid' }), t); }
    for (const [v, s] of xTicks) { const t = el('text', { x: X(v), y: H - 5, class: 'tick', 'text-anchor': X(v) > W - 26 ? 'end' : X(v) < left + 14 ? 'start' : 'middle' }); t.textContent = s; svg.append(t); }
    for (const s of series) { const d = s.x.map((v, i) => `${i ? 'L' : 'M'}${X(v).toFixed(1)} ${Y(s.y[i]).toFixed(1)}`).join(''); if (s.area) svg.append(el('path', { d: `${d}L${X(s.x[s.x.length - 1])} ${Y(Math.max(lo, zero ?? lo))}L${X(s.x[0])} ${Y(Math.max(lo, zero ?? lo))}Z`, class: 'area ' + s.cls })); svg.append(el('path', { d, class: 'line ' + s.cls })); }
    for (const m of marks) { svg.append(el('circle', { cx: X(m.x), cy: Y(m.y), r: 5, class: 'dot ' + m.cls })); }
    const hair = el('line', { y1: top, y2: H - bottom, class: 'hair', visibility: 'hidden' }), dots = series.map(s => el('circle', { r: 4, class: 'dot ' + s.cls, visibility: 'hidden' })), note = h('div', 'tip'); note.hidden = true; svg.append(hair, ...dots);
    const move = e => { const r = svg.getBoundingClientRect(), v = X0 + (X1 - X0) * Math.max(0, Math.min(1, ((e.clientX - r.left) / r.width * W - left) / (W - left - right))); const out = []; let px = 0;
      series.forEach((s, j) => { let a = 0, b = s.x.length - 1; while (a < b) { const m = (a + b) >> 1; s.x[m] < v ? a = m + 1 : b = m; } if (a && Math.abs(s.x[a - 1] - v) < Math.abs(s.x[a] - v)) a--; px = X(s.x[a]); dots[j].setAttribute('cx', px); dots[j].setAttribute('cy', Y(s.y[a])); dots[j].setAttribute('visibility', 'visible'); out.push([s, s.y[a], s.x[a]]); });
      hair.setAttribute('x1', px); hair.setAttribute('x2', px); hair.setAttribute('visibility', 'visible'); note.replaceChildren(h('b', '', (tip || xText)(out[0][2])), ...out.map(([s, y]) => h('span', '', series.length > 1 ? s.name + ' ' : '', yText(y, true)))); note.hidden = false; const w = note.offsetWidth, q = px / W * r.width; note.style.left = Math.max(0, Math.min(r.width - w, q > r.width / 2 ? q - w - 10 : q + 10)) + 'px'; };
    const off = () => { hair.setAttribute('visibility', 'hidden'); dots.forEach(d => d.setAttribute('visibility', 'hidden')); note.hidden = true; };
    svg.addEventListener('pointermove', move); svg.addEventListener('pointerdown', move); svg.addEventListener('pointerleave', off); box.append(svg, note);
    if (series.length > 1) box.append(h('div', 'legend', ...series.map(s => h('span', '', h('i', s.cls), s.name)))); return box;
  }

  /** Punktwolke vorher/nachher. points: [[x, y, chosen, text]] */
  function scatter({ points, xName, yName, width = 352, height = 220, label }) {
    const box = h('div', 'chart'), svg = el('svg', { viewBox: `0 0 ${width} ${height}`, role: 'img', 'aria-label': label }), L = 26, R = 8, T0 = 22, B = 34, all = points.flatMap(p => [p[0], p[1]]), lo = Math.min(-0.5, ...all) - 0.1, hi = Math.max(1, ...all) + 0.1;
    const X = v => L + (width - L - R) * (v - lo) / (hi - lo), Y = v => T0 + (height - T0 - B) * (1 - (v - lo) / (hi - lo)); for (const v of ticks(lo, hi, 4)) { svg.append(el('line', { x1: X(v), x2: X(v), y1: T0, y2: height - B, class: v === 0 ? 'grid base' : 'grid' }), el('line', { x1: L, x2: width - R, y1: Y(v), y2: Y(v), class: v === 0 ? 'grid base' : 'grid' })); const a = el('text', { x: X(v), y: height - B + 14, class: 'tick', 'text-anchor': 'middle' }), b = el('text', { x: L - 7, y: Y(v) + 4, class: 'tick', 'text-anchor': 'end' }); a.textContent = b.textContent = OfficeModel.fmt.num(v, v % 1 ? 1 : 0); svg.append(a, b); }
    const xt = el('text', { x: width - R, y: height - 4, class: 'tick', 'text-anchor': 'end' }), yt = el('text', { x: 0, y: 12, class: 'tick' }); xt.textContent = xName; yt.textContent = yName; svg.append(xt, yt);
    const note = h('div', 'tip'); note.hidden = true; const dots = [...points].sort((a, b) => a[2] - b[2]).map(p => { const c = el('circle', { cx: X(p[0]), cy: Y(p[1]), r: p[2] ? 5 : 4, class: p[2] ? 'dot a' : 'dot quiet' }); svg.append(c); return [c, p]; });
    const move = e => { const r = svg.getBoundingClientRect(), mx = (e.clientX - r.left) / r.width * width, my = (e.clientY - r.top) / r.height * height; let best = null, d = 400; for (const [, p] of dots) { const q = (X(p[0]) - mx) ** 2 + (Y(p[1]) - my) ** 2; if (q < d) { d = q; best = p; } } if (!best) { note.hidden = true; return; } note.replaceChildren(h('b', '', best[3]), h('span', '', `${xName} ${OfficeModel.fmt.num(best[0], 2)}`), h('span', '', `${yName} ${OfficeModel.fmt.num(best[1], 2)}`)); note.hidden = false; const w = note.offsetWidth, q = X(best[0]) / width * r.width; note.style.left = Math.max(0, Math.min(r.width - w, q > r.width / 2 ? q - w - 10 : q + 10)) + 'px'; };
    svg.addEventListener('pointermove', move); svg.addEventListener('pointerdown', move); svg.addEventListener('pointerleave', () => note.hidden = true); box.append(svg, note); return box;
  }
  window.OfficeCharts = { line, scatter, h, el, ticks };
})();
