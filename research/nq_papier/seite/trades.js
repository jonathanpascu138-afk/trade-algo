// Reiter "Trades": jeder Trade im 5-Minuten-Chart. Daten: trades.json (Test 2026) und papier.json (ab 28.12.2026).
{
  const $ = (id) => document.getElementById(id), NS = 'http://www.w3.org/2000/svg';
  const S = (n, a = {}, t) => { const e = document.createElementNS(NS, n); for (const k in a) e.setAttribute(k, a[k]); if (t != null) e.textContent = t; return e; };
  const uhr = (m) => `${String(Math.floor((570 + m) / 60)).padStart(2, '0')}:${String((570 + m) % 60).padStart(2, '0')}`, pkt = (x) => x.toLocaleString('de-DE', { maximumFractionDigits: 0 });
  const R = (r) => (r < 0 ? '−' : '+') + Math.abs(r).toLocaleString('de-DE', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + ' R', tagText = (t) => { const [j, m, d] = t.split('-').map(Number); return new Date(j, m - 1, d).toLocaleDateString('de-DE', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' }); };
  const wahl = { strat: 'alle', erg: 'alle', trend: true }; let ALLE = [], liste = [], jetzt = null;
  const grund = (t, b) => t.s === 'Rauschzone' ? `Der Kurs lag ${t.d > 0 ? 'über' : 'unter'} der Rauschzone und ${t.d > 0 ? 'über' : 'unter'} dem VWAP.` : `Der Kurs lief von der Eröffnung um die halbe Spanne des Vortags nach ${t.d > 0 ? 'oben' : 'unten'}.`;
  const ENDE = { Stop: 'Der Stop wurde erreicht.', BE: 'Der Kurs kam zum Einstieg zurück, der Stop lag schon auf Break-even.', Ziel: 'Das Ziel mit RR 4 wurde erreicht.', Zeit: 'Handelsschluss, Trade beendet.', Zone: 'Der Kurs fiel in die Rauschzone zurück oder drehte.' };
  function chart(svg = $('tchart'), z = jetzt, max = 480) {
    const { b, t } = z, w = svg.clientWidth, h = Math.max(300, Math.min(max, w * .5)), rechts = 58, unten = 24, oben = 14; if (!w) return;
    svg.setAttribute('height', h); svg.replaceChildren();
    const rel = (x) => x - b.p, ziel = rel(t.ein + t.d * 4 * t.st), stop = rel(t.ein - t.d * t.st), ein = rel(t.ein), aus = rel(t.aus);
    let lo = Math.min(stop, ...b.k.map((k) => k[2])), hi = Math.max(stop, ...b.k.map((k) => k[1])); const sp = hi - lo, zeigZiel = ziel > lo - sp * .5 && ziel < hi + sp * .5; if (zeigZiel) { lo = Math.min(lo, ziel); hi = Math.max(hi, ziel); } lo -= sp * .04; hi += sp * .04;
    const X = (m) => m / 390 * (w - rechts), Y = (v) => oben + (hi - v) / (hi - lo) * (h - oben - unten), L = (x1, y1, x2, y2, c, a = {}) => svg.append(S('line', { x1, y1, x2, y2, stroke: c, ...a }));
    const roh = (hi - lo) / 5, p10 = 10 ** Math.floor(Math.log10(roh)), schritt = [1, 2, 5, 10].map((x) => x * p10).find((x) => x >= roh);
    for (let v = Math.ceil((lo + b.p) / schritt) * schritt; v < hi + b.p; v += schritt) { L(0, Y(rel(v)), w - rechts, Y(rel(v)), 'var(--linie)'); svg.append(S('text', { x: w - rechts + 8, y: Y(rel(v)) + 4 }, pkt(v))); }
    for (let m = 30; m <= 390; m += w < 600 ? 120 : 60) svg.append(S('text', { x: Math.min(X(m), w - rechts), y: h - 6, 'text-anchor': m > 380 ? 'end' : 'middle' }, uhr(m)));
    const pfad = (i, ab = 0) => 'M' + b.k.slice(ab).map((k, j) => `${X((j + ab) * 5 + 2.5).toFixed(1)},${Y(k[i]).toFixed(1)}`).join('L');
    if (t.s === 'Rauschzone') { svg.append(S('path', { d: pfad(4) + 'L' + b.k.map((k, j) => `${X(j * 5 + 2.5).toFixed(1)},${Y(k[5]).toFixed(1)}`).reverse().join('L') + 'Z', fill: 'var(--r)', 'fill-opacity': .13 }), S('path', { d: pfad(6, 1), fill: 'none', stroke: 'var(--fonds)', 'stroke-width': 1.5 })); }
    else for (const v of [b.u, b.n]) if (v > lo && v < hi) L(0, Y(v), X(150), Y(v), 'var(--r)', { 'stroke-width': 1.5 });
    const x1 = X(t.a), x2 = Math.max(X(t.e), x1 + 3), gut = t.r > 0; svg.append(S('rect', { x: x1, width: x2 - x1, y: Math.min(Y(ein), Y(aus)), height: Math.max(1, Math.abs(Y(ein) - Y(aus))), fill: gut ? 'var(--plus)' : 'var(--minus)', 'fill-opacity': .2 }));
    const br = Math.max(1.5, X(5) * .62); b.k.forEach((k, j) => { const x = X(j * 5 + 2.5), c = k[3] >= k[0] ? '#7f93aa' : '#475567'; L(x, Y(k[1]), x, Y(k[2]), c); svg.append(S('rect', { x: x - br / 2, width: br, y: Y(Math.max(k[0], k[3])), height: Math.max(1, Math.abs(Y(k[0]) - Y(k[3]))), fill: c })); });
    const xb = t.be == null ? x2 : X(t.be); L(x1, Y(stop), xb, Y(stop), 'var(--minus)', { 'stroke-width': 2, 'stroke-dasharray': '5 4' }); if (t.be != null) { L(xb, Y(stop), xb, Y(ein), 'var(--minus)', { 'stroke-width': 2, 'stroke-dasharray': '5 4' }); L(xb, Y(ein), x2, Y(ein), 'var(--minus)', { 'stroke-width': 2, 'stroke-dasharray': '5 4' }); }
    if (zeigZiel) L(x1, Y(ziel), x2, Y(ziel), 'var(--plus)', { 'stroke-width': 2, 'stroke-dasharray': '5 4' });
    const text = (x, y, s, c) => { const links = x > (w - rechts) * .72; svg.append(S('text', { x: links ? x - 8 : x + 8, y: Math.max(12, Math.min(h - unten - 4, y)), 'text-anchor': links ? 'end' : 'start', style: `fill:${c};paint-order:stroke;stroke:var(--box);stroke-width:4px` }, s)); };
    if (zeigZiel) text(x1, Y(ziel) + (t.d > 0 ? 15 : -7), 'Ziel RR 4', 'var(--plus)'); text(x1, Y(stop) + (t.d > 0 ? 15 : -7), 'Stop', 'var(--minus)');
    const ye = Y(ein), q = t.d > 0 ? 1 : -1; svg.append(S('path', { d: `M${x1},${ye}l-8,${14 * q}h16z`, fill: 'var(--ink)', stroke: 'var(--box)' }), S('circle', { cx: x2, cy: Y(aus), r: 6, fill: gut ? 'var(--plus)' : 'var(--minus)', stroke: 'var(--ink)', 'stroke-width': 2 }));
    svg.setAttribute('aria-label', `${t.s}, ${t.d > 0 ? 'Long' : 'Short'}, Einstieg ${uhr(t.a)}, Ausstieg ${uhr(t.e)}, ${R(t.r)}`);
  }
  function streifen() {
    const svg = $('tstreifen'), b = Math.max(8, Math.min(22, ($('tstreifenbox').clientWidth - 2) / Math.max(1, liste.length))), h = 110, y = (r) => 78 - r * 17; svg.setAttribute('width', b * liste.length); svg.setAttribute('height', h); svg.replaceChildren(S('line', { x1: 0, x2: b * liste.length, y1: y(0), y2: y(0), stroke: 'var(--linie)' }));
    liste.forEach((z, i) => { const r = z.t.r, an = z === jetzt; svg.append(S('rect', { x: i * b + 1, width: b - 2, y: Math.min(y(0), y(r)), height: Math.max(2, Math.abs(y(r) - y(0))), fill: r > 0 ? 'var(--plus)' : 'var(--minus)', 'fill-opacity': an ? 1 : .45, stroke: an ? 'var(--ink)' : 'none' })); const f = S('rect', { class: 'fang', x: i * b, width: b, y: 0, height: h, fill: 'transparent' }); f.append(S('title', {}, `${z.tag} ${z.t.s} ${R(r)}`)); f.addEventListener('click', () => zeige(z)); svg.append(f); });
    const i = liste.indexOf(jetzt), box = $('tstreifenbox'); if (i >= 0) box.scrollLeft = i * b - box.clientWidth / 2;
  }
  function zeige(z) {
    jetzt = z; const { t, b } = z, i = liste.indexOf(z), el = (n, x, c) => { const e = document.createElement(n); e.textContent = x; if (c) e.className = c; return e; };
    $('ttitel').replaceChildren(`${t.s} ${t.d > 0 ? 'Long' : 'Short'} `, el('span', R(t.r), t.r > 0 ? 'plus' : 'minus')); $('ttag').textContent = `${tagText(z.tag)}. Trade ${i + 1} von ${liste.length}${z.papier ? ', Papier-Handel' : ', aus dem Test'}. Zeiten in New York.`;
    const P = [['var(--ink)', `${uhr(t.a)} Einstieg bei ${pkt(t.ein)}`, grund(t, b)], ['var(--minus)', `Stop ${pkt(t.ein - t.d * t.st)}, Ziel ${pkt(t.ein + t.d * 4 * t.st)}`, `Stop ${pkt(t.st)} Punkte entfernt, Ziel viermal so weit.` + (t.be != null ? ` Um ${uhr(t.be)} waren 1,5 RR erreicht, danach lag der Stop auf dem Einstieg.` : '')], [t.r > 0 ? 'var(--plus)' : 'var(--minus)', `${uhr(t.e)} Ausstieg bei ${pkt(t.aus)}`, `${ENDE[t.g] || t.g} ${R(t.r)} sind bei 500 $ Risiko etwa ${t.r < 0 ? '−' : '+'}${pkt(Math.abs(t.r * 500))} $.`]];
    if (t.s === 'Rauschzone') P.push(['var(--r)', t.f ? 'Trend-Filter: erlaubt' : 'Trend-Filter: nicht handeln', `Die Eröffnung lag bei ${pkt(b.p)}, der 20-Tage-Durchschnitt bei ${pkt(b.ma)}. Der Trade ${t.f ? 'geht mit' : 'ginge gegen'} den Trend.`]);
    $('tschritte').replaceChildren(...P.map(([c, a, x]) => { const li = document.createElement('li'); li.style.setProperty('--c', c); li.append(el('b', a), el('p', x)); return li; }));
    $('tleg1').hidden = t.s !== 'Rauschzone'; $('tleg2').hidden = t.s === 'Rauschzone'; $('tvor').disabled = i <= 0; $('tnach').disabled = i >= liste.length - 1; chart(); streifen();
  }
  function filtern() {
    liste = ALLE.filter(({ t }) => (wahl.strat === 'alle' || t.s === wahl.strat) && (wahl.erg === 'alle' || (wahl.erg === 'plus') === t.r > 0) && (!wahl.trend || t.f)); document.querySelectorAll('#v-trades [data-w]').forEach((x) => x.setAttribute('aria-pressed', x.dataset.w === 'trend' ? wahl.trend : wahl[x.dataset.w] === x.dataset.v));
    const n = liste.length, s = liste.reduce((a, z) => a + z.t.r, 0), g = liste.filter((z) => z.t.r > 0).length; $('tsumme').textContent = n ? `${n} Trades, ${R(s)}, ${Math.round(g / n * 100)} % im Plus. Jeder Balken ist ein Trade, antippen zum Öffnen.` : 'Kein Trade passt zu dieser Auswahl.'; if (n) zeige(liste.includes(jetzt) ? jetzt : liste.at(-1)); else $('tstreifen').replaceChildren();
  }
  document.querySelectorAll('#v-trades [data-w]').forEach((x) => x.addEventListener('click', () => { if (x.dataset.w === 'trend') wahl.trend = !wahl.trend; else wahl[x.dataset.w] = x.dataset.v; filtern(); }));
  const gehe = (d) => { const z = liste[liste.indexOf(jetzt) + d]; if (z) zeige(z); }; $('tvor').addEventListener('click', () => gehe(-1)); $('tnach').addEventListener('click', () => gehe(1));
  addEventListener('keydown', (e) => { if ($('v-trades').hidden || !jetzt) return; if (e.key === 'ArrowLeft') gehe(-1); if (e.key === 'ArrowRight') gehe(1); });
  const hole = (f) => fetch(f + '?' + Date.now(), { cache: 'no-store' }).then((r) => (r.ok ? r.json() : null)).catch(() => null);
  const bereit = Promise.all([hole('trades.json'), hole('papier.json')]).then(([a, p]) => {
    const auf = (o, papier) => Object.keys(o || {}).sort().flatMap((tag) => o[tag].t.map((t) => ({ tag, t, b: o[tag], papier }))), neu = p?.bilder || {}, alt = Object.fromEntries(Object.entries(a || {}).filter(([k]) => !neu[k])); ALLE = [...auf(alt, false), ...auf(neu, true)];
    if (!ALLE.length) { $('ttitel').textContent = 'Die Trades konnten nicht geladen werden.'; return { ALLE, p }; } filtern(); let breit = 0; const tro = new ResizeObserver(() => { const w = $('tchart').clientWidth; if (w && w !== breit) { breit = w; chart(); streifen(); } }); tro.observe($('tchart'));
    return { ALLE, p };
  });
  window.Trades = { bereit, chart, grund, ENDE, uhr, R, pkt };
}
