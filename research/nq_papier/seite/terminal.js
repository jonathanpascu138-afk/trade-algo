// Reiter "Terminal": Befehlszeile, Signale für den nächsten Tag (papier.json, Feld marken), Trades, Risiko, Konten.
{
  const $ = (id) => document.getElementById(id), T = window.Trades, { R, uhr, pkt } = T, NS = 'http://www.w3.org/2000/svg';
  const el = (n, a = {}, ...k) => { const e = document.createElement(n); for (const x in a) x === 'on' ? e.addEventListener('click', a.on) : a[x] != null && e.setAttribute(x, a[x]); e.append(...k.map((x) => (x instanceof Node ? x : String(x)))); return e; };
  const S = (n, a, t) => { const e = document.createElementNS(NS, n); for (const k in a) e.setAttribute(k, a[k]); if (t != null) e.textContent = t; return e; };
  const farbe = (v, t) => el('span', { class: v < 0 ? 'minus' : 'plus' }, t), tag = (t) => t.slice(8) + '.' + t.slice(5, 7) + '.', geld = (n) => (n < 0 ? '−' : '') + pkt(Math.abs(n)) + ' $', num = (s) => { s = String(s).trim(); if (/^-?\d{1,3}(\.\d{3})+(,\d+)?$/.test(s)) s = s.replace(/\./g, ''); return s === '' ? NaN : Number(s.replace(',', '.').replace('−', '-')); };
  const tab = (kopf, zeilen) => { const z = (n, c) => (c && c.z != null ? el(n, { class: 'z' }, c.z) : el(n, {}, c)); return el('table', {}, el('thead', {}, el('tr', {}, ...kopf.map((c) => z('th', c)))), el('tbody', {}, ...zeilen.map((r) => { const a = Array.isArray(r) ? { c: r } : r; return el('tr', { class: a.k, on: a.on }, ...a.c.map((c) => z('td', c))); }))); };
  const RISK = [['50K Combine', 500], ['50K Express', 350], ['150K Combine', 1300], ['150K Express', 800]], FREI = ['2027-01-01', '2027-01-18', '2027-02-15', '2027-03-26', '2027-05-31', '2027-06-18', '2027-07-05', '2027-09-06', '2027-11-25', '2027-12-24'], GRENZE = 17;
  let ALLE = [], p = {}, M = null, liste = [], jetzt = null, breit = 0, diff = 0, open = NaN; const plan = () => ALLE.filter((z) => z.t.f);
  try { diff = Number(localStorage.getItem('nq-diff')) || 0; } catch {}
  const sag = (t, falsch) => { $('taus').textContent = t; $('taus').className = falsch ? 'falsch' : ''; };

  /* Uhr */
  const teile = (tz) => Object.fromEntries(new Intl.DateTimeFormat('en-CA', { timeZone: tz, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23' }).formatToParts(new Date()).map((x) => [x.type, x.value]));
  const plus = (d, n) => new Date(Date.parse(d + 'T12:00:00Z') + n * 864e5).toISOString().slice(0, 10), offen = (d) => ![0, 6].includes(new Date(d + 'T12:00:00Z').getUTCDay()) && !FREI.includes(d);
  function lage() {
    const n = teile('America/New_York'), d = `${n.year}-${n.month}-${n.day}`, s = +n.hour * 3600 + +n.minute * 60 + +n.second; let P = [[570, 'Eröffnung'], ...Array.from({ length: 12 }, (_, i) => [600 + i * 30, 'Rauschzone prüfen']), [955, 'Volatilität schließen'], [960, 'Handelsschluss']];
    let t = d, x = offen(d) && P.find(([m]) => m * 60 > s); if (!x) { do t = plus(t, 1); while (!offen(t)); x = P[0]; }
    const r = Math.round((Date.parse(t) - Date.parse(d)) / 1000) + x[0] * 60 - s, h = Math.floor(r / 3600), zz = (v) => String(v).padStart(2, '0'); return { ny: `${n.hour}:${n.minute}:${n.second}`, auf: offen(d) && s >= 34200 && s < 57600, was: x[1], um: `${zz(Math.floor(x[0] / 60))}:${zz(x[0] % 60)}`, rest: `${h}:${zz(Math.floor(r % 3600 / 60))}:${zz(r % 60)}`, tag: t };
  }
  const TK = [['ny', 'New York'], ['de', 'Deutschland'], ['mk', 'US-Börse'], ['nx', 'Als Nächstes'], ['pr', 'Papier seit 28.12.'], ['ab', 'Unter dem Hoch'], ['nt', 'Payouts minus Gebühren']];
  $('ttick').append(...TK.map(([k, n]) => el('div', {}, el('small', { id: 'tk-' + k + '-n' }, n), el('b', { id: 'tk-' + k }, '…'))));
  function ticke() { const l = lage(), d = teile('Europe/Berlin'); $('tk-ny').textContent = l.ny; $('tk-de').textContent = `${d.hour}:${d.minute}:${d.second}`; $('tk-mk').textContent = l.auf ? 'offen' : 'zu'; $('tk-mk').className = l.auf ? 'plus' : 'leise'; $('tk-nx-n').textContent = `${l.was}, ${tag(l.tag)} ${l.um} NY`; $('tk-nx').textContent = 'in ' + l.rest; }

  /* Signale */
  function signale() {
    if (!M) { $('tsignal').textContent = 'Noch keine Marken geladen.'; return; }
    const an = Number.isFinite(open), o = an ? open - diff : M.schluss, lang = o > M.ma, z = (x) => ({ z: pkt(x + diff) }), up = Math.max(o, M.schluss), dn = Math.min(o, M.schluss), rest = M.zone.map(([m, s]) => [uhr(m), z(lang ? up * (1 + s) : dn * (1 - s))]);
    $('signach').textContent = `Kurse bis ${tag(M.nach)}`; $('topen').placeholder = pkt(M.schluss + diff);
    const L = (a, c, t) => el('div', { class: 'lampe' }, el('b', { class: c }, a), el('span', {}, t));
    const h = Math.ceil(rest.length / 2); $('tsignal').replaceChildren(
      ...(an ? [] : [el('p', { class: 'leise', style: 'margin-bottom:8px' }, 'Gerechnet mit dem letzten Schluss. Trage um 9:30 die echte Eröffnung ein.')]),
      L(lang ? 'Nur Long' : 'Nur Short', lang ? 'plus' : 'minus', `Rauschzone. 20-Tage-Durchschnitt bei ${pkt(M.ma + diff)}, Stop ${pkt(M.stopR)} Punkte.`),
      L(M.ruhig ? 'Aktiv' : 'Aus', M.ruhig ? 'plus' : 'leise', M.ruhig ? `Volatilität. Long ab ${pkt(o + M.halb + diff)}, Short ab ${pkt(o - M.halb + diff)}, bis 12:00. Stop ${pkt(M.stopV)} Punkte.` : 'Volatilität. Der letzte Tag war zu wild, kein Trade.'),
      el('p', { style: 'margin:10px 0 4px' }, `Rauschzone: ${lang ? 'Long, wenn der Kurs über der Marke und über dem VWAP liegt' : 'Short, wenn der Kurs unter der Marke und unter dem VWAP liegt'}`),
      tab(['Zeit NY', { z: 'Marke' }, { z: 'Zeit NY' }, { z: 'Marke' }], rest.slice(0, h).map((r, i) => [r[0], r[1], { z: rest[i + h][0] }, rest[i + h][1]])));
  }
  const stueck = (risk, st, express) => Math.min(150, Math.max(1, Math.floor(risk / (2 * st) + (express ? 0 : .5)))); // Combine: nächste ganze Zahl, Express: abrunden
  function kontrakte() { if (!M) return; $('tkontr').replaceChildren(tab(['Konto', { z: 'Ziel' }, { z: 'Rausch.' }, { z: 'Vola.' }], RISK.map(([n, r]) => { const x = (st) => { const k = stueck(r, st, n.includes('Express')); return el('span', {}, k, el('small', { class: 'leise', style: 'display:block;font-size:12px' }, geld(k * 2 * st))); }; return [n, { z: geld(r) }, { z: x(M.stopR) }, { z: M.ruhig ? x(M.stopV) : '–' }]; })), el('p', { class: 'leise', style: 'margin-top:10px' }, `Stop ${pkt(M.stopR)} Punkte bei Rauschzone, ${pkt(M.stopV)} bei Volatilität. 1 MNQ sind 2 $ je Punkt. Combine: auf die nächste ganze Zahl gerundet, Express: abgerundet.`), el('p', { class: 'leise', style: 'margin-top:6px' }, 'Tageslimit 50K: 1.000 $, das sind etwa zwei volle Stops in der Combine.')); }

  /* Trades */
  function zeige(z) {
    if (!z) return; jetzt = z; const t = z.t; $('pctitel').textContent = `Quant: ${t.s} ${t.d > 0 ? 'Long' : 'Short'}, ${tag(z.tag)}${z.tag.slice(0, 4)}`; $('pcinfo').replaceChildren(farbe(t.r, R(t.r)));
    $('pctext').textContent = `${uhr(t.a)} Einstieg ${pkt(t.ein)}, Stop ${pkt(t.ein - t.d * t.st)}, ${uhr(t.e)} Ausstieg ${pkt(t.aus)}. ${T.grund(t, z.b)} ${T.ENDE[t.g] || ''}` + (t.f ? '' : ' Gegen den Trend, der Plan lässt ihn aus.'); T.chart($('pchart'), z, 400);
    document.querySelectorAll('#tliste tr').forEach((r) => r.classList.toggle('an', r.dataset.i === String(ALLE.indexOf(z))));
  }
  function handel(l, name) { liste = l; $('tlinfo').textContent = `${name}: ${l.length} ${l.length === 1 ? 'Trade' : 'Trades'}, ${R(l.reduce((a, z) => a + z.t.r, 0))}`; const w = tab(['Tag', 'Zeit NY', 'Strategie', 'Seite', 'Ende', { z: 'Ergebnis' }], [...l].reverse().map((z) => ({ k: 'klick', on: () => zeige(z), c: [tag(z.tag), uhr(z.t.a), z.t.s, z.t.d > 0 ? 'Long' : 'Short', z.t.g === 'BE' ? 'Break-even' : z.t.g, { z: farbe(z.t.r, R(z.t.r)) }] }))); [...l].reverse().forEach((z, i) => { w.tBodies[0].rows[i].dataset.i = ALLE.indexOf(z); }); $('tliste').replaceChildren(w); $('tliste').scrollTop = 0; if (l.length) zeige(l.at(-1)); }
  const stat = (l) => { let c = 0, h = 0, dd = 0, s = 0, ms = 0; for (const z of l) { c += z.t.r; h = Math.max(h, c); dd = Math.max(dd, h - c); s = z.t.r > 0 ? 0 : s + 1; ms = Math.max(ms, s); } return { n: l.length, c, ab: h - c, dd, s, ms, tr: l.filter((z) => z.t.r > 0).length / Math.max(1, l.length) }; };
  function strategien() {
    const P = plan(), zeile = (n, l) => { const s = stat(l); return [n, { z: s.n }, { z: Math.round(s.tr * 100) + ' %' }, { z: farbe(s.c, R(s.c).replace(/,\d+/, (x) => x.slice(0, 2))) }]; }, mon = {}; for (const z of P) mon[z.tag.slice(0, 7)] = (mon[z.tag.slice(0, 7)] || 0) + z.t.r; const g = Math.max(...Object.values(mon).map(Math.abs), 1);
    $('tstrat').replaceChildren(tab(['Strategie', { z: 'Trades' }, { z: 'Treffer' }, { z: 'Summe' }], [zeile('Rauschzone', P.filter((z) => z.t.s === 'Rauschzone')), zeile('Volatilität', P.filter((z) => z.t.s !== 'Rauschzone')), zeile('Zusammen', P)]), el('div', { class: 'mon' }, ...Object.entries(mon).slice(-12).map(([m, v]) => el('div', { style: `--m:var(--${v < 0 ? 'minus' : 'plus'});--p:${Math.round(10 + Math.abs(v) / g * 35)}%` }, el('small', {}, new Date(m + '-15T12:00:00Z').toLocaleDateString('de-DE', { month: 'short' })), el('b', {}, (v < 0 ? '−' : '+') + Math.abs(v).toLocaleString('de-DE', { minimumFractionDigits: 1, maximumFractionDigits: 1 }))))), el('p', { class: 'leise', style: 'margin-top:6px' }, 'Monate in R.'));
  }
  function risiko() {
    const P = plan(), s = stat(P), svg = $('tkurve'), w = svg.clientWidth, h = 190; svg.replaceChildren(); if (w && P.length) {
      let c = 0, m = 0; const U = P.map((z) => { c += z.t.r; m = Math.max(m, c); return c - m; }), X = (i) => i / Math.max(1, U.length - 1) * w, Y = (v) => 18 - v / (GRENZE + 3) * (h - 28);
      svg.append(S('path', { d: `M0,${Y(0)}L` + U.map((v, i) => `${X(i).toFixed(1)},${Y(v).toFixed(1)}`).join('L') + `L${w},${Y(0)}Z`, fill: 'var(--fonds)', 'fill-opacity': .22, stroke: 'var(--fonds)' }), S('line', { x1: 0, x2: w, y1: Y(-GRENZE), y2: Y(-GRENZE), stroke: 'var(--minus)', 'stroke-dasharray': '5 4' }), S('text', { x: 0, y: Y(-GRENZE) - 6, style: 'fill:var(--minus)' }, `Warnung ab ${GRENZE} R`), S('text', { x: 0, y: 11 }, 'Hoch')); svg.setAttribute('aria-label', `Rückgang vom Hoch, jetzt ${s.ab.toFixed(1)} R`); }
    const e = (x) => x.toLocaleString('de-DE', { maximumFractionDigits: 1 }) + ' R'; $('trisk').replaceChildren(tab(['', { z: 'Jetzt' }, { z: 'Größter' }], [['Unter dem Hoch', { z: e(s.ab) }, { z: e(s.dd) }], ['Verluste in Folge', { z: s.s }, { z: s.ms }]]));
  }
  function konten() {
    const k = p.kasse || {}, K = p.konten || [], g = k.groesse === '150K' ? 3 : k.kauf > 0 && K.length > 3 ? 2 : K.length > 1 ? 1 : 0, r = (n, v) => [n, { z: v }]; $('tkonten').replaceChildren(el('div', { class: 'stuf' }, ...['1 Konto', '3 Konten', '5 Konten', '150K'].map((n, i) => el('div', { class: i === g ? 'an' : null }, n))),
      K.length ? tab(['Konto', { z: 'Stand' }, { z: 'Verloren bei' }], K.map((x) => [`${x.nr}: ${x.art}`, { z: farbe(x.stand, geld(x.stand)) }, { z: geld(x.grenze) }])) : el('p', { style: 'margin-bottom:8px' }, 'Das erste 50K-Konto startet am 28.12.2026.'), tab(['Bisher', { z: '' }], [r('Payouts', `${k.zahl || 0}, ${geld(k.payouts || 0)}`), r('Gebühren', geld(k.gebuehren || 0)), r('Bestanden / geplatzt', `${k.bestanden || 0} / ${k.geplatzt || 0}`)]), el('p', { class: 'leise', style: 'margin-top:8px' }, 'Payout-Chance im Test, 1 Konto, 1 Jahr: 92 %, nur seit 2025: 82 %.'));
  }

  /* Befehle */
  const setzOpen = (v) => { open = v; $('topen').value = Number.isFinite(v) ? pkt(v) : ''; signale(); }, setzDiff = (v) => { diff = v; $('tdiff').value = v ? String(v).replace('.', ',') : ''; try { localStorage.setItem('nq-diff', v); } catch {} signale(); };
  const B = {
    HILFE: ['zeigt alle Befehle', () => Object.entries(B).map(([k, [t]]) => k.padEnd(9) + t).join('\n')],
    HEUTE: ['Signale für den nächsten Handelstag', () => { if (!M) return '!Keine Marken geladen.'; const o = Number.isFinite(open) ? open - diff : M.schluss; return `Rauschzone nur ${o > M.ma ? 'Long' : 'Short'}, Volatilität ${M.ruhig ? 'aktiv' : 'aus'}${Number.isFinite(open) ? '' : '. Annahme: Eröffnung beim letzten Schluss'}.`; }],
    OPEN: ['OPEN 27950: Eröffnung eintragen', (a) => { const v = num(a); if (!(v > 1000)) return '!So geht es: OPEN 27950'; setzOpen(v); return B.HEUTE[1](); }],
    DIFF: ['DIFF 120: Abstand Future minus CFD', (a) => { const v = num(a); if (!Number.isFinite(v)) return '!So geht es: DIFF 120'; setzDiff(v); return `Alle Marken um ${pkt(v)} Punkte verschoben.`; }],
    RISIKO: ['RISIKO 400: Kontrakte für einen Betrag', (a) => { const v = num(a); if (!(v > 0) || !M) return '!So geht es: RISIKO 400'; const x = (n, s) => `${n}: ${stueck(v, s)} MNQ, echtes Risiko ${geld(stueck(v, s) * 2 * s)}`; return x('Rauschzone', M.stopR) + '\n' + (M.ruhig ? x('Volatilität', M.stopV) : 'Volatilität: nächster Tag aus'); }],
    TRADE: ['TRADE 20.11.2026: Trade an einem Tag', (a) => { const m = a.match(/^(\d{1,2})\.(\d{1,2})\.?(\d{4})?$/), d = m ? `-${m[2].padStart(2, '0')}-${m[1].padStart(2, '0')}` : a, x = ALLE.filter((z) => (m ? z.tag.endsWith(d) && (!m[3] || z.tag.startsWith(m[3])) : z.tag === d)); if (!a || !x.length) return '!An dem Tag gab es keinen Trade. So geht es: TRADE 20.11.2026'; handel(x, tag(x[0].tag)); return `${x.length} ${x.length === 1 ? 'Trade' : 'Trades'} an diesem Tag, ausgelassene zählen mit.`; }],
    LETZTER: ['letzter Trade', () => { handel(plan(), 'Plan'); return ''; }], BESTER: ['größter Gewinn', () => { handel(plan(), 'Plan'); zeige(plan().reduce((a, z) => (z.t.r > a.t.r ? z : a))); return ''; }], VERLUST: ['nur Verlierer', () => { handel(plan().filter((z) => z.t.r <= 0), 'Verlierer'); return ''; }], GEWINN: ['nur Gewinner', () => { handel(plan().filter((z) => z.t.r > 0), 'Gewinner'); return ''; }],
    RAUSCH: ['nur Rauschzone', () => { handel(plan().filter((z) => z.t.s === 'Rauschzone'), 'Rauschzone'); return ''; }], VOLA: ['nur Volatilität', () => { handel(plan().filter((z) => z.t.s !== 'Rauschzone'), 'Volatilität'); return ''; }], AUS: ['vom Trend-Filter ausgelassene Trades', () => { handel(ALLE.filter((z) => !z.t.f), 'Ausgelassen'); return ''; }],
    VOR: ['nächster Trade', () => { const z = liste[liste.indexOf(jetzt) + 1]; if (!z) return 'Das ist der letzte Trade der Liste.'; zeige(z); return ''; }], ZURÜCK: ['voriger Trade', () => { const z = liste[liste.indexOf(jetzt) - 1]; if (!z) return 'Das ist der erste Trade der Liste.'; zeige(z); return ''; }],
  };
  const alt = []; let ai = 0;
  function los(s) { s = s.trim().toUpperCase(); if (!s) return; alt.push(s); ai = alt.length; const [k, ...r] = s.split(/\s+/), n = B[k] ? k : Object.keys(B).find((x) => k.length > 1 && x.startsWith(k)); if (!n) return sag(`${k} kenne ich nicht. HILFE zeigt alle Befehle.`, true); if (!ALLE.length && !['HILFE', 'HEUTE', 'OPEN', 'DIFF', 'RISIKO'].includes(n)) return sag('Die Trades sind noch nicht geladen.', true); const a = B[n][1](r.join(' ')) || `${n}: fertig.`; a[0] === '!' ? sag(a.slice(1), true) : sag(a); }
  $('tform').addEventListener('submit', (e) => { e.preventDefault(); los($('tbefehl').value); $('tbefehl').value = ''; });
  $('tbefehl').addEventListener('keydown', (e) => { if (e.key !== 'ArrowUp' && e.key !== 'ArrowDown') return; e.preventDefault(); ai = Math.max(0, Math.min(alt.length, ai + (e.key === 'ArrowUp' ? -1 : 1))); $('tbefehl').value = alt[ai] || ''; });
  addEventListener('keydown', (e) => { if (e.key === '/' && !/INPUT|TEXTAREA/.test(document.activeElement.tagName) && !$('v-terminal').hidden) { e.preventDefault(); $('tbefehl').focus(); } });
  $('tknoepfe').append(...['HILFE', 'HEUTE', 'ZURÜCK', 'VOR', 'BESTER', 'GEWINN', 'VERLUST', 'RAUSCH', 'VOLA', 'AUS', 'LETZTER'].map((k) => el('button', { type: 'button', on: () => los(k) }, k)));
  $('topen').addEventListener('change', (e) => { const v = num(e.target.value); if (e.target.value.trim() && !(v > 1000)) return sag('Die Eröffnung muss eine Zahl wie 27950 sein.', true); setzOpen(v); sag(Number.isFinite(v) ? B.HEUTE[1]() : 'Eröffnung gelöscht.'); });
  $('tdiff').addEventListener('change', (e) => { const v = e.target.value.trim() ? num(e.target.value) : 0; if (!Number.isFinite(v)) return sag('Der Abstand muss eine Zahl sein.', true); setzDiff(v); });
  ticke(); setInterval(ticke, 1000);
  T.bereit.then((x) => {
    ALLE = x.ALLE; p = x.p || {}; M = p.marken || null; $('tk-pr').replaceChildren(farbe(p.summe || 0, R(p.summe || 0))); $('tk-ab').textContent = (p.abstand || 0).toLocaleString('de-DE') + ' R'; $('tk-nt').replaceChildren(farbe(p.netto || 0, geld(p.netto || 0)));
    setzDiff(diff); kontrakte(); konten(); if (ALLE.length) { handel(plan(), 'Plan'); strategien(); } else $('pctext').textContent = 'Die Trades konnten nicht geladen werden.'; sag('Bereit. Tippe HILFE oder drücke einen Knopf. Mit / springst du in die Befehlszeile.');
    const pro = new ResizeObserver(() => { const w = $('pchart').clientWidth; if (w && w !== breit) { breit = w; if (jetzt) T.chart($('pchart'), jetzt, 400); risiko(); } }); pro.observe($('pchart'));
  });
}
