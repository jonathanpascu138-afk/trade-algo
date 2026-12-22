/* Zusammenbau: Uhr, Kamera, Klicks, Leiste, Sprechblasen und die geöffnete Akte. */
(function () {
  'use strict';
  const $ = id => document.getElementById(id), { h, el } = OfficeCharts;
  const quiet = matchMedia('(prefers-reduced-motion: reduce)').matches, hot = window.claude?.hot;
  const ROOMS = [
    { name: 'Trend', color: '#bcd1ca', ink: '#1f1e1d', who: ['trend', 'ausbruch', 'momentum', 'rotation'] }, { name: 'Gegenseite', color: '#ebdbbc', ink: '#1f1e1d', who: ['schnaeppchen', 'masse', 'wetten', 'umkehr'] },
    { name: 'Zinsen und Stimmung', color: '#b9cde3', ink: '#1f1e1d', who: ['funding', 'zins', 'wallstreet', 'ruhe'] }, { name: 'Forschung', color: '#cbcadb', ink: '#1f1e1d', who: ['ki', 'doppel', 'uhrzeit'] },
    { name: 'Belegschaft', color: '#3d3d3a', ink: '#faf9f5', who: ['henrik', 'ruth', 'emil', 'deniz', 'gina', 'sami'] },
  ];
  const PLACES = [[-13.6, 1.7, -1, 'ruth'], [-13.6, 1.2, -3.4, 'ruth'], [-6.55, 2.75, 2.6, 'emil'], [8.6, 1.3, -10.3, 'deniz'], [10.3, 1.3, -10.3, 'deniz'], [12, 1.3, -10.3, 'deniz'], [-10.6, 0.4, -8.05, 'henrik']];
  let M, S = null, sim = null, screens = null, panel;
  const state = { playing: !quiet, who: null, tab: 'now', more: false };
  let jump = true, dirty = true, follow = false, drag = null;

  // ---------- Kamera ----------
  const small = () => innerWidth <= 640, low = () => innerWidth > 640 && innerHeight <= 500, phone = () => small() || low();   // Handy hoch, Handy quer
  function stage() {                                                           // Größe der 3D-Fläche: endet an der Leiste, auf dem Handy an der Akte
    const open = state.who && !$('file').hidden, high = small() && open ? Math.round(innerHeight * 0.34) + 16 : innerHeight - $('dock').offsetHeight; if (S.w === innerWidth && S.h === high && S.dpr === dpr) return;
    canvas.style.height = $('labels').style.height = high + 'px'; $('labels').style.bottom = 'auto'; S.dpr = dpr; S.resize(innerWidth, high, dpr);
  }
  function free() {                                                            // Bereich, der nicht von Kopf und Akte verdeckt ist
    const open = state.who && !$('file').hidden; return small() ? { x0: 0, x1: S.w, y0: 62, y1: open ? S.h - 16 : S.h } : { x0: 0, x1: open ? $('file').offsetLeft : S.w, y0: open && !low() ? 70 : 56, y1: S.h };
  }
  function overview(now) {
    if (!S) return; stage(); follow = false; const r = free(), g = S.cam.goal, w = r.x1 - r.x0, hh = r.y1 - r.y0, tall = w < hh * 0.95; g.x = 0; g.z = 0.3; g.az = nearest(tall ? 0.26 : 0.36, g.az); g.el = tall ? 0.9 : w > hh * 1.7 ? 0.62 : 0.72;
    const c = S.camera.clone(), pts = [], v = new THREE.Vector3(); c.clearViewOffset(); for (const x of tall ? [-14.6, 14.6] : [-16.4, 16.4]) for (const z of tall ? [-11.5, 11.6] : [-13.4, 13.9]) pts.push([x, -0.5, z]); for (const [x, z] of [[-14.2, -11.2], [14.2, -11.2], [-14.2, 11.2]]) pts.push([x, 3.1, z]);
    let lo = 20, hi = 190, box; const fit = d => { const k = Math.cos(g.el) * d; c.position.set(g.x + Math.sin(g.az) * k, 0.8 + Math.sin(g.el) * d, g.z + Math.cos(g.az) * k); c.lookAt(g.x, 0.8, g.z); c.updateMatrixWorld(); box = [1e9, -1e9, 1e9, -1e9]; for (const q of pts) { v.set(...q).project(c); const x = v.x * S.w / 2, y = -v.y * S.h / 2; box = [Math.min(box[0], x), Math.max(box[1], x), Math.min(box[2], y), Math.max(box[3], y)]; } return box[1] - box[0] < w * (tall ? 1.04 : 0.98) && box[3] - box[2] < hh * (tall ? 0.97 : 0.995); };
    for (let i = 0; i < 22; i++) { const m = (lo + hi) / 2; fit(m) ? hi = m : lo = m; } fit(hi); g.d = hi; S.cam.shiftGoal = [S.w / 2 - (r.x0 + r.x1) / 2 + (box[0] + box[1]) / 2, S.h / 2 - (r.y0 + r.y1) / 2 + (box[2] + box[3]) / 2]; S.cam.far = hi; if (now) S.moveCamera(0, true);
  }
  const nearest = (a, b) => a + Math.round((b - a) / (2 * Math.PI)) * 2 * Math.PI;
  function focus(face) {                                                    // face: Kamera nach vorn drehen, damit man das Gesicht sieht
    if (!S) return; stage(); const r = free(), g = S.cam.goal; S.cam.shiftGoal = [S.w / 2 - (r.x0 + r.x1) / 2, S.h / 2 - (r.y0 + r.y1) / 2 - 10];
    if (state.who === 'team' && state.tab === 'orders' && S.demoBoard) { follow = false; Object.assign(g, { x: -8.3, z: -1, az: nearest(0.45, g.az), el: 0.42, d: Math.max(17, 5.4 * (S.w / (r.x1 - r.x0)) / Math.tan(0.2094) / S.camera.aspect * 0.55) }); }
    else if (state.who === 'team') { follow = false; Object.assign(g, { x: 0.3, z: -8.5, az: nearest(0.18, g.az), el: 0.4, d: Math.max(17, 9.6 * (S.w / (r.x1 - r.x0)) / Math.tan(0.2094) / S.camera.aspect * 0.55) }); }
    else if (state.who) { follow = true; const p = sim.by[state.who]; if (face && p) g.az = nearest(p.ry + 0.5, g.az); g.el = 0.62; g.d = Math.max(13, Math.min(24, (small() ? 4.7 : 6.4) * S.h / (r.y1 - r.y0) / 2 / Math.tan(0.2094))); }
  }

  // ---------- Auswahl und Akte ----------
  let sections = new Map(), shownFor = '';
  function select(key, tab) {
    const back = !key ? state.who : null; state.who = key || null; state.more = false;
    if (key && phone()) hush(); $('file').hidden = !key; document.body.classList.toggle('open', !!key); for (const b of document.querySelectorAll('.person')) b.setAttribute('aria-pressed', b.dataset.key === key);
    if (!key) { overview(); try { history.replaceState(null, '', location.pathname + location.search); } catch { /* im Rahmen gesperrt */ } const b = back && document.querySelector(`.person[data-key="${back}"]`); (b || $('account')).focus({ preventScroll: true }); dirty = true; return; }
    const tabs = panel.tabs(key); state.tab = tabs.some(t => t[0] === tab) ? tab : tabs[0][0]; const room = ROOMS.find(r => r.who.includes(key)) || { color: '#3d3d3a', ink: '#faf9f5' };
    $('file').style.setProperty('--cover', room.color); $('file').style.setProperty('--cover-ink', room.ink); $('who').textContent = panel.name(key); $('job').textContent = panel.job(key);
    const f = $('face'), x = f.getContext('2d'); x.clearRect(0, 0, 320, 320); f.hidden = !faces[key]; if (faces[key]) x.drawImage(faces[key], 0, 0); $('cover').style.paddingLeft = faces[key] ? '' : '18px';
    drawTabs(); focus(true); redraw(true); $('page').scrollTop = 0; document.querySelector(`.person[data-key="${key}"]`)?.scrollIntoView({ block: 'nearest', inline: 'center', behavior: quiet ? 'auto' : 'smooth' });
    try { history.replaceState(null, '', '#' + panel.name(key).toLowerCase()); } catch { /* im Rahmen gesperrt */ }
  }
  function drawTabs() {
    const box = $('tabs'); box.replaceChildren(...panel.tabs(state.who).map(([id, name]) => { const b = h('button', '', name); b.type = 'button'; b.id = 'tab-' + id; b.setAttribute('role', 'tab'); b.setAttribute('aria-controls', 'page'); b.setAttribute('aria-selected', id === state.tab); b.tabIndex = id === state.tab ? 0 : -1; b.onclick = () => { state.tab = id; if (state.who === 'team') focus(); state.more = false; drawTabs(); redraw(true); $('page').scrollTop = 0; $('tab-' + id).focus({ preventScroll: true }); }; return b; })); $('page').setAttribute('aria-labelledby', 'tab-' + state.tab);
  }
  $('tabs').addEventListener('keydown', e => { const d = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (!d) return; const all = [...$('tabs').children], i = all.findIndex(b => b.getAttribute('aria-selected') === 'true'); all[(i + d + all.length) % all.length].click(); e.preventDefault(); });
  function redraw(force) {
    if (!state.who) return; const where = state.who + '/' + state.tab, page = $('page'); if (where !== shownFor) { sections = new Map(); shownFor = where; }
    const sums = panel.head(state.who); $('sums').hidden = !sums; if (sums) { const key = sums.map(s => s[1]).join(); if ($('sums').dataset.key !== key) { $('sums').dataset.key = key; $('sums').replaceChildren(...sums.map(([k, v]) => { const d = h('div', '', h('dt', '', k), h('dd', '', v)); return d; })); } }
    const next = new Map(); let changed = force; for (const [id, key, build] of panel.tabs(state.who).find(t => t[0] === state.tab)[2]()) { const old = sections.get(id), k = String(key); if (old && old.key === k) { next.set(id, old); continue; } const kid = build(); next.set(id, { key: k, node: kid ? h('section', '', kid) : null }); changed = true; }
    if (!changed && next.size === sections.size) return; sections = next; const top = page.scrollTop, held = document.activeElement?.dataset?.id; page.replaceChildren(...[...next.values()].map(s => s.node).filter(Boolean)); page.scrollTop = top; if (held) page.querySelector(`[data-id="${CSS.escape(held)}"]`)?.focus({ preventScroll: true });
  }

  // ---------- Leiste ----------
  const faces = {};
  function portraits() {
    const T = THREE, cam = new T.PerspectiveCamera(24.5, 1, 0.1, 40), sc = new T.Scene(); sc.add(new T.HemisphereLight('#fffcf6', '#cdb89e', 1.9)); const sun = new T.DirectionalLight('#fff6ea', 2.2); sun.position.set(-3, 6, 7); sc.add(sun);
    S.renderer.setPixelRatio(1); S.renderer.setSize(320, 320, false); S.renderer.shadowMap.autoUpdate = false;
    for (const p of sim.people) { const room = ROOMS.find(r => r.who.includes(p.key)); sc.background = new T.Color(room.color); const old = [p.x, p.y, p.z, p.ry, p.pose]; p.x = p.y = p.z = 0; p.ry = 0.12; p.pose = 'stand'; p.update(1, 0, true); sc.add(p.mesh); cam.position.set(0.9, 1.35, 4.1); cam.lookAt(0, 0.7, 0); S.renderer.render(sc, cam); const c = document.createElement('canvas'); c.width = c.height = 320; c.getContext('2d').drawImage(S.renderer.domElement, 0, 0, 320, 320); faces[p.key] = c; [p.x, p.y, p.z, p.ry, p.pose] = old; S.scene.add(p.mesh); }
    S.renderer.shadowMap.autoUpdate = true; S.w = 0;
  }
  function drawStaff() {
    for (const r of ROOMS) { const row = h('div'); for (const key of r.who) { const c = h('canvas'); c.width = c.height = 84; if (faces[key]) c.getContext('2d').drawImage(faces[key], 0, 0, 84, 84); else c.style.background = r.color; const b = h('button', 'person', c, h('b', '', panel.name(key)), h('span', '', M.byKey[key] ? `${M.bets(M.byKey[key]).length} ${M.bets(M.byKey[key]).length === 1 ? 'Wette' : 'Wetten'}` : '')); b.type = 'button'; b.dataset.key = key; b.classList.toggle('off', M.byKey[key] ? !M.byKey[key].active || M.byKey[key].pair : false); b.setAttribute('aria-pressed', false); b.title = panel.job(key); b.onclick = () => state.who === key ? select(null) : select(key); row.append(b); } $('staff').append(h('section', '', h('h2', '', r.name), row)); }
  }
  const ICON = { play: 'M8 5.500v13l10.500-6.500z', pause: 'M8 5.500v13M16 5.500v13' };
  function drawPlay() { const s = el('svg', { viewBox: '0 0 24 24' }, el('path', { d: ICON[state.playing ? 'pause' : 'play'].replace(/\.500/g, '.5'), 'stroke-width': state.playing ? 4 : 1.5 })); $('play').replaceChildren(s); $('play').setAttribute('aria-label', state.playing ? 'Pause' : 'Abspielen'); }
  function play(on) { state.playing = on; drawPlay(); }
  let bannerTime = 0;
  function banner(title, text, sec = 6) { $('banner').replaceChildren(h('b', '', title), h('span', '', text)); $('banner').hidden = false; bannerTime = sec; }
  function hush() { $('banner').hidden = true; bannerTime = 0; }

  // ---------- Namen und Sprechblasen ----------
  const says = [], tags = new Map();
  function say(p, title, reason) {
    const max = phone() ? 2 : 4, mine = p.key === state.who; const old = says.findIndex(s => s.p === p); if (old >= 0) says.splice(old, 1)[0].node.remove(); if (says.length >= max) { if (!mine) return; says.shift().node.remove(); }
    const node = h('div', 'say', h('b', '', title), reason ? h('span', '', reason) : null); $('labels').append(node); says.push({ p, node, left: 5.5, w: node.offsetWidth, h: node.offsetHeight });
  }
  let v3; const spot = (x, y, z) => { v3 ||= new THREE.Vector3(); v3.set(x, y, z).project(S.camera); return [(v3.x + 1) * S.w / 2, (1 - v3.y) * S.h / 2, v3.z]; };
  function labels(dt) {
    const near = S.cam.d < 27 && !small(), want = new Set(); for (const p of sim.people) if (p === hovered || p.key === state.who || near) want.add(p);
    for (const [p, t] of tags) if (!want.has(p)) { t.remove(); tags.delete(p); }
    const boxes = []; for (const s of says) s.left -= dt; for (let i = says.length - 1; i >= 0; i--) if (says[i].left <= 0) says.splice(i, 1)[0].node.remove();
    const r = free(), seen = (node, x) => { const on = x > r.x0 && x < r.x1; node.style.visibility = on ? '' : 'hidden'; return on; };      // nichts schaut hinter der Akte hervor
    const area = e => [e.offsetLeft, e.offsetTop, e.offsetWidth, e.offsetHeight], cover = says.length || want.size ? ['view', 'head', 'banner'].map(id => area($(id))) : [], hit = (a, b) => a[0] < b[0] + b[2] && a[0] + a[2] > b[0] && a[1] < b[1] + b[3] && a[1] + a[3] > b[1];
    for (const s of says) {                                                     // die Spitze zeigt immer auf die Figur, auch wenn die Blase am Rand oder an den Knöpfen ausweicht
      const [ax, ay] = spot(s.p.x, s.p.head + 0.12, s.p.z), side = cover[0]; if (!seen(s.node, ax)) continue; let q;
      const place = left => { q = [Math.max(left, Math.min(r.x1 - s.w - 6, ax - s.w / 2)), ay - s.h - 9, s.w, s.h]; for (let b, n = 0; n < 6 && (b = boxes.find(b => hit(b, q))); n++) q[1] = b[1] - s.h - 12; };
      place(r.x0 + 6); if (hit(side, q)) place(side[0] + side[2] + 6); const tip = Math.round(Math.max(14, Math.min(s.w - 14, ax - q[0])));
      if (q[1] < 4 || Math.abs(ax - q[0] - tip) > 24 || cover.some(b => hit(b, q))) { s.node.style.visibility = 'hidden'; continue; }
      boxes.push(q); s.node.style.transform = `translate(${q[0].toFixed(1)}px,${q[1].toFixed(1)}px)`; if (s.tip !== tip) s.node.style.setProperty('--tip', (s.tip = tip) + 'px');
    }
    const first = p => p.key === state.who ? 2 : p === hovered ? 1 : 0;      // Schilder überdecken sich nicht: die ausgewählte Figur hat Vorrang
    for (const p of [...want].sort((a, b) => first(b) - first(a))) { let t = tags.get(p); if (!t) { t = h('div', 'tag', panel.name(p.key)); $('labels').append(t); tags.set(p, t); } const plate = !p.path && p.spot?.tag, [x, y, z] = plate ? spot(...plate) : spot(p.x, -0.05, p.z);      // sitzt die Figur, steht das Schild auf ihrem Tisch
      if (!seen(t, x)) continue; 
      const w = t.w ||= t.offsetWidth, q = [Math.max(r.x0 + 4, Math.min(r.x1 - w - 4, x - w / 2)), plate ? y - 12 : y + 8, w, 24]; if (z >= 1 || q[1] < 0 || q[1] + 24 > S.h || cover.some(b => hit(b, q))) { t.style.visibility = 'hidden'; continue; } cover.push(q); t.style.transform = `translate(${q[0].toFixed(1)}px,${q[1].toFixed(1)}px)`; }
  }

  // ---------- Zeigen und Klicken ----------
  let hovered = null; const canvas = $('world'), fingers = new Map();
  function pick(x, y, reach) {
    const c = new THREE.Vector2(x / S.w * 2 - 1, 1 - y / S.h * 2), ray = pick.ray ||= new THREE.Raycaster(); ray.setFromCamera(c, S.camera); if (S.demoBoard && ray.intersectObject(S.demoBoard, true).length) return 'demo';
    let best = null, d = reach; for (const p of sim.people) { const a = spot(p.x, p.y + 0.1, p.z), b = spot(p.x, p.head ?? 2, p.z), len = (b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2 || 1, t = Math.max(0, Math.min(1, ((x - a[0]) * (b[0] - a[0]) + (y - a[1]) * (b[1] - a[1])) / len)), q = Math.hypot(x - a[0] - t * (b[0] - a[0]), y - a[1] - t * (b[1] - a[1])) - Math.sqrt(len) * 0.45; if (q < d) { d = q; best = p; } } if (best) return best.key;
    if (ray.intersectObject(S.wallMesh).length) return 'team';
    let near = null, m = 1; for (const [px, py, pz, key] of PLACES) { const a = spot(px, py, pz), b = spot(px, py + 0.8, pz), q = Math.hypot(x - a[0], y - a[1]) / Math.max(14, Math.abs(a[1] - b[1])); if (q < m) { m = q; near = key; } } return near;
  }
  const at = e => { const r = canvas.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
  function hookInput() {
    canvas.addEventListener('contextmenu', e => e.preventDefault());
    canvas.addEventListener('pointerdown', e => { canvas.setPointerCapture(e.pointerId); fingers.set(e.pointerId, at(e)); drag = fingers.size === 1 ? { x: at(e)[0], y: at(e)[1], moved: 0, turn: e.button === 2 || e.shiftKey, t: performance.now(), touch: e.pointerType === 'touch' } : { pinch: true, moved: 99 }; });
    canvas.addEventListener('pointermove', e => {
      const [x, y] = at(e), g = S.cam.goal; if (!fingers.has(e.pointerId)) { const k = e.pointerType === 'mouse' ? pick(x, y, 7) : null; hovered = k && sim.by[k] || null; canvas.classList.toggle('point', !!k); return; }
      const [ox, oy] = fingers.get(e.pointerId);
      if (fingers.size === 2) { const other = [...fingers].find(([id]) => id !== e.pointerId)[1], a = Math.hypot(ox - other[0], oy - other[1]), b = Math.hypot(x - other[0], y - other[1]), t = Math.atan2(y - other[1], x - other[0]) - Math.atan2(oy - other[1], ox - other[0]); g.d = Math.max(9, Math.min(S.cam.far * 1.15, g.d * a / Math.max(b, 1))); if (Math.abs(t) < 1) g.az += t; follow = false; }
      else if (drag && !drag.pinch) { drag.moved += Math.hypot(x - ox, y - oy); if (drag.moved > (drag.touch ? 9 : 5)) { canvas.classList.add('grab'); follow = false; if (drag.turn) { g.az -= (x - ox) * 0.007; g.el = Math.max(0.28, Math.min(1.35, g.el + (y - oy) * 0.005)); } else { const u = 2 * g.d * Math.tan(0.2094) / S.h, dx = (x - ox) * u, dy = (y - oy) * u / Math.max(0.35, Math.sin(g.el)); g.x = Math.max(-15, Math.min(15, g.x - Math.cos(g.az) * dx - Math.sin(g.az) * dy)); g.z = Math.max(-13, Math.min(13, g.z + Math.sin(g.az) * dx - Math.cos(g.az) * dy)); S.cam.x += (g.x - S.cam.x) * 0.6; S.cam.z += (g.z - S.cam.z) * 0.6; } } }
      fingers.set(e.pointerId, [x, y]);
    });
    const up = e => { fingers.delete(e.pointerId); canvas.classList.remove('grab'); if (e.type === 'pointerup' && drag && !drag.pinch && drag.moved <= (drag.touch ? 9 : 5) && performance.now() - drag.t < 700) { const k = pick(...at(e), drag.touch ? 20 : 8); if (k === 'demo') select('team', 'orders'); else if (k) select(k); else if (state.who && !small()) select(null); } if (!fingers.size) drag = null; };
    canvas.addEventListener('pointerup', up); canvas.addEventListener('pointercancel', up); canvas.addEventListener('pointerleave', () => { hovered = null; });
    canvas.addEventListener('wheel', e => { e.preventDefault(); S.cam.goal.d = Math.max(9, Math.min(S.cam.far * 1.15, S.cam.goal.d * Math.exp(Math.sign(e.deltaY) * Math.min(0.22, Math.abs(e.deltaY) * 0.0016)))); }, { passive: false });
    canvas.addEventListener('keydown', e => { const g = S.cam.goal, k = { ArrowLeft: () => g.az -= 0.2, ArrowRight: () => g.az += 0.2, ArrowUp: () => g.el = Math.min(1.35, g.el + 0.1), ArrowDown: () => g.el = Math.max(0.28, g.el - 0.1), '+': () => g.d = Math.max(9, g.d * 0.85), '-': () => g.d = Math.min(S.cam.far * 1.15, g.d / 0.85) }[e.key]; if (k) { k(); e.preventDefault(); } });
    $('home').onclick = () => state.who ? select(null) : overview(); $('turn').onclick = () => { S.cam.goal.az += Math.PI / 4; }; $('near').onclick = () => { S.cam.goal.d = Math.max(9, S.cam.goal.d * 0.75); }; $('far').onclick = () => { S.cam.goal.d = Math.min(S.cam.far * 1.15, S.cam.goal.d / 0.75); };
  }
  let pressing = false, release;                                                        // solange ein Finger auf der Akte liegt, wird sie nicht neu aufgebaut, sonst ginge der Klick verloren
  function hookPage() {
    $('page').addEventListener('pointerdown', () => { clearTimeout(release); pressing = true; }); for (const t of ['pointerup', 'pointercancel']) addEventListener(t, () => { clearTimeout(release); release = setTimeout(() => { pressing = false; }, 80); });
    $('close').onclick = () => select(null); $('account').onclick = () => state.who === 'team' ? select(null) : select('team'); $('play').onclick = () => play(!state.playing);
    document.addEventListener('keydown', e => { if (e.key === 'Escape' && state.who) select(null); if (e.key === ' ' && !e.target.closest('button, a, input')) { play(!state.playing); e.preventDefault(); } });
    addEventListener('resize', size);
  }

  // ---------- Takt ----------
  let dpr = Math.min(devicePixelRatio || 1, 2), slow = 0, last = 0, tick = 0;
  function size() { document.documentElement.style.setProperty('--dock', $('dock').offsetHeight + 'px'); if (S) state.who ? focus() : overview(true); }
  function header() {
    const d = M.demo; $('clock').replaceChildren(h('b', '', M.time()), ' ' + (phone() ? M.short() : M.long())); if (d) { $('gain').textContent = M.cash(d.profit, true); $('gain').className = M.tone(d.profit); $('stand').textContent = `Demo-Konto, Stand ${M.time(new Date(d.at))}`; } $('equity').textContent = d ? M.cash(d.balance) : 'nicht erreichbar';
  }
  function frame(ts) {
    requestAnimationFrame(frame); const raw = (ts - last) / 1000 || 0.016, dt = Math.min(0.1, raw); last = ts;
    if (state.playing) dirty = true;
    if (S) {
      if (state.playing || jump) sim.step(state.playing ? dt : 0.016, jump, quiet || (jump && !state.playing));
      if (follow && state.who && sim.by[state.who]) { const p = sim.by[state.who]; S.cam.goal.x = p.x; S.cam.goal.z = p.z; }
      S.setHour(M.hour()); S.moveCamera(dt, quiet); screens.update(dt, jump); sim.mark(sim.ring, sim.by[state.who]); sim.mark(sim.hover, hovered && hovered.key !== state.who ? hovered : null); S.renderer.render(S.scene, S.camera); labels(state.playing ? dt : 0);
      if (state.playing && raw < 0.5) { slow = slow * 0.96 + raw * 0.04; if (slow > 0.034 && dpr > 1 && ts > 6000) { dpr = Math.max(1, dpr - 0.35); slow = 0.02; stage(); } }
    }
    if (bannerTime > 0 && (bannerTime -= dt) <= 0) hush();
    tick += dt; if (jump || tick > 20 || (dirty && tick > 0.25)) { tick = 0; dirty = pressing; header(); if (!pressing) redraw(); } jump = false;
  }

  async function start(saved = {}) {
    let D; try { D = await window.OFFICE; } catch (e) { $('load').textContent = 'Die Daten ließen sich nicht laden. Prüfe die Verbindung und lade die Seite neu.'; return; }
    await Promise.race([Promise.all(['600 40px "Source Serif 4"', '700 32px "JetBrains Mono"', '800 32px "JetBrains Mono"', '400 16px "Hanken Grotesk"'].map(f => document.fonts.load(f))), new Promise(r => setTimeout(r, 1500))]).catch(() => {});
    M = OfficeModel.load(D); Object.assign(state, saved); window.OFFICE_MODEL = M;
    try { S = OfficeScene(canvas); } catch (e) { S = null; }
    const calls = {
      order: (p, o) => say(p, panel.verb(o), `Order vom ${M.stamp(o.at)} Uhr`),
    };
    if (S) { sim = new OfficeSim.Sim(S, M, calls); screens = OfficeScreens(S, M, sim); for (const [k, d] of [...Object.entries(S.spots.desk), ['ruth', S.spots.ruth], ['deniz', S.spots.deniz], ['gina', S.spots.gina]]) PLACES.push([d.x, 0.35, d.z + 1.2, k]); }      // ein leerer Tisch öffnet die Akte seiner Figur
    panel = OfficePanel(M, { state, select, redraw: () => redraw(true), status: k => sim ? sim.by[k]?.text || '' : '' });
    if (S) portraits(); else { document.body.classList.add('flat'); banner('Kein 3D möglich', 'Dieser Browser zeigt keine 3D-Grafik. Alle Akten funktionieren trotzdem.', 12); }
    for (const id of ['head', 'dock', 'view']) $(id).hidden = false; if (!S) $('view').hidden = true; drawStaff(); hookPage(); if (S) hookInput(); drawPlay(); size();
    if (S) { sim.step(0.016, true, true); screens.update(0, true); overview(true); }
    const wanted = () => [...ROOMS.flatMap(r => r.who), 'team'].find(k => '#' + panel.name(k).toLowerCase() === location.hash); if (wanted() || saved.who) select(wanted() || saved.who, saved.tab);
    addEventListener('hashchange', () => { const k = wanted(); if ((k || null) !== state.who) select(k); });
    $('boot').remove(); header(); if (S && !saved.tab && M.demo) { const n = M.positions.length; banner(`Demo-Konto: ${M.cash(M.demo.balance)}`, `${n} ${n === 1 ? 'offene Position' : 'offene Positionen'}, gerade ${M.cash(M.demo.profit, true)}. Alle vier Stunden passt das Team sie an.`, 10); } requestAnimationFrame(frame); window.OFFICE_READY = true;
  }
  hot?.snapshot?.(() => ({ playing: state.playing, who: state.who, tab: state.tab }));
  hot?.ready ? hot.ready(start) : start(hot?.data ?? {});
  window.OfficeApp = { state, select, play, get sim() { return sim; }, get scene() { return S; } };
})();
