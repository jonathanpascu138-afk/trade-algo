/* Das Büro: Räume, Möbel, Licht und Kamera. Alle Möbel werden zu wenigen großen Netzen verschmolzen,
   damit es auch auf dem Handy flüssig läuft. Maße in Metern, x = Osten, z = Süden, y = oben. */
(function () {
  'use strict';
  const T = THREE;

  const C = {
    petrol: '#1c6664', petrolDark: '#124a4b', petrolLight: '#3c8a84', tomato: '#e2512e', mustard: '#e9ab34', walnut: '#7a4a2e',
    oak: '#b98455', white: '#f6f2e9', paper: '#ffffff', ink: '#1a3331', turf: '#4d8f4c', leaf: '#3c7f48', leafDark: '#2c6238',
    steel: '#8f9a98', dark: '#27363a', black: '#172023', grey: '#cfd2ca', sand: '#e6dcc8', sky: '#8fc7c4', brick: '#b5482f',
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
  function chair(b, x, z, ry, color = C.tomato) {
    b.at(x, 0, z, ry, b => {
      b.box(0, 0.42, 0, 0.46, 0.08, 0.46, color, 0.04).box(0, 0.52, -0.23, 0.42, 0.42, 0.07, color, 0.035);
      b.cyl(0, 0.08, 0, 0.03, 0.34, C.steel);
      for (let i = 0; i < 5; i++) b.at(0, 0, 0, i * 1.257, b => b.box(0, 0.04, 0.13, 0.05, 0.04, 0.26, C.dark, 0.015));
    });
  }
  function desk(b, x, z, ry, w = 1.62, d = 0.78, top = C.paper, side = C.walnut) {
    b.at(x, 0, z, ry, b => {
      b.box(0, 0.7, 0, w, 0.05, d, top, 0.02);
      b.box(-w / 2 + 0.05, 0, 0, 0.05, 0.7, d - 0.1, side, 0.015).box(w / 2 - 0.05, 0, 0, 0.05, 0.7, d - 0.1, side, 0.015);
      b.box(w / 2 - 0.28, 0.3, 0.02, 0.38, 0.4, d - 0.16, side, 0.02).box(w / 2 - 0.28, 0.5, -(d - 0.16) / 2, 0.12, 0.02, 0.03, C.mustard, 0.01);
    });
  }
  function plant(b, x, z, s = 1, pot = C.tomato, kind = 0) {
    b.at(x, 0, z, x * 7 + z, b => {
      b.cyl(0, 0, 0, 0.17 * s, 0.34 * s, pot, 0.22 * s).cyl(0, 0.32 * s, 0, 0.19 * s, 0.03 * s, '#4a3423');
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
      const books = [C.tomato, C.mustard, C.petrol, C.white, C.brick, C.petrolLight, C.sand, C.ink];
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
  function sofa(b, x, z, ry, w = 2, color = C.tomato) {
    b.at(x, 0, z, ry, b => {
      b.box(0, 0.12, 0, w, 0.26, 0.8, color, 0.06).box(0, 0.3, -0.34, w, 0.5, 0.2, color, 0.08);
      b.box(-w / 2, 0.12, 0, 0.18, 0.46, 0.82, color, 0.07).box(w / 2, 0.12, 0, 0.18, 0.46, 0.82, color, 0.07);
      const n = Math.round(w / 0.8); for (let i = 0; i < n; i++) b.box(-w / 2 + (i + 0.5) * w / n, 0.36, 0.06, w / n - 0.05, 0.13, 0.62, color, 0.05);
      b.box(-w / 2 + 0.32, 0.5, -0.12, 0.34, 0.3, 0.12, C.mustard, 0.06, 0.2, -0.25);
      for (const s of [-1, 1]) for (const t of [-1, 1]) b.cyl(s * (w / 2 - 0.1), 0, t * 0.3, 0.03, 0.13, C.walnut);
    });
  }
  function floorLamp(b, glow, x, z, color = C.mustard) {
    b.cyl(x, 0, z, 0.18, 0.04, C.dark).cyl(x, 0.04, z, 0.018, 1.62, C.dark); b.cyl(x, 1.6, z, 0.24, 0.26, color, 0.15);
    glow.cyl(x, 1.59, z, 0.22, 0.02, '#ffe2a6');
  }
  function tree(b, x, z, s = 1) {
    b.cyl(x, -0.35, z, 0.1 * s, 1.5 * s, C.walnut, 0.07 * s);
    b.ball(x, 1.75 * s, z, 0.75 * s, C.leaf, 1.05).ball(x + 0.45 * s, 1.45 * s, z + 0.2 * s, 0.5 * s, C.leafDark).ball(x - 0.4 * s, 1.5 * s, z - 0.15 * s, 0.52 * s, '#4f9457').ball(x + 0.05 * s, 2.3 * s, z, 0.48 * s, '#56a05e');
  }
  function treadmill(b, glow, x, z, ry) {
    b.at(x, 0, z, ry, b => {
      b.box(0, 0.02, 0, 0.78, 0.16, 1.7, C.dark, 0.05).box(0, 0.17, -0.05, 0.54, 0.02, 1.5, '#3f4d50', 0.008);
      b.box(-0.36, 0.1, 0.72, 0.06, 1.05, 0.06, C.steel, 0.02).box(0.36, 0.1, 0.72, 0.06, 1.05, 0.06, C.steel, 0.02);
      b.box(0, 1.1, 0.72, 0.8, 0.3, 0.08, C.tomato, 0.04, 0, -0.35).box(-0.36, 0.86, 0.42, 0.05, 0.05, 0.6, C.steel, 0.02).box(0.36, 0.86, 0.42, 0.05, 0.05, 0.6, C.steel, 0.02);
    });
  }

  /** Bodenfläche mit gemaltem Muster. */
  function floor(scene, x0, z0, x1, z1, y, paint, scale = 48) {
    const w = x1 - x0, d = z1 - z0, k = canvasTexture(Math.round(w * scale), Math.round(d * scale));
    k.x.scale(scale, scale); paint(k.x, w, d);
    const m = new T.Mesh(new T.PlaneGeometry(w, d), new T.MeshLambertMaterial({ map: k.t }));
    m.rotation.x = -Math.PI / 2; m.position.set((x0 + x1) / 2, y, (z0 + z1) / 2); m.receiveShadow = true; scene.add(m); return m;
  }
  const letter = (x, text, px, py, size, color, align = 'left') => { x.fillStyle = color; x.font = `800 ${size}px "Sofia Sans Condensed", "Arial Narrow", sans-serif`; x.textAlign = align; x.textBaseline = 'alphabetic'; x.fillText(text, px, py); };
  const planks = (base, line, step = 0.32) => (x, w, d) => {
    x.fillStyle = base; x.fillRect(0, 0, w, d);
    for (let i = 0, r = 0; i < d; i += step, r++) for (let j = -((r * 0.73) % 1.9); j < w; j += 1.9) { x.fillStyle = `rgba(${(r * 7 + Math.round(j * 5)) % 3 ? '40,20,8' : '255,225,190'},${0.03 + ((r * 13 + Math.round(j * 3)) % 5) * 0.012})`; x.fillRect(j, i, 1.9, step); x.fillStyle = line; x.fillRect(j, i, 1.9, 0.014); x.fillRect(j, i, 0.014, step); }
  };

  // ---------- Bühne ----------
  window.OfficeScene = function (canvas) {
    const renderer = new T.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
    renderer.shadowMap.enabled = true; renderer.shadowMap.type = T.PCFSoftShadowMap;
    const scene = new T.Scene(); scene.background = new T.Color('#efb53c');
    const camera = new T.PerspectiveCamera(24, 1, 1, 200);
    const S = { THREE: T, renderer, scene, camera, C, Builder, roundBox, matte, canvasTexture, spots: {}, blocked: [], clickable: [] };

    const b = new Builder(), glow = new Builder(), glass = new Builder();
    const block = (x, z, w, d) => S.blocked.push([x - w / 2, z - d / 2, x + w / 2, z + d / 2]);

    // Grundstück
    b.box(0, -0.62, 0.2, 33, 0.6, 27.4, '#d9d2c1', 0.28); b.box(0, -0.98, 0.2, 32.4, 0.4, 26.8, '#a99f8b', 0.2);
    b.box(0, -0.06, 0, 28.6, 0.05, 22.6, C.walnut, 0.01);

    // Böden
    floor(scene, -6.9, -7, 7.5, 7.2, 0.012, (x, w, d) => {
      x.fillStyle = C.petrol; x.fillRect(0, 0, w, d);
      for (let i = 0; i < w; i++) for (let j = 0; j < d; j++) { x.fillStyle = `rgba(${(i + j) % 2 ? '255,255,255' : '0,20,20'},.028)`; x.fillRect(i, j, 1, 1); }
      letter(x, 'Handelsraum', 0.35, d - 0.4, 1.15, 'rgba(255,255,255,.16)');
    });
    floor(scene, -6.9, -11, 7.5, -7, 0.012, (x, w, d) => { x.fillStyle = C.petrolDark; x.fillRect(0, 0, w, d); x.strokeStyle = 'rgba(255,255,255,.1)'; x.lineWidth = 0.05; for (let r = 1.6; r < 9; r += 0.8) { x.beginPath(); x.arc(w / 2, 0.2, r, 0, 7); x.stroke(); } });
    floor(scene, -14, -11, -6.9, -4.9, 0.014, planks('#a66f45', 'rgba(50,25,10,.35)'));
    floor(scene, -14, -4.9, -6.9, 0.2, 0.013, (x, w, d) => { x.fillStyle = '#e9e3d6'; x.fillRect(0, 0, w, d); for (let i = 0; i < 700; i++) { x.fillStyle = ['#c9bda6', '#b7a88f', '#d9806a', '#7fa8a2'][i % 4]; x.globalAlpha = 0.5; x.fillRect((i * 0.6180339) % 1 * w, (i * 0.7548776) % 1 * d, 0.05, 0.035); } x.globalAlpha = 1; letter(x, 'Risiko', 0.35, d - 0.35, 1.05, 'rgba(200,70,40,.5)'); });
    floor(scene, -14, 0.2, -6.9, 11, 0.013, (x, w, d) => { x.fillStyle = '#edb646'; x.fillRect(0, 0, w, d); for (let i = 0; i < w / 0.7; i++) for (let j = 0; j < d / 0.7; j++) if ((i + j) % 2) { x.fillStyle = '#f5ecd8'; x.fillRect(i * 0.7, j * 0.7, 0.7, 0.7); } });
    floor(scene, 7.5, -11, 14, -5.4, 0.014, (x, w, d) => { x.fillStyle = '#34454a'; x.fillRect(0, 0, w, d); x.strokeStyle = 'rgba(255,255,255,.09)'; x.lineWidth = 0.03; for (let i = 0; i <= w; i += 0.65) { x.beginPath(); x.moveTo(i, 0); x.lineTo(i, d); x.stroke(); } for (let j = 0; j <= d; j += 0.65) { x.beginPath(); x.moveTo(0, j); x.lineTo(w, j); x.stroke(); } letter(x, 'Daten', 0.3, d - 0.3, 1, 'rgba(255,255,255,.2)'); });
    const TR = S.track = { x: 10.75, z: 1.1, a: 2.0, b: 3.6 };                     // Laufbahn: Mitte, halbe Breite, halbe Länge der Mittellinie
    floor(scene, 7.5, -5.4, 14, 11, 0.013, (x, w, d) => {
      x.fillStyle = '#e8dcc6'; x.fillRect(0, 0, w, d);
      const cx = TR.x - 7.5, cz = TR.z + 5.4;
      const oval = (a, c) => { x.beginPath(); x.moveTo(cx - a, cz - c + a); x.arc(cx, cz - c + a, a, Math.PI, 0); x.lineTo(cx + a, cz + c - a); x.arc(cx, cz + c - a, a, 0, Math.PI); x.closePath(); };
      oval(2.9, 5.3); x.fillStyle = C.tomato; x.fill();
      x.strokeStyle = 'rgba(255,255,255,.85)'; x.lineWidth = 0.05; for (const k of [0, 0.6, 1.2]) { oval(2.84 - k, 5.24 - k); x.stroke(); }
      oval(1.45, 3.85); x.fillStyle = C.turf; x.fill(); x.save(); x.clip(); for (let j = 0; j < 14; j += 2) { x.fillStyle = 'rgba(255,255,255,.07)'; x.fillRect(0, cz - 4 + j * 0.62, w, 0.62); } x.restore();
      x.fillStyle = '#fff'; for (let i = 0; i < 6; i++) for (let j = 0; j < 2; j++) if ((i + j) % 2) x.fillRect(cx + 1.45 + i * 0.235, cz + j * 0.2, 0.235, 0.2);
      letter(x, 'Training', 0.4, d - 0.35, 1.05, 'rgba(180,60,30,.55)');
    });
    floor(scene, -6.9, 7.2, 7.5, 11, 0.012, (x, w, d) => { x.fillStyle = '#e9e3d6'; x.fillRect(0, 0, w, d); for (let i = 0; i < 1100; i++) { x.fillStyle = ['#c9bda6', '#b7a88f', '#d9a24a', '#7fa8a2'][i % 4]; x.globalAlpha = 0.45; x.fillRect((i * 0.6180339) % 1 * w, (i * 0.7548776) % 1 * d, 0.05, 0.035); } x.globalAlpha = 1; });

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
      frame(w, 5.95, 1.1, 1.1, 1.4, (w, x, y) => w.cyl(x, y - 0.2, 0.15, 0.26, 0.02, C.tomato, 0.26, 24, Math.PI / 2).box(x, y - 0.55, 0.15, 0.7, 0.26, 0.02, C.petrol, 0.004));
    });
    const west = wall(-14.1, 0, 22.4, Math.PI / 2, (w, g) => {
      windows([[8, 2], [-2.5, 1.7], [-5.2, 1.7], [-7.9, 1.7]])(w, g);
      frame(w, 5.6, 1.2, 0.9, 1.2, (w, x, y) => w.add(new T.CylinderGeometry(0.28, 0.28, 0.02, 24, 1, false, 0, Math.PI), C.mustard, x, y - 0.1, 0.15, Math.PI / 2, 0, Math.PI / 2).box(x, y - 0.42, 0.15, 0.56, 0.16, 0.02, C.tomato, 0.004));
    });
    wall(14.1, 0, 22.4, -Math.PI / 2, windows([[-3, 2.4], [2, 2.4], [7, 2.4]]));
    wall(-5.55, 11.1, 17.3, Math.PI, windows([[5, 2.4], [0.5, 2.4], [-4.5, 2.4]])); wall(9.95, 11.1, 8.5, Math.PI, windows([[-1.5, 2.4], [2, 2.4]]));
    S.walls = walls;

    // ---------- Glaswände ----------
    const pane = (x, z, len, ry, h = 2.1) => { b.at(x, 0, z, ry, b => { b.box(0, 0, 0, len, 0.08, 0.08, C.dark, 0.01).box(0, h, 0, len, 0.06, 0.08, C.dark, 0.01); const n = Math.max(1, Math.round(len / 1.3)); for (let i = 0; i <= n; i++) b.box(-len / 2 + i * len / n, 0, 0, 0.05, h, 0.06, C.dark, 0.01); }); glass.at(x, 0, z, ry, g => g.box(0, 0.08, 0, len, h - 0.08, 0.02, '#cdeeea', 0.001)); };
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
      trend: b => b.add(new T.TorusGeometry(0.07, 0.02, 6, 14, 3.4), C.tomato, 0.55, 0.83, 0.05), ausbruch: b => b.cyl(0.55, 0.75, 0.05, 0.035, 0.22, C.tomato, 0.03).cyl(0.55, 0.97, 0.05, 0.03, 0.03, C.white),
      absturz: b => b.add(new T.TorusGeometry(0.13, 0.045, 8, 18), C.tomato, 0.56, 0.93, 0.02, 0, 0.3), wallstreet: b => b.box(0.55, 0.75, 0.05, 0.34, 0.02, 0.24, '#f3ead6', 0.004, 0.2).box(0.55, 0.77, 0.02, 0.26, 0.004, 0.05, C.ink, 0.001, 0.2),
      rotation: b => b.ball(0.56, 0.9, 0.05, 0.11, C.petrolLight).cyl(0.56, 0.75, 0.05, 0.06, 0.04, C.walnut), momentum: b => b.box(0.56, 0.75, 0.05, 0.2, 0.11, 0.12, C.mustard, 0.03).ball(0.5, 0.75, 0.12, 0.035, C.black).ball(0.62, 0.75, 0.12, 0.035, C.black),
      funding: b => { for (let i = 0; i < 6; i++) b.cyl(0.52 + (i > 3 ? 0.13 : 0), 0.75 + (i % 4) * 0.025, 0.05, 0.055, 0.022, C.mustard); }, zins: b => b.ball(0.56, 0.86, 0.05, 0.1, '#e58a78', 0.9, 1.2).ball(0.69, 0.87, 0.05, 0.035, '#d97763').cyl(0.5, 0.75, 0, 0.02, 0.05, '#d97763').cyl(0.62, 0.75, 0.1, 0.02, 0.05, '#d97763'),
      masse: b => b.add(new T.ConeGeometry(0.1, 0.2, 14, 1, true), C.tomato, 0.56, 0.87, 0.05, 0, 0, 1.3).box(0.52, 0.75, 0.05, 0.04, 0.1, 0.04, C.dark, 0.01), wetten: b => b.box(0.56, 0.75, 0.05, 0.3, 0.02, 0.2, C.oak, 0.01).ball(0.48, 0.79, 0.05, 0.03, C.tomato).ball(0.56, 0.79, 0.05, 0.03, C.mustard).ball(0.64, 0.79, 0.05, 0.03, C.petrol),
      ki: b => b.box(0.56, 0.75, 0.05, 0.14, 0.13, 0.11, C.grey, 0.03).box(0.56, 0.89, 0.05, 0.18, 0.12, 0.13, C.white, 0.03).ball(0.52, 0.95, 0.12, 0.018, C.tomato).ball(0.6, 0.95, 0.12, 0.018, C.tomato).cyl(0.56, 1.01, 0.05, 0.006, 0.07, C.dark).ball(0.56, 1.09, 0.05, 0.02, C.mustard),
      neulinge: b => b.cyl(0.56, 0.75, 0.05, 0.05, 0.09, C.brick, 0.065).ball(0.54, 0.9, 0.05, 0.04, '#7cc46a', 0.5, 1.4).ball(0.6, 0.93, 0.05, 0.04, '#7cc46a', 0.5, 1.4), ruhe: b => b.ball(0.56, 0.84, 0.05, 0.09, C.petrolLight, 0.85).cyl(0.68, 0.82, 0.05, 0.014, 0.08, C.petrolLight, 0.014, 8, 0, -0.9).cyl(0.4, 0.75, 0.1, 0.03, 0.05, C.white),
      umkehr: b => b.cyl(0.56, 0.78, 0.05, 0.02, 0.26, C.steel, 0.02, 10, 0, Math.PI / 2).ball(0.44, 0.91, 0.05, 0.055, C.dark).ball(0.69, 0.91, 0.05, 0.055, C.dark), uhrzeit: b => b.cyl(0.56, 0.8, 0.05, 0.085, 0.05, C.tomato, 0.085, 20, Math.PI / 2).cyl(0.56, 0.8, 0.078, 0.07, 0.01, C.white, 0.07, 20, Math.PI / 2).ball(0.5, 0.92, 0.05, 0.03, C.mustard).ball(0.62, 0.92, 0.05, 0.03, C.mustard),
      sami: b => { for (let i = 0; i < 3; i++) b.cyl(0.46 + i * 0.1, 0.75, 0.05 + (i % 2) * 0.09, 0.03, 0.09, C.white, 0.038); },
    };
    const station = (key, x, z, ry, color) => {
      desk(b, x, z + Math.cos(ry) * 0.42, ry + Math.PI); chair(b, x, z - Math.cos(ry) * 0.4, ry, color);
      b.at(x, 0, z + Math.cos(ry) * 0.42, ry + Math.PI, b => {                     // auf dem Tisch, Blickrichtung der Figur = -z
        b.box(-0.08, 0.75, 0.2, 0.46, 0.02, 0.15, C.dark, 0.01).box(0.26, 0.75, 0.2, 0.07, 0.025, 0.1, C.dark, 0.012).box(-0.5, 0.75, 0.12, 0.24, 0.03, 0.31, C.white, 0.006, 0.15);
        things[key] && things[key](b);
        monitor(b, -0.2, 0.94, -0.2, 0.12, 0.7, 0.42, key);
      });
      const away = 1.25;
      seats[key] = { x, z: z - Math.cos(ry) * 0.4, ry, seat: 0.5, via: [x, z - Math.cos(ry) * away] };
    };
    const island = (cx, cz, keys, felt, seat) => {
      station(keys[0], cx - 0.84, cz - 0.84, 0, seat); station(keys[1], cx + 0.84, cz - 0.84, 0, seat);
      station(keys[2], cx - 0.84, cz + 0.84, Math.PI, seat); station(keys[3], cx + 0.84, cz + 0.84, Math.PI, seat);
      b.box(cx, 0.72, cz, 3.3, 0.34, 0.05, felt, 0.02); block(cx, cz, 3.5, 1.9); for (const s of [-1, 1]) for (const t of [-1, 1]) block(cx + s * 0.84, cz + t * 1.24, 0.5, 0.5);
    };
    island(-3.1, -3.5, ['trend', 'ausbruch', 'rotation', 'momentum'], C.tomato, C.tomato);
    island(3.7, -3.5, ['absturz', 'masse', 'wetten', 'umkehr'], C.mustard, C.mustard);
    island(-3.1, 3.1, ['funding', 'zins', 'wallstreet', 'ruhe'], C.mustard, C.petrolLight);
    island(3.7, 3.1, ['ki', 'neulinge', 'uhrzeit', 'sami'], C.tomato, C.white);

    // ---------- Arena vor dem großen Bildschirm ----------
    b.box(0.3, 0, -10.25, 8.8, 0.14, 1.3, C.walnut, 0.03); b.box(0.3, 0.42, -10.95, 8.6, 2.9, 0.12, C.black, 0.05); block(0.3, -10.6, 8.9, 1.5);
    S.wall = { x: 0.3, y: 1.87, z: -10.88, w: 8.4, h: 2.7 };
    S.spots.arena = []; for (let r = 0, i = 0; r < 3; r++) for (let k = 0; k < 7; k++, i++) { const a = -1.02 + k * 0.34 + (r % 2) * 0.1, rad = 2.6 + r * 0.75; const x = 0.3 + Math.sin(a) * rad * 1.35, z = -11.2 + Math.cos(a) * rad * 0.95 + 0.6; S.spots.arena.push({ x, z, ry: Math.atan2(0.3 - x, -10.4 - z) }); }
    S.spots.stage = { x: 0.3, z: -9.3, ry: 0 };

    // ---------- Chefbüro ----------
    b.box(-10.6, 0.02, -8.1, 3.6, 0.03, 2.8, C.petrol, 0.01).box(-10.6, 0.03, -8.1, 3.3, 0.03, 2.5, '#d9654a', 0.01);
    desk(b, -10.6, -8.5, 0, 2.2, 0.95, C.walnut, C.walnut); chair(b, -10.6, -9.35, 0, C.ink); monitor(b, -11.1, 0.94, -8.35, Math.PI - 0.2, 0.7, 0.42, 'henrik');
    b.cyl(-9.9, 0.75, -8.6, 0.05, 0.02, C.mustard).cyl(-9.9, 0.77, -8.6, 0.012, 0.26, C.mustard).ball(-9.9, 1.06, -8.6, 0.07, C.mustard); b.box(-10.35, 0.75, -8.45, 0.3, 0.02, 0.22, C.white, 0.004, 0.2);
    shelf(b, -8.6, -10.8, 0, 2.3, 2.1); sofa(b, -13.3, -6.6, Math.PI / 2, 1.9, C.mustard); plant(b, -13.4, -10.3, 1.25, C.petrol, 0); plant(b, -7.4, -5.4, 0.95, C.white, 1); floorLamp(b, glow, -13.5, -8.4, C.tomato);
    block(-10.6, -8.5, 2.3, 1); block(-10.6, -9.35, 0.6, 0.6); block(-8.6, -10.8, 2.4, 0.5); block(-13.3, -6.6, 1, 2.1); block(-13.4, -10.3, 0.6, 0.6); block(-7.4, -5.4, 0.5, 0.5); block(-13.5, -8.4, 0.4, 0.4);
    S.spots.henrik = { x: -10.6, z: -9.35, ry: 0, seat: 0.5, via: [-9.3, -9.5] };

    // ---------- Risiko: Ampel und Bremshebel ----------
    desk(b, -10.4, -2.4, Math.PI / 2, 1.8, 0.8, C.paper, C.brick); chair(b, -11.2, -2.4, Math.PI / 2, C.ink); monitor(b, -10.25, 0.94, -2.75, -Math.PI / 2 - 0.15, 0.62, 0.4, 'ruth'); monitor(b, -10.25, 0.94, -2.05, -Math.PI / 2 + 0.15, 0.62, 0.4, 'ruth2');
    b.box(-10.4, 0.75, -2.4, 0.2, 0.02, 0.3, C.white, 0.004); block(-10.4, -2.4, 0.9, 1.9); block(-11.2, -2.4, 0.5, 0.5);
    b.box(-13.72, 0, -1.0, 0.36, 0.5, 0.36, C.dark, 0.03).cyl(-13.72, 0.5, -1.0, 0.05, 0.7, C.dark).box(-13.72, 1.15, -1.0, 0.34, 1.2, 0.4, C.black, 0.06); block(-13.72, -1, 0.5, 0.5);
    S.lights = [['#ff4a2f', 2.08], ['#ffc02e', 1.74], ['#3ddc7a', 1.4]].map(([c, y]) => { const m = new T.Mesh(new T.SphereGeometry(0.13, 18, 14), new T.MeshBasicMaterial({ color: c })); m.scale.x = 0.6; m.position.set(-13.53, y, -1.0); m.userData.on = new T.Color(c); m.userData.off = new T.Color(c).multiplyScalar(0.16); scene.add(m); return m; });
    b.box(-13.6, 0, -3.4, 0.5, 0.86, 0.7, C.brick, 0.05).box(-13.6, 0.86, -3.4, 0.4, 0.05, 0.6, C.dark, 0.02); block(-13.6, -3.4, 0.7, 0.8);
    { const h = new Builder(); h.cyl(0, 0, 0, 0.035, 0.72, C.steel).ball(0, 0.76, 0, 0.09, C.tomato); S.lever = h.mesh(matte); S.lever.position.set(-13.6, 0.88, -3.4); scene.add(S.lever); }
    plant(b, -13.4, -4.3, 0.9, C.mustard, 1); block(-13.4, -4.3, 0.5, 0.5);
    S.spots.ruth = { x: -11.2, z: -2.4, ry: Math.PI / 2, seat: 0.5, via: [-11.5, -1.3] }; S.spots.lever = { x: -12.85, z: -3.4, ry: -Math.PI / 2 };

    // ---------- Orderdesk ----------
    b.box(-6.55, 0, 2.6, 0.6, 1.0, 3.6, C.walnut, 0.06).box(-6.55, 1.0, 2.6, 0.78, 0.06, 3.8, C.paper, 0.025); b.box(-6.22, 0.3, 2.6, 0.03, 0.4, 3.1, C.mustard, 0.01); block(-6.55, 2.6, 0.8, 3.9);
    for (let i = 0; i < 4; i++) b.box(-6.62, 1.06, 1.35 + i * 0.32, 0.3, 0.05 + (i % 3) * 0.025, 0.24, [C.white, C.sand, C.white, C.mustard][i], 0.008);
    b.cyl(-6.4, 1.06, 2.95, 0.07, 0.02, C.mustard).ball(-6.4, 1.08, 2.95, 0.06, C.mustard, 0.8); monitor(b, -6.75, 1.28, 3.75, -Math.PI / 2 - 0.25, 0.62, 0.38, 'emil');
    b.box(-6.55, 2.5, 2.6, 0.06, 0.5, 2.5, C.tomato, 0.03).cyl(-6.55, 1.05, 1.45, 0.02, 1.46, C.dark).cyl(-6.55, 1.05, 3.75, 0.02, 1.46, C.dark);
    { const k = canvasTexture(512, 104); k.x.fillStyle = C.tomato; k.x.fillRect(0, 0, 512, 104); letter(k.x, 'Orderdesk', 256, 78, 78, '#fff', 'center'); for (const s of [1, -1]) { const m = new T.Mesh(new T.PlaneGeometry(2.36, 0.46), new T.MeshLambertMaterial({ map: k.t })); m.position.set(-6.55 + s * 0.034, 2.75, 2.6); m.rotation.y = s * Math.PI / 2; scene.add(m); } }
    S.spots.emil = { x: -7.35, z: 2.6, ry: Math.PI / 2 }; S.spots.order = [2.3, 3.0, 1.6, 3.7, 0.9].map(z => ({ x: -5.75, z, ry: -Math.PI / 2 }));

    // ---------- Kaffee-Ecke ----------
    b.box(-13.6, 0, 3.2, 0.75, 0.9, 4.4, C.petrol, 0.04).box(-13.6, 0.9, 3.2, 0.82, 0.06, 4.5, C.oak, 0.02); block(-13.6, 3.2, 0.9, 4.5);
    b.box(-13.65, 0.96, 2.3, 0.5, 0.5, 0.75, C.tomato, 0.07).box(-13.4, 1.12, 2.3, 0.14, 0.06, 0.6, C.steel, 0.02).cyl(-13.38, 0.98, 2.12, 0.04, 0.07, C.white).cyl(-13.38, 0.98, 2.48, 0.04, 0.07, C.white).cyl(-13.65, 1.46, 2.1, 0.07, 0.12, C.white).cyl(-13.65, 1.46, 2.32, 0.07, 0.12, C.white);
    b.cyl(-13.6, 0.96, 3.3, 0.09, 0.26, C.dark, 0.12).box(-13.6, 0.96, 4.2, 0.4, 0.04, 0.5, C.white, 0.02).ball(-13.6, 1.05, 4.1, 0.08, C.tomato).ball(-13.5, 1.05, 4.3, 0.08, C.mustard).ball(-13.7, 1.04, 4.32, 0.07, C.leaf).box(-13.62, 0, 0.75, 0.72, 1.75, 0.7, C.white, 0.06).box(-13.25, 1.0, 0.5, 0.03, 0.4, 0.05, C.steel, 0.01); block(-13.62, 0.75, 0.8, 0.8);
    const bar = (x, z) => { b.cyl(x, 0, z, 0.28, 0.03, C.dark).cyl(x, 0.03, z, 0.035, 0.98, C.dark).cyl(x, 1.0, z, 0.42, 0.045, C.paper, 0.42, 28); b.cyl(x + 0.16, 1.045, z + 0.1, 0.035, 0.07, C.tomato); block(x, z, 0.8, 0.8); };
    bar(-11.2, 1.9); bar(-9.4, 1.0);
    b.cyl(-10.9, 0.015, 8.4, 1.75, 0.02, C.petrol, 1.75, 40).cyl(-10.9, 0.03, 8.4, 1.35, 0.015, C.white, 1.35, 40).cyl(-10.9, 0.04, 8.4, 0.95, 0.015, C.tomato, 0.95, 40);
    sofa(b, -13.2, 8.4, Math.PI / 2, 2.6, C.tomato); sofa(b, -10.9, 10.35, Math.PI, 2.4, C.petrolLight); b.cyl(-10.9, 0.05, 8.4, 0.05, 0.36, C.walnut).cyl(-10.9, 0.4, 8.4, 0.5, 0.05, C.oak, 0.5, 28).box(-10.95, 0.45, 8.35, 0.28, 0.02, 0.2, C.mustard, 0.004, 0.4).cyl(-10.7, 0.45, 8.6, 0.035, 0.07, C.white);
    block(-13.2, 8.4, 1, 2.8); block(-10.9, 10.35, 2.6, 1); block(-10.9, 8.4, 0.9, 0.9); plant(b, -13.3, 10.4, 1.3, C.white, 0); block(-13.3, 10.4, 0.6, 0.6); plant(b, -13.4, 6.2, 1.05, C.petrol, 2); block(-13.4, 6.2, 0.6, 0.6); floorLamp(b, glow, -9.2, 10.4, C.mustard); block(-9.2, 10.4, 0.4, 0.4);
    for (const z of [2.2, 3.2, 4.2]) { b.cyl(-12.2, 2.35, z, 0.17, 0.2, C.tomato, 0.06); glow.cyl(-12.2, 2.34, z, 0.15, 0.015, '#ffe2a6'); }
    S.spots.coffee = [{ x: -11.2, z: 2.65, ry: Math.PI, cup: 1 }, { x: -9.4, z: 1.75, ry: Math.PI, cup: 1 }, { x: -10.5, z: 1.9, ry: -Math.PI / 2, cup: 1 }, { x: -12.9, z: 7.85, ry: Math.PI / 2, seat: 0.5, via: [-12.1, 7.6] }, { x: -12.9, z: 9.0, ry: Math.PI / 2, seat: 0.5, via: [-12.1, 9.3] }, { x: -11.4, z: 10.1, ry: Math.PI, seat: 0.5, via: [-11.5, 9.4] }, { x: -10.3, z: 10.1, ry: Math.PI, seat: 0.5, via: [-10.2, 9.4] }, { x: -8.7, z: 1.0, ry: -Math.PI / 2, cup: 1 }];
    S.spots.barista = { x: -12.95, z: 2.35, ry: -Math.PI / 2 };

    // ---------- Datenraum ----------
    S.racks = []; for (let i = 0; i < 5; i++) { const x = 8.35 + i * 0.98; b.box(x, 0, -10.55, 0.9, 2.3, 0.8, C.black, 0.03); S.racks.push(x); }
    block(10.3, -10.55, 5, 0.9); b.box(13.4, 0, -10.4, 0.8, 1.1, 0.9, C.steel, 0.04).box(13.4, 1.1, -10.4, 0.6, 0.25, 0.6, C.mustard, 0.04); block(13.4, -10.4, 0.9, 1);
    desk(b, 12.3, -7.6, -Math.PI / 2, 1.8, 0.8, C.paper, C.dark); chair(b, 13.1, -7.6, -Math.PI / 2, C.petrolLight); monitor(b, 12.15, 0.94, -7.95, Math.PI / 2 + 0.15, 0.62, 0.4, 'deniz'); monitor(b, 12.15, 0.94, -7.25, Math.PI / 2 - 0.15, 0.62, 0.4, 'deniz2'); block(12.3, -7.6, 0.9, 1.9); block(13.1, -7.6, 0.5, 0.5);
    S.spots.deniz = { x: 13.1, z: -7.6, ry: -Math.PI / 2, seat: 0.5, via: [13.2, -6.4] }; S.spots.rack = { x: 9.8, z: -9.6, ry: Math.PI };

    // ---------- Training ----------
    b.box(10.75, 0, 0.5, 0.62, 0.05, 3.1, C.white, 0.02); b.box(10.65, 0.4, 0.5, 0.42, 0.06, 3.0, C.white, 0.02).box(10.46, 0.5, 0.5, 0.05, 0.36, 3.0, C.white, 0.02); for (const z of [-0.8, 0.5, 1.8]) b.box(10.65, 0, z, 0.36, 0.4, 0.06, C.dark, 0.01);
    b.add(new T.CylinderGeometry(0.95, 0.95, 3.3, 20, 1, true, Math.PI * 1.02, Math.PI * 0.42), C.petrol, 11.2, 0.72, 0.5, Math.PI / 2, 0, 0); block(10.6, 0.5, 0.9, 3.4);
    glass.add(new T.CylinderGeometry(0.96, 0.96, 3.3, 20, 1, true, Math.PI * 0.62, Math.PI * 0.42), '#cdeeea', 11.2, 0.72, 0.5, Math.PI / 2, 0, 0);
    S.spots.bench = [-0.65, 0.05, 0.75, 1.45].map(z => ({ x: 10.72, z, ry: Math.PI / 2, seat: 0.48, via: [11.5, z] }));
    b.box(11.35, 0, 2.6, 0.3, 0.26, 0.3, C.mustard, 0.05).ball(11.4, 0.13, 3.2, 0.13, C.white).ball(11.0, 0.13, 3.35, 0.13, C.white);
    for (const x of [8.75, 10.45, 12.15]) { treadmill(b, glow, x, 8.6, Math.PI); block(x, 8.6, 0.9, 1.8); }
    S.spots.tread = [8.75, 10.45, 12.15].map(x => ({ x, z: 8.62, ry: Math.PI, lift: 0.18, via: [x, 9.95] })); S.treadScreens = [8.75, 10.45, 12.15];
    b.box(13.6, 0, 9.6, 0.5, 0.9, 1.2, C.oak, 0.04); for (let i = 0; i < 3; i++) b.cyl(13.6, 0.9 + (i % 2) * 0.12, 9.2 + i * 0.35, 0.05, 0.26, C.dark, 0.05, 10, 0, Math.PI / 2); block(13.6, 9.6, 0.6, 1.3); plant(b, 13.4, -4.7, 1.05, C.white, 1); block(13.4, -4.7, 0.5, 0.5); plant(b, 8.1, -4.8, 0.8, C.petrol, 2); block(8.1, -4.8, 0.5, 0.5);

    // ---------- Eingang ----------
    b.box(4.4, 0.01, 10.2, 2, 0.03, 1.1, C.dark, 0.01).box(4.4, 0.02, 10.2, 1.8, 0.03, 0.9, C.brick, 0.01);
    for (const x of [3.2, 5.6]) b.box(x, 0, 11.1, 0.14, 2.35, 0.2, C.walnut, 0.02); b.box(4.4, 2.3, 11.1, 2.6, 0.14, 0.26, C.walnut, 0.02);
    desk(b, -2.4, 9.2, Math.PI, 1.6, 0.75, C.paper, C.oak); chair(b, -2.4, 10.0, Math.PI, C.mustard); monitor(b, -2.55, 0.94, 9.05, 0.1, 0.62, 0.4, 'gina'); b.box(-1.85, 0.75, 9.2, 0.34, 0.07, 0.26, C.walnut, 0.01).box(-1.85, 0.76, 9.2, 0.3, 0.07, 0.22, C.white, 0.004); block(-2.4, 9.2, 1.7, 0.9); block(-2.4, 10, 0.5, 0.5);
    S.spots.gina = { x: -2.4, z: 10.0, ry: Math.PI, seat: 0.5, via: [-1.5, 10.3] };
    plant(b, 1.9, 10.2, 1.25, C.petrol, 0); block(1.9, 10.2, 0.6, 0.6); plant(b, 6.6, 10.3, 1.1, C.tomato, 2); block(6.6, 10.3, 0.6, 0.6); plant(b, -5.9, 10.3, 1.15, C.mustard, 1); block(-5.9, 10.3, 0.6, 0.6); plant(b, -6.2, -6.4, 1.1, C.white, 0); block(-6.2, -6.4, 0.6, 0.6); plant(b, 6.8, -6.5, 1.1, C.tomato, 1); block(6.8, -6.5, 0.6, 0.6);
    b.box(0.3, 0.4, 10.4, 1.7, 0.08, 0.45, C.oak, 0.03).box(-0.35, 0, 10.4, 0.08, 0.4, 0.4, C.walnut, 0.01).box(0.95, 0, 10.4, 0.08, 0.4, 0.4, C.walnut, 0.01); block(0.3, 10.4, 1.8, 0.6);

    // ---------- draußen ----------
    tree(b, -15.3, 12.4, 1.1); tree(b, 15.2, -11.6, 1.15); tree(b, 15.3, 12.3, 0.95); tree(b, 15.4, 3.5, 0.8);
    { const k = canvasTexture(768, 150); k.x.fillStyle = C.petrolDark; k.x.fillRect(0, 0, 768, 150); letter(k.x, 'Quant-Büro', 384, 112, 122, '#fff', 'center'); b.box(0, -0.3, 13.2, 4.9, 1.05, 0.22, C.petrolDark, 0.04); const m = new T.Mesh(new T.PlaneGeometry(4.6, 0.9), new T.MeshLambertMaterial({ map: k.t })); m.position.set(0, 0.24, 13.32); scene.add(m); }
    b.box(8.6, -0.02, 12.6, 2.2, 0.06, 0.5, C.oak, 0.02).box(7.8, -0.32, 12.6, 0.1, 0.34, 0.4, C.dark, 0.01).box(9.4, -0.32, 12.6, 0.1, 0.34, 0.4, C.dark, 0.01);

    S.lampMat = new T.MeshBasicMaterial({ vertexColors: true });
    scene.add(b.mesh(matte), glow.mesh(S.lampMat, false, false));
    { const g = glass.mesh(new T.MeshLambertMaterial({ vertexColors: true, transparent: true, opacity: 0.2, side: T.DoubleSide, depthWrite: false }), false, false); g.renderOrder = 5; scene.add(g); }

    // ---------- Licht ----------
    const sky = new T.HemisphereLight('#fff6e4', '#b98d63', 1), sun = new T.DirectionalLight('#fff', 2);
    sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.03; sun.shadow.radius = 4;
    Object.assign(sun.shadow.camera, { left: -20, right: 20, top: 18, bottom: -18, near: 5, far: 80 }); scene.add(sky, sun, sun.target);
    const lamps = [[-3, 3.4, -3.5], [3.7, 3.4, 0], [-3, 3.4, 4], [-11, 2.8, -7.5], [-11, 2.8, 4], [10.7, 3.2, 1.5]].map(([x, y, z]) => { const l = new T.PointLight('#ffca7a', 0, 13, 1.4); l.position.set(x, y, z); scene.add(l); return l; });
    const col = s => new T.Color(s), keys = [                                       // Stunde, Hintergrund, Sonne, Stärke, Himmel, Boden, Stärke, Lampen
      [0, '#0e2f33', '#7ea3c9', 0.55, '#5d8296', '#22383a', 1.05, 1], [5, '#0e2f33', '#7ea3c9', 0.55, '#5d8296', '#22383a', 1.05, 1], [6.7, '#d9785a', '#ffb98a', 1.5, '#e8c2ae', '#6e4c40', 1.3, 0.5],
      [8.5, '#efb53c', '#fff0d6', 2.5, '#fff8ea', '#c09468', 1.55, 0], [17.5, '#efb53c', '#fff0d6', 2.5, '#fff8ea', '#c09468', 1.55, 0], [19.8, '#de6a3c', '#ff9d5c', 1.7, '#f0bd9d', '#7a4a38', 1.3, 0.45], [21.6, '#0e2f33', '#7ea3c9', 0.55, '#5d8296', '#22383a', 1.05, 1], [24, '#0e2f33', '#7ea3c9', 0.55, '#5d8296', '#22383a', 1.05, 1],
    ].map(k => [k[0], col(k[1]), col(k[2]), k[3], col(k[4]), col(k[5]), k[6], k[7]]);
    S.setHour = hour => {
      let i = 0; while (i < keys.length - 2 && keys[i + 1][0] <= hour) i++;
      const a = keys[i], z = keys[i + 1], f = Math.min(1, Math.max(0, (hour - a[0]) / (z[0] - a[0]))), mix = (p, q) => p + (q - p) * f;
      scene.background.lerpColors(a[1], z[1], f); sun.color.lerpColors(a[2], z[2], f); sun.intensity = mix(a[3], z[3]); sky.color.lerpColors(a[4], z[4], f); sky.groundColor.lerpColors(a[5], z[5], f); sky.intensity = mix(a[6], z[6]);
      const night = mix(a[7], z[7]); S.night = night; for (const l of lamps) l.intensity = night * 14;
      S.lampMat.color.setScalar(0.75 + night * 0.6); S.windowMat.color.lerpColors(col('#e4f4ef'), col('#174046'), night);
      const day = Math.min(1, Math.max(0, (hour - 6) / 14)), ang = night > 0.6 ? 0.9 : -0.9 + day * 1.8;           // Sonne wandert von Osten nach Westen
      sun.position.set(-Math.sin(ang) * -24 * (night > 0.6 ? -1 : -1), 30, 20); sun.target.position.set(0, 0, 0);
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
