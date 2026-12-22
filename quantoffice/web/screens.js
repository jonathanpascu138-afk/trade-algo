/* Alles, was im Büro leuchtet: Großbildschirm, Monitore, Server. Gezeigt werden dieselben Zahlen wie in den Akten. */
(function () {
  'use strict';
  const T = THREE, FONT = '"JetBrains Mono", ui-monospace, Menlo, monospace';
  const INK = '#1f1e1d', TEXT = '#faf9f5', SOFT = '#b0aea5', UP = '#7fcf95', DOWN = '#ff7f7f', GOLD = '#e08a6a';

  window.OfficeScreens = function (S, M, sim) {
    const { usd, gain, pct, pctGain, num } = M.fmt, mats = [];
    const text = (x, s, px, py, size, color, align = 'left', weight = 700) => { x.fillStyle = color; x.font = `${weight} ${size * 0.8}px ${FONT}`; x.textAlign = align; x.fillText(s, px, py); return x.measureText(s).width; };
    const curve = (x, f, n, X, Y, W, H, color, width, lo, hi, fill) => {
      x.beginPath(); for (let i = 0; i < n; i++) { const px = X + W * i / Math.max(1, n - 1), py = Y + H - H * (f(i) - lo) / (hi - lo || 1); i ? x.lineTo(px, py) : x.moveTo(px, py); }
      x.strokeStyle = color; x.lineWidth = width; x.lineJoin = 'round'; x.stroke(); if (fill) { x.lineTo(X + W, Y + H); x.lineTo(X, Y + H); x.closePath(); x.fillStyle = fill; x.fill(); }
    };
    const range = (fs, n) => { let lo = 1e18, hi = -1e18; for (const f of fs) for (let i = 0; i < n; i++) { const v = f(i); if (v < lo) lo = v; if (v > hi) hi = v; } const pad = (hi - lo) * 0.08 || 1; return [lo - pad, hi + pad]; };

    // ---------- Großbildschirm ----------
    const W = 1344, H = 432, wall = S.canvasTexture(W, H), wm = new T.MeshBasicMaterial({ map: wall.t, toneMapped: false }), wp = new T.Mesh(new T.PlaneGeometry(S.wall.w, S.wall.h), wm);
    wp.position.set(S.wall.x, S.wall.y, S.wall.z); S.scene.add(wp); S.wallMesh = wp; mats.push(wm);
    const news = []; let shown = -1;
    function drawWall(h, live) {
      const x = wall.x, e = M.equity(h), a = M.dayStart(Math.max(0, h - 1e-6)), day = e - M.equity(a), n = 120;
      x.fillStyle = INK; x.fillRect(0, 0, W, H);
      text(x, 'Teamkonto', 44, 64, 34, SOFT); text(x, usd(e), 40, 150, 96, TEXT, 'left', 800);
      text(x, `${gain(day)} heute`, 44, 204, 40, day >= 0 ? UP : DOWN); text(x, `${pctGain(e / M.cap - 1)} seit Januar 2026`, 44, 252, 34, TEXT);
      const L = 500, R = W - 40, top = 40, bot = 300, end = Math.max(24 * 7, h), at = i => M.equity(end * i / (n - 1)) / M.cap, bt = i => M.bitcoin(end * i / (n - 1)), [lo, hi] = range([at, bt, () => 1], n), Y = v => bot - (bot - top) * (v - lo) / (hi - lo);
      x.strokeStyle = 'rgba(255,255,255,.22)'; x.lineWidth = 2; x.setLineDash([6, 8]); x.beginPath(); x.moveTo(L, Y(1)); x.lineTo(R - 150, Y(1)); x.stroke(); x.setLineDash([]);
      const shownTo = n; curve(x, bt, shownTo, L, top, R - 150 - L, bot - top, '#8a8880', 4, lo, hi); curve(x, at, shownTo, L, top, R - 150 - L, bot - top, GOLD, 6, lo, hi);
      let ya = Y(at(n - 1)), yb = Y(bt(n - 1)); if (Math.abs(ya - yb) < 34) { const m = (ya + yb) / 2, s = ya <= yb ? 17 : -17; ya = m - s; yb = m + s; }
      text(x, 'Team', R - 138, ya + 11, 32, GOLD); text(x, 'Bitcoin', R - 138, yb + 11, 32, SOFT);
      x.fillStyle = 'rgba(255,255,255,.07)'; x.fillRect(0, 326, W, 106); text(x, '>', 44, 394, 40, GOLD, 'left', 800); text(x, live || M.long(h) + ', ' + M.time(h), 84, 394, 40, TEXT, 'left', 700); wall.t.needsUpdate = true;
    }

    // ---------- Tafel über dem Orderdesk: das Demo-Konto bei Capital.com ----------
    if (M.D.demo) {
      const d = M.D.demo, w = 960, H2 = 480, c = S.canvasTexture(w, H2), x = c.x, cash = (v, sign) => (sign && v > 0 ? '+' : '') + new Intl.NumberFormat('de-DE', { style: 'currency', currency: d.currency }).format(v).replace('-', '−');
      const drawBoard = () => {
        x.fillStyle = INK; x.fillRect(0, 0, w, H2); text(x, 'Demo-Konto', 36, 62, 42, GOLD, 'left', 800); text(x, new Date(d.at).toLocaleTimeString('de-DE', { timeZone: 'Europe/Berlin', hour: '2-digit', minute: '2-digit' }), w - 36, 62, 36, SOFT, 'right');
        text(x, cash(d.balance), 36, 146, 82, TEXT, 'left', 800); text(x, cash(d.profit, true), w - 36, 146, 50, d.profit < 0 ? DOWN : UP, 'right', 800);
        const all = [...d.positions].sort((a, b) => Math.abs(b[1] * b[3]) - Math.abs(a[1] * a[3])), rest = all.length - 10; x.fillStyle = 'rgba(255,255,255,.14)'; x.fillRect(36, 172, w - 72, 2);
        all.slice(0, 10).forEach(([e, n, , , g], i) => { const X = 36 + (i % 2) * 460, Y = 218 + Math.floor(i / 2) * 46; text(x, n > 0 ? '▲' : '▼', X, Y, 28, n > 0 ? UP : DOWN); text(x, e.replace(/USD$/, ''), X + 38, Y, 36, TEXT); text(x, cash(g, true), X + 428, Y, 34, g < 0 ? DOWN : g > 0 ? UP : SOFT, 'right'); });
        text(x, all.length ? rest > 0 ? `und ${rest} weitere. Zum Ansehen anklicken` : 'Zum Ansehen anklicken' : 'Keine offene Position', 36, 456, 28, SOFT); c.t.needsUpdate = true;
      };
      drawBoard(); document.fonts?.ready.then(drawBoard); const mat = new T.MeshBasicMaterial({ map: c.t, toneMapped: false }); mats.push(mat);
      const g = new T.Group(), frame = new T.Mesh(new T.BoxGeometry(0.1, 1.72, 3.32), new T.MeshLambertMaterial({ color: '#3d3d3a' })); g.add(frame);
      for (const s of [1, -1]) { const m = new T.Mesh(new T.PlaneGeometry(3.2, 1.6), mat); m.position.x = s * 0.055; m.rotation.y = s * Math.PI / 2; g.add(m); }
      const stem = new T.Mesh(new T.CylinderGeometry(0.05, 0.05, 0.3), frame.material); stem.position.y = -0.95; g.add(stem); g.position.set(-6.55, 4.05, 2.6); S.scene.add(g); S.demoBoard = g;
    }

    // ---------- Monitore: ein gemeinsames Bild mit einem Feld je Schlüssel ----------
    const small = Math.min(innerWidth, innerHeight) < 600, k = small ? 0.5 : 1, CW = 256, CH = 160, COL = 8, cells = [...new Set(S.monitors.map(m => m.key))], atlas = S.canvasTexture(COL * CW * k, Math.ceil(cells.length / COL) * CH * k); atlas.x.scale(k, k);
    { const pos = [], uv = [], v = new T.Vector3(), rows = Math.ceil(cells.length / COL);
      S.monitors.forEach(m => { const i = cells.indexOf(m.key), cx = i % COL, cy = Math.floor(i / COL), q = [[-1, -1], [1, -1], [1, 1], [-1, -1], [1, 1], [-1, 1]]; for (const [a, b] of q) { v.set(a * m.w / 2, b * m.h / 2, 0).applyMatrix4(m.m); pos.push(v.x, v.y, v.z); uv.push((cx + (a + 1) / 2) / COL, 1 - (cy + (1 - b) / 2) / rows); } });
      const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new T.Float32BufferAttribute(uv, 2)); const mm = new T.MeshBasicMaterial({ map: atlas.t, toneMapped: false }); mats.push(mm); S.scene.add(new T.Mesh(g, mm)); }
    const last = [];                                                              // jüngste Orders für Emils Liste
    const draw = {
      worker(x, w, h) {
        const bench = M.benched(w, h) && w.practiceTotal, s = bench ? w.practiceTotal : w.total, d = M.today(w, h), n = 60, from = Math.max(0, h - 24 * 30), f = i => { const q = Math.floor(from + (h - from) * i / (n - 1)); return q < 1 ? 0 : s[Math.min(q, M.T) - 1]; }, [lo, hi] = range([f], n);
        curve(x, f, n, 14, 74, 228, 66, d.now >= 0 ? UP : DOWN, 4, lo, hi, d.now >= 0 ? 'rgba(127,207,149,.16)' : 'rgba(255,127,127,.16)');
        const o = M.open(w, h)[0]; text(x, bench ? 'Übung' : o ? o.t.name : 'Pause', 14, 34, 28, TEXT, 'left', 800); text(x, gain(d.now), 242, 34, 28, d.now >= 0 ? UP : DOWN, 'right', 800);
        if (o && !bench) text(x, o.t.w.pair ? 'Zinsgeschäft' : o.t.side > 0 ? 'setzt auf steigend' : 'setzt auf fallend', 14, 60, 20, SOFT);
      },
      henrik(x, h) { text(x, 'Budgets', 14, 32, 26, TEXT, 'left', 800); const b = M.workers.map(w => M.alloc(w, h)), top = Math.max(...b, 0.01); b.forEach((v, i) => { x.fillStyle = v ? GOLD : '#4a4945'; const q = Math.max(3, 96 * v / top); x.fillRect(14 + i * 15.4, 146 - q, 11, q); }); },
      ruth(x, h) { const b = M.brake(h); text(x, 'Bremse', 14, 32, 26, TEXT, 'left', 800); text(x, pct(b, 0), 128, 112, 70, b >= 0.95 ? UP : b >= 0.6 ? GOLD : DOWN, 'center', 800); text(x, 'der normalen Größe', 128, 142, 21, SOFT, 'center'); },
      ruth2(x, h) { const n = 70, f = i => M.drawdown(h * i / (n - 1)); text(x, 'Rückgang', 14, 32, 26, TEXT, 'left', 800); text(x, pct(M.drawdown(h)), 242, 32, 26, DOWN, 'right', 800); curve(x, f, n, 14, 46, 228, 100, DOWN, 4, Math.min(-0.03, range([f], n)[0]), 0); },
      emil(x) { text(x, 'Aufträge', 14, 32, 26, TEXT, 'left', 800); last.slice(-4).forEach((o, i) => { text(x, o.t.name, 14, 62 + i * 27, 22, TEXT); text(x, gain(o.usd), 242, 62 + i * 27, 22, o.usd > 0 ? UP : DOWN, 'right'); }); },
      gina(x, h) { text(x, 'GEX', 14, 32, 26, TEXT, 'left', 800); text(x, 'keine Daten', 128, 96, 40, GOLD, 'center', 800); text(x, 'warte ' + '.'.repeat(1 + Math.floor(sim.time * 2) % 3), 100, 128, 24, SOFT); },
      deniz(x, h) { text(x, 'Kurse', 14, 32, 26, TEXT, 'left', 800); text(x, M.time(Math.floor(h)), 242, 32, 26, SOFT, 'right'); text(x, `${M.D.deniz.coins} Coins`, 14, 78, 34, TEXT, 'left', 800); text(x, `${num(M.D.deniz.checked)} Stichproben`, 14, 110, 22, SOFT); text(x, `${M.D.deniz.wrong} Fehler`, 14, 138, 24, UP); },
      deniz2(x) { text(x, 'Nicht mehr am Markt', 14, 32, 24, TEXT, 'left', 800); M.D.deniz.dead.slice(0, 4).forEach((d, i) => { text(x, d[0], 14, 62 + i * 27, 22, SOFT); text(x, d[1].slice(0, 4), 242, 62 + i * 27, 22, DOWN, 'right'); }); },
      sami(x, h) { const stop = h >= M.sami.stop, n = 60, e = Math.min(h, M.sami.end), f = i => M.sami.equity(e * i / (n - 1)); text(x, stop ? 'Gestoppt' : 'Scalper', 14, 34, 28, stop ? DOWN : TEXT, 'left', 800); text(x, usd(M.sami.equity(h)), 242, 34, 26, TEXT, 'right', 800); const [lo, hi] = range([f], n); curve(x, f, n, 14, 56, 228, 88, stop ? DOWN : GOLD, 4, lo, hi); },
    };
    function drawMonitor(i, h) {
      const key = cells[i], x = atlas.x; x.save(); x.beginPath(); x.rect(i % COL * CW, Math.floor(i / COL) * CH, CW, CH); x.clip(); x.translate(i % COL * CW, Math.floor(i / COL) * CH); x.fillStyle = '#262624'; x.fillRect(0, 0, CW, CH);
      const w = M.byKey[key]; w ? draw.worker(x, w, h) : draw[key]?.(x, h); x.restore();
    }

    // ---------- Server ----------
    const lamps = new T.InstancedMesh(new T.BoxGeometry(1, 1, 1), new T.MeshBasicMaterial({ toneMapped: false }), S.racks.length * 48); let li = 0; const m4 = new T.Matrix4(), cols = ['#7fcf95', '#e08a6a', '#3d3d3a', '#3d3d3a', '#faf9f5', '#7fcf95'].map(c => new T.Color(c));
    for (const rx of S.racks) for (let r = 0; r < 12; r++) for (let c = 0; c < 4; c++) { m4.makeScale(c === 0 ? 0.3 : 0.05, 0.035, 0.02); m4.setPosition(rx - 0.2 + (c ? 0.2 + c * 0.1 : 0), 0.3 + r * 0.155, -10.14); lamps.setMatrixAt(li, m4); lamps.setColorAt(li++, cols[c ? (r + c) % 6 : 2]); }
    S.scene.add(lamps); let blink = 0, turn = 0, wait = 0, soon = 0;
    return {
      news(t) { news.push(t); }, order(o) { last.push(o); if (last.length > 8) last.shift(); },
      update(dt, h, all) {
        if (S.demoBoard) S.demoBoard.rotation.y = S.cam.az - Math.PI / 2;            // immer zur Kamera
        blink += dt; if (blink > 0.12) { blink = 0; for (let j = 0; j < 9; j++) { const i = Math.floor(Math.random() * li); if (i % 4) lamps.setColorAt(i, cols[Math.floor(Math.random() * 6)]); } lamps.instanceColor.needsUpdate = true; }
        soon -= dt; const now = Math.floor(h * 2); if (all || (now !== shown && soon <= 0)) { shown = now; soon = 0.3; drawWall(h); }
        if (all) { for (let i = 0; i < cells.length; i++) drawMonitor(i, h); atlas.t.needsUpdate = true; return; }
        wait += dt; if (wait > 0.45) { wait = 0; for (let j = 0; j < 6; j++) { drawMonitor(turn, h); turn = (turn + 1) % cells.length; } atlas.t.needsUpdate = true; }
        const g = 1 - 0.12 * (S.night || 0); for (const m of mats) m.color.setScalar(g);
      },
    };
  };
})();
