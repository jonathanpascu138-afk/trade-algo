/* Alles, was im Büro leuchtet: Großbildschirm, Monitore, Server. Gezeigt wird überall das Demo-Konto, wie in den Akten. */
(function () {
  'use strict';
  const T = THREE, FONT = '"JetBrains Mono", ui-monospace, Menlo, monospace';
  const INK = '#1f1e1d', TEXT = '#faf9f5', SOFT = '#b0aea5', UP = '#7fcf95', DOWN = '#ff7f7f', GOLD = '#e08a6a';

  window.OfficeScreens = function (S, M, sim) {
    const { pct, num, size } = M.fmt, { cash } = M, d = M.demo, mats = [], tint = v => v >= 0.005 ? UP : v <= -0.005 ? DOWN : SOFT;
    const text = (x, s, px, py, size, color, align = 'left', weight = 700) => { x.fillStyle = color; x.font = `${weight} ${size * 0.8}px ${FONT}`; x.textAlign = align; x.fillText(s, px, py); return x.measureText(s).width; };
    // ---------- Großbildschirm ----------
    const W = 1344, H = 432, wall = S.canvasTexture(W, H), wm = new T.MeshBasicMaterial({ map: wall.t, toneMapped: false }), wp = new T.Mesh(new T.PlaneGeometry(S.wall.w, S.wall.h), wm);
    wp.position.set(S.wall.x, S.wall.y, S.wall.z); S.scene.add(wp); S.wallMesh = wp; mats.push(wm);
    let shown = '';
    function drawWall(clock) {
      const x = wall.x; x.fillStyle = INK; x.fillRect(0, 0, W, H); text(x, 'Demo-Konto', 44, 64, 34, SOFT);
      if (d) {
        const all = M.positions.slice(0, 16), n = M.positions.length; text(x, cash(d.balance), 40, 150, 84, TEXT, 'left', 800); text(x, `${cash(d.profit, true)} offen`, 44, 212, 42, tint(d.profit)); text(x, `${n} ${n === 1 ? 'Position' : 'Positionen'}, Stand ${M.time(new Date(d.at))}`, 44, 264, 30, SOFT);
        const L = 590, R = W - 36, step = (R - L) / Math.max(all.length, 1), top = Math.max(0.01, ...all.map(q => Math.abs(q.gain))), up = Math.max(0, ...all.map(q => q.gain)) / top, down = Math.max(0, ...all.map(q => -q.gain)) / top, high = 218 / (up + down || 1), zero = 40 + up * high;
        all.forEach((q, i) => { const v = Math.max(Math.abs(q.gain) / top * high, 3), X = L + i * step, w = Math.min(step - 8, 60), mid = X + step / 2; x.fillStyle = tint(q.gain); x.fillRect(mid - w / 2, q.gain < 0 ? zero : zero - v, w, v); text(x, q.coin.slice(0, 5), mid, 298, Math.min(24, step * 0.5), TEXT, 'center'); });
        x.fillStyle = 'rgba(255,255,255,.4)'; x.fillRect(L, zero - 1, R - L, 2); if (!n) text(x, 'Keine offene Position', (L + R) / 2, 170, 40, SOFT, 'center');
      } else text(x, 'gerade nicht erreichbar', 44, 150, 56, TEXT, 'left', 800);
      x.fillStyle = 'rgba(255,255,255,.07)'; x.fillRect(0, 326, W, 106); text(x, '>', 44, 394, 40, GOLD, 'left', 800); text(x, clock, 84, 394, 40, TEXT); wall.t.needsUpdate = true;
    }

    // ---------- Tafel über dem Orderdesk: die letzten echten Orders ----------
    if (d) {
      const w = 960, H2 = 480, c = S.canvasTexture(w, H2), x = c.x;
      const drawBoard = () => {
        x.fillStyle = INK; x.fillRect(0, 0, w, H2); text(x, 'Letzte Orders', 36, 62, 42, GOLD, 'left', 800); x.fillStyle = 'rgba(255,255,255,.14)'; x.fillRect(36, 84, w - 72, 2);
        M.orders.slice(0, 6).forEach((o, i) => { const Y = 138 + i * 54; text(x, M.time(new Date(o.at)), 36, Y, 34, SOFT); text(x, o.n > 0 ? 'Gekauft' : 'Verkauft', 190, Y, 38, o.n > 0 ? UP : DOWN); text(x, o.coin, 440, Y, 40, TEXT, 'left', 800); text(x, size(o.n), w - 36, Y, 36, TEXT, 'right'); });
        text(x, M.orders.length ? 'Zum Ansehen anklicken' : 'Noch keine Order in dieser Woche', 36, 460, 28, SOFT); c.t.needsUpdate = true;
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
    const rows = (x, a, name, value, color) => a.slice(0, 4).forEach((q, i) => { text(x, name(q), 14, 62 + i * 27, 22, TEXT); text(x, value(q), 242, 62 + i * 27, 22, color(q), 'right'); });
    const draw = {
      worker(x, w) {
        const a = M.bets(w); text(x, a.length ? `${a.length} ${a.length === 1 ? 'Wette' : 'Wetten'}` : w.pair ? 'Zinsen' : 'Pause', 14, 32, 26, TEXT, 'left', 800);
        if (a.length) rows(x, a, q => (q.side > 0 ? '▲ ' : '▼ ') + q.coin, q => cash(q.gain, true), q => tint(q.gain)); else text(x, 'nicht im Demo-Konto', 14, 70, 20, SOFT);
      },
      henrik(x) { text(x, 'Budgets', 14, 32, 26, TEXT, 'left', 800); const b = M.workers.map(w => w.budget), top = Math.max(...b, 0.01); b.forEach((v, i) => { x.fillStyle = v ? GOLD : '#4a4945'; const q = Math.max(3, 96 * v / top); x.fillRect(14 + i * 15.4, 146 - q, 11, q); }); },
      ruth(x) { const b = M.D.brake; text(x, 'Bremse', 14, 32, 26, TEXT, 'left', 800); text(x, pct(b), 128, 112, 70, b >= 0.95 ? UP : b >= 0.6 ? GOLD : DOWN, 'center', 800); text(x, 'der normalen Größe', 128, 142, 21, SOFT, 'center'); },
      ruth2(x) { text(x, 'Positionen', 14, 32, 26, TEXT, 'left', 800); for (const [name, n, c, y] of [['im Plus', M.positions.filter(q => q.gain > 0).length, UP, 86], ['im Minus', M.positions.filter(q => q.gain < 0).length, DOWN, 134]]) { text(x, name, 14, y, 24, SOFT); text(x, num(n), 242, y, 44, c, 'right', 800); } },
      emil(x) { text(x, 'Orders', 14, 32, 26, TEXT, 'left', 800); rows(x, M.orders, o => o.coin, o => o.n > 0 ? 'Gekauft' : 'Verkauft', o => o.n > 0 ? UP : DOWN); },
      gina(x) { text(x, 'GEX', 14, 32, 26, TEXT, 'left', 800); text(x, 'keine Daten', 128, 96, 40, GOLD, 'center', 800); text(x, 'warte ' + '.'.repeat(1 + Math.floor(sim.time * 2) % 3), 100, 128, 24, SOFT); },
      deniz(x) { text(x, 'Kurse', 14, 32, 26, TEXT, 'left', 800); text(x, `${M.D.deniz.coins} Coins`, 14, 78, 34, TEXT, 'left', 800); text(x, `${num(M.D.deniz.checked)} Stichproben`, 14, 110, 22, SOFT); text(x, `${M.D.deniz.wrong} Fehler`, 14, 138, 24, UP); },
      deniz2(x) { text(x, 'Nicht mehr am Markt', 14, 32, 24, TEXT, 'left', 800); rows(x, M.D.deniz.dead, q => q[0], q => q[1].slice(0, 4), () => DOWN); },
      sami(x) { text(x, 'Scalper', 14, 32, 26, TEXT, 'left', 800); text(x, 'Pause', 128, 96, 44, GOLD, 'center', 800); text(x, 'kocht Kaffee', 128, 130, 24, SOFT, 'center'); },
    };
    function drawMonitor(i) {
      const key = cells[i], x = atlas.x; x.save(); x.beginPath(); x.rect(i % COL * CW, Math.floor(i / COL) * CH, CW, CH); x.clip(); x.translate(i % COL * CW, Math.floor(i / COL) * CH); x.fillStyle = '#262624'; x.fillRect(0, 0, CW, CH);
      const w = M.byKey[key]; w ? draw.worker(x, w) : draw[key]?.(x); x.restore();
    }

    // ---------- Server ----------
    const lamps = new T.InstancedMesh(new T.BoxGeometry(1, 1, 1), new T.MeshBasicMaterial({ toneMapped: false }), S.racks.length * 48); let li = 0; const m4 = new T.Matrix4(), cols = ['#7fcf95', '#e08a6a', '#3d3d3a', '#3d3d3a', '#faf9f5', '#7fcf95'].map(c => new T.Color(c));
    for (const rx of S.racks) for (let r = 0; r < 12; r++) for (let c = 0; c < 4; c++) { m4.makeScale(c === 0 ? 0.3 : 0.05, 0.035, 0.02); m4.setPosition(rx - 0.2 + (c ? 0.2 + c * 0.1 : 0), 0.3 + r * 0.155, -10.14); lamps.setMatrixAt(li, m4); lamps.setColorAt(li++, cols[c ? (r + c) % 6 : 2]); }
    S.scene.add(lamps); let blink = 0, turn = 0, wait = 0;
    return {
      update(dt, all) {
        if (S.demoBoard) S.demoBoard.rotation.y = S.cam.az - Math.PI / 2;            // immer zur Kamera
        blink += dt; if (blink > 0.12) { blink = 0; for (let j = 0; j < 9; j++) { const i = Math.floor(Math.random() * li); if (i % 4) lamps.setColorAt(i, cols[Math.floor(Math.random() * 6)]); } lamps.instanceColor.needsUpdate = true; }
        const clock = M.running() ? `${M.time()} Uhr. Das Team lernt gerade` : `${M.time()} Uhr. Nächster Durchgang gegen ${M.nextRun()}`; if (all || clock !== shown) { shown = clock; drawWall(clock); }
        if (all) { for (let i = 0; i < cells.length; i++) drawMonitor(i); atlas.t.needsUpdate = true; return; }
        wait += dt; if (wait > 0.45) { wait = 0; for (let j = 0; j < 6; j++) { drawMonitor(turn); turn = (turn + 1) % cells.length; } atlas.t.needsUpdate = true; }
        const g = 1 - 0.12 * (S.night || 0); for (const m of mats) m.color.setScalar(g);
      },
    };
  };
})();
