/* Was die Figuren tun. Alles Wichtige folgt den gerechneten Daten:
   Order -> Gang zum Orderdesk, kein Budget -> Ersatzbank und Laufband, Quartalsbeginn -> Training,
   Monatsbeginn -> Besprechung, Ruths Bremse -> Hebel und Ampel, auffälliger Tag -> Besuch vom Chef.
   Auf der Bahn und den Laufbändern übt fast immer jemand, weil alle Varianten mit jeder neuen Stunde weiterrechnen.
   Kaffee und Nickerchen sind Beiwerk. */
(function () {
  'use strict';
  const T = THREE, { Figure, Walkways } = OfficePeople;
  const STAFF = ['henrik', 'ruth', 'emil', 'deniz', 'gina', 'sami'];
  // Stunden Simulation pro Sekunde, wie lange Training und Besprechung zu sehen sind und wie viele Stunden eine Beschäftigung dauert
  const MODES = { watch: { speed: 0.4, train: [2, 9], meet: 5, walk: 2.5, block: 6 }, fast: { speed: 2.4, train: [2, 38], meet: 24, walk: 5.5, block: 30 }, lapse: { speed: 24, train: [0, 72], meet: 0, walk: 0, block: 240 } };
  const dice = (a, b) => { let x = Math.imul(a * 374761393 + b * 668265263, 1274126177); x ^= x >>> 15; x = Math.imul(x, 2246822519); x ^= x >>> 13; return (x >>> 0) / 4294967296; };

  class Sim {
    constructor(S, M, on) {
      this.S = S; this.M = M; this.on = on; this.mode = 'watch'; this.ways = new Walkways(S.blocked); this.time = 0; this.h = -1; this.taken = new Map(); this.days = [];
      this.people = [...M.workers.map(w => w.key), ...STAFF].map((key, i) => { const p = new Figure(key, S); p.i = i; p.worker = M.byKey[key] || null; p.order = -99; p.task = null; S.scene.add(p.mesh); return p; });
      this.by = Object.fromEntries(this.people.map(p => [p.key, p]));
      const body = new T.BoxGeometry(1, 1, 1), mat = () => new T.MeshBasicMaterial({ toneMapped: false });
      this.candle = new T.InstancedMesh(body, mat(), 45); this.candle.frustumCulled = false; S.scene.add(this.candle);
      this.ring = new T.Mesh(new T.RingGeometry(0.8, 0.94, 44), new T.MeshBasicMaterial({ color: '#4f86c0', transparent: true, opacity: 0.95, depthWrite: false })); this.ring.rotation.x = -Math.PI / 2; this.ring.visible = false; S.scene.add(this.ring);
      this.hover = this.ring.clone(); this.hover.material = this.ring.material.clone(); this.hover.material.opacity = 0.5; S.scene.add(this.hover);
      this.starts = M.starts; this.quarters = this.starts.filter((h, i) => i % 3 === 0);
      this.lever = 0;
    }
    /** Läuft gerade Training oder Besprechung? */
    phase(h) {
      const m = MODES[this.mode], q = this.quarters.filter(x => x <= h).pop(), s = this.starts.filter(x => x <= h).pop();
      if (q !== undefined && h - q >= m.train[0] && h - q < m.train[1]) return 'train';
      const begin = s === q ? m.train[1] : 6; if (s !== undefined && m.meet && h - s >= begin && h - s < begin + m.meet) return 'meet';
      return null;
    }
    slot(p, kind) {                                                            // freien Platz suchen und reservieren
      const list = this.S.spots[kind]; let best = -1;
      for (let i = 0; i < list.length; i++) { const k = kind + i, who = this.taken.get(k); if (who === p) return i; if (!who && best < 0) best = i; }
      const start = Math.floor(dice(p.i, 7) * list.length); if (best >= 0) for (let j = 0; j < list.length; j++) { const i = (start + j) % list.length; if (!this.taken.get(kind + i)) { best = i; break; } }
      return best;
    }
    /** Tageskerze und Zahl der offenen Positionen, höchstens alle sechs Simulationsminuten neu gerechnet. */
    look(w, h) { const k = Math.floor(h * 10), c = this.days[w.i]; return c && c.k === k ? c : this.days[w.i] = { k, day: this.M.today(w, h), open: this.M.count(w, h) }; }
    /** Wer hat heute den auffälligsten Tag? Dort schaut Henrik vorbei und bleibt, bis sein Block um ist oder die Figur weggeht. */
    notable(h, block) {
      if (this.guest?.block === block && (!this.guest.p || /^(desk|order)/.test(this.guest.p.at))) return this.guest.p; let best = null, top = 0.6;
      for (const p of this.people) if (p.worker && p.at === 'desk' && !this.M.benched(p.worker, h)) { const d = this.look(p.worker, h).day, q = Math.abs(d.now) / d.usual; if (q > top) { top = q; best = p; } }
      this.guest = { block, p: best }; return best;
    }
    /** Was die Figur zur Stunde h tun möchte: { kind, i, pose, text }. Eine Beschäftigung dauert einen Block lang (10 bis 15 echte
        Sekunden, damit auch jeder ankommt), und jede Figur wechselt zu ihrer eigenen Zeit. */
    wish(p, h, phase) {
      if (p.task && p.task.until > this.time) return p.task.wish;
      const M = this.M, w = p.worker, len = MODES[this.mode].block, shift = dice(p.i, 3), block = Math.floor(h / len + shift), r = dice(p.i + 1, block), r2 = dice(p.i + 40, Math.floor(2 * h / len));
      const hour = M.local((block + 0.5 - shift) * len).hour, night = this.mode === 'watch' && (hour >= 22.5 || hour < 5.5);
      if (w) {
        if (phase === 'train') return { kind: 'track', i: w.i, pose: 'run', text: 'Trainiert auf der Bahn: sucht die besten Einstellungen fürs neue Quartal.' };
        if (phase === 'meet') return { kind: 'arena', i: w.i, pose: 'listen', text: 'Hört zu, wie Henrik die neuen Budgets verteilt.' };
        if (M.benched(w, h)) return r < 0.62 && !night ? { kind: 'tread', pose: 'run', text: 'Kein Budget. Trainiert auf dem Laufband und handelt nur zur Übung.' } : { kind: 'bench', pose: r2 < 0.35 ? 'talk' : 'sit', text: 'Kein Budget. Sitzt auf der Ersatzbank und handelt nur zur Übung.' };
        const { day, open: n } = this.look(w, h), mood = day.now / day.usual, next = M.next(w, h) - h, last = w.step - next;
        if (!night && r < 0.09) return { kind: 'track', i: w.i, pose: 'run', text: 'Dreht Übungsrunden. Alle Varianten rechnen mit den neuen Kursen weiter.' };
        if (!night && r < 0.16) return { kind: 'tread', pose: 'run', text: 'Übt auf dem Laufband. Alle Varianten rechnen mit den neuen Kursen weiter.' };
        if (r > (night ? 0.94 : n ? 0.91 : 0.55)) return { kind: 'coffee', pose: 'coffee', text: n ? 'Holt sich einen Kaffee.' : 'Hat keine Position offen und macht Pause.' };
        if (!night && r < 0.2) return { kind: 'bench', pose: r2 < 0.4 ? 'talk' : 'sit', text: 'Verschnauft nach den Übungsrunden.' };
        if (!night && r < 0.25) return { kind: 'arena', i: (w.i * 5) % 21, pose: 'listen', text: 'Schaut auf den großen Bildschirm.' };
        const at = n ? `Sitzt am Platz und beobachtet ${n === 1 ? 'eine Position' : n + ' Positionen'}.` : 'Hat keine Position offen und wartet auf die nächste Gelegenheit.';
        if (w.step > 1 && (next < 0.7 || last < 0.8)) return { kind: 'desk', pose: 'type', text: next < 0.7 ? 'Rechnet: gleich kommt die nächste Entscheidung.' : 'Hat gerade entschieden.' };
        if (n && mood > 1.5) return { kind: 'desk', pose: r2 < 0.5 ? 'yeah' : 'relax', text: `Guter Tag. ${at}` };
        if (n && mood < -1.5) return { kind: 'desk', pose: 'slump', text: `Schlechter Tag. ${at}` };
        if (night && r < 0.35) return { kind: 'desk', pose: 'nap', text: `Macht ein Nickerchen am Schreibtisch. ${n ? 'Die Positionen laufen weiter.' : 'Es ist keine Position offen.'}` };
        return { kind: 'desk', pose: r2 < 0.34 ? 'type' : r2 < 0.85 ? 'watch' : 'relax', text: at };
      }
      if (p.key === 'henrik' && !phase && !night && r > 0.35) {
        const g = this.notable(h, block); if (g) { const d = this.look(g.worker, h).day.now, sum = M.fmt.gain(d); return { kind: 'visit', to: g, pose: 'talk', text: d > 0 ? `Steht bei ${g.worker.name} und lobt: ${sum} heute.` : `Steht bei ${g.worker.name} und fragt nach: ${sum} heute.` }; }
      }
      if (p.key === 'henrik') return phase === 'meet' ? { kind: 'stage', pose: 'present', text: 'Verteilt die Budgets für den neuen Monat.' } : phase === 'train' ? { kind: 'trainer', pose: 'talk', text: 'Schaut beim Training zu.' } : { kind: 'henrik', pose: night ? 'nap' : r < 0.5 ? 'watch' : r < 0.8 ? 'type' : 'relax', text: 'Sitzt im Chefbüro und liest die Zeugnisse.' };
      if (p.key === 'ruth' && r2 < 0.14 && M.brake(h) === 1) return { kind: 'lever', pose: 'check', text: 'Prüft, ob der Bremshebel leicht geht. Die Bremse ist offen.' };
      if (p.key === 'ruth') return { kind: 'ruth', pose: r < 0.3 ? 'type' : 'watch', text: M.brake(h) < 1 ? `Bremst gerade: Alle Positionen laufen mit ${M.fmt.pct(M.brake(h), 0)} der normalen Größe.` : 'Passt auf. Die Bremse ist offen.' };
      if (p.key === 'emil') return { kind: 'emil', pose: this.time - (this.busy || -9) < 4 ? 'counter' : r < 0.5 ? 'stand' : 'check', text: 'Nimmt am Orderdesk die Aufträge an.' };
      if (p.key === 'deniz') return r < 0.4 ? { kind: 'rack', pose: 'check', text: 'Prüft die Server.' } : { kind: 'deniz', pose: 'type', text: 'Holt neue Kurse und kontrolliert sie.' };
      if (p.key === 'gina') return r < 0.22 && !night ? { kind: 'coffee', pose: 'coffee', text: 'Wartet auf ihre Daten und trinkt einen Kaffee.' } : { kind: 'gina', pose: night ? 'nap' : r2 < 0.5 ? 'sit' : 'relax', text: 'Wartet auf ihre Daten. Ohne sie kann sie nicht anfangen.' };
      if (h < M.sami.stop) return { kind: 'desk', pose: r < 0.6 ? 'type' : 'watch', text: 'Handelt mit dem Scalper aus deinem Projekt.' };
      return r < 0.3 ? { kind: 'coffee', pose: 'coffee', text: 'Darf nicht mehr handeln und kümmert sich um den Kaffee.' } : { kind: 'barista', pose: 'counter', text: 'Darf nicht mehr handeln und kocht Kaffee für alle.' };
    }
    place(p, w) {
      const s = this.S.spots, one = ['henrik', 'ruth', 'deniz', 'gina', 'emil', 'stage', 'lever', 'rack', 'barista'];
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
    /** Ein Bild weiter. dt in echten Sekunden, h = Simulationsstunde, jump = Zeitsprung (alle sofort an ihren Platz). */
    step(dt, h, jump, still) {
      this.time += dt; const m = MODES[this.mode], before = this.h; this.h = h; jump = jump || !m.walk || before < 0;
      const phase = this.phase(h); if (phase !== this.lastPhase && before >= 0) this.on.phase?.(phase, h); this.lastPhase = phase;
      if (before >= 0 && h > before && h - before < 48) this.happen(before, h, phase, m);
      for (const p of this.people) {
        const w = this.wish(p, h, phase), [spot, id] = this.place(p, w); p.text = w.text;
        if (id !== p.at) this.go(p, spot, id, jump);
        if (jump && p.path) this.go(p, spot, id, true);
        const up = p.path ? 0 : spot.lift || 0; p.y = still || jump ? up : p.y + (up - p.y) * Math.min(1, dt * 12);                      // Stufe zum Podest oder Laufband
        if (p.path) {
          let left = (w.kind === 'track' ? 1.35 : 1) * m.walk * dt; p.stride += left * 3.6;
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
        p.update(dt, this.time, still);
      }
      this.lamps(h, dt, still); this.candles(h);
    }
    /** Ereignisse zwischen zwei Bildern: Orders, Bremse, Training. */
    happen(a, b, phase, m) {
      const M = this.M;
      for (const p of this.people) if (p.worker) {
        const o = M.orders(p.worker, a, b); if (!o.length) continue; let top = o[0]; for (const x of o) if (Math.abs(x.usd) > Math.abs(top.usd)) top = x; this.busy = this.time;
        this.on.order?.(p, top, o.length);
        const free = this.S.spots.order.findIndex((_, i) => !this.taken.get('order' + i) && !this.people.some(q => q.task?.wish.kind === 'order' && q.task.wish.i === i));
        if (m.walk && !phase && !p.task && !p.path && free >= 0 && p.at === 'desk' && this.time - p.order > (this.mode === 'watch' ? 16 : 7)) { p.order = this.time; p.task = { wish: { kind: 'order', i: free, pose: 'talk', text: `Bringt Emil ${o.length === 1 ? 'einen Auftrag' : o.length + ' Aufträge'}.` }, until: this.time + 14, stay: 1.4 }; }
      }
      for (const [h, from, to] of M.D.ruth.brake) if (h > a && h <= b) { this.on.brake?.(h, from, to); const r = this.by.ruth; if (m.walk) r.task = { wish: { kind: 'lever', pose: 'pull', text: to < from ? 'Zieht die Bremse an.' : 'Löst die Bremse.' }, until: this.time + 9, stay: 2.2 }; }
    }
    lamps(h, dt, still) {
      const b = this.M.brake(h), on = b >= 0.95 ? 2 : b >= 0.6 ? 1 : 0; this.S.lights.forEach((m, i) => m.material.color.copy(i === on ? m.userData.on : m.userData.off));
      const goal = -0.75 + 1.5 * (1 - b); this.lever += (goal - this.lever) * (still ? 1 : Math.min(1, dt * 4)); this.S.lever.rotation.x = this.lever;
    }
    /** Kerze über dem Kopf: Tagesgewinn als Körper, Tief und Hoch des Tages als Docht. Wer heute nichts bewegt, hat keine. */
    candles(h) {
      const m = this._m ||= new T.Matrix4(), c = this._c ||= { up: new T.Color('#2f9e5f'), down: new T.Color('#c8262f'), upQuiet: new T.Color('#8fb89d'), downQuiet: new T.Color('#c99a9a'), line: new T.Color(), wick: new T.Color(), day: new T.Color('#7d776b'), night: new T.Color('#faf9f5') };
      c.wick.copy(c.line.lerpColors(c.day, c.night, this.S.night > 0.4 ? 1 : 0));
      // Die Kerzen schauen immer in die Kamera, sonst sieht man von oben nur ihren Deckel
      const cam = this.S.camera, up = this._up ||= new T.Vector3(); up.set(0, 1, 0).applyQuaternion(cam.quaternion); let n = 0;
      const put = (p, base, y, w, t, color, deep) => { m.compose(this._at ||= new T.Vector3(), cam.quaternion, this._s ||= new T.Vector3()); this._at.set(p.x + up.x * y, base + up.y * y, p.z + up.z * y); this._s.set(w, Math.max(t, 0.001), deep); m.compose(this._at, cam.quaternion, this._s); this.candle.setMatrixAt(n, m); this.candle.setColorAt(n++, color); };
      for (const p of this.people) if (p.worker) {
        const { day: d } = this.look(p.worker, h), k = x => Math.max(-1.1, Math.min(1.1, x / d.usual * 0.6)), base = p.y + (p.now.hip + p.now.bounce + p.tall) * p.size + 0.42, b = k(d.now), lo = k(d.low), hi = k(d.high);
        const zero = Math.max(0, -lo - 0.12);      // die Nulllinie rückt hoch, damit kein Verlust vor dem Gesicht hängt
        p.top = base + Math.max(0.05, zero + hi); p.head = base - 0.42; p.day = d; if (hi - lo < 0.03) continue;
        const size = Math.max(Math.abs(b), 0.07), sign = b < 0 ? -1 : 1;                       // mindestens ein kleiner farbiger Block, sonst bliebe nur ein Kreuz
        put(p, base, zero + (lo + hi) / 2, 0.04, hi - lo, c.wick, 0.02); put(p, base, zero, 0.3, 0.025, c.line, 0.06); put(p, base, zero + sign * size / 2, 0.2, size, sign > 0 ? (d.practice ? c.upQuiet : c.up) : d.practice ? c.downQuiet : c.down, 0.04);
      } else p.head = p.top = p.y + (p.now.hip + p.now.bounce + p.tall) * p.size;
      this.candle.count = n; this.candle.instanceMatrix.needsUpdate = true; if (this.candle.instanceColor) this.candle.instanceColor.needsUpdate = true;
    }
    mark(ring, p) { ring.visible = !!p; if (p) ring.position.set(p.x, 0.045 + p.y, p.z); }
  }
  Figure.prototype.turnTo = function (ry, dt) { let d = (ry - this.ry) % (2 * Math.PI); if (d > Math.PI) d -= 2 * Math.PI; if (d < -Math.PI) d += 2 * Math.PI; this.ry += d * Math.min(1, dt * 9); };
  window.OfficeSim = { Sim, MODES, STAFF };
})();
