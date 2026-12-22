/* Rechenkern der Seite. Entpackt data.json und beantwortet Fragen wie
   "Was hält Kenji am 3. Mai um 9 Uhr?". Kein HTML, kein 3D, deshalb einzeln testbar
   (tests/test_office_page.py vergleicht die Antworten mit den Zahlen aus Python).
   Zeit = Stunden seit Beginn des Jahres 2026, UTC. Angezeigt wird immer deutsche Zeit. */
(function (root) {
  'use strict';

  const running = a => { let s = 0; const out = new Array(a.length); for (let i = 0; i < a.length; i++) out[i] = s += a[i]; return out; };

  // ---------- deutsche Schreibweise ----------
  const nf = [0, 1, 2, 3, 4, 5, 6].map(d => new Intl.NumberFormat('de-DE', { minimumFractionDigits: d, maximumFractionDigits: d }));
  const num = (x, d = 0) => nf[d].format(Math.abs(x) < 0.5 * 10 ** -d ? 0 : x).replace('-', '−');
  const plus = (x, d = 0) => (x >= 0.5 * 10 ** -d ? '+' : '') + num(x, d);
  const fmt = {
    num, plus,
    usd: x => num(x) + ' $',
    gain: x => plus(x) + ' $',
    pct: (x, d = 1) => num(100 * x, d) + ' %',
    pctGain: (x, d = 1) => plus(100 * x, d) + ' %',
    price: p => (p >= 1000 ? num(p) : p >= 10 ? num(p, 2) : p >= 0.1 ? num(p, 4) : num(p, 6)) + ' $',
    tick: p => new Intl.NumberFormat('de-DE', { maximumSignificantDigits: 4 }).format(p).replace('-', '−') + ' $',
    span: h => h < 1 ? 'unter 1 Stunde' : h < 48 ? `${Math.round(h)} ${Math.round(h) === 1 ? 'Stunde' : 'Stunden'}` : `${num(h / 24)} Tage`,
  };
  const MONTHS = ['Januar', 'Februar', 'März', 'April', 'Mai', 'Juni', 'Juli', 'August', 'September', 'Oktober', 'November', 'Dezember'];
  const DAYS = ['Sonntag', 'Montag', 'Dienstag', 'Mittwoch', 'Donnerstag', 'Freitag', 'Samstag'];

  function load(D) {
    const T = D.meta.hours, cap = D.meta.capital, t0 = Date.parse(D.meta.from + 'T00:00:00Z');
    const M = { D, T, cap, fmt };
    const clamp = (h, hi = T) => Math.max(0, Math.min(hi, h));

    // ---------- Uhr ----------
    const sunday = (y, m) => { const d = new Date(Date.UTC(y, m + 1, 0, 1)); return (d - d.getUTCDay() * 864e5 - t0) / 36e5; };   // letzter Sonntag im Monat, 1 Uhr UTC
    const summer = {}; for (let y = 2026, z = new Date(t0 + T * 36e5).getUTCFullYear() + 1; y <= z; y++) summer[y] = [sunday(y, 2), sunday(y, 9)];
    M.zone = h => { const s = summer[new Date(t0 + h * 36e5).getUTCFullYear()] || [1 / 0, 1 / 0]; return h >= s[0] && h < s[1] ? 2 : 1; };   // Stunden vor UTC
    M.local = h => {
      const d = new Date(t0 + (h + M.zone(h)) * 36e5);
      return { hour: d.getUTCHours() + d.getUTCMinutes() / 60, day: d.getUTCDate(), month: d.getUTCMonth(), year: d.getUTCFullYear(), week: d.getUTCDay() };
    };
    const two = x => String(x).padStart(2, '0');
    M.time = h => { const l = M.local(h); return `${two(Math.floor(l.hour))}:${two(Math.round((l.hour % 1) * 60) % 60)}`; };
    const thisYear = M.local(T - 2).year;                                      // andere Jahre werden dazugeschrieben
    M.day = h => { const l = M.local(h); return `${l.day}. ${MONTHS[l.month]}` + (l.year < thisYear ? ` ${l.year}` : ''); };
    M.shortDay = h => { const l = M.local(h); return `${two(l.day)}.${two(l.month + 1)}.` + (l.year < thisYear ? String(l.year).slice(2) : ''); };
    M.long = h => { const l = M.local(h); return `${DAYS[l.week]}, ${l.day}. ${MONTHS[l.month]} ${l.year}`; };
    M.last = `${M.day(T)}, ${M.time(T)} Uhr`;                                  // letzte Stunde mit Kursen
    M.fixed = D.meta.fixed ?? T;                                               // bis hierher echte Perp-Kurse, danach vorläufig
    M.dayStart = h => Math.floor(h / 24) * 24;
    M.utc = h => new Date(t0 + h * 36e5);
    M.hourOf = (iso) => (Date.parse(iso + 'T00:00:00Z') - t0) / 36e5;
    M.months = MONTHS;

    // ---------- Team ----------
    const equity = running(D.team.equity);
    M.equity = h => h < 1 ? cap : equity[Math.floor(clamp(h)) - 1];
    let peak = cap; const peaks = equity.map(x => peak = Math.max(peak, x));
    M.drawdown = h => h < 1 ? 0 : M.equity(h) / Math.max(cap, peaks[Math.floor(clamp(h)) - 1]) - 1;
    const btc = running(D.team.bitcoin_daily);
    M.bitcoin = h => { const i = h >= T ? btc.length - 1 : Math.min(Math.floor(clamp(h) / 24), btc.length - 1); return btc[i] / btc[0]; };   // 1 = Startkurs

    // ---------- Coins ----------
    M.coins = new Map(D.coins.map(c => [c.id, { ...c, v: running(c.v) }]));
    M.price = (id, h) => {
      const c = M.coins.get(id); if (!c) return NaN;
      const x = Math.max(0, Math.min(c.v.length - 1, (h - c.from) / c.step)), i = Math.floor(x), j = Math.min(i + 1, c.v.length - 1);
      return c.ref * (c.v[i] + (c.v[j] - c.v[i]) * (x - i)) / 1e4;
    };

    // ---------- Figuren ----------
    const months = D.boss.months;
    M.starts = months.map(m => M.hourOf(m + '-01')).filter(h => h >= 0);               // Stunde, in der ein Monat des Prüfungsjahres beginnt
    M.monthIndex = h => { const d = M.utc(clamp(h, T - 1)); return Math.max(0, months.indexOf(`${d.getUTCFullYear()}-${two(d.getUTCMonth() + 1)}`)); };
    const unpack = (r, w) => {
      const [coin, side, start, end, open, pnl, cost, funding, size, reason, flat] = r;
      const steps = []; let at = start;
      for (let i = 0; i < flat.length; i += 4) { at += flat[i]; steps.push({ h: at, size: flat[i + 1], pnl: flat[i + 2], order: flat[i + 3] }); }
      return { w, coin, side, start, end, open: !!open, pnl, cost, funding, size, reason, steps, name: M.coins.get(coin)?.name ?? '?' };
    };
    M.workers = D.workers.map((raw, i) => {
      const w = { ...raw, i, total: running(raw.pnl), practiceTotal: raw.practice ? running(raw.practice) : null };
      w.trades = raw.trades.map(r => unpack(r, w));
      w.practiceTrades = (raw.practice_trades || []).map(r => unpack(r, w));
      const spread = s => { let q = 0, n = 0; for (let h = 24; h <= T; h += 24) { const x = s[h - 1] - (h > 24 ? s[h - 25] : 0); if (x) { q += x * x; n++; } } return n ? Math.sqrt(q / n) : 0; };
      w.usual = spread(w.total) || 1;                                          // übliche Tagesbewegung in $
      w.usualPractice = w.practiceTotal ? spread(w.practiceTotal) || 1 : 1;
      return w;
    });
    M.byKey = Object.fromEntries(M.workers.map(w => [w.key, w]));
    M.budget = (w, h) => D.boss.budget[M.monthIndex(h)][w.i];
    M.alloc = (w, h) => D.boss.alloc[M.monthIndex(h)][w.i];
    M.grade = (w, h) => D.boss.grades[M.monthIndex(h)][w.i];
    M.benched = (w, h) => M.alloc(w, h) === 0;

    const at = (series, h) => h < 1 ? 0 : series[Math.floor(clamp(h)) - 1];
    M.pnl = (w, h) => at(w.total, h);
    M.today = (w, h) => {                                                      // Tageskerze: Start 0, Stand, Tief, Hoch
      const practice = M.benched(w, h) && !!w.practiceTotal, s = practice ? w.practiceTotal : w.total;
      h = clamp(h); const a = M.dayStart(Math.max(0, h - 1e-6)), first = at(s, a);
      let lo = 0, hi = 0, x = 0;
      for (let k = a + 1; k <= Math.floor(h); k++) { x = s[k - 1] - first; lo = Math.min(lo, x); hi = Math.max(hi, x); }
      return { now: x, low: lo, high: hi, practice, usual: practice ? w.usualPractice : w.usual };
    };

    // Stand eines Trades zur Stunde h. An jeder Order ist der Gewinn exakt bekannt; dazwischen wird er über den
    // Kurs fortgeschrieben und so verschoben, dass er die nächste bekannte Zahl genau trifft.
    M.live = (t, h) => {
      if (!t.open && h >= t.end) return { size: 0, pnl: t.pnl, done: true };
      let i = 0; while (i + 1 < t.steps.length && t.steps[i + 1].h <= h) i++;
      const s = t.steps[i], next = t.steps[i + 1] || { h: Math.min(t.end, T), pnl: t.pnl };
      const still = t.w.pair;                         // beim Zinsgeschäft ist der Kurs egal
      const move = x => still ? 0 : M.price(t.coin, x) / M.price(t.coin, s.h) - 1;
      const guess = x => s.pnl + t.side * s.size * move(x), part = next.h > s.h ? Math.min(1, (h - s.h) / (next.h - s.h)) : 1;
      return { size: s.size * (1 + move(h)), pnl: guess(h) + (next.pnl - guess(next.h)) * part, done: false };
    };
    const list = (w, h) => M.benched(w, h) && w.practiceTrades.length ? w.practiceTrades : w.trades;
    M.isPractice = (w, h) => list(w, h) === w.practiceTrades && w.practiceTrades.length > 0;
    M.open = (w, h) => list(w, h).filter(t => t.start <= h && (t.open || h < t.end)).map(t => ({ t, ...M.live(t, h) })).sort((a, b) => b.size - a.size);
    M.count = (w, h) => { let n = 0; for (const t of list(w, h)) if (t.start <= h && (t.open || h < t.end)) n++; return n; };
    M.closed = (w, h) => list(w, h).filter(t => !t.open && t.end <= h).sort((a, b) => b.end - a.end);
    M.started = (w, h) => list(w, h).filter(t => t.start <= h);

    // Alle Orders einer Figur, zeitlich sortiert
    const word = (t, i) => i === 0 ? 'entry' : t.steps[i].size === 0 ? 'exit' : t.side * t.steps[i].order > 0 ? 'more' : 'less';
    for (const w of M.workers) {
      const all = [];
      for (const t of w.trades) t.steps.forEach((s, i) => { if (Math.abs(s.order) >= 1) all.push({ h: s.h, t, usd: s.order, kind: word(t, i), pnl: s.pnl }); });
      w.orders = all.sort((a, b) => a.h - b.h || Math.abs(b.usd) - Math.abs(a.usd));
      w.orderHours = [...new Set(w.orders.map(o => o.h))];
    }
    const seek = (a, h, key = x => x) => { let lo = 0, hi = a.length; while (lo < hi) { const m = (lo + hi) >> 1; key(a[m]) < h ? lo = m + 1 : hi = m; } return lo; };
    M.orders = (w, a, b) => w.orders.slice(seek(w.orders, a, o => o.h), seek(w.orders, b, o => o.h));      // a <= h < b
    M.next = (w, h) => { let k = Math.ceil((h - w.offset + 1e-9) / w.step) * w.step + w.offset; return k < h ? k + w.step : k; };
    M.hours = (w, h) => {                                                      // Uhrzeiten der Entscheidungen in deutscher Zeit, Sommer wie Winter
      if (w.step === 1) return 'jede Stunde';
      const z = M.zone(h), out = []; for (let k = w.offset; k < 24; k += w.step) out.push((k + z) % 24);
      return out.sort((a, b) => a - b).map(x => `${two(x)}:00`).join(', ');
    };

    // Was in den letzten 24 Stunden vor h passiert ist: Gewinn, Bitcoin, Aufträge und wer vorn und hinten liegt
    const btcId = [...M.coins.values()].find(c => c.name === 'BTC')?.id;
    M.recent = h => {
      const a = Math.max(0, h - 24), active = M.workers.filter(w => !M.benched(w, h)), sums = (active.length ? active : M.workers).map(w => ({ w, sum: M.pnl(w, h) - M.pnl(w, a) })).sort((x, y) => y.sum - x.sum), gain = M.equity(h) - M.equity(a);
      return { gain, rate: gain / M.equity(a), bitcoin: btcId === undefined ? NaN : M.price(btcId, h) / M.price(btcId, a) - 1, orders: M.workers.reduce((n, w) => n + M.orders(w, a, h + 1e-9).length, 0), best: sums[0], worst: sums[sums.length - 1] };
    };

    // ---------- Risiko ----------
    M.brake = h => { let b = 1; for (const e of D.ruth.brake) { if (e[0] > h) break; b = e[2]; } return b; };
    M.gross = h => D.ruth.gross[Math.min(D.ruth.gross.length - 1, Math.floor(clamp(h) / 4))] / 100;

    // ---------- Sami ----------
    const deals = D.sami.trades.map(([a, b, side, entry, exit, pnl, why]) => ({ start: a / 60, end: b / 60, side, entry, exit, pnl, why }));
    M.sami = { equity: h => deals.reduce((s, t) => t.end <= h ? s + t.pnl : s, D.sami.capital), end: D.sami.equity.length, stop: deals[deals.length - 1].end, trades: deals };
    return M;
  }

  root.OfficeModel = { load, fmt, running };
  if (typeof module === 'object' && module.exports) module.exports = root.OfficeModel;
})(typeof window === 'undefined' ? globalThis : window);
