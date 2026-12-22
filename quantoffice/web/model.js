/* Rechenkern der Seite: das Demo-Konto, die Wetten der Figuren und die deutsche Uhr.
   Kein HTML, kein 3D, deshalb einzeln testbar (tests/test_office_page.py). */
(function (root) {
  'use strict';
  const ZONE = 'Europe/Berlin', two = x => String(x).padStart(2, '0');

  // ---------- deutsche Schreibweise ----------
  const nf = [0, 1, 2, 3, 4, 5, 6, 7, 8].map(d => new Intl.NumberFormat('de-DE', { minimumFractionDigits: d, maximumFractionDigits: d }));
  const num = (x, d = 0) => nf[d].format(Math.abs(x) < 0.5 * 10 ** -d ? 0 : x).replace('-', '−');
  const fmt = {
    num, pct: (x, d = 0) => num(100 * x, d) + ' %',
    price: p => (p >= 1000 ? num(p) : p >= 10 ? num(p, 2) : p >= 0.1 ? num(p, 4) : p >= 0.001 ? num(p, 6) : num(p, 8)) + ' $',
    size: x => new Intl.NumberFormat('de-DE', { maximumSignificantDigits: 5 }).format(Math.abs(x)),
  };
  const plain = c => c.replace(/USDT$/, '').replace(/^1000+/, '');              // 1000PEPE heißt im Demo-Konto PEPE

  function load(D) {
    const d = D.demo || null, M = { D, fmt, demo: d };

    // ---------- Uhr ----------
    const part = (when, how) => new Intl.DateTimeFormat('de-DE', { timeZone: ZONE, ...how }).format(when);
    M.hour = (when = new Date()) => { const [h, m] = part(when, { hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).split(':'); return +h + m / 60; };
    M.time = (when = new Date()) => { const h = M.hour(when); return `${two(Math.floor(h))}:${two(Math.round(h % 1 * 60))}`; };
    M.long = (when = new Date()) => part(when, { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' });
    M.short = (when = new Date()) => part(when, { day: '2-digit', month: '2-digit' });
    M.stamp = iso => { const w = new Date(iso); return `${M.short(w)} ${M.time(w)}`; };
    M.running = (when = new Date()) => { const h = M.hour(when) % 4; return h >= 7 / 60 && h < 17 / 60; };      // der Lauf startet alle vier Stunden um Minute 7
    M.nextRun = (when = new Date()) => { const h = M.hour(when), k = 4 * Math.floor(h / 4); return `${two((h % 4 < 7 / 60 ? k : k + 4) % 24)}:07`; };
    M.month = part(new Date(D.meta.month + '-15T12:00:00Z'), { month: 'long', year: 'numeric' });

    // ---------- Figuren und Positionen ----------
    M.workers = D.workers.map((w, i) => ({ ...w, i, holds: w.holds.map(([name, side, why]) => ({ coin: plain(name), side, why })) }));
    M.byKey = Object.fromEntries(M.workers.map(w => [w.key, w]));
    const coin = e => e.replace(/USD$/, ''), who = (c, side) => M.workers.filter(w => w.holds.some(q => q.coin === c && q.side === side));
    M.positions = (d?.positions || []).map(([e, n, from, to, gain]) => ({ coin: coin(e), side: Math.sign(n), size: Math.abs(n), from, to, gain, who: who(coin(e), Math.sign(n)) }))
      .sort((a, b) => b.size * b.to - a.size * a.to);
    /** Die Positionen im Demo-Konto, auf die auch diese Figur setzt, und die Wetten, die dort nicht stehen. */
    M.bets = w => M.positions.filter(q => q.who.includes(w)).map(q => ({ ...q, why: w.holds.find(o => o.coin === q.coin && o.side === q.side).why }));
    M.missing = w => w.holds.filter(o => !M.positions.some(q => q.coin === o.coin && q.side === o.side));
    M.gain = w => M.bets(w).reduce((s, q) => s + q.gain, 0);
    M.orders = (d?.log || []).map(([at, e, n, level]) => ({ at, coin: coin(e), n, level }));
    /** Echte Orders zum Vorspielen im Büro, älteste zuerst: nur solche, hinter denen noch jemand steht. */
    M.replay = M.orders.map(o => ({ ...o, who: who(o.coin, Math.sign(o.n)) })).filter(o => o.who.length).reverse();
    M.last = (d?.orders || []).map(([e, a, b, , why]) => ({ coin: coin(e), from: a, to: b, why }));

    // ---------- Geld ----------
    M.cash = (x, sign) => { const v = Math.abs(x) < 0.005 ? 0 : x; return (sign && v > 0 ? '+' : '') + new Intl.NumberFormat('de-DE', { style: 'currency', currency: d?.currency || 'EUR' }).format(v).replace('-', '−'); };
    M.tone = x => x >= 0.005 ? 'up' : x <= -0.005 ? 'down' : '';

    M.hours = (w, when = new Date()) => {                                      // Uhrzeiten der Entscheidungen in deutscher Zeit, Sommer wie Winter
      if (w.step === 1) return 'jede Stunde';
      const noon = new Date(when); noon.setUTCHours(12, 0, 0, 0); const z = Math.round(M.hour(noon)) - 12, out = [];
      for (let k = w.offset; k < 24; k += w.step) out.push((k + z) % 24);
      return out.sort((a, b) => a - b).map(x => `${two(x)}:00`).join(', ');
    };
    return M;
  }

  root.OfficeModel = { load, fmt };
  if (typeof module === 'object' && module.exports) module.exports = root.OfficeModel;
})(typeof window === 'undefined' ? globalThis : window);
