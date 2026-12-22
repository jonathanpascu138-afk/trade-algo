/* Das Büro: Räume, Möbel, Licht und Kamera. Alle Möbel werden zu wenigen großen Netzen verschmolzen,
   damit es auch auf dem Handy flüssig läuft. Maße in Metern, x = Osten, z = Süden, y = oben. */
(function () {
  'use strict';
  const T = THREE;

  const C = {
    // Warme Papiertöne; Terrakotta gehört den Figuren und steht sonst nur auf kleinen Dingen
    olive: '#8a9b6e', slate: '#3d3d3a', sky: '#8fb2d6', clay: '#c6613f', kraft: '#dcb68c', walnut: '#a88565',
    oak: '#d6b993', white: '#faf9f5', paper: '#ffffff', ink: '#3d3d3a', turf: '#a3b587', leaf: '#788c5d', leafDark: '#5f7048',
    steel: '#b0aea5', dark: '#4a4945', black: '#262624', grey: '#d1cfc5', sand: '#e8e6dc', brick: '#c98a6c', cactus: '#bcd1ca', heather: '#cbcadb',
  };

  // ---------- Bausteine ----------
  function roundBox(w, h, d, r = 0.03, s = 1) {
    r = Math.min(r, w / 2, h / 2, d / 2);
    const n = s * 2 + 1, g = new T.BoxGeometry(1, 1, 1, n, n, n).toNonIndexed();
    const p = g.attributes.position.array, q = g.attributes.normal.array, v = new T.Vector3();
    const b = [w / 2 - r, h / 2 - r, d / 2 - r], half = 0.5 / n;
    for (let i = 0; i < p.length; i += 3) {
      const a = [p[i], p[i + 1], p[i + 2]].map(Math.sign);
      v.set(p[i] - a[0] * half, p[i + 1] - a[1] * half, p[i + 2] - a[2] * half).normalize();
      p[i] = b[0] * a[0] + v.x * r; p[i + 1] = b[1] * a[1] + v.y * r; p[i + 2] = b[2] * a[2] + v.z * r;
      q[i] = v.x; q[i + 1] = v.y; q[i + 2] = v.z;
    }
    return g;
  }

  class Builder {
    constructor() { this.p = []; this.n = []; this.c = []; this.top = new T.Matrix4(); this.m = new T.Matrix4(); this.nm = new T.Matrix3(); this.col = new T.Color(); }
    /** Alles, was fn baut, steht an dieser Stelle und ist um ry gedreht. */
    at(x, y, z, ry, fn) {
      const old = this.top.clone();
      this.top.multiply(new T.Matrix4().makeRotationY(ry).setPosition(x, y, z));
      fn(this); this.top.copy(old); return this;
    }
    add(geo, color, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0, sx = 1, sy = 1, sz = 1) {
      const g = geo.index ? geo.toNonIndexed() : geo, v = new T.Vector3();
      this.m.compose(new T.Vector3(x, y, z), new T.Quaternion().setFromEuler(new T.Euler(rx, ry, rz)), new T.Vector3(sx, sy, sz)).premultiply(this.top);
      this.nm.getNormalMatrix(this.m); this.col.set(color);
      const p = g.attributes.position, n = g.attributes.normal;
      for (let i = 0; i < p.count; i++) {
        v.fromBufferAttribute(p, i).applyMatrix4(this.m); this.p.push(v.x, v.y, v.z);
        v.fromBufferAttribute(n, i).applyMatrix3(this.nm).normalize(); this.n.push(v.x, v.y, v.z);
        this.c.push(this.col.r, this.col.g, this.col.b);
      }
      return this;
    }
    /** Quader mit runden Kanten; x, z = Mitte, y = Unterkante. */
    box(x, y, z, w, h, d, color, r = 0.025, ry = 0, rx = 0, rz = 0) { return this.add(roundBox(w, h, d, r), color, x, y + h / 2, z, rx, ry, rz); }
    cyl(x, y, z, r, h, color, r2 = r, seg = 18, rx = 0, rz = 0) { return this.add(new T.CylinderGeometry(r2, r, h, seg), color, x, y + h / 2, z, rx, 0, rz); }
    ball(x, y, z, r, color, sy = 1, sx = 1, sz = 1, seg = 14) { return this.add(new T.SphereGeometry(r, seg, Math.round(seg * 0.7)), color, x, y, z, 0, 0, 0, sx, sy, sz); }
    mesh(mat, cast = true, receive = true) {
      const g = new T.BufferGeometry();
      g.setAttribute('position', new T.Float32BufferAttribute(this.p, 3));
      g.setAttribute('normal', new T.Float32BufferAttribute(this.n, 3));
      g.setAttribute('color', new T.Float32BufferAttribute(this.c, 3));
      const m = new T.Mesh(g, mat); m.castShadow = cast; m.receiveShadow = receive; return m;
    }
  }

  const matte = new T.MeshLambertMaterial({ vertexColors: true });
  window.OfficeBuilder = Builder;

  function canvasTexture(w, h) {
    const c = document.createElement('canvas'); c.width = w; c.height = h;
    const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.anisotropy = 4;
    return { c, x: c.getContext('2d'), t };
  }

  // ---------- Möbel (Vorderseite zeigt nach +z) ----------
  function chair(b, x, z, ry, color = C.sky) {                                     // Hocker: die Figuren sind breit und brauchen keine Lehne
    b.at(x, 0, z, ry, b => {
      b.box(0, 0.38, 0, 0.66, 0.12, 0.54, color, 0.05);
      b.cyl(0, 0.08, 0, 0.03, 0.34, C.steel);
      for (let i = 0; i < 5; i++) b.at(0, 0, 0, i * 1.257, b => b.box(0, 0.04, 0.13, 0.05, 0.04, 0.26, C.dark, 0.015));
    });
  }
  function desk(b, x, z, ry, w = 1.62, d = 0.78, top = C.paper, side = C.walnut) {
    b.at(x, 0, z, ry, b => {
      b.box(0, 0.7, 0, w, 0.05, d, top, 0.02);
      b.box(-w / 2 + 0.05, 0, 0, 0.05, 0.7, d - 0.1, side, 0.015).box(w / 2 - 0.05, 0, 0, 0.05, 0.7, d - 0.1, side, 0.015);
      b.box(w / 2 - 0.28, 0.3, 0.02, 0.38, 0.4, d - 0.16, side, 0.02).box(w / 2 - 0.28, 0.5, -(d - 0.16) / 2, 0.12, 0.02, 0.03, C.kraft, 0.01);
    });
  }
  function plant(b, x, z, s = 1, pot = C.clay, kind = 0) {
    b.at(x, 0, z, x * 7 + z, b => {
      b.cyl(0, 0, 0, 0.17 * s, 0.34 * s, pot, 0.22 * s).cyl(0, 0.32 * s, 0, 0.19 * s, 0.03 * s, '#6b5442');
      if (kind === 0) for (let i = 0; i < 9; i++) {
        const a = i * 2.4, r = 0.1 + 0.03 * (i % 3);
        b.add(new T.SphereGeometry(0.16 * s, 8, 6), i % 2 ? C.leaf : C.leafDark, Math.cos(a) * r * 2.2 * s, (0.6 + i * 0.09) * s, Math.sin(a) * r * 2.2 * s, 0, a, 0.7, 1.5, 0.35, 0.8);
      } else if (kind === 1) for (let i = 0; i < 7; i++) {
        const a = i * 0.9;
        b.add(new T.ConeGeometry(0.06 * s, (0.8 + (i % 3) * 0.22) * s, 5), i % 2 ? C.leaf : C.leafDark, Math.cos(a) * 0.09 * s, (0.75 + (i % 3) * 0.1) * s, Math.sin(a) * 0.09 * s, 0.16 * Math.sin(a), 0, -0.16 * Math.cos(a));
      } else b.ball(0, 0.62 * s, 0, 0.3 * s, C.leaf, 1.05).ball(0.1 * s, 0.86 * s, 0.05 * s, 0.2 * s, C.leafDark);
    });
  }
  function shelf(b, x, z, ry, w = 1.8, h = 1.9) {
    b.at(x, 0, z, ry, b => {
      b.box(0, 0, -0.14, w, h, 0.04, C.walnut, 0.01).box(-w / 2, 0, 0, 0.05, h, 0.34, C.walnut, 0.01).box(w / 2, 0, 0, 0.05, h, 0.34, C.walnut, 0.01);
      const books = [C.clay, C.kraft, C.olive, C.white, C.brick, C.sky, C.sand, C.ink];
      for (let r = 0; r <= 4; r++) {
        const y = r * (h - 0.05) / 4; b.box(0, y, 0, w, 0.04, 0.34, C.walnut, 0.01);
        if (r < 4) for (let i = 0, px = -w / 2 + 0.1; px < w / 2 - 0.14; i++) {
          const k = (i * 7 + r * 5 + Math.round(x)) % 11, bw = 0.05 + (k % 4) * 0.012, bh = 0.24 + (k % 3) * 0.04;
          if (k === 4) { b.ball(px + 0.09, y + 0.13, 0.02, 0.08, books[(i + r) % 8]); px += 0.24; continue; }
          if (k === 9) { px += 0.13; continue; }
          b.box(px + bw / 2, y + 0.04, 0.02, bw, bh, 0.2, books[(k + r) % 8], 0.006); px += bw + 0.008;
        }
      }
    });
  }
  function sofa(b, x, z, ry, w = 2, color = C.cactus) {
    b.at(x, 0, z, ry, b => {
      b.box(0, 0.12, 0, w, 0.26, 0.8, color, 0.06).box(0, 0.3, -0.34, w, 0.5, 0.2, color, 0.08);
      b.box(-w / 2, 0.12, 0, 0.18, 0.46, 0.82, color, 0.07).box(w / 2, 0.12, 0, 0.18, 0.46, 0.82, color, 0.07);
      const n = Math.round(w / 0.8); for (let i = 0; i < n; i++) b.box(-w / 2 + (i + 0.5) * w / n, 0.36, 0.06, w / n - 0.05, 0.13, 0.62, color, 0.05);
      b.box(-w / 2 + 0.32, 0.5, -0.12, 0.34, 0.3, 0.12, C.kraft, 0.06, 0.2, -0.25);
      for (const s of [-1, 1]) for (const t of [-1, 1]) b.cyl(s * (w / 2 - 0.1), 0, t * 0.3, 0.03, 0.13, C.walnut);
    });
  }
  function floorLamp(b, glow, x, z, color = C.kraft) {
    b.cyl(x, 0, z, 0.18, 0.04, C.dark).cyl(x, 0.04, z, 0.018, 1.62, C.dark); b.cyl(x, 1.6, z, 0.24, 0.26, color, 0.15);
    glow.cyl(x, 1.59, z, 0.22, 0.02, '#ffe2a6');
  }
  function tree(b, x, z, s = 1) {
    b.cyl(x, -0.35, z, 0.1 * s, 1.5 * s, C.walnut, 0.07 * s);
    b.ball(x, 1.75 * s, z, 0.75 * s, C.leaf, 1.05).ball(x + 0.45 * s, 1.45 * s, z + 0.2 * s, 0.5 * s, C.leafDark).ball(x - 0.4 * s, 1.5 * s, z - 0.15 * s, 0.52 * s, '#8fa36f').ball(x + 0.05 * s, 2.3 * s, z, 0.48 * s, '#9db07c');
  }
  function treadmill(b, glow, x, z, ry) {
    b.at(x, 0, z, ry, b => {
      b.box(0, 0.02, 0, 1.4, 0.16, 1.7, C.grey, 0.05).box(0, 0.17, -0.05, 1.12, 0.02, 1.5, '#6b6a63', 0.008);
      b.box(-0.66, 0.1, 0.72, 0.06, 0.78, 0.06, C.steel, 0.02).box(0.66, 0.1, 0.72, 0.06, 0.78, 0.06, C.steel, 0.02);
      b.box(0, 0.8, 0.72, 1.4, 0.24, 0.08, C.sky, 0.04, 0, -0.35).box(-0.66, 0.62, 0.42, 0.05, 0.05, 0.6, C.steel, 0.02).box(0.66, 0.62, 0.42, 0.05, 0.05, 0.6, C.steel, 0.02);
    });
  }

  /** Bodenfläche mit gemaltem Muster. */
  function floor(scene, x0, z0, x1, z1, y, paint, scale = 48) {
    const w = x1 - x0, d = z1 - z0, k = canvasTexture(Math.round(w * scale), Math.round(d * scale));
    k.x.scale(scale, scale); paint(k.x, w, d);
    const m = new T.Mesh(new T.PlaneGeometry(w, d), new T.MeshLambertMaterial({ map: k.t }));
    m.rotation.x = -Math.PI / 2; m.position.set((x0 + x1) / 2, y, (z0 + z1) / 2); m.receiveShadow = true; scene.add(m); return m;
  }
  const letter = (x, text, px, py, size, color, align = 'left') => { x.fillStyle = color; x.font = `600 ${size}px "Source Serif 4", Georgia, serif`; x.textAlign = align; x.textBaseline = 'alphabetic'; x.fillText(text, px, py); };
  const planks = (base, line, step = 0.32) => (x, w, d) => {
    x.fillStyle = base; x.fillRect(0, 0, w, d);
    for (let i = 0, r = 0; i < d; i += step, r++) for (let j = -((r * 0.73) % 1.9); j < w; j += 1.9) { x.fillStyle = `rgba(${(r * 7 + Math.round(j * 5)) % 3 ? '40,20,8' : '255,225,190'},${0.03 + ((r * 13 + Math.round(j * 3)) % 5) * 0.012})`; x.fillRect(j, i, 1.9, step); x.fillStyle = line; x.fillRect(j, i, 1.9, 0.014); x.fillRect(j, i, 0.014, step); }
  };

  // ---------- Bühne ----------
  window.OfficeScene = function (canvas) {
    const renderer = new T.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
    renderer.shadowMap.enabled = true; renderer.shadowMap.type = T.PCFSoftShadowMap;
    const scene = new T.Scene(); scene.background = new T.Color('#efe9dc');
    const camera = new T.PerspectiveCamera(24, 1, 1, 200);
    const S = { THREE: T, renderer, scene, camera, C, Builder, roundBox, matte, canvasTexture, spots: {}, blocked: [], clickable: [] };

    const b = new Builder(), glow = new Builder(), glass = new Builder(), frames = new Builder();
    const block = (x, z, w, d) => S.blocked.push([x - w / 2, z - d / 2, x + w / 2, z + d / 2]);

    // Grundstück
    b.box(0, -0.62, 0.2, 33, 0.6, 27.4, '#dedcd1', 0.28); b.box(0, -0.98, 0.2, 32.4, 0.4, 26.8, '#c4bfb0', 0.2);
    b.box(0, -0.06, 0, 28.6, 0.05, 22.6, C.walnut, 0.01);

    // Böden
    const GROUPS = [
      { name: 'Trend', x: -2.4, z: -2.9, color: C.cactus, who: ['trend', 'ausbruch', 'rotation', 'momentum'] }, { name: 'Gegenseite', x: 3.9, z: -2.9, color: '#ebdbbc', seat: C.kraft, who: ['schnaeppchen', 'masse', 'wetten', 'umkehr'] },
      { name: 'Zinsen und Stimmung', x: -2.4, z: 3.3, color: '#b9cde3', seat: C.sky, who: ['funding', 'zins', 'wallstreet', 'ruhe'] }, { name: 'Forschung', x: 3.9, z: 3.3, color: C.heather, who: ['ki', 'doppel', 'uhrzeit', 'sami'] },
    ];
    floor(scene, -6.9, -7, 7.5, 7.2, 0.012, (x, w, d) => {
      x.fillStyle = '#e6ddcd'; x.fillRect(0, 0, w, d);
      for (let i = 0; i < w; i++) for (let j = 0; j < d; j++) { x.fillStyle = `rgba(${(i + j) % 2 ? '255,255,255' : '90,60,30'},.05)`; x.fillRect(i, j, 1, 1); }
      for (const g of GROUPS) { const l = g.x + 6.9 - 2.05, t = g.z + 7 - 2.65; x.fillStyle = '#faf9f5'; x.beginPath(); x.roundRect(l - 0.07, t - 0.07, 4.24, 5.14, 0.3); x.fill(); x.fillStyle = g.color; x.beginPath(); x.roundRect(l, t, 4.1, 5, 0.25); x.fill(); letter(x, g.name, l + 0.2, t + 4.82, 0.42, 'rgba(38,38,36,.72)'); }
      letter(x, 'Handelsraum', 0.35, d - 0.4, 1.05, 'rgba(110,80,50,.3)');
    });
    floor(scene, -6.9, -11, 7.5, -7, 0.012, (x, w, d) => { x.fillStyle = C.heather; x.fillRect(0, 0, w, d); x.strokeStyle = 'rgba(255,255,255,.4)'; x.lineWidth = 0.05; for (let r = 1.6; r < 9; r += 0.8) { x.beginPath(); x.arc(w / 2, 0.2, r, 0, 7); x.stroke(); } });
    floor(scene, -14, -11, -6.9, -4.9, 0.014, planks('#dcc09c', 'rgba(110,70,35,.28)'));
    floor(scene, -14, -4.9, -6.9, 0.2, 0.013, (x, w, d) => { x.fillStyle = '#f0eee6'; x.fillRect(0, 0, w, d); for (let i = 0; i < 700; i++) { x.fillStyle = ['#c9bda6', '#b7a88f', '#e0a58c', '#a9c4bc'][i % 4]; x.globalAlpha = 0.5; x.fillRect((i * 0.6180339) % 1 * w, (i * 0.7548776) % 1 * d, 0.05, 0.035); } x.globalAlpha = 1; letter(x, 'Risiko', 0.35, d - 0.35, 1, 'rgba(198,97,63,.6)'); });
    floor(scene, -14, 0.2, -6.9, 11, 0.013, (x, w, d) => { x.fillStyle = C.cactus; x.fillRect(0, 0, w, d); for (let i = 0; i < w / 0.7; i++) for (let j = 0; j < d / 0.7; j++) if ((i + j) % 2) { x.fillStyle = '#f5f3ec'; x.fillRect(i * 0.7, j * 0.7, 0.7, 0.7); } });
    floor(scene, 7.5, -11, 14, -5.4, 0.014, (x, w, d) => { x.fillStyle = '#57554f'; x.fillRect(0, 0, w, d); x.strokeStyle = 'rgba(255,255,255,.09)'; x.lineWidth = 0.03; for (let i = 0; i <= w; i += 0.65) { x.beginPath(); x.moveTo(i, 0); x.lineTo(i, d); x.stroke(); } for (let j = 0; j <= d; j += 0.65) { x.beginPath(); x.moveTo(0, j); x.lineTo(w, j); x.stroke(); } letter(x, 'Daten', 0.3, d - 0.3, 1, 'rgba(255,255,255,.35)'); });
    const TR = S.track = { x: 10.75, z: 1.1, a: 2.2, b: 4.6 };                     // Laufbahn: Mitte, halbe Breite, halbe Länge der Mittellinie
    floor(scene, 7.5, -5.4, 14, 11, 0.013, (x, w, d) => {
      x.fillStyle = '#f0eee6'; x.fillRect(0, 0, w, d);
      const cx = TR.x - 7.5, cz = TR.z + 5.4;
      const oval = (a, c) => { x.beginPath(); x.moveTo(cx - a, cz - c + a); x.arc(cx, cz - c + a, a, Math.PI, 0); x.lineTo(cx + a, cz + c - a); x.arc(cx, cz + c - a, a, 0, Math.PI); x.closePath(); };
      oval(2.9, 5.3); x.fillStyle = '#a9c0da'; x.fill();
      x.strokeStyle = 'rgba(255,255,255,.85)'; x.lineWidth = 0.05; for (const k of [0, 0.6, 1.2]) { oval(2.84 - k, 5.24 - k); x.stroke(); }
      oval(1.45, 3.85); x.fillStyle = C.turf; x.fill(); x.save(); x.clip(); for (let j = 0; j < 14; j += 2) { x.fillStyle = 'rgba(255,255,255,.07)'; x.fillRect(0, cz - 4 + j * 0.62, w, 0.62); } x.restore();
      x.fillStyle = '#fff'; for (let i = 0; i < 6; i++) for (let j = 0; j < 2; j++) if ((i + j) % 2) x.fillRect(cx + 1.45 + i * 0.235, cz + j * 0.2, 0.235, 0.2);
      letter(x, 'Training', 0.4, d - 0.35, 1.05, 'rgba(80,110,145,.65)');
    });
    floor(scene, -6.9, 7.2, 7.5, 11, 0.012, (x, w, d) => { x.fillStyle = '#f0eee6'; x.fillRect(0, 0, w, d); for (let i = 0; i < 1100; i++) { x.fillStyle = ['#c9bda6', '#b7a88f', '#e0c08c', '#a9c4bc'][i % 4]; x.globalAlpha = 0.45; x.fillRect((i * 0.6180339) % 1 * w, (i * 0.7548776) % 1 * d, 0.05, 0.035); } x.globalAlpha = 1; });

    // ---------- Außenwände: zur Kamera hin nur als niedriger Sockel, wie im Puppenhaus ----------
    const walls = [];
    const wall = (x, z, len, ry, decorate) => {
      const full = new Builder(), low = new Builder(), g = new Builder();
      full.at(x, 0, z, ry, w => { w.box(0, -0.05, 0, len, 3.15, 0.18, C.white, 0.02); w.box(0, 0, 0.1, len, 0.14, 0.03, C.walnut, 0.01); w.box(0, 3.08, 0, len + 0.04, 0.05, 0.24, C.walnut, 0.01); decorate && g.at(x, 0, z, ry, g => decorate(w, g)); });
      low.at(x, 0, z, ry, w => w.box(0, -0.05, 0, len, 0.32, 0.18, C.white, 0.02).box(0, 0.25, 0, len + 0.02, 0.04, 0.22, C.walnut, 0.01));
      const group = { full: full.mesh(matte), low: low.mesh(matte), nx: Math.sin(ry), nz: Math.cos(ry), extra: [] };
      if (g.p.length) { const m = g.mesh(S.windowMat, false, false); group.extra.push(m); scene.add(m); }
      scene.add(group.full, group.low); walls.push(group); return group;
    };
    S.windowMat = new T.MeshBasicMaterial({ vertexColors: true });
    const windows = xs => (w, g) => { for (const [x, wd] of xs) { w.box(x, 0.85, 0.08, wd + 0.16, 1.76, 0.08, C.walnut, 0.02); g.box(x, 0.93, 0.115, wd, 1.6, 0.03, '#ffffff', 0.004); w.box(x, 0.93, 0.13, 0.05, 1.6, 0.04, C.walnut, 0.01).box(x, 1.7, 0.13, wd, 0.05, 0.04, C.walnut, 0.01).box(x, 0.8, 0.16, wd + 0.3, 0.05, 0.2, C.walnut, 0.01); } };
    const frame = (w, x, y, wd, h, art) => { w.box(x, y, 0.1, wd, h, 0.05, C.walnut, 0.01).box(x, y + 0.05, 0.12, wd - 0.1, h - 0.1, 0.04, C.white, 0.004); art(w, x, y + h / 2); };
    const north = wall(0, -11.1, 28.4, 0, (w, g) => {
      windows([[-12.2, 1.6]])(w, g);
      frame(w, 5.95, 1.1, 1.1, 1.4, (w, x, y) => w.cyl(x, y - 0.2, 0.15, 0.26, 0.02, C.clay, 0.26, 24, Math.PI / 2).box(x, y - 0.55, 0.15, 0.7, 0.26, 0.02, C.olive, 0.004));
    });
    const west = wall(-14.1, 0, 22.4, Math.PI / 2, (w, g) => {
      windows([[8, 2], [-2.5, 1.7], [-5.2, 1.7], [-7.9, 1.7]])(w, g);
      frame(w, 5.6, 1.2, 0.9, 1.2, (w, x, y) => w.add(new T.CylinderGeometry(0.28, 0.28, 0.02, 24, 1, false, 0, Math.PI), C.kraft, x, y - 0.1, 0.15, Math.PI / 2, 0, Math.PI / 2).box(x, y - 0.42, 0.15, 0.56, 0.16, 0.02, C.clay, 0.004));
    });
    wall(14.1, 0, 22.4, -Math.PI / 2, windows([[-3, 2.4], [2, 2.4], [7, 2.4]]));
    wall(-5.55, 11.1, 17.3, Math.PI, windows([[5, 2.4], [0.5, 2.4], [-4.5, 2.4]])); wall(9.95, 11.1, 8.5, Math.PI, windows([[-1.5, 2.4], [2, 2.4]]));
    S.walls = walls;

    // ---------- Glaswände ----------
    const pane = (x, z, len, ry, h = 2.1) => { frames.at(x, 0, z, ry, b => { b.box(0, 0, 0, len, 0.08, 0.08, C.dark, 0.01).box(0, h, 0, len, 0.06, 0.08, C.dark, 0.01); const n = Math.max(1, Math.round(len / 1.3)); for (let i = 0; i <= n; i++) b.box(-len / 2 + i * len / n, 0, 0, 0.05, h, 0.06, C.dark, 0.01); }); glass.at(x, 0, z, ry, g => g.box(0, 0.08, 0, len, h - 0.08, 0.02, '#dcecf2', 0.001)); };
    pane(-6.9, -9.3, 3.2, Math.PI / 2); pane(-6.9, -5.65, 1.4, Math.PI / 2); pane(-10.45, -4.9, 7, 0);
    pane(7.5, -9.6, 2.7, Math.PI / 2); pane(7.5, -6.15, 1.5, Math.PI / 2); pane(10.75, -5.4, 6.5, 0);
    block(-6.9, -9.3, 0.2, 3.3); block(-6.9, -5.65, 0.2, 1.5); block(-10.45, -4.9, 7.1, 0.2); block(7.5, -9.6, 0.2, 2.8); block(7.5, -6.15, 0.2, 1.6); block(10.75, -5.4, 6.6, 0.2);

    // ---------- Handelsraum: vier Inseln mit je vier Plätzen ----------
    const monitors = S.monitors = [];                                              // {key, Mesh-Ecken} für screens.js
    const monitor = (b, x, y, z, ry, w, h, key) => b.at(x, y, z, ry, b => {
      b.box(0, 0, -0.03, w + 0.05, h + 0.05, 0.05, C.black, 0.02).box(0, -0.16, -0.05, 0.05, 0.18, 0.04, C.steel, 0.01).cyl(0, -0.17, -0.05, 0.11, 0.015, C.steel);
      monitors.push({ key, w, h, m: b.top.clone().multiply(new T.Matrix4().makeTranslation(0, h / 2 + 0.025, 0.002)) });
    });
    const seats = S.spots.desk = {};
    const things = {                                                              // Persönliches auf dem Schreibtisch
      trend: b => b.add(new T.TorusGeometry(0.07, 0.02, 6, 14, 3.4), C.clay, 0.55, 0.83, 0.05), ausbruch: b => b.cyl(0.55, 0.75, 0.05, 0.035, 0.22, C.clay, 0.03).cyl(0.55, 0.97, 0.05, 0.03, 0.03, C.white),
      schnaeppchen: b => b.box(0.56, 0.75, 0.05, 0.2, 0.2, 0.12, C.kraft, 0.02).add(new T.TorusGeometry(0.05, 0.012, 6, 14), C.walnut, 0.56, 0.97, 0.05), wallstreet: b => b.box(0.55, 0.75, 0.05, 0.34, 0.02, 0.24, '#f3ead6', 0.004, 0.2).box(0.55, 0.77, 0.02, 0.26, 0.004, 0.05, C.ink, 0.001, 0.2),
      rotation: b => b.ball(0.56, 0.9, 0.05, 0.11, C.sky).cyl(0.56, 0.75, 0.05, 0.06, 0.04, C.walnut), momentum: b => b.box(0.56, 0.75, 0.05, 0.2, 0.11, 0.12, C.kraft, 0.03).ball(0.5, 0.75, 0.12, 0.035, C.black).ball(0.62, 0.75, 0.12, 0.035, C.black),
      funding: b => { for (let i = 0; i < 6; i++) b.cyl(0.52 + (i > 3 ? 0.13 : 0), 0.75 + (i % 4) * 0.025, 0.05, 0.055, 0.022, C.kraft); }, zins: b => b.ball(0.56, 0.86, 0.05, 0.1, '#e8b4b4', 0.9, 1.2).ball(0.69, 0.87, 0.05, 0.035, '#d99a9a').cyl(0.5, 0.75, 0, 0.02, 0.05, '#d99a9a').cyl(0.62, 0.75, 0.1, 0.02, 0.05, '#d99a9a'),
      masse: b => b.add(new T.ConeGeometry(0.1, 0.2, 14, 1, true), C.clay, 0.56, 0.87, 0.05, 0, 0, 1.3).box(0.52, 0.75, 0.05, 0.04, 0.1, 0.04, C.dark, 0.01), wetten: b => b.box(0.56, 0.75, 0.05, 0.3, 0.02, 0.2, C.oak, 0.01).ball(0.48, 0.79, 0.05, 0.03, C.clay).ball(0.56, 0.79, 0.05, 0.03, C.kraft).ball(0.64, 0.79, 0.05, 0.03, C.olive),
      ki: b => b.box(0.56, 0.75, 0.05, 0.14, 0.13, 0.11, C.grey, 0.03).box(0.56, 0.89, 0.05, 0.18, 0.12, 0.13, C.white, 0.03).ball(0.52, 0.95, 0.12, 0.018, C.clay).ball(0.6, 0.95, 0.12, 0.018, C.clay).cyl(0.56, 1.01, 0.05, 0.006, 0.07, C.dark).ball(0.56, 1.09, 0.05, 0.02, C.kraft),
      doppel: b => { for (const x of [0.5, 0.64]) b.add(new T.TorusGeometry(0.055, 0.014, 6, 16), C.clay, x, 0.86, 0.05).box(x, 0.75, 0.05, 0.022, 0.06, 0.022, C.dark, 0.004); }, ruhe: b => b.ball(0.56, 0.84, 0.05, 0.09, C.sky, 0.85).cyl(0.68, 0.82, 0.05, 0.014, 0.08, C.sky, 0.014, 8, 0, -0.9).cyl(0.4, 0.75, 0.1, 0.03, 0.05, C.white),
      umkehr: b => b.cyl(0.56, 0.78, 0.05, 0.02, 0.26, C.steel, 0.02, 10, 0, Math.PI / 2).ball(0.44, 0.91, 0.05, 0.055, C.dark).ball(0.69, 0.91, 0.05, 0.055, C.dark), uhrzeit: b => b.cyl(0.56, 0.8, 0.05, 0.085, 0.05, C.clay, 0.085, 20, Math.PI / 2).cyl(0.56, 0.8, 0.078, 0.07, 0.01, C.white, 0.07, 20, Math.PI / 2).ball(0.5, 0.92, 0.05, 0.03, C.kraft).ball(0.62, 0.92, 0.05, 0.03, C.kraft),
      sami: b => { for (let i = 0; i < 3; i++) b.cyl(0.46 + i * 0.1, 0.75, 0.05 + (i % 2) * 0.09, 0.03, 0.09, C.white, 0.038); },
    };
    // Bildschirm vorn am Tisch: zeigt den Besuchern dasselbe Bild, das die Figur vor sich hat
    const front = (b, x, y, z, ry, key, w = 0.9) => b.at(x, y, z, ry, b => { b.box(0, -0.03, -0.022, w + 0.06, w / 1.6 + 0.06, 0.04, C.black, 0.018); monitors.push({ key, w, h: w / 1.6, m: b.top.clone().multiply(new T.Matrix4().makeTranslation(0, w / 3.2, 0.002)) }); });
    /** Tisch mit Hocker. Die Figur sitzt bei (x, z) und schaut nach Süden, zur Kamera. */
    const station = (key, x, z, { seat = C.sky, w = 1.62, top = C.paper, side = C.walnut, keys = [key, key], solid = true } = {}) => {
      desk(b, x, z + 0.82, Math.PI, w, 0.78, top, side); chair(b, x, z, 0, seat);
      b.at(x, 0, z + 0.82, Math.PI, b => {                                          // auf dem Tisch, Blickrichtung der Figur = -z
        b.box(0, 0.75, 0.2, 0.46, 0.02, 0.15, C.dark, 0.01).box(0.33, 0.75, 0.2, 0.07, 0.025, 0.1, C.dark, 0.012); b.box(0, 0.06, -0.33, w - 0.1, 0.64, 0.04, side, 0.01);
        if (things[key]) b.at(-1.12, 0, 0.02, 0, things[key]);
        monitor(b, w / 2 - 0.3, 0.94, -0.12, -0.5, 0.62, 0.39, keys[0]); front(b, 0, 0.1, -0.375, Math.PI, keys[1]);
      });
      if (solid) { block(x, z + 0.82, w + 0.1, 0.9); block(x, z, 0.5, 0.5); }
      return { x, z, ry: 0, seat: 0.5, via: [x, z - 0.8], tag: [x, 0.78, z + 1.02] };
    };
    for (const g of GROUPS) {
      g.who.forEach((key, i) => { seats[key] = station(key, g.x + (i % 2 ? 0.84 : -0.84), g.z + (i < 2 ? -2 : 0.5), { seat: g.seat || g.color, solid: false }); seats[key].side = i % 2 ? 1 : -1; });
      for (const dz of [-1.18, 1.32]) block(g.x, g.z + dz, 3.5, 0.9); for (const s of [-1, 1]) for (const dz of [-2, 0.5]) block(g.x + s * 0.84, g.z + dz, 0.5, 0.5);
    }

    // ---------- Arena vor dem großen Bildschirm ----------
    b.box(0.3, 0, -10.25, 8.8, 0.14, 1.3, C.walnut, 0.03); b.box(0.3, 0.42, -10.95, 8.6, 2.9, 0.12, C.black, 0.05); block(0.3, -10.6, 8.9, 1.5);
    S.wall = { x: 0.3, y: 1.87, z: -10.88, w: 8.4, h: 2.7 };
    S.spots.arena = []; for (let r = 0, i = 0; r < 3; r++) for (let k = 0; k < 7; k++, i++) { const a = -1.02 + k * 0.34 + (r % 2) * 0.1, x = 0.3 + Math.sin(a) * (4.7 + r * 1.25), z = -10.6 + Math.cos(a) * (2.6 + r); S.spots.arena.push({ x, z, ry: Math.atan2(0.3 - x, -10.4 - z) }); }
    S.spots.stage = { x: 0.3, z: -9.3, ry: 0 };

    // ---------- Chefbüro ----------
    b.box(-10.6, 0.02, -8.1, 3.6, 0.03, 2.8, C.olive, 0.01).box(-10.6, 0.03, -8.1, 3.3, 0.03, 2.5, '#c3cda9', 0.01);
    desk(b, -10.6, -8.5, 0, 2.2, 0.95, C.walnut, C.walnut); b.box(-10.6, 0.06, -8.1, 2.1, 0.64, 0.04, C.walnut, 0.01); front(b, -10.6, 0.1, -8.05, 0, 'henrik'); chair(b, -10.6, -9.35, 0, C.ink); monitor(b, -11.1, 0.94, -8.35, Math.PI - 0.2, 0.7, 0.42, 'henrik');
    b.cyl(-9.9, 0.75, -8.6, 0.05, 0.02, C.kraft).cyl(-9.9, 0.77, -8.6, 0.012, 0.26, C.kraft).ball(-9.9, 1.06, -8.6, 0.07, C.kraft); b.box(-10.35, 0.75, -8.45, 0.3, 0.02, 0.22, C.white, 0.004, 0.2);
    shelf(b, -8.6, -10.8, 0, 2.3, 2.1); sofa(b, -13.3, -6.6, Math.PI / 2, 1.9, C.sky); plant(b, -13.4, -10.3, 1.25, C.olive, 0); plant(b, -7.4, -5.4, 0.95, C.white, 1); floorLamp(b, glow, -13.5, -8.4, C.kraft);
    block(-10.6, -8.5, 2.3, 1); block(-10.6, -9.35, 0.6, 0.6); block(-8.6, -10.8, 2.4, 0.5); block(-13.3, -6.6, 1, 2.1); block(-13.4, -10.3, 0.6, 0.6); block(-7.4, -5.4, 0.5, 0.5); block(-13.5, -8.4, 0.4, 0.4);
    S.spots.henrik = { x: -10.6, z: -9.35, ry: 0, seat: 0.5, via: [-9.3, -9.5], tag: [-10.6, 0.78, -8.28] };

    // ---------- Risiko: Ampel und Bremshebel ----------
    S.spots.ruth = station('ruth', -10.3, -3.75, { seat: C.ink, w: 1.8, side: C.brick, keys: ['ruth2', 'ruth'] });
    b.box(-13.72, 0, -1.0, 0.36, 0.5, 0.36, C.dark, 0.03).cyl(-13.72, 0.5, -1.0, 0.05, 0.7, C.dark).box(-13.72, 1.15, -1.0, 0.34, 1.2, 0.4, C.black, 0.06); block(-13.72, -1, 0.5, 0.5);
    S.lights = [['#ff4a2f', 2.08], ['#ffc02e', 1.74], ['#3ddc7a', 1.4]].map(([c, y]) => { const m = new T.Mesh(new T.SphereGeometry(0.13, 18, 14), new T.MeshBasicMaterial({ color: c })); m.scale.x = 0.6; m.position.set(-13.53, y, -1.0); m.userData.on = new T.Color(c); m.userData.off = new T.Color(c).multiplyScalar(0.16); scene.add(m); return m; });
    b.box(-13.6, 0, -3.4, 0.5, 0.86, 0.7, C.brick, 0.05).box(-13.6, 0.86, -3.4, 0.4, 0.05, 0.6, C.dark, 0.02); block(-13.6, -3.4, 0.7, 0.8);
    { const h = new Builder(); h.cyl(0, 0, 0, 0.035, 0.72, C.steel).ball(0, 0.76, 0, 0.09, C.clay); S.lever = h.mesh(matte); S.lever.position.set(-13.6, 0.88, -3.4); scene.add(S.lever); }
    plant(b, -13.4, -4.3, 0.9, C.kraft, 1); block(-13.4, -4.3, 0.5, 0.5);
    S.spots.lever = { x: -12.85, z: -3.4, ry: -Math.PI / 2 };

    // ---------- Orderdesk ----------
    b.box(-6.55, 0, 2.6, 0.6, 0.66, 3.6, C.walnut, 0.06).box(-6.55, 0.66, 2.6, 0.78, 0.06, 3.8, C.paper, 0.025).box(-7.4, 0, 2.6, 0.95, 0.14, 1.5, C.oak, 0.03); front(b, -6.2, 0.06, 2.6, Math.PI / 2, 'emil', 0.88); block(-6.55, 2.6, 0.8, 3.9);
    for (let i = 0; i < 4; i++) b.box(-6.62, 0.72, 3.25 + i * 0.32, 0.3, 0.05 + (i % 3) * 0.025, 0.24, [C.white, C.sand, C.white, C.kraft][i], 0.008);
    b.cyl(-6.4, 0.72, 2.95, 0.07, 0.02, C.kraft).ball(-6.4, 0.74, 2.95, 0.06, C.kraft, 0.8); monitor(b, -6.7, 0.92, 1.3, -0.62, 0.62, 0.38, 'emil');
    b.box(-6.55, 2.5, 2.6, 0.06, 0.5, 2.5, C.slate, 0.03).cyl(-6.55, 0.7, 1.45, 0.02, 1.81, C.dark).cyl(-6.55, 0.7, 3.75, 0.02, 1.81, C.dark);
    { const k = canvasTexture(512, 104); k.x.fillStyle = C.slate; k.x.fillRect(0, 0, 512, 104); letter(k.x, 'Orderdesk', 256, 78, 78, '#fff', 'center'); for (const s of [1, -1]) { const m = new T.Mesh(new T.PlaneGeometry(2.36, 0.46), new T.MeshLambertMaterial({ map: k.t })); m.position.set(-6.55 + s * 0.034, 2.75, 2.6); m.rotation.y = s * Math.PI / 2; scene.add(m); } }
    S.spots.emil = { x: -7.4, z: 2.6, ry: Math.PI / 2, lift: 0.14 }; S.spots.order = [2.4, 3.9, 0.9].map(z => ({ x: -5.65, z, ry: -Math.PI / 2 }));

    // ---------- Kaffee-Ecke ----------
    b.box(-13.62, 0, 3.3, 0.7, 0.72, 4.2, C.olive, 0.04).box(-13.62, 0.72, 3.3, 0.78, 0.06, 4.3, C.oak, 0.02); block(-13.62, 3.3, 0.8, 4.3);
    b.box(-13.66, 0.78, 2.4, 0.5, 0.5, 0.75, C.steel, 0.07).box(-13.42, 0.82, 2.4, 0.06, 0.2, 0.6, C.black, 0.02).cyl(-13.42, 0.8, 2.22, 0.04, 0.07, C.white).cyl(-13.42, 0.8, 2.58, 0.04, 0.07, C.white).cyl(-13.66, 1.28, 2.2, 0.07, 0.12, C.white).cyl(-13.66, 1.28, 2.42, 0.07, 0.12, C.white).cyl(-13.66, 1.28, 2.64, 0.07, 0.12, C.white);
    b.cyl(-13.66, 0.78, 3.4, 0.09, 0.26, C.dark, 0.12); for (let i = 0; i < 4; i++) b.cyl(-13.68, 0.78, 4.0 + i * 0.3, 0.09, 0.24, [C.kraft, C.white, C.cactus, C.kraft][i], 0.09).cyl(-13.68, 1.02, 4.0 + i * 0.3, 0.07, 0.04, C.walnut);
    b.box(-13.62, 0, 0.75, 0.72, 1.75, 0.7, C.white, 0.06).box(-13.25, 1.0, 0.5, 0.03, 0.4, 0.05, C.steel, 0.01); block(-13.62, 0.75, 0.8, 0.8);
    b.box(-11.75, 0, 3.3, 0.5, 0.6, 3.4, C.olive, 0.04).box(-11.75, 0.6, 3.3, 0.68, 0.06, 3.6, C.oak, 0.02).box(-11.48, 0.1, 3.3, 0.03, 0.42, 3.1, '#9dac82', 0.01).box(-12.72, 0, 3.3, 0.85, 0.1, 3.4, C.oak, 0.02); block(-11.75, 3.3, 0.7, 3.6);
    b.box(-11.75, 0.66, 4.5, 0.34, 0.03, 0.5, C.white, 0.012).ball(-11.75, 0.74, 4.4, 0.075, C.kraft).ball(-11.67, 0.74, 4.6, 0.075, C.kraft).ball(-11.83, 0.74, 4.58, 0.07, C.oak).cyl(-11.62, 0.66, 2.0, 0.035, 0.07, C.white).cyl(-11.62, 0.66, 2.22, 0.035, 0.07, C.white);
    const bar = (x, z) => { b.cyl(x, 0, z, 0.28, 0.03, C.dark).cyl(x, 0.03, z, 0.035, 0.62, C.dark).cyl(x, 0.64, z, 0.42, 0.045, C.paper, 0.42, 28); b.cyl(x + 0.16, 0.685, z + 0.1, 0.035, 0.07, C.white); block(x, z, 0.8, 0.8); };
    bar(-9.6, 2.1); bar(-8.7, 5.0);
    b.cyl(-10.9, 0.015, 8.7, 1.75, 0.02, C.olive, 1.75, 40).cyl(-10.9, 0.03, 8.7, 1.35, 0.015, C.white, 1.35, 40).cyl(-10.9, 0.04, 8.7, 0.95, 0.015, C.kraft, 0.95, 40);
    sofa(b, -13.2, 8.7, Math.PI / 2, 2.8, C.heather); sofa(b, -10.9, 6.75, 0, 2.6, C.sky); b.cyl(-10.9, 0.05, 8.7, 0.05, 0.36, C.walnut).cyl(-10.9, 0.4, 8.7, 0.5, 0.05, C.oak, 0.5, 28).box(-10.95, 0.45, 8.65, 0.28, 0.02, 0.2, C.kraft, 0.004, 0.4).cyl(-10.7, 0.45, 8.9, 0.035, 0.07, C.white);
    block(-13.2, 8.7, 1, 2.8); block(-10.9, 6.75, 2.6, 1); block(-10.9, 8.7, 0.9, 0.9); plant(b, -13.35, 10.5, 1.2, C.white, 0); block(-13.35, 10.5, 0.5, 0.5); plant(b, -13.45, 6.35, 1.0, C.olive, 2); block(-13.45, 6.35, 0.5, 0.5); floorLamp(b, glow, -8.9, 7.4, C.kraft); block(-8.9, 7.4, 0.4, 0.4); plant(b, -8, 10.4, 1.1, C.kraft, 0); block(-8, 10.4, 0.5, 0.5);
    for (const [x, y, z] of [[-13.66, 0.78, 5.2], [-11.78, 0.66, 1.72]]) { b.cyl(x, y, z, 0.08, 0.03, C.dark).cyl(x, y + 0.03, z, 0.015, 0.24, C.dark).cyl(x, y + 0.25, z, 0.15, 0.2, C.sand, 0.08); glow.cyl(x, y + 0.245, z, 0.135, 0.01, '#ffe2a6'); }
    const sit = (x, z, ry, vx, vz) => ({ x, z, ry, seat: 0.5, via: [vx, vz] });
    S.spots.coffee = [{ x: -9.6, z: 1.15, ry: 0 }, { x: -10.55, z: 2.1, ry: Math.PI / 2 }, { x: -8.7, z: 4.05, ry: 0 }, { x: -9.65, z: 5.0, ry: Math.PI / 2 }, sit(-12.9, 7.98, Math.PI / 2, -12.1, 7.9), sit(-12.9, 9.42, Math.PI / 2, -12.1, 9.6), sit(-11.6, 7.02, 0, -11.6, 7.8), sit(-10.2, 7.02, 0, -10.1, 7.8)];
    S.spots.barista = { x: -12.72, z: 3.1, ry: Math.PI / 2, lift: 0.1 };

    // ---------- Datenraum ----------
    S.racks = []; for (let i = 0; i < 5; i++) { const x = 8.35 + i * 0.98; b.box(x, 0, -10.55, 0.9, 2.3, 0.8, C.black, 0.03); S.racks.push(x); }
    block(10.3, -10.55, 5, 0.9); b.box(13.4, 0, -10.4, 0.8, 1.1, 0.9, C.steel, 0.04).box(13.4, 1.1, -10.4, 0.6, 0.25, 0.6, C.kraft, 0.04); block(13.4, -10.4, 0.9, 1);
    S.spots.deniz = station('deniz', 11.8, -8.35, { w: 1.8, side: C.dark, keys: ['deniz2', 'deniz'] }); S.spots.rack = { x: 9.8, z: -9.6, ry: Math.PI };

    // ---------- Training ----------
    for (const z of [-0.5, 2.3]) {                                                 // Ersatzbank: zwei Bänke im Innenfeld, Blick zur Kamera
      b.box(10.75, 0.4, z, 2.6, 0.07, 0.56, C.white, 0.025).box(10.75, 0.54, z - 0.33, 2.6, 0.38, 0.06, C.sky, 0.025); block(10.75, z, 2.6, 0.7);
      for (const x of [9.75, 11.75]) b.box(x, 0, z, 0.07, 0.4, 0.46, C.dark, 0.01).box(x, 0.4, z - 0.29, 0.07, 0.42, 0.04, C.dark, 0.01);
    }
    S.spots.bench = [[10.11, -0.5], [11.39, -0.5], [10.11, 2.3], [11.39, 2.3]].map(([x, z]) => ({ x, z: z + 0.04, ry: 0, seat: 0.48, via: [x, z + 0.85] }));
    b.box(11.5, 0, -1.75, 0.36, 0.26, 0.3, C.kraft, 0.05, 0.3).ball(10.1, 0.13, -1.7, 0.13, C.white).ball(10.36, 0.13, -1.9, 0.13, C.white);
    for (const x of [8.75, 10.45, 12.15]) { treadmill(b, glow, x, 8.7, 0); block(x, 8.7, 1.4, 1.8); }
    S.spots.tread = [8.75, 10.45, 12.15].map(x => ({ x, z: 8.68, ry: 0, lift: 0.18, via: [x, 7.35] })); S.treadScreens = [8.75, 10.45, 12.15];
    b.box(13.6, 0, 9.6, 0.5, 0.9, 1.2, C.oak, 0.04); for (let i = 0; i < 3; i++) b.cyl(13.6, 0.9 + (i % 2) * 0.12, 9.2 + i * 0.35, 0.05, 0.26, C.dark, 0.05, 10, 0, Math.PI / 2); block(13.6, 9.6, 0.6, 1.3); plant(b, 13.4, -4.7, 1.05, C.white, 1); block(13.4, -4.7, 0.5, 0.5); plant(b, 8.1, -4.8, 0.8, C.olive, 2); block(8.1, -4.8, 0.5, 0.5);

    // ---------- Eingang ----------
    b.box(4.4, 0.01, 10.2, 2, 0.03, 1.1, C.dark, 0.01).box(4.4, 0.02, 10.2, 1.8, 0.03, 0.9, C.brick, 0.01);
    for (const x of [3.2, 5.6]) b.box(x, 0, 11.1, 0.14, 2.35, 0.2, C.walnut, 0.02); b.box(4.4, 2.3, 11.1, 2.6, 0.14, 0.26, C.walnut, 0.02);
    S.spots.gina = station('gina', -2.4, 8.55, { seat: C.kraft, w: 1.6, side: C.oak }); b.box(-1.9, 0.75, 9.4, 0.34, 0.07, 0.26, C.walnut, 0.01).box(-1.9, 0.76, 9.4, 0.3, 0.07, 0.22, C.white, 0.004);
    plant(b, 1.9, 10.2, 1.25, C.olive, 0); block(1.9, 10.2, 0.6, 0.6); plant(b, 6.6, 10.3, 1.1, C.clay, 2); block(6.6, 10.3, 0.6, 0.6); plant(b, -5.9, 10.3, 1.15, C.kraft, 1); block(-5.9, 10.3, 0.6, 0.6); plant(b, -6.2, -6.4, 1.1, C.white, 0); block(-6.2, -6.4, 0.6, 0.6); plant(b, 6.8, -6.5, 1.1, C.clay, 1); block(6.8, -6.5, 0.6, 0.6);
    b.box(0.3, 0.4, 10.4, 1.7, 0.08, 0.45, C.oak, 0.03).box(-0.35, 0, 10.4, 0.08, 0.4, 0.4, C.walnut, 0.01).box(0.95, 0, 10.4, 0.08, 0.4, 0.4, C.walnut, 0.01); block(0.3, 10.4, 1.8, 0.6);

    // ---------- draußen ----------
    tree(b, -15.3, 12.4, 1.1); tree(b, 15.2, -11.6, 1.15); tree(b, 15.3, 12.3, 0.95); tree(b, 15.4, 3.5, 0.8);
    { const k = canvasTexture(768, 150); k.x.fillStyle = C.slate; k.x.fillRect(0, 0, 768, 150); letter(k.x, 'Quant-Büro', 384, 112, 122, '#fff', 'center'); b.box(0, -0.3, 13.2, 4.9, 1.05, 0.22, C.slate, 0.04); const m = new T.Mesh(new T.PlaneGeometry(4.6, 0.9), new T.MeshLambertMaterial({ map: k.t })); m.position.set(0, 0.24, 13.32); scene.add(m); }
    b.box(8.6, -0.02, 12.6, 2.2, 0.06, 0.5, C.oak, 0.02).box(7.8, -0.32, 12.6, 0.1, 0.34, 0.4, C.dark, 0.01).box(9.4, -0.32, 12.6, 0.1, 0.34, 0.4, C.dark, 0.01);

    S.lampMat = new T.MeshBasicMaterial({ vertexColors: true });
    scene.add(b.mesh(matte), frames.mesh(matte, false, true), glow.mesh(S.lampMat, false, false));      // die dünnen Rahmen werfen keinen Schatten, sonst liegen abends Striche auf Boden und Rasen
    { const g = glass.mesh(new T.MeshLambertMaterial({ vertexColors: true, transparent: true, opacity: 0.2, side: T.DoubleSide, depthWrite: false }), false, false); g.renderOrder = 5; scene.add(g); }

    // ---------- Licht ----------
    const sky = new T.HemisphereLight('#fffcf6', '#cdb89e', 1), sun = new T.DirectionalLight('#fff', 2);
    sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.03; sun.shadow.radius = 4;
    Object.assign(sun.shadow.camera, { left: -20, right: 20, top: 18, bottom: -18, near: 5, far: 80 }); scene.add(sky, sun, sun.target);
    const lamps = [[-3, 3.4, -3.5], [3.7, 3.4, 0], [-3, 3.4, 4], [-11, 2.8, -7.5], [-11, 2.8, 4], [10.7, 3.2, 1.5]].map(([x, y, z]) => { const l = new T.PointLight('#ffd9ab', 0, 13, 1.4); l.position.set(x, y, z); scene.add(l); return l; });
    const col = s => new T.Color(s), keys = [                                       // Stunde, Hintergrund, Sonne, Stärke, Himmel, Boden, Stärke, Lampen
      [0, '#262624', '#9db0d0', 0.6, '#7c8296', '#3d3833', 1.05, 1], [5, '#262624', '#9db0d0', 0.6, '#7c8296', '#3d3833', 1.05, 1], [6.7, '#e8cdbb', '#ffd3b4', 1.55, '#eedacd', '#86695a', 1.3, 0.45],
      [8.5, '#efe9dc', '#fff6ea', 2.25, '#fffcf6', '#cdb89e', 1.6, 0], [17.5, '#efe9dc', '#fff6ea', 2.25, '#fffcf6', '#cdb89e', 1.6, 0], [19.8, '#dfc3b1', '#ffd3b6', 1.6, '#f1dfd3', '#967a6e', 1.35, 0.4], [21.6, '#262624', '#9db0d0', 0.6, '#7c8296', '#3d3833', 1.05, 1], [24, '#262624', '#9db0d0', 0.6, '#7c8296', '#3d3833', 1.05, 1],
    ].map(k => [k[0], col(k[1]), col(k[2]), k[3], col(k[4]), col(k[5]), k[6], k[7]]);
    S.setHour = hour => {
      let i = 0; while (i < keys.length - 2 && keys[i + 1][0] <= hour) i++;
      const a = keys[i], z = keys[i + 1], f = Math.min(1, Math.max(0, (hour - a[0]) / (z[0] - a[0]))), mix = (p, q) => p + (q - p) * f;
      scene.background.lerpColors(a[1], z[1], f); sun.color.lerpColors(a[2], z[2], f); sun.intensity = mix(a[3], z[3]); sky.color.lerpColors(a[4], z[4], f); sky.groundColor.lerpColors(a[5], z[5], f); sky.intensity = mix(a[6], z[6]);
      const night = mix(a[7], z[7]); S.night = night; for (const l of lamps) l.intensity = night * 14;
      S.lampMat.color.setScalar(0.75 + night * 0.6); S.windowMat.color.lerpColors(col('#e6f0f5'), col('#34383f'), night);
      const day = Math.min(1, Math.max(0, (hour - 6) / 14)), ang = night > 0.6 ? 0.9 : -0.9 + day * 1.8;           // Sonne wandert von Osten nach Westen
      sun.position.set(-24 * Math.sin(ang), 30, 20); sun.target.position.set(0, 0, 0);
    };
    S.setHour(12);

    // ---------- Kamera ----------
    const cam = S.cam = { x: 0, z: 0, az: 0.55, el: 0.72, d: 60, goal: { x: 0, z: 0, az: 0.55, el: 0.72, d: 60 }, shift: [0, 0], shiftGoal: [0, 0] };
    S.resize = (w, h, dpr) => { renderer.setPixelRatio(dpr); renderer.setSize(w, h, false); S.w = w; S.h = h; camera.aspect = w / h; camera.updateProjectionMatrix(); };
    S.moveCamera = (dt, jump) => {
      const g = cam.goal, k = jump ? 1 : 1 - Math.exp(-dt * 5); for (const n of ['x', 'z', 'az', 'el', 'd']) cam[n] += (g[n] - cam[n]) * k; for (const i of [0, 1]) cam.shift[i] += (cam.shiftGoal[i] - cam.shift[i]) * k;
      const c = Math.cos(cam.el) * cam.d; camera.position.set(cam.x + Math.sin(cam.az) * c, 0.8 + Math.sin(cam.el) * cam.d, cam.z + Math.cos(cam.az) * c); camera.lookAt(cam.x, 0.8, cam.z);
      if (Math.abs(cam.shift[0]) + Math.abs(cam.shift[1]) > 0.5) camera.setViewOffset(S.w, S.h, cam.shift[0], cam.shift[1], S.w, S.h); else if (camera.view) camera.clearViewOffset();
      for (const w of walls) { const back = w.nx * Math.sin(cam.az) + w.nz * Math.cos(cam.az) > 0.12; w.full.visible = back; w.low.visible = !back; for (const m of w.extra) m.visible = back; }
    };
    S.north = north; S.west = west;
    return S;
  };
})();
