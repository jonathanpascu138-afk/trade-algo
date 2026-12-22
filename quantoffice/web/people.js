/* Die Figuren: kleine Pixel-Wesen im Stil von Claude Code. Körper, Augen, Ärmchen und vier Beine folgen
   dem Pixelraster des Vorbilds (U = ein Pixel); jede Figur hat ein eigenes Erkennungszeichen.
   Was eine Figur gerade tut, entscheidet sim.js; hier steht nur, wie es aussieht. */
(function () {
  'use strict';
  const T = THREE, U = 0.09, LEGS = 0.2, W = 6 * U, D = 0.3, TOP = LEGS + 8 * U, EYE = TOP - 3 * U, ARMY = LEGS + 3 * U;
  const HIPS = 0, BODY = 1, ARM = 2, ARM_R = 3, LEG = 4, LEG_R = 5, EYES = 6, SPIN = 7;
  const JOINT = [[0, LEGS, 0], [0, LEGS, 0], [W - 0.02, ARMY, 0.08], [0.02 - W, ARMY, 0.08], [0, LEGS + 0.03, 0.1], [0, LEGS + 0.03, 0.1], [0, EYE, D], [0, TOP, 0]];
  const PARENT = [-1, HIPS, BODY, BODY, HIPS, HIPS, BODY, BODY];
  const CLAY = '#d97757', EYEC = '#1a1918', INK = '#30302e', IVORY = '#faf9f5', SKY = '#6a9bcc', OLIVE = '#788c5d', GOLD = '#e8b64c', FIG = '#c46686', STONE = '#b0aea5', LEAF = '#7fa35a', RED = '#b8352f';

  // ---------- Bausteine für Kopfbedeckungen und Gesicht ----------
  const glasses = (m, c = INK) => { for (const s of [1, -1]) { const x = s * 3.5 * U; m.box(x, EYE + 0.1, D + 0.02, 0.26, 0.035, 0.04, c, 0.005).box(x, EYE - 0.135, D + 0.02, 0.26, 0.035, 0.04, c, 0.005).box(x - 0.115, EYE - 0.12, D + 0.02, 0.035, 0.24, 0.04, c, 0.005).box(x + 0.115, EYE - 0.12, D + 0.02, 0.035, 0.24, 0.04, c, 0.005).box(s * (W + 0.01), EYE + 0.08, 0.1, 0.03, 0.035, 0.46, c, 0.005); } m.box(0, EYE + 0.03, D + 0.02, 0.4, 0.035, 0.04, c, 0.005); };
  const cap = (m, c, dir = 1, c2 = c) => m.box(0, TOP - 0.03, 0, 0.84, 0.2, 0.56, c, 0.03).box(0, TOP - 0.03, dir * 0.4, 0.7, 0.05, 0.3, c2, 0.02).box(0, TOP + 0.17, 0, 0.1, 0.04, 0.1, c2, 0.01);
  const phones = (m, c) => { m.box(0, TOP + 0.02, 0, 2 * W + 0.16, 0.07, 0.12, c, 0.02); for (const s of [1, -1]) m.box(s * (W + 0.05), EYE + 0.05, 0, 0.07, TOP - EYE + 0.02, 0.1, c, 0.02).box(s * (W + 0.06), EYE - 0.14, 0, 0.12, 0.28, 0.28, c, 0.04); };
  const tie = (m, c) => m.box(0, LEGS + 0.27, D + 0.012, 0.11, 0.07, 0.04, c, 0.008).box(0, LEGS + 0.03, D + 0.01, 0.085, 0.25, 0.03, c, 0.008);
  const bow = (m, c, y = LEGS + 0.2) => { for (const s of [1, -1]) m.box(s * 0.085, y, D + 0.015, 0.12, 0.13, 0.05, c, 0.015); m.box(0, y + 0.035, D + 0.03, 0.06, 0.06, 0.05, c, 0.01); };
  const tash = (m, c) => { for (const s of [1, -1]) m.box(s * 0.09, LEGS + 0.28, D + 0.02, 0.17, 0.065, 0.05, c, 0.015).box(s * 0.185, LEGS + 0.31, D + 0.02, 0.05, 0.08, 0.05, c, 0.012); };
  const band = (m, c, y = TOP - 0.13) => m.box(0, y, 0, 2 * W + 0.05, 0.085, 2 * D + 0.05, c, 0.012);

  // Erkennungszeichen: { dress, hat = zusätzliche Höhe, small, spin }
  const LOOK = {
    trend: { hat: 0.06, dress: m => { band(m, SKY); m.box(W + 0.03, TOP - 0.3, -0.1, 0.04, 0.2, 0.09, SKY, 0.01, 0, 0.3); } },
    ausbruch: { hat: 0.34, dress: m => { m.box(0, TOP - 0.05, 0, 0.98, 0.2, 0.64, STONE, 0.04).box(0, TOP + 0.13, 0, 0.7, 0.1, 0.46, STONE, 0.04).box(0, TOP - 0.06, 0, 1.12, 0.07, 0.68, '#8a7a5c', 0.015); for (const s of [1, -1]) m.box(s * 0.55, TOP + 0.04, 0, 0.16, 0.13, 0.13, IVORY, 0.02).box(s * 0.6, TOP + 0.14, 0, 0.1, 0.2, 0.1, IVORY, 0.02); } },
    schnaeppchen: { hat: 0.3, dress: m => { m.box(0, TOP - 0.03, 0, 0.82, 0.1, 0.56, OLIVE, 0.03).box(0, TOP + 0.05, 0, 0.6, 0.12, 0.42, OLIVE, 0.05).box(0, TOP + 0.05, 0, 0.62, 0.05, 0.44, IVORY, 0.01).box(0.27, TOP + 0.09, -0.02, 0.05, 0.24, 0.05, RED, 0.01, 0, 0, -0.3); m.box(0, LEGS + 0.12, 0, 2 * W + 0.05, 0.07, 2 * D + 0.05, '#8a5a3c', 0.01).box(-0.27, LEGS - 0.01, D + 0.05, 0.24, 0.2, 0.1, '#8a5a3c', 0.02); } },
    wallstreet: { hat: 0.48, dress: m => { m.box(0, TOP - 0.01, 0, 0.92, 0.06, 0.64, INK, 0.02).box(0, TOP + 0.03, 0, 0.58, 0.42, 0.42, INK, 0.02).box(0, TOP + 0.05, 0, 0.6, 0.08, 0.44, GOLD, 0.01); tie(m, INK); } },
    rotation: { hat: 0.32, spin: 7, dress: m => { m.box(0, TOP - 0.02, 0, 0.72, 0.13, 0.5, SKY, 0.04).box(0.18, TOP - 0.015, 0, 0.2, 0.135, 0.515, GOLD, 0.03).box(-0.18, TOP - 0.015, 0, 0.2, 0.135, 0.515, OLIVE, 0.03).box(0, TOP + 0.1, 0, 0.05, 0.17, 0.05, INK, 0.01).on(SPIN).box(0, TOP + 0.26, 0, 0.62, 0.035, 0.11, RED, 0.015); } },
    momentum: { hat: 0.1, dress: m => phones(m, INK) },
    funding: { hat: 0.26, dress: m => { for (let i = 0; i < 4; i++) m.box((i % 2) * 0.03, TOP + i * 0.062, 0, 0.36, 0.052, 0.36, GOLD, 0.02); glasses(m); } },
    zins: { hat: 0.26, small: 0.94, dress: m => { m.box(0, TOP - 0.05, -0.03, 1.02, 0.11, 0.6, '#d9d7cf', 0.05).box(0, TOP + 0.04, -0.08, 0.36, 0.22, 0.32, '#d9d7cf', 0.08); glasses(m, '#7a6a9a'); } },
    masse: { hat: 0.26, small: 1.06, dress: m => { m.box(0, TOP - 0.01, 0, 0.94, 0.055, 0.66, '#5a4636', 0.02).box(0, TOP + 0.03, 0, 0.62, 0.21, 0.46, '#5a4636', 0.08).box(0, TOP + 0.03, 0, 0.64, 0.06, 0.48, IVORY, 0.01); tash(m, '#4a382b'); } },
    wetten: { hat: 0.26, dress: m => { m.box(0, TOP - 0.01, 0, 1.0, 0.05, 0.7, OLIVE, 0.02).box(0, TOP + 0.03, 0, 0.62, 0.21, 0.44, OLIVE, 0.05).box(0, TOP + 0.03, 0, 0.64, 0.06, 0.46, INK, 0.01).box(0.27, TOP + 0.05, 0.2, 0.13, 0.19, 0.03, IVORY, 0.005, 0, -0.1, -0.25).box(0.27, TOP + 0.12, 0.225, 0.05, 0.05, 0.02, RED, 0.004); } },
    ki: { hat: 0.34, dress: m => { m.box(0, TOP, 0, 0.16, 0.05, 0.16, STONE, 0.01).box(0, TOP + 0.04, 0, 0.035, 0.2, 0.035, STONE, 0.006).box(0, TOP + 0.23, 0, 0.11, 0.11, 0.11, '#7fd4a0', 0.02); band(m, INK, TOP - 0.12); for (const s of [1, -1]) m.box(s * 0.17, TOP - 0.17, D + 0.03, 0.25, 0.17, 0.08, STONE, 0.03).box(s * 0.17, TOP - 0.14, D + 0.06, 0.17, 0.11, 0.04, SKY, 0.01); } },
    doppel: { hat: 0.24, small: 0.96, dress: m => { glasses(m, FIG); m.box(0, TOP - 0.02, 0, 0.7, 0.09, 0.5, FIG, 0.04); for (const s of [1, -1]) m.box(s * 0.3, TOP + 0.03, -0.04, 0.22, 0.2, 0.22, FIG, 0.07); m.box(W + 0.02, LEGS + 0.12, 0.12, 0.03, 0.2, 0.2, IVORY, 0.01); } },
    ruhe: { hat: 0.38, dress: m => m.box(0, TOP - 0.04, 0, 0.94, 0.11, 0.62, IVORY, 0.04).box(0, TOP + 0.05, 0, 0.74, 0.12, 0.48, '#8f8cc0', 0.04).box(0.1, TOP + 0.15, 0, 0.48, 0.12, 0.34, '#8f8cc0', 0.04).box(0.27, TOP + 0.24, 0, 0.27, 0.1, 0.2, '#8f8cc0', 0.03).box(0.44, TOP + 0.17, 0, 0.14, 0.14, 0.14, IVORY, 0.04) },
    umkehr: { hat: 0.2, dress: m => cap(m, SKY, -1, IVORY) },
    uhrzeit: { hat: 0.42, dress: m => { m.box(0, TOP + 0.02, 0, 0.4, 0.32, 0.2, IVORY, 0.05).box(0, TOP + 0.05, 0.09, 0.3, 0.26, 0.04, '#ffffff', 0.02).box(0, TOP + 0.17, 0.118, 0.025, 0.11, 0.02, INK, 0.004).box(0.045, TOP + 0.165, 0.118, 0.09, 0.025, 0.02, INK, 0.004); for (const s of [1, -1]) m.box(s * 0.13, TOP + 0.33, 0, 0.13, 0.09, 0.13, GOLD, 0.03).box(s * 0.13, TOP - 0.01, 0, 0.05, 0.05, 0.05, GOLD, 0.01); bow(m, INK); } },
    henrik: { hat: 0.28, small: 1.1, dress: m => { m.box(0, TOP - 0.01, 0, 0.76, 0.12, 0.5, GOLD, 0.012); for (const x of [-0.32, 0, 0.32]) for (const z of [0.2, -0.2]) m.box(x, TOP + 0.1, z, 0.11, 0.14, 0.09, GOLD, 0.012); m.box(0, TOP + 0.02, 0.25, 0.08, 0.07, 0.03, RED, 0.01).box(0.27, TOP + 0.02, 0.25, 0.07, 0.06, 0.03, SKY, 0.01).box(-0.27, TOP + 0.02, 0.25, 0.07, 0.06, 0.03, SKY, 0.01); tie(m, INK); } },
    ruth: { hat: 0.26, dress: m => m.box(0, TOP - 0.03, 0.04, 1.02, 0.06, 0.74, '#f0c33c', 0.02).box(0, TOP + 0.01, 0, 0.86, 0.17, 0.56, '#f0c33c', 0.06).box(0, TOP + 0.05, 0, 0.14, 0.17, 0.6, '#fbe08a', 0.03).box(0, LEGS + 0.05, 0, 2 * W + 0.03, 0.08, 2 * D + 0.03, '#f0c33c', 0.01).box(0, LEGS + 0.07, 0, 2 * W + 0.04, 0.035, 2 * D + 0.04, IVORY, 0.005) },
    emil: { hat: 0.06, dress: m => { band(m, INK, TOP - 0.1); m.box(0, TOP - 0.09, D + 0.12, 0.9, 0.04, 0.26, '#6fae7c', 0.015, 0, 0.15); tash(m, '#4a382b'); } },
    deniz: { hat: 0.1, dress: m => { phones(m, OLIVE); m.box(W - 0.02, LEGS + 0.24, 0.24, 0.05, 0.05, 0.3, OLIVE, 0.01).box(W - 0.13, LEGS + 0.225, D + 0.07, 0.2, 0.08, 0.08, INK, 0.02); } },
    gina: { hat: 0.2, small: 0.94, dress: m => { for (const s of [1, -1]) m.box(0.27 + s * 0.13, TOP - 0.02, 0.1, 0.18, 0.2, 0.12, FIG, 0.04, 0, 0, s * -0.2); m.box(0.27, TOP + 0.02, 0.11, 0.1, 0.1, 0.14, '#e59ab4', 0.02); } },
    sami: { hat: 0.2, small: 0.96, dress: m => { cap(m, INK); m.box(0, LEGS - 0.01, D + 0.005, 0.72, 0.3, 0.03, IVORY, 0.01).box(0, LEGS + 0.08, D + 0.02, 0.26, 0.11, 0.02, '#d4a27f', 0.005); } },
  };

  class Body extends OfficeBuilder {
    constructor() { super(); this.bone = 0; this.b = []; }
    add(...a) { super.add(...a); while (this.b.length < this.p.length / 3) this.b.push(this.bone); return this; }
    on(bone) { this.bone = bone; return this; }
  }

  function build(look) {
    const m = new Body();
    m.on(BODY).box(0, LEGS, 0, 2 * W, TOP - LEGS, 2 * D, CLAY, 0.022);
    m.on(ARM).box(W + 0.07, ARMY - U, 0.08, 0.2, 2 * U, 0.2, CLAY, 0.018); m.on(ARM_R).box(-W - 0.07, ARMY - U, 0.08, 0.2, 2 * U, 0.2, CLAY, 0.018);
    // Vier Beine in einer Reihe; je zwei schwingen zusammen
    for (const [bone, xs] of [[LEG, [4.5, -2.5]], [LEG_R, [2.5, -4.5]]]) for (const x of xs) m.on(bone).box(x * U, 0, 0.1, 0.115, LEGS + 0.05, 0.17, CLAY, 0.012);
    for (const s of [1, -1]) m.on(EYES).box(s * 3.5 * U, EYE - U, D, 1.15 * U, 2 * U, 0.025, EYEC, 0.004);
    m.on(BODY); look.dress(m);
    const g = new T.BufferGeometry(), n = m.b.length, si = new Uint16Array(n * 4), sw = new Float32Array(n * 4);
    for (let i = 0; i < n; i++) { si[i * 4] = m.b[i]; sw[i * 4] = 1; }
    g.setAttribute('position', new T.Float32BufferAttribute(m.p, 3)); g.setAttribute('normal', new T.Float32BufferAttribute(m.n, 3)); g.setAttribute('color', new T.Float32BufferAttribute(m.c, 3));
    g.setAttribute('skinIndex', new T.Uint16BufferAttribute(si, 4)); g.setAttribute('skinWeight', new T.Float32BufferAttribute(sw, 4));
    return g;
  }

  const material = new T.MeshLambertMaterial({ vertexColors: true });

  class Figure {
    constructor(key, S) {
      this.key = key; this.look = LOOK[key]; this.S = S;
      this.bones = JOINT.map(([x, y, z], i) => { const b = new T.Bone(), p = PARENT[i]; b.position.set(x - (p < 0 ? 0 : JOINT[p][0]), y - (p < 0 ? 0 : JOINT[p][1]), z - (p < 0 ? 0 : JOINT[p][2])); return b; });
      PARENT.forEach((p, i) => p >= 0 && this.bones[p].add(this.bones[i]));
      this.mesh = new T.SkinnedMesh(build(this.look), material); this.mesh.add(this.bones[0]); this.mesh.updateMatrixWorld(true); this.mesh.bind(new T.Skeleton(this.bones));
      this.mesh.castShadow = this.mesh.receiveShadow = true; this.mesh.frustumCulled = false; this.size = 1.04 * (this.look.small || 1); this.mesh.scale.setScalar(this.size); this.tall = TOP + this.look.hat;
      const prop = f => { const b = new OfficeBuilder(); f(b); const m = b.mesh(S.matte); m.visible = false; m.position.set(-0.17, 0.09, 0.06); this.bones[ARM_R].add(m); return m; };
      this.cup = prop(b => b.cyl(0, 0, 0, 0.055, 0.14, '#ffffff', 0.07, 12).cyl(0, 0.135, 0, 0.055, 0.01, '#5a3c28', 0.055, 12)); this.slip = prop(b => b.box(0, 0, 0, 0.03, 0.34, 0.26, '#ffffff', 0.004).box(-0.018, 0.24, 0, 0.004, 0.03, 0.18, CLAY, 0.001).box(-0.018, 0.16, 0, 0.004, 0.025, 0.18, STONE, 0.001).box(-0.018, 0.09, 0, 0.004, 0.025, 0.18, STONE, 0.001));
      this.x = 0; this.z = 0; this.ry = 0; this.y = 0; this.path = null; this.seed = [...key].reduce((s, c) => (s * 31 + c.charCodeAt(0)) % 997, 7); this.phase = this.seed / 50; this.stride = this.seed;
      this.now = { hip: 0, lean: 0, twist: 0, tilt: 0, squash: 0, eye: 1, a: [0, 0, 0], A: [0, 0, 0], l: 0, L: 0, bounce: 0 }; this.pose = 'stand';
    }
    /** Haltung der aktuellen Pose. a/A = linkes/rechtes Ärmchen [auf und ab kippen, nach vorn, heben], l/L = Beinpaare. */
    want(t) {
      const s = Math.sin, p = this.phase, u = this.stride, o = { hip: 0, lean: 0, twist: s(t * 0.6 + p) * 0.1, tilt: 0, squash: s(t * 1.9 + p) * 0.012, eye: 1, a: [0, 0, 0], A: [0, 0, 0], l: 0, L: 0, bounce: 0 };
      const sit = () => { o.hip = 0.3; o.l = o.L = -1.5; }, lift = (x, y = x, fwd = 0) => { o.a = [0, -fwd, x]; o.A = [0, fwd, -y]; };
      switch (this.pose) {
        case 'walk': case 'carry': o.l = s(u) * 0.6; o.L = -o.l; o.tilt = s(u) * 0.06; o.bounce = Math.abs(Math.cos(u)) * 0.05; o.twist = 0; lift(s(u) * 0.35, -s(u) * 0.35); if (this.pose === 'carry') o.A = [0, 0.5, -0.5]; break;
        case 'run': o.l = s(u) * 0.95; o.L = -o.l; o.lean = 0.12; o.tilt = s(u) * 0.05; o.bounce = Math.abs(Math.cos(u)) * 0.14; o.twist = 0; lift(0.3 + s(u) * 0.5, 0.3 - s(u) * 0.5); break;
        case 'type': sit(); o.lean = 0.07; o.a = [0, -0.75, s(t * 14 + p) * 0.35]; o.A = [0, 0.75, s(t * 12 + p + 1) * 0.35]; o.twist = s(t * 0.9 + p) * 0.06; break;
        case 'watch': sit(); o.lean = 0.09; lift(-0.15, -0.15, 0.5); o.twist = s(t * 0.45 + p) * 0.2; break;
        case 'relax': sit(); o.lean = -0.13; lift(0.95); o.twist = s(t * 0.4 + p) * 0.12; break;
        case 'slump': sit(); o.lean = 0.2; o.squash = -0.07; o.eye = 0.5; lift(-0.75, -0.75, 0.3); o.twist = s(t * 1.4 + p) * 0.08; break;
        case 'nap': sit(); o.lean = 0.16; o.squash = -0.06 + s(t * 1.3 + p) * 0.03; o.eye = 0.12; o.tilt = 0.1; o.twist = 0.15; lift(-0.6); break;
        case 'sit': sit(); lift(-0.2); o.twist = s(t * 0.5 + p) * 0.3; break;
        case 'sofa': sit(); o.lean = -0.1; o.a = [0, 0, 0.25]; o.A = [0, 0.8, -Math.max(0, s(t * 0.6 + p)) * 0.6]; o.twist = s(t * 0.4 + p) * 0.25; break;
        case 'yeah': sit(); lift(1.1 + s(t * 9) * 0.25, 1.1 - s(t * 9) * 0.25); o.bounce = Math.abs(s(t * 6 + p)) * 0.07; o.tilt = s(t * 6 + p) * 0.06; break;
        case 'cheer': lift(1.1 + s(t * 10) * 0.25, 1.1 - s(t * 10) * 0.25); o.bounce = Math.abs(s(t * 7 + p)) * 0.22; break;
        case 'sad': o.lean = 0.12; o.eye = 0.5; o.squash = -0.06; lift(-0.8); break;
        case 'talk': lift(0.2 + s(t * 3.1 + p) * 0.45, 0.1 + s(t * 2.3 + p) * 0.3, 0.4); o.squash = s(t * 6 + p) * 0.025; o.tilt = s(t * 1.7 + p) * 0.05; break;
        case 'present': o.A = [0, 0.2, -0.75 - s(t * 0.9 + p) * 0.45]; o.a = [0, -0.4, s(t * 2.4) * 0.4]; o.twist = s(t * 0.7) * 0.35; o.squash = s(t * 6) * 0.025; break;
        case 'listen': lift(-0.3, -0.3, 0.6); o.lean = -0.06; o.tilt = s(t * 0.8 + p) * 0.05; break;
        case 'coffee': { const k = Math.max(0, s(t * 0.7 + p)); o.A = [0, 0.9, -0.1 - k * 0.65]; o.a = [0, 0, -0.25]; o.lean = -k * 0.06; break; }
        case 'counter': o.lean = 0.07; o.a = [0, -0.7, s(t * 6 + p) * 0.4]; o.A = [0, 0.7, s(t * 5 + p) * 0.4]; o.twist = s(t * 0.8 + p) * 0.25; break;
        case 'pull': { const k = 0.5 + 0.5 * s(t * 5); o.lean = 0.12 - k * 0.24; lift(0.5 - k * 0.5, 0.5 - k * 0.5, 1); break; }
        case 'check': o.a = [0, -0.5, 0.5 + s(t * 1.2 + p) * 0.4]; o.A = [0, 0.5, 0.1]; o.lean = -0.05 + s(t * 1.1) * 0.05; break;
        case 'wave': o.A = [0, 0, -0.95 + s(t * 9) * 0.35]; break;
      }
      if (o.eye === 1 && (t * 0.31 + p) % 1 < 0.035) o.eye = 0.08;                // blinzeln
      return o;
    }
    update(dt, t, still) {
      const k = still ? 1 : 1 - Math.exp(-dt * 11), n = this.now, o = this.want(still ? this.phase : t), mix = (a, b) => a + (b - a) * k; if (still && o.eye === 0.08) o.eye = 1;
      for (const q in o) if (Array.isArray(o[q])) for (let i = 0; i < 3; i++) n[q][i] = mix(n[q][i], o[q][i]); else n[q] = q === 'eye' ? n[q] + (o[q] - n[q]) * Math.min(1, k * 2.5) : mix(n[q], o[q]);
      const b = this.bones; b[HIPS].position.y = JOINT[HIPS][1] + n.hip + n.bounce; b[BODY].rotation.set(n.lean, n.twist, n.tilt); b[BODY].scale.set(1 - n.squash * 0.5, 1 + n.squash, 1 - n.squash * 0.5);
      b[ARM].rotation.set(...n.a); b[ARM_R].rotation.set(...n.A); b[LEG].rotation.x = n.l; b[LEG_R].rotation.x = n.L; b[EYES].scale.y = n.eye; if (this.look.spin) b[SPIN].rotation.y = still ? 0.5 : t * this.look.spin;
      this.mesh.position.set(this.x, this.y, this.z); this.mesh.rotation.y = this.ry;
      this.cup.visible = this.pose === 'coffee' || this.pose === 'sofa'; this.slip.visible = this.pose === 'carry';
    }
  }

  // ---------- Wege: Raster von einem halben Meter, A*, danach Ecken glätten ----------
  class Walkways {
    constructor(blocked) {
      this.x0 = -13.75; this.z0 = -10.75; this.w = 56; this.h = 44; this.wall = new Uint8Array(this.w * this.h); const r = 0.2;
      for (let j = 0; j < this.h; j++) for (let i = 0; i < this.w; i++) { const x = this.x0 + i * 0.5, z = this.z0 + j * 0.5; if (blocked.some(b => x > b[0] - r && x < b[2] + r && z > b[1] - r && z < b[3] + r)) this.wall[j * this.w + i] = 1; }
    }
    cell(x, z) {
      let i = Math.max(0, Math.min(this.w - 1, Math.round((x - this.x0) * 2))), j = Math.max(0, Math.min(this.h - 1, Math.round((z - this.z0) * 2)));
      if (!this.wall[j * this.w + i]) return j * this.w + i;
      let best = -1, d = 1e9; for (let b = -5; b <= 5; b++) for (let a = -5; a <= 5; a++) { const p = i + a, q = j + b; if (p < 0 || q < 0 || p >= this.w || q >= this.h || this.wall[q * this.w + p]) continue; const e = (this.x0 + p / 2 - x) ** 2 + (this.z0 + q / 2 - z) ** 2; if (e < d) { d = e; best = q * this.w + p; } }
      return best;
    }
    clear(ax, az, bx, bz) { const n = Math.ceil(Math.hypot(bx - ax, bz - az) / 0.2); for (let k = 0; k <= n; k++) { const x = ax + (bx - ax) * k / n, z = az + (bz - az) * k / n; if (this.wall[Math.round((z - this.z0) * 2) * this.w + Math.round((x - this.x0) * 2)]) return false; } return true; }
    path(ax, az, bx, bz) {
      const W = this.w, start = this.cell(ax, az), goal = this.cell(bx, bz); if (start < 0 || goal < 0) return [[bx, bz]];
      const cost = new Float32Array(W * this.h).fill(1e9), from = new Int32Array(W * this.h).fill(-1), open = [[0, start]]; cost[start] = 0; const gx = goal % W, gz = (goal / W) | 0;
      while (open.length) {
        let m = 0; for (let i = 1; i < open.length; i++) if (open[i][0] < open[m][0]) m = i; const c = open[m][1]; open[m] = open[open.length - 1]; open.pop(); if (c === goal) break;
        const cx = c % W, cz = (c / W) | 0;
        for (let b = -1; b <= 1; b++) for (let a = -1; a <= 1; a++) { if (!a && !b) continue; const x = cx + a, z = cz + b, n = z * W + x; if (x < 0 || z < 0 || x >= W || z >= this.h || this.wall[n] || (a && b && (this.wall[cz * W + x] || this.wall[z * W + cx]))) continue; const g = cost[c] + (a && b ? 1.414 : 1); if (g < cost[n] - 1e-4) { cost[n] = g; from[n] = c; open.push([g + Math.hypot(x - gx, z - gz), n]); } }
      }
      const pts = [[bx, bz]]; for (let c = goal; c >= 0 && c !== start; c = from[c]) pts.push([this.x0 + (c % W) / 2, this.z0 + ((c / W) | 0) / 2]); pts.push([ax, az]); pts.reverse();
      const out = []; let i = 0; while (i < pts.length - 1) { let j = pts.length - 1; while (j > i + 1 && !this.clear(...pts[i], ...pts[j])) j--; out.push(pts[j]); i = j; } return out;
    }
  }

  window.OfficePeople = { Figure, Walkways, LOOK };
})();
