/* Was die Figuren tun. Es ist immer jetzt: Uhrzeit und Nachtruhe kommen von der echten Uhr, die Wetten aus dem Demo-Konto.
   Echte Order der letzten Tage -> Gang zum Orderdesk, neuer Durchgang alle vier Stunden -> alle auf die Bahn,
   auffällige Wette -> Besuch vom Chef, Ruths Bremse -> Hebel und Ampel. Kaffee, Sport und Nickerchen sind Beiwerk. */
(function () {
  'use strict';
  const T = THREE, { Figure, Walkways } = OfficePeople;
  const STAFF = ['henrik', 'ruth', 'emil', 'deniz', 'gina', 'sami'];
  const WALK = 2.5, BLOCK = 15, EVERY = 9;                                     // Schritt pro Sekunde, Sekunden je Beschäftigung, Sekunden bis zur nächsten vorgespielten Order
  const dice = (a, b) => { let x = Math.imul(a * 374761393 + b * 668265263, 1274126177); x ^= x >>> 15; x = Math.imul(x, 2246822519); x ^= x >>> 13; return (x >>> 0) / 4294967296; };

  class Sim {
    constructor(S, M, on) {
      this.S = S; this.M = M; this.on = on; this.ways = new Walkways(S.blocked); this.time = 0; this.taken = new Map(); this.turn = 0; this.next = 4;
      this.people = [...M.workers.map(w => w.key), ...STAFF].map((key, i) => { const p = new Figure(key, S); p.i = i; p.worker = M.byKey[key] || null; p.task = null; S.scene.add(p.mesh); return p; });
      this.by = Object.fromEntries(this.people.map(p => [p.key, p]));
      this.ring = new T.Mesh(new T.RingGeometry(0.8, 0.94, 44), new T.MeshBasicMaterial({ color: '#4f86c0', transparent: true, opacity: 0.95, depthWrite: false })); this.ring.rotation.x = -Math.PI / 2; this.ring.visible = false; S.scene.add(this.ring);
      this.hover = this.ring.clone(); this.hover.material = this.ring.material.clone(); this.hover.material.opacity = 0.5; S.scene.add(this.hover);
      for (const p of this.people) if (p.worker) { p.bets = M.bets(p.worker); p.sum = M.gain(p.worker); }
      this.lever = 0;
    }
    slot(p, kind) {                                                            // freien Platz suchen und reservieren
      const list = this.S.spots[kind]; let best = -1;
      for (let i = 0; i < list.length; i++) { const k = kind + i, who = this.taken.get(k); if (who === p) return i; if (!who && best < 0) best = i; }
      const start = Math.floor(dice(p.i, 7) * list.length); if (best >= 0) for (let j = 0; j < list.length; j++) { const i = (start + j) % list.length; if (!this.taken.get(kind + i)) { best = i; break; } }
      return best;
    }
    /** Bei wem bewegen die Wetten gerade am meisten? Dort schaut Henrik vorbei, jeden Block bei einem anderen. */
    notable(block) {
      if (this.guest?.block === block && (!this.guest.p || /^(desk|order)/.test(this.guest.p.at))) return this.guest.p;
      const a = this.people.filter(p => p.worker && p.at === 'desk' && Math.abs(p.sum) >= 0.01).sort((x, y) => Math.abs(y.sum) - Math.abs(x.sum)).slice(0, 5), best = a[Math.floor(dice(block, 11) * a.length)] || null;
      this.guest = { block, p: best }; return best;
    }
    /** Was die Figur gerade tun möchte: { kind, i, pose, text }. Eine Beschäftigung dauert einen Block lang, damit auch jeder
        ankommt, und jede Figur wechselt zu ihrer eigenen Zeit. */
    wish(p, night, run) {
      if (p.task && p.task.until > this.time) return p.task.wish;
      const M = this.M, w = p.worker, x = this.time / BLOCK, block = Math.floor(x + dice(p.i, 3)), r = dice(p.i + 1, block), r2 = dice(p.i + 40, Math.floor(2 * x));
      if (w) {
        if (run) return { kind: 'track', i: w.i, pose: 'run', text: 'Lernt gerade mit den neuen Kursen weiter. Gleich gibt es neue Orders.' };
        const n = p.bets.length, at = n ? `Beobachtet ${n === 1 ? 'eine Position' : n + ' Positionen'} im Demo-Konto.` : 'Hat gerade keine Position im Demo-Konto.';
        if (!w.active && r < 0.7) return !night && r < 0.4 ? { kind: 'tread', pose: 'run', text: 'Kein Budget. Übt auf dem Laufband.' } : { kind: 'bench', pose: r2 < 0.35 ? 'talk' : 'sit', text: 'Kein Budget. Sitzt auf der Ersatzbank.' };
        if (!night && r < 0.09) return { kind: 'track', i: w.i, pose: 'run', text: `Dreht eine Runde auf der Bahn. ${at}` };
        if (!night && r < 0.16) return { kind: 'tread', pose: 'run', text: `Übt auf dem Laufband. ${at}` };
        if (r > (night ? 0.94 : n ? 0.91 : 0.7)) return { kind: 'coffee', pose: 'coffee', text: `Holt sich einen Kaffee. ${at}` };
        if (!night && r < 0.2) return { kind: 'bench', pose: r2 < 0.4 ? 'talk' : 'sit', text: `Verschnauft kurz. ${at}` };
        if (!night && r < 0.25) return { kind: 'arena', i: (w.i * 5) % 21, pose: 'listen', text: 'Schaut auf den großen Bildschirm.' };
        if (night && r < 0.35) return { kind: 'desk', pose: 'nap', text: `Macht ein Nickerchen am Schreibtisch. ${n ? 'Die Positionen laufen weiter.' : ''}`.trim() };
        if (r > 0.8 && p.sum >= 0.01) return { kind: 'desk', pose: 'yeah', text: `Freut sich: Die Wetten liegen zusammen im Plus. ${at}` };
        if (r > 0.8 && p.sum <= -0.01) return { kind: 'desk', pose: 'slump', text: `Ärgert sich: Die Wetten liegen zusammen im Minus. ${at}` };
        return { kind: 'desk', pose: r2 < 0.34 ? 'type' : r2 < 0.85 ? 'watch' : 'relax', text: at };
      }
      if (p.key === 'henrik') {
        if (run) return { kind: 'trainer', pose: 'talk', text: 'Schaut beim Lernen zu.' }; const g = !night && r > 0.35 && this.notable(block);
        if (g) return { kind: 'visit', to: g, pose: 'talk', text: g.sum > 0 ? `Steht bei ${g.worker.name} und lobt: Die Wetten liegen im Plus.` : `Steht bei ${g.worker.name} und fragt nach: Die Wetten liegen im Minus.` };
        return { kind: 'henrik', pose: night ? 'nap' : r < 0.2 ? 'watch' : r < 0.3 ? 'type' : 'relax', text: 'Sitzt im Chefbüro und schaut auf die Budgets.' };
      }
      const b = M.D.brake;
      if (p.key === 'ruth' && r2 < 0.14) return { kind: 'lever', pose: 'check', text: b < 1 ? 'Prüft den Bremshebel. Die Bremse ist angezogen.' : 'Prüft, ob der Bremshebel leicht geht. Die Bremse ist offen.' };
      if (p.key === 'ruth') return { kind: 'ruth', pose: r < 0.3 ? 'type' : 'watch', text: b < 1 ? `Bremst gerade: Alle Positionen laufen mit ${M.fmt.pct(b)} der normalen Größe.` : 'Passt auf. Die Bremse ist offen.' };
      if (p.key === 'emil') return { kind: 'emil', pose: this.time - (this.busy || -9) < 7 ? 'counter' : r < 0.5 ? 'stand' : 'check', text: 'Schickt die Orders ans Demo-Konto.' };
      if (p.key === 'deniz') return r < 0.4 ? { kind: 'rack', pose: 'check', text: 'Prüft die Server.' } : { kind: 'deniz', pose: 'type', text: 'Holt neue Kurse und kontrolliert sie.' };
      if (p.key === 'gina') return r < 0.22 && !night ? { kind: 'coffee', pose: 'coffee', text: 'Wartet auf ihre Daten und trinkt einen Kaffee.' } : { kind: 'gina', pose: night ? 'nap' : r2 < 0.5 ? 'sit' : 'relax', text: 'Wartet auf ihre Daten. Ohne sie kann sie nicht anfangen.' };
      return r < 0.3 ? { kind: 'coffee', pose: 'coffee', text: 'Kümmert sich um den Kaffee.' } : { kind: 'barista', pose: 'counter', text: 'Kocht Kaffee für alle.' };
    }
    place(p, w) {
      const s = this.S.spots, one = ['henrik', 'ruth', 'deniz', 'gina', 'emil', 'lever', 'rack', 'barista'];
      if (w.kind === 'desk') return [s.desk[p.key], 'desk'];
      if (one.includes(w.kind)) return [s[w.kind], w.kind];
      if (w.kind === 'trainer') return [{ x: 10.75, z: 0.95, ry: 0 }, 'trainer'];
      if (w.kind === 'track') return [{ track: w.i }, 'track'];
      if (w.kind === 'visit') { const d = s.desk[w.to.key]; return [{ x: d.x + d.side * 1.42, z: d.z + 0.45, ry: d.side > 0 ? -0.55 : 0.85 }, 'visit' + w.to.key]; }
      const i = w.i ?? this.slot(p, w.kind); if (i < 0) { if (w.pose === 'run') { w.pose = 'watch'; w.text = 'Wartet am Platz, bis ein Laufband frei wird.'; } return [s.desk[p.key] || s[p.key], 'desk']; }
      return [s[w.kind][i], w.kind + i];
    }
    runner(i, t) {                                                             // Punkt auf der Laufbahn: alle gleich schnell, jede Figur mit festem Abstand auf ihrer Spur
      const { x, z, a, b } = this.S.track, lane = a + ((i % 3) - 1) * 0.36, straight = 2 * (b - a), bow = Math.PI * a, L = 2 * straight + 2 * bow; let s = ((t * 3.1 + i * L / 15) % L + L) % L;
      if (s < straight) return [x + lane, z + (b - a) - s, Math.PI]; s -= straight;
      if (s < bow) { const g = s / a; return [x + Math.cos(g) * lane, z - (b - a) - Math.sin(g) * lane, Math.atan2(-Math.sin(g), -Math.cos(g))]; } s -= bow;
      if (s < straight) return [x - lane, z - (b - a) + s, 0]; s -= straight;
      const g = s / a; return [x - Math.cos(g) * lane, z + (b - a) + Math.sin(g) * lane, Math.atan2(Math.sin(g), Math.cos(g))];
    }
    go(p, spot, id, jump) {
      for (const [k, who] of this.taken) if (who === p) this.taken.delete(k); this.taken.set(id, p); p.at = id;
      const goal = spot.track !== undefined ? this.runner(spot.track, this.time + 3) : [spot.x, spot.z], via = spot.via || goal;
      if (jump) { p.path = null; p.spot = spot; p.x = goal[0]; p.z = goal[1]; p.y = spot.lift || 0; p.ry = spot.ry ?? goal[2]; return; }
      const from = p.spot && p.spot.via && Math.hypot(p.x - p.spot.x, p.z - p.spot.z) < 0.6 ? p.spot.via : [p.x, p.z], path = from[0] === p.x ? [] : [from];
      path.push(...this.ways.path(from[0], from[1], via[0], via[1])); if (spot.via) path.push(goal); p.path = path; p.spot = spot;
    }
    /** Ein Bild weiter. dt in Sekunden, jump = alle sofort an ihren Platz. */
    step(dt, jump, still) {
      this.time += dt; const hour = this.M.hour(), night = hour >= 22.5 || hour < 5.5, run = this.M.running();
      if (!run && !still) this.replay();
      for (const p of this.people) {
        const w = this.wish(p, night, run), [spot, id] = this.place(p, w); p.text = w.text;
        if (id !== p.at) this.go(p, spot, id, jump);
        if (jump && p.path) this.go(p, spot, id, true);
        const up = p.path ? 0 : spot.lift || 0; p.y = still || jump ? up : p.y + (up - p.y) * Math.min(1, dt * 12);                      // Stufe zum Podest oder Laufband
        if (p.path) {
          let left = (w.kind === 'track' ? 1.35 : 1) * WALK * dt; p.stride += left * 3.6;
          while (left > 0 && p.path.length) { const [x, z] = p.path[0], d = Math.hypot(x - p.x, z - p.z); if (d <= left) { p.x = x; p.z = z; left -= d; p.path.shift(); } else { p.x += (x - p.x) / d * left; p.z += (z - p.z) / d * left; p.face = Math.atan2(x - p.x, z - p.z); left = 0; } }
          p.pose = p.task ? 'carry' : w.kind === 'track' ? 'run' : 'walk'; if (p.task && p.task.done) p.pose = 'walk';
          if (!p.path.length) { p.path = null; p.arrived = this.time; } else p.turnTo(p.face, dt);
        } else if (spot.track !== undefined) {
          const [x, z, ry] = this.runner(spot.track, this.time), d = Math.hypot(x - p.x, z - p.z), v = Math.min(1, (still ? 1e9 : 5.2 * dt) / Math.max(d, 1e-6)); p.x += (x - p.x) * v; p.z += (z - p.z) * v; p.stride += dt * 9.5; p.pose = 'run'; still || jump ? p.ry = ry : p.turnTo(d > 0.5 ? Math.atan2(x - p.x, z - p.z) : ry, dt);
        } else {
          p.x = spot.x; p.z = spot.z; still || jump ? p.ry = spot.ry : p.turnTo(spot.ry, dt); p.pose = spot.seat ? (w.pose === 'coffee' ? 'sofa' : w.pose === 'talk' || w.pose === 'listen' ? 'sit' : w.pose) : w.pose; if (p.pose === 'run') p.stride += dt * 9.5;
          if (p.task && !p.task.reached) { p.task.reached = true; p.task.until = Math.min(p.task.until, this.time + p.task.stay); if (p.task.then) p.task.then(); }
        }
        if (p.task && p.task.until <= this.time) p.task = null;
        p.update(dt, this.time, still); p.head = p.y + (p.now.hip + p.now.bounce + p.tall) * p.size;
      }
      this.lamps(dt, still);
    }
    /** Alle paar Sekunden bringt jemand eine echte Order der letzten Tage zu Emil, reihum von der ältesten zur neuesten. */
    replay() {
      const all = this.M.replay; if (!all.length || this.time < this.next) return; this.next = this.time + EVERY;
      const o = all[this.turn++ % all.length], idle = this.people.filter(p => o.who.includes(p.worker) && p.at === 'desk' && !p.path && !p.task), p = idle[Math.floor(dice(this.turn, 5) * idle.length)];
      const free = this.S.spots.order.findIndex((_, i) => !this.taken.get('order' + i) && !this.people.some(q => q.task?.wish.kind === 'order' && q.task.wish.i === i)); if (!p || free < 0) return;
      p.task = { wish: { kind: 'order', i: free, pose: 'talk', text: `Bringt Emil die Order für ${o.coin}.` }, until: this.time + 14, stay: 2.5, then: () => { this.busy = this.time; this.on.order?.(p, o); } };
    }
    lamps(dt, still) {
      const b = this.M.D.brake, on = b >= 0.95 ? 2 : b >= 0.6 ? 1 : 0; this.S.lights.forEach((m, i) => m.material.color.copy(i === on ? m.userData.on : m.userData.off));
      const goal = -0.75 + 1.5 * (1 - b); this.lever += (goal - this.lever) * (still ? 1 : Math.min(1, dt * 4)); this.S.lever.rotation.x = this.lever;
    }
    mark(ring, p) { ring.visible = !!p; if (p) ring.position.set(p.x, 0.045 + p.y, p.z); }
  }
  Figure.prototype.turnTo = function (ry, dt) { let d = (ry - this.ry) % (2 * Math.PI); if (d > Math.PI) d -= 2 * Math.PI; if (d < -Math.PI) d += 2 * Math.PI; this.ry += d * Math.min(1, dt * 9); };
  window.OfficeSim = { Sim, STAFF };
})();
