/* Die Figuren: Aussehen, Gelenke, Posen, Wege. Jede Figur ist ein einziges Netz mit elf Gelenken.
   Was eine Figur gerade tut, entscheidet sim.js; hier steht nur, wie es aussieht. */
(function () {
  'use strict';
  const T = THREE;
  const HIPS = 0, BODY = 1, HEAD = 2, ARM = 3, FORE = 4, ARM_R = 5, FORE_R = 6, LEG = 7, SHIN = 8, LEG_R = 9, SHIN_R = 10;
  const JOINT = [[0, 0.72, 0], [0, 0.78, 0], [0, 1.27, 0], [0.235, 1.17, 0], [0.275, 0.94, 0], [-0.235, 1.17, 0], [-0.275, 0.94, 0], [0.095, 0.7, 0], [0.1, 0.38, 0], [-0.095, 0.7, 0], [-0.1, 0.38, 0]];
  const PARENT = [-1, HIPS, BODY, BODY, ARM, BODY, ARM_R, HIPS, LEG, HIPS, LEG_R];
  const SKIN = ['#f6cfae', '#e9b48c', '#c98d5f', '#9a6240', '#6e432c'];

  // Aussehen: Haut, Frisur + Farbe, Oberteil, Hose, Besonderes
  const LOOK = {
    trend: { skin: 1, hair: ['long', '#4a2a1c'], top: '#e9ab34', pants: '#1c4f52', band: '#e2512e' },
    ausbruch: { skin: 0, hair: ['buzz', '#5a3a22'], top: '#e2512e', pants: '#e2512e', stripe: '#ffffff', beard: '#5a3a22', wide: 1.12 },
    absturz: { skin: 0, hair: ['short', '#d9a55a'], cap: '#e2512e', top: '#ffffff', pants: '#e2512e', shorts: 1 },
    wallstreet: { skin: 0, hair: ['slick', '#8d8f8c'], top: '#23343a', pants: '#23343a', suit: '#e2512e', glasses: 1 },
    rotation: { skin: 0, hair: ['curls', '#c4512b'], top: '#3c8a84', pants: '#3c8a84', skirt: 1, legs: 0 },
    momentum: { skin: 1, hair: ['spiky', '#1c1a1e'], top: '#f6f2e9', pants: '#c98a24', phones: '#e2512e', small: 0.96 },
    funding: { skin: 0, hair: ['bob', '#e6bd62'], top: '#1c6664', pants: '#1c6664', skirt: 1, legs: 0, glasses: 1 },
    zins: { skin: 0, hair: ['bun', '#c9c9c4'], top: '#b5482f', pants: '#e6dcc8', skirt: 1, legs: 0, glasses: 1, small: 0.93 },
    masse: { skin: 0, hair: ['bald', '#7a5a3c'], top: '#7a3a2c', pants: '#3a4a4c', moustache: '#7a5a3c', wide: 1.2, belly: 1 },
    wetten: { skin: 4, hair: ['afro', '#241a18'], top: '#efb53c', pants: '#23343a', suit: '#f6f2e9' },
    ki: { skin: 3, hair: ['braid', '#1d1614'], top: '#fbfaf6', pants: '#1c4f52', coat: '#fbfaf6', goggles: 1 },
    neulinge: { skin: 2, hair: ['short', '#2b1d16'], beanie: '#e9ab34', top: '#4f8f86', pants: '#6b4630', beard: '#2b1d16' },
    ruhe: { skin: 1, hair: ['straight', '#17171b'], top: '#e9ded0', pants: '#8fb7ae', band: '#3c8a84' },
    umkehr: { skin: 0, hair: ['pony', '#efcf7a'], top: '#e2512e', pants: '#23343a', stripe: '#efb53c' },
    uhrzeit: { skin: 0, hair: ['short', '#c96a2c'], top: '#f6f2e9', pants: '#3a4a4c', vest: '#3c8a84', bow: '#e2512e', glasses: 1, small: 1.07 },
    henrik: { skin: 1, hair: ['slick', '#e8e6e0'], top: '#1c5a5a', pants: '#1c5a5a', suit: '#efb53c', small: 1.08 },
    ruth: { skin: 2, hair: ['pixie', '#d9d9d4'], top: '#d0432a', pants: '#23343a', suit: '#f6f2e9' },
    emil: { skin: 1, hair: ['short', '#3b2a20'], visor: '#3f9a5a', top: '#f6f2e9', pants: '#6b4630', vest: '#c98a24', moustache: '#3b2a20' },
    deniz: { skin: 2, hair: ['short', '#1b1818'], top: '#2b3a3f', pants: '#48585a', phones: '#efb53c', beard: '#1b1818' },
    gina: { skin: 2, hair: ['buns', '#2a1a17'], top: '#ffffff', pants: '#5b9aa0', bib: '#5b9aa0', small: 0.93 },
    sami: { skin: 3, hair: ['short', '#1b1614'], cap: '#1c6664', back: 1, top: '#e2512e', pants: '#8a8f86', shorts: 1, small: 0.95 },
  };

  class Body extends OfficeBuilder {
    constructor() { super(); this.bone = 0; this.b = []; }
    add(...a) { super.add(...a); while (this.b.length < this.p.length / 3) this.b.push(this.bone); return this; }
    on(bone) { this.bone = bone; return this; }
  }

  function hair(m, style, color) {
    const cap = (r, cut, tilt = -0.35, y = 1.55) => m.add(new T.SphereGeometry(r, 18, 10, 0, 7, 0, cut), color, 0, y, -0.012, tilt, 0, 0, 1.02, 1.04, 1.04);
    const ball = (x, y, z, r, sy = 1, sx = 1, sz = 1) => m.ball(x, y, z, r, color, sy, sx, sz, 10);
    if (style === 'bald') { m.add(new T.TorusGeometry(0.225, 0.045, 7, 18, Math.PI * 1.15), color, 0, 1.5, -0.01, Math.PI / 2, 0, Math.PI * 1.075); return; }
    if (style === 'buzz') return cap(0.257, 1.45, -0.42);
    if (style === 'afro') { ball(0, 1.74, -0.09, 0.33, 0.92, 1.1); ball(0.23, 1.6, -0.1, 0.19); ball(-0.23, 1.6, -0.1, 0.19); return; }
    if (style === 'curls') { cap(0.262, 1.6); for (let i = 0; i < 15; i++) { const a = i * 2.4, h = 1.36 + (i % 5) * 0.09; if (Math.sin(a) > 0.45 && h < 1.62) continue; ball(Math.cos(a) * 0.235, h, Math.sin(a) * 0.2 - 0.05, 0.1); } return; }
    if (style === 'spiky') { cap(0.262, 1.5, -0.3); for (let i = 0; i < 9; i++) { const a = i * 0.7; m.add(new T.ConeGeometry(0.075, 0.22, 6), color, Math.cos(a) * 0.14, 1.79 - (i % 2) * 0.03, Math.sin(a) * 0.14, Math.sin(a) * 0.7, 0, -Math.cos(a) * 0.7); } return; }
    if (style === 'slick') { cap(0.264, 1.55, -0.5); ball(0, 1.72, 0.08, 0.14, 0.5, 1.4, 1.2); return; }
    if (style === 'pixie') { cap(0.268, 1.62, -0.38); ball(0.1, 1.7, 0.16, 0.1, 0.6, 1.4); return; }
    cap(0.264, style === 'short' ? 1.52 : 1.62, style === 'short' ? -0.42 : -0.32);
    if (style === 'short') { ball(0.1, 1.755, 0.1, 0.095, 0.7, 1.3); ball(-0.05, 1.775, 0.09, 0.1, 0.75, 1.3); ball(-0.16, 1.72, 0.06, 0.08, 0.8); ball(0.02, 1.8, -0.06, 0.13, 0.6, 1.3); }
    if (style === 'straight' || style === 'long' || style === 'bob') ball(0, 1.725, 0.075, 0.2, 0.42, 1.12);
    if (style === 'long' || style === 'straight') { m.box(0, 1.08, -0.17, 0.46, 0.5, 0.17, color, 0.08); ball(0.21, 1.42, -0.05, 0.11, 1.7); ball(-0.21, 1.42, -0.05, 0.11, 1.7); }
    if (style === 'bob') { ball(0.205, 1.42, -0.03, 0.13, 1.35); ball(-0.205, 1.42, -0.03, 0.13, 1.35); m.box(0, 1.26, -0.16, 0.44, 0.34, 0.19, color, 0.08); }
    if (style === 'bun') { ball(0, 1.8, -0.12, 0.125); ball(0.2, 1.5, -0.06, 0.09); ball(-0.2, 1.5, -0.06, 0.09); }
    if (style === 'buns') { ball(0.19, 1.77, -0.03, 0.115); ball(-0.19, 1.77, -0.03, 0.115); }
    if (style === 'pony') { ball(0, 1.74, -0.24, 0.1); ball(0, 1.6, -0.35, 0.095, 1.9); }
    if (style === 'braid') { for (let i = 0; i < 6; i++) ball(0.02 * (i % 2), 1.4 - i * 0.085, -0.25 + (i > 3 ? 0.03 : 0), 0.075 - i * 0.005); }
  }

  function build(look) {
    const m = new Body(), skin = SKIN[look.skin], dark = '#2a1c18', w = look.wide || 1, shoe = look.top === look.pants && !look.suit ? '#ffffff' : '#2a2422';
    // Kopf
    m.on(HEAD).cyl(0, 1.2, 0, 0.065, 0.16, skin).ball(0, 1.54, 0, 0.25, skin, 1.04, 1, 0.98, 20).ball(0.245, 1.52, 0, 0.05, skin, 1.2).ball(-0.245, 1.52, 0, 0.05, skin, 1.2).ball(0, 1.5, 0.25, 0.032, skin);
    for (const s of [1, -1]) { if (look.skin > 2) m.ball(s * 0.09, 1.555, 0.214, 0.043, '#fbf4ea', 1.2, 0.95, 0.6, 12); m.ball(s * 0.09, 1.555, look.skin > 2 ? 0.232 : 0.222, look.skin > 2 ? 0.025 : 0.03, '#1d1716', 1.25, 0.9, 0.6, 10).box(s * 0.09, 1.61, 0.225, 0.085, 0.018, 0.02, look.hair[1] === '#e8e6e0' ? '#a9a8a2' : look.hair[1], 0.008, 0, 0, s * -0.12); }
    m.add(new T.TorusGeometry(0.055, 0.0115, 5, 10, Math.PI * 0.8), dark, 0, 1.475, 0.226, 0.16, 0, Math.PI * 1.1);
    hair(m, ...look.hair);
    if (look.beard) m.add(new T.SphereGeometry(0.235, 16, 8, 0, Math.PI, Math.PI * 0.56, Math.PI * 0.36), look.beard, 0, 1.55, 0.016, 0, 0, 0, 1.06, 1.04, 1.06).box(0, 1.475, 0.235, 0.1, 0.02, 0.03, look.beard, 0.01);
    if (look.moustache) m.box(0.055, 1.478, 0.235, 0.12, 0.045, 0.05, look.moustache, 0.022, 0, 0, -0.3).box(-0.055, 1.478, 0.235, 0.12, 0.045, 0.05, look.moustache, 0.022, 0, 0, 0.3);
    if (look.glasses) { for (const s of [1, -1]) m.add(new T.TorusGeometry(0.062, 0.0115, 6, 18), dark, s * 0.09, 1.55, 0.248).box(s * 0.205, 1.55, 0.125, 0.012, 0.014, 0.26, dark, 0.004, s * -0.36); m.box(0, 1.55, 0.255, 0.05, 0.014, 0.012, dark, 0.004); }
    if (look.goggles) { m.add(new T.TorusGeometry(0.262, 0.02, 6, 22), dark, 0, 1.68, 0, Math.PI / 2 - 0.25); for (const s of [1, -1]) m.cyl(s * 0.08, 1.7, 0.235, 0.062, 0.05, '#efb53c', 0.062, 14, Math.PI / 2 - 0.3); }
    if (look.band) m.add(new T.TorusGeometry(0.258, 0.026, 6, 24), look.band, 0, 1.665, -0.005, Math.PI / 2 - 0.12);
    if (look.cap) { m.add(new T.SphereGeometry(0.278, 18, 8, 0, 7, 0, 1.4), look.cap, 0, 1.585, 0, look.back ? 0.12 : -0.12); m.box(0, 1.62, look.back ? -0.33 : 0.33, 0.3, 0.03, 0.24, look.cap, 0.014, 0, look.back ? -0.15 : 0.15); }
    if (look.visor) { m.add(new T.TorusGeometry(0.262, 0.03, 6, 22), look.visor, 0, 1.655, 0, Math.PI / 2 - 0.1); m.box(0, 1.65, 0.33, 0.34, 0.025, 0.22, look.visor, 0.012, 0, 0.2); }
    if (look.beanie) { m.add(new T.SphereGeometry(0.285, 18, 9, 0, 7, 0, 1.5), look.beanie, 0, 1.59, -0.015, -0.2, 0, 0, 1, 1.12, 1); m.add(new T.TorusGeometry(0.272, 0.036, 7, 22), '#f6f2e9', 0, 1.625, -0.005, Math.PI / 2 - 0.2); m.ball(0, 1.92, -0.08, 0.07, '#f6f2e9'); }
    if (look.phones) { m.add(new T.TorusGeometry(0.283, 0.021, 6, 18, Math.PI), look.phones, 0, 1.55, -0.02); for (const s of [1, -1]) m.cyl(s * 0.275, 1.48, -0.01, 0.075, 0.06, look.phones, 0.075, 14, 0, Math.PI / 2); }
    // Rumpf
    m.on(BODY).box(0, 0.74, 0, 0.42 * w, 0.52, 0.27 * w, look.coat || look.top, 0.11);
    if (look.belly) m.ball(0, 0.93, 0.06, 0.2, look.top, 1.05, 1.02 * w, 0.9);
    if (look.suit) m.box(0, 0.84, 0.127, 0.13, 0.4, 0.03, '#fbfaf6', 0.012).box(0, 0.86, 0.143, 0.048, 0.33, 0.016, look.suit, 0.007).box(0.1, 0.83, 0.133, 0.06, 0.4, 0.024, look.top, 0.01, 0, 0, 0.17).box(-0.1, 0.83, 0.133, 0.06, 0.4, 0.024, look.top, 0.01, 0, 0, -0.17);
    if (look.stripe) for (const s of [1, -1]) m.box(s * 0.1 * w, 0.79, 0.132 * w, 0.035, 0.4, 0.016, look.stripe, 0.006);
    if (look.vest) m.box(0, 0.75, 0, 0.434, 0.42, 0.284, look.vest, 0.09).box(0, 0.98, 0.128, 0.1, 0.16, 0.03, '#fbfaf6', 0.01);
    if (look.bow) for (const s of [1, -1]) m.box(s * 0.05, 1.165, 0.137, 0.075, 0.055, 0.03, look.bow, 0.014, 0, 0, s * 0.25);
    if (look.bib) m.box(0, 0.74, 0.02, 0.33, 0.33, 0.27, look.bib, 0.05).box(0.12, 1.04, 0.0, 0.045, 0.22, 0.29, look.bib, 0.014).box(-0.12, 1.04, 0.0, 0.045, 0.22, 0.29, look.bib, 0.014).ball(0.12, 1.04, 0.15, 0.022, '#efb53c').ball(-0.12, 1.04, 0.15, 0.022, '#efb53c');
    if (look.coat) { m.box(0, 0.8, 0.13, 0.09, 0.42, 0.02, '#1c6664', 0.008); m.on(HIPS).box(0, 0.44, -0.035, 0.44, 0.36, 0.25, look.coat, 0.07); }
    // Becken, Rock
    m.on(HIPS).box(0, 0.64, 0, 0.38 * w, 0.2, 0.26 * w, look.pants, 0.09);
    if (look.skirt) m.add(new T.CylinderGeometry(0.17, 0.29, 0.36, 18), look.pants, 0, 0.6, 0);
    // Arme und Beine
    for (const [s, A, F, L, S] of [[1, ARM, FORE, LEG, SHIN], [-1, ARM_R, FORE_R, LEG_R, SHIN_R]]) {
      const sleeve = look.coat || look.top, bare = look.shorts || look.stripe === '#efb53c';
      m.on(A).ball(s * 0.235 * w, 1.17, 0, 0.082, sleeve, 1, 1, 1, 10).cyl(s * 0.258 * w, 0.93, 0, 0.062, 0.24, sleeve, 0.076, 10, 0, s * 0.14);
      m.on(F).ball(s * 0.275 * w, 0.94, 0, 0.063, bare ? skin : sleeve, 1, 1, 1, 10).cyl(s * 0.28 * w, 0.73, 0, 0.05, 0.21, bare ? skin : sleeve, 0.062, 10).ball(s * 0.28 * w, 0.695, 0.005, 0.063, skin, 1.1, 0.9, 1, 10);
      const leg = look.skirt ? skin : look.pants;
      m.on(L).cyl(s * 0.1, 0.37, 0, 0.074, 0.35, leg, 0.1, 10);
      m.on(S).ball(s * 0.1, 0.38, 0, 0.076, look.shorts ? skin : leg, 1, 1, 1, 10).cyl(s * 0.1, 0.08, 0, 0.055, 0.3, look.shorts ? skin : leg, 0.074, 10).box(s * 0.1, 0, 0.045, 0.135, 0.105, 0.27, shoe, 0.045);
    }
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
      this.bones = JOINT.map(([x, y, z], i) => { const b = new T.Bone(), p = PARENT[i]; b.position.set(x - (p < 0 ? 0 : JOINT[p][0]), y - (p < 0 ? 0 : JOINT[p][1]), z); return b; });
      PARENT.forEach((p, i) => p >= 0 && this.bones[p].add(this.bones[i]));
      this.mesh = new T.SkinnedMesh(build(this.look), material); this.mesh.add(this.bones[0]); this.mesh.updateMatrixWorld(true); this.mesh.bind(new T.Skeleton(this.bones));
      this.mesh.castShadow = this.mesh.receiveShadow = true; this.mesh.frustumCulled = false; this.size = 1.1 * (this.look.small || 1); this.mesh.scale.setScalar(this.size);
      const prop = f => { const b = new OfficeBuilder(); f(b); const m = b.mesh(S.matte); m.visible = false; m.position.set(-0.005, -0.27, 0.05); this.bones[FORE_R].add(m); return m; };
      this.cup = prop(b => b.cyl(0, -0.03, 0.03, 0.04, 0.1, '#ffffff', 0.05, 12)); this.slip = prop(b => b.box(0, 0, 0.05, 0.2, 0.012, 0.27, '#fffdf4', 0.004).box(0, 0.012, 0.09, 0.13, 0.003, 0.025, '#1c6664', 0.001).box(0, 0.012, 0.03, 0.13, 0.003, 0.02, '#c9bda6', 0.001));
      this.x = 0; this.z = 0; this.ry = 0; this.y = 0; this.path = null; this.seed = [...key].reduce((s, c) => (s * 31 + c.charCodeAt(0)) % 997, 7); this.phase = this.seed / 50; this.stride = this.seed;
      this.now = { hip: 0, lean: 0, twist: 0, nod: 0, turn: 0, tilt: 0, a: [0, 0, 0], f: 0, A: [0, 0, 0], F: 0, l: 0, s: 0, L: 0, Z: 0, bounce: 0 }; this.pose = 'stand'; this.sitting = 0;
    }
    /** Gelenkwinkel der aktuellen Pose. a/f = linker Arm/Unterarm, A/F = rechts, l/s = linkes Bein/Schienbein, L/Z = rechts. */
    want(t) {
      const s = Math.sin, p = this.phase, breathe = s(t * 1.7 + p) * 0.02, o = { hip: 0, lean: breathe, twist: 0, nod: 0, turn: s(t * 0.6 + p) * 0.18, tilt: 0, a: [0, 0, 0.1], f: -0.15, A: [0, 0, -0.1], F: -0.15, l: 0, s: 0, L: 0, Z: 0, bounce: 0 };
      const sit = () => { o.hip = -0.16; o.l = o.L = -1.5; o.s = o.Z = 1.45; };
      const u = this.stride;
      switch (this.pose) {
        case 'walk': case 'carry': o.l = s(u) * 0.6; o.L = -o.l; o.s = Math.max(0, -Math.cos(u)) * 0.8; o.Z = Math.max(0, Math.cos(u)) * 0.8; o.a = [-s(u) * 0.55, 0, 0.1]; o.A = [s(u) * 0.55, 0, -0.1]; o.f = o.F = -0.35; o.bounce = Math.abs(Math.cos(u)) * 0.035; o.turn = 0;
          if (this.pose === 'carry') { o.A = [-0.75, 0, -0.05]; o.F = -0.9; } break;
        case 'run': o.l = s(u) * 0.95; o.L = -o.l; o.s = 0.35 + Math.max(0, -Math.cos(u)) * 1.3; o.Z = 0.35 + Math.max(0, Math.cos(u)) * 1.3; o.a = [-s(u) * 0.9, 0, 0.12]; o.A = [s(u) * 0.9, 0, -0.12]; o.f = o.F = -1.6; o.lean = 0.2; o.bounce = Math.abs(Math.cos(u)) * 0.1; o.turn = 0; break;
        case 'type': sit(); o.lean = 0.1; o.a = [-0.75 + s(t * 13 + p) * 0.05, 0.1, 0.05]; o.A = [-0.75 + s(t * 11 + p + 2) * 0.05, -0.1, -0.05]; o.f = -0.75 + s(t * 15 + p) * 0.07; o.F = -0.75 + s(t * 14 + p + 1) * 0.07; o.turn = s(t * 0.9 + p) * 0.12; o.nod = 0.06; break;
        case 'watch': sit(); o.lean = 0.16; o.a = [-0.9, 0.35, 0]; o.f = -0.55; o.A = [-1.05, -0.35, -0.15]; o.F = -1.75; o.nod = 0.05; o.turn = s(t * 0.45 + p) * 0.35; break;
        case 'relax': sit(); o.lean = -0.24; o.a = [-2.7, 0, 0.75]; o.f = -2.1; o.A = [-2.7, 0, -0.75]; o.F = -2.1; o.nod = -0.1; o.turn = s(t * 0.4 + p) * 0.2; break;
        case 'slump': sit(); o.lean = 0.42; o.a = [-1.15, 0.4, 0.1]; o.f = -1.75; o.A = [-1.15, -0.4, -0.1]; o.F = -1.75; o.nod = 0.5; o.turn = s(t * 1.4 + p) * 0.12; break;
        case 'nap': sit(); o.lean = 0.78 + breathe; o.a = [-1.45, 0.7, 0]; o.f = -1.0; o.A = [-1.45, -0.7, 0]; o.F = -1.0; o.nod = 0.35; o.turn = 0.5; break;
        case 'sit': sit(); o.lean = 0.05 + breathe; o.a = [-0.45, 0, 0.08]; o.A = [-0.45, 0, -0.08]; o.f = o.F = -0.55; o.turn = s(t * 0.5 + p) * 0.45; break;
        case 'sofa': sit(); o.lean = -0.18; o.a = [-0.35, 0, 0.55]; o.f = -0.35; o.A = [-0.8 - Math.max(0, s(t * 0.6 + p)) * 0.55, 0, -0.1]; o.F = -1.2 - Math.max(0, s(t * 0.6 + p)) * 0.7; o.turn = s(t * 0.4 + p) * 0.5; break;
        case 'yeah': sit(); o.a = [-2.9 + s(t * 9) * 0.2, 0, 0.3]; o.A = [-2.9 - s(t * 9) * 0.2, 0, -0.3]; o.f = o.F = -0.3; o.nod = -0.2; o.lean = -0.05; break;
        case 'cheer': o.a = [-2.8 + s(t * 10) * 0.25, 0, 0.35]; o.A = [-2.8 - s(t * 10) * 0.25, 0, -0.35]; o.f = o.F = -0.2; o.bounce = Math.abs(s(t * 7 + p)) * 0.2; o.nod = -0.2; break;
        case 'sad': o.lean = 0.3; o.nod = 0.45; o.a = [0.05, 0, 0.05]; o.A = [0.05, 0, -0.05]; o.f = o.F = -0.05; o.turn = s(t * 0.8 + p) * 0.2; break;
        case 'talk': o.a = [-0.7 + s(t * 2.3 + p) * 0.35, 0, 0.25]; o.f = -1.1 + s(t * 3.1 + p) * 0.35; o.A = [-0.25, 0, -0.15]; o.F = -0.6 + s(t * 2 + p) * 0.2; o.nod = s(t * 2.7 + p) * 0.08; break;
        case 'present': { const k = 0.5 + 0.5 * s(t * 0.9 + p); o.A = [-1.2 - k * 1.1, 0, -0.5]; o.F = -0.3; o.a = [-0.5, 0, 0.2]; o.f = -1.0 + s(t * 2.4) * 0.3; o.turn = s(t * 0.7) * 0.5; break; }
        case 'listen': o.a = [-0.55, 0.5, 0.05]; o.f = -1.75; o.A = [-0.5, -0.5, -0.05]; o.F = -1.75; o.nod = Math.max(0, s(t * 1.5 + p * 3)) * 0.14 - 0.1; break;
        case 'coffee': { const k = Math.max(0, s(t * 0.7 + p)); o.A = [-0.75 - k * 0.6, 0, -0.1]; o.F = -1.1 - k * 0.95; o.nod = -k * 0.1; o.a = [-0.1, 0, 0.15]; break; }
        case 'counter': o.lean = 0.12; o.a = [-0.95 + s(t * 6 + p) * 0.12, 0.2, 0.05]; o.f = -0.75; o.A = [-0.95 - s(t * 5 + p) * 0.12, -0.2, -0.05]; o.F = -0.75 + s(t * 7) * 0.12; o.turn = s(t * 0.8 + p) * 0.4; break;
        case 'pull': { const k = 0.5 + 0.5 * s(t * 5); o.lean = 0.1 + k * 0.18; o.a = [-1.35 + k * 0.5, 0.15, 0]; o.A = [-1.35 + k * 0.5, -0.15, 0]; o.f = o.F = -0.35 - k * 0.5; break; }
        case 'check': o.a = [-1.35 + s(t * 1.2 + p) * 0.5, 0, 0.15]; o.f = -0.5; o.nod = s(t * 1.1) * 0.2; o.A = [-0.5, 0, -0.1]; o.F = -1.2; break;
        case 'wave': o.A = [-2.7, 0, -0.35 + s(t * 9) * 0.35]; o.F = -0.35; break;
      }
      return o;
    }
    update(dt, t, still) {
      const k = still ? 1 : 1 - Math.exp(-dt * 11), n = this.now, o = this.want(still ? this.phase : t), mix = (a, b) => a + (b - a) * k;
      for (const q in o) if (Array.isArray(o[q])) for (let i = 0; i < 3; i++) n[q][i] = mix(n[q][i], o[q][i]); else n[q] = mix(n[q], o[q]);
      const b = this.bones, set = (i, x, y, z) => b[i].rotation.set(x, y, z);
      b[HIPS].position.y = JOINT[0][1] + n.hip + n.bounce; set(BODY, n.lean, n.twist, 0); set(HEAD, n.nod - n.lean * 0.6, n.turn, n.tilt);
      set(ARM, ...n.a); set(FORE, n.f, 0, 0); set(ARM_R, ...n.A); set(FORE_R, n.F, 0, 0); set(LEG, n.l, 0, 0); set(SHIN, n.s, 0, 0); set(LEG_R, n.L, 0, 0); set(SHIN_R, n.Z, 0, 0);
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

  window.OfficePeople = { Figure, Walkways, LOOK, HEAD };
})();
