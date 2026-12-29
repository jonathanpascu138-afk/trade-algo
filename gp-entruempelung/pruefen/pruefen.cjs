// Prüft die Website gegen die Regeln aus konzept.md.
// Aufruf:  node pruefen.cjs            Entwurf prüfen, Platzhalter sind erlaubt
//          node pruefen.cjs --online   vor dem Livegang, Platzhalter sind verboten
const fs = require('fs');
const http = require('http');
const path = require('path');
const { chromium } = require('playwright');

const WURZEL = path.resolve(__dirname, '..', 'website');
const ONLINE = process.argv.includes('--online');
const SEITEN = ['index.html', 'impressum.html', 'datenschutz.html'];
const BREITEN = [320, 360, 390, 720, 1024, 1440, 1920];
const ERSTER_BILDSCHIRM = [[360, 640], [390, 844], [844, 390], [1440, 900]];

// Nicht vom Inhaber bestätigt. Darf auf keiner Seite stehen.
const NICHT_BESTAETIGT = [
  /festpreis/i, /feste[rnm]? preis/i, /haftpflicht/i, /\bversichert\b/i,
  /entsorgungsnachweis/i, /\bakten/i, /\bankauf/i, /kostenlos|kostenfrei|gratis/i,
  /besenrein/i, /zertifi/i, /bewertung/i, /referenz/i, /\bseit (19|20)\d\d\b/i,
];
const PLATZHALTER = [/02921\s*\/?\s*00/, /\[[^\]]+\]/, /tel:\+?0*(49)?0*2921000000/, /folgt\b/i];

const TYPEN = { '.html': 'text/html; charset=utf-8', '.css': 'text/css', '.svg': 'image/svg+xml',
  '.webp': 'image/webp', '.jpg': 'image/jpeg', '.png': 'image/png', '.woff2': 'font/woff2' };

let fehler = 0;
const melde = (gut, was, mehr = '') => {
  if (!gut) fehler++;
  console.log(`${gut ? 'ok     ' : 'FEHLER '} ${was}${mehr ? '  →  ' + mehr : ''}`);
};

(async () => {
  if (!fs.existsSync(path.join(WURZEL, 'index.html'))) {
    melde(false, 'website/index.html ist da');
    process.exit(1);
  }

  const server = http.createServer((req, res) => {
    const datei = path.join(WURZEL, decodeURIComponent(new URL(req.url, 'http://x').pathname).replace(/\/$/, '/index.html'));
    if (!datei.startsWith(WURZEL) || !fs.existsSync(datei)) { res.writeHead(404); return res.end(); }
    res.writeHead(200, { 'content-type': TYPEN[path.extname(datei)] || 'application/octet-stream' });
    fs.createReadStream(datei).pipe(res);
  });
  await new Promise(r => server.listen(0, '127.0.0.1', r));
  const basis = `http://127.0.0.1:${server.address().port}/`;

  // Erst messen, wenn sich auf der Seite nichts mehr bewegt.
  const ruhe = async s => {
    for (let i = 0; i < 60; i++) {
      await s.waitForTimeout(100);
      if (!await s.evaluate(() => document.getAnimations().some(a => a.playState !== 'finished'))) return;
    }
  };

  const browser = await chromium.launch();
  const seite = await browser.newPage();
  const fremd = new Set(), kaputt = new Set();
  seite.on('request', r => { if (!r.url().startsWith(basis) && !r.url().startsWith('data:')) fremd.add(r.url()); });
  seite.on('response', r => { if (r.status() >= 400) kaputt.add(r.url().replace(basis, '')); });

  for (const name of SEITEN) {
    console.log(`\n${name}`);
    const antwort = await seite.goto(basis + name);
    if (!antwort.ok()) { melde(false, 'Seite ist da'); continue; }

    const zuBreit = [];
    for (const breite of BREITEN) {
      await seite.setViewportSize({ width: breite, height: 900 });
      const ueber = await seite.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
      if (ueber > 0) zuBreit.push(`${breite} px: ${ueber} px zu viel`);
    }
    melde(!zuBreit.length, 'kein seitliches Scrollen von 320 bis 1920 px', zuBreit.join(', '));

    // Wer schlecht sieht, stellt im Browser die Schrift auf 200 %.
    const gross = [];
    for (const breite of [320, 390, 768, 1280]) {
      const lupe = await browser.newPage({ viewport: { width: breite, height: 900 } });
      const cdp = await lupe.context().newCDPSession(lupe);
      await cdp.send('Page.setFontSizes', { fontSizes: { standard: 32, fixed: 26 } });
      await lupe.goto(basis + name);
      const [ueber, grund] = await lupe.evaluate(() => [document.documentElement.scrollWidth - document.documentElement.clientWidth, getComputedStyle(document.documentElement).fontSize]);
      if (ueber > 0 || grund !== '32px') gross.push(`${breite} px: ${ueber} px zu viel bei ${grund}`);
      await lupe.close();
    }
    melde(!gross.length, 'auch mit doppelt so großer Schrift nicht', gross.join(', '));

    await seite.setViewportSize({ width: 320, height: 640 });   // dort ist die Schrift am kleinsten
    const d = await seite.evaluate(() => ({
      sprache: document.documentElement.lang,
      titel: document.title,
      h1: [...document.querySelectorAll('h1')].map(e => e.textContent.trim()),
      stufen: [...document.querySelectorAll('h1,h2,h3,h4')].map(e => +e.tagName[1]),
      text: document.body.innerText,
      bilder: [...document.images].filter(b => !b.hasAttribute('alt') || !b.getAttribute('width') || !b.getAttribute('height')).map(b => b.src),
      bedienung: [...document.querySelectorAll('form,button,input,select,textarea,details,iframe')].map(e => e.tagName.toLowerCase()),
      skripte: [...document.querySelectorAll('script:not([type="application/ld+json"])')].map(e => e.getAttribute('src') || 'eingebaut'),
      links: [...document.querySelectorAll('a')].map(a => a.getAttribute('href')),
      kleinsteSchrift: Math.min(...[...document.querySelectorAll('body *')]
        .filter(e => [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()) && e.offsetParent)
        .map(e => parseFloat(getComputedStyle(e).fontSize))),
    }));
    melde(d.sprache === 'de' && d.titel.includes('GP/Entrümpelung'), 'Sprache Deutsch, Firmenname im Titel', d.titel);
    melde(d.h1.length === 1, 'genau eine Hauptüberschrift', d.h1.join(' | '));
    melde(d.stufen.every((s, i) => !i || s - d.stufen[i - 1] <= 1), 'Überschriften überspringen keine Stufe');
    melde(!d.bilder.length, 'Bilder haben Alternativtext und Maße', d.bilder.join(', '));
    melde(!d.bedienung.length, 'nichts zum Antippen oder Ziehen außer Links', d.bedienung.join(', '));
    melde(d.skripte.join() === (name === 'index.html' ? 'eingebaut' : ''), 'kein Skript außer dem Einblenden auf der Startseite', d.skripte.join(', '));
    melde(d.kleinsteSchrift >= 16, 'keine Schrift unter 16 px', `${d.kleinsteSchrift} px`);

    const quelle = fs.readFileSync(path.join(WURZEL, name), 'utf8');
    const verboten = NICHT_BESTAETIGT.filter(m => m.test(quelle)).map(String);
    melde(!verboten.length, 'keine unbestätigten Zusagen', verboten.join(' '));
    melde(!/entr[uü]pl/i.test(quelle), 'Firmenname ohne Tippfehler');

    const tot = d.links.filter(h => {
      if (!h) return true;
      if (/^(tel:|mailto:|https:\/\/)/.test(h)) return false;
      const [datei, anker] = h.split('#');
      const ziel = path.join(WURZEL, datei || name);
      if (!fs.existsSync(ziel)) return true;
      return anker ? !new RegExp(`id="${anker}"`).test(fs.readFileSync(ziel, 'utf8')) : false;
    });
    melde(!tot.length, 'alle Links haben ein Ziel', tot.join(', '));

    const offen = PLATZHALTER.flatMap(m => d.text.match(new RegExp(m, 'g' + m.flags.replace('g', ''))) || []);
    if (ONLINE) melde(!offen.length, 'keine Platzhalter mehr', [...new Set(offen)].join(' '));
    else if (offen.length) console.log(`offen   Platzhalter: ${[...new Set(offen)].join(' ')}`);

    if (name !== 'index.html') continue;
    melde(['Büros', 'Lager', 'Läden', 'Wohnungen'].every(w => d.h1[0]?.includes(w)) && !/abend|wochenende/i.test(d.h1[0]),
      'die Seite beginnt mit allem, was geräumt wird');
    const daneben = [];
    for (const [width, height] of ERSTER_BILDSCHIRM) {
      await seite.setViewportSize({ width, height });
      await seite.evaluate(() => scrollTo(0, 0));
      await ruhe(seite);
      const da = await seite.evaluate(() => [...document.querySelectorAll('main a[href^="tel:"]')].some(a => {
        const k = a.getBoundingClientRect(); return k.height >= 44 && k.top >= 0 && k.bottom <= innerHeight; }));
      if (!da) daneben.push(`${width} × ${height}`);
    }
    melde(!daneben.length, 'Anrufen steht im ersten Bildschirm', daneben.join(', '));

    // Am Handy muss beim Lesen immer eine Nummer zum Antippen da sein. Oben reicht der Knopf, und der Fuß bleibt frei.
    const nummer = [];
    for (const [width, height] of [[360, 560], [390, 664], [430, 740], [639, 900]]) {
      const probe = await browser.newPage({ viewport: { width, height }, reducedMotion: 'reduce' });
      await probe.goto(basis + name);
      const [luecke, oben, fuss] = await probe.evaluate(() => {
        const frei = a => {
          const k = a.getBoundingClientRect();
          return a.contains(document.elementFromPoint(k.left + k.width / 2, k.top + k.height / 2));
        };
        const anrufe = [...document.querySelectorAll('a[href^="tel:"]')], ende = document.documentElement.scrollHeight - innerHeight;
        const oben = anrufe.filter(frei).length;
        let luecke = 0;
        for (let y = 0, folge = 0; y <= ende; y += 20) {
          scrollTo({ top: y, behavior: 'instant' });
          folge = anrufe.some(frei) ? 0 : folge + 20;
          luecke = Math.max(luecke, folge);
        }
        scrollTo({ top: ende, behavior: 'instant' });
        return [luecke, oben, [...document.querySelectorAll('footer a')].every(frei)];
      });
      if (luecke > 200) nummer.push(`${width} × ${height}: ${luecke} px ohne Nummer`);
      if (oben !== 1) nummer.push(`${width} × ${height}: oben ${oben} Nummern statt einer`);
      if (!fuss) nummer.push(`${width} × ${height}: Impressum oder Datenschutz verdeckt`);
      await probe.close();
    }
    melde(!nummer.length, 'am Handy ist beim Scrollen immer eine Nummer da', nummer.join(', '));

    // Die Abschnitte blenden sich beim Scrollen ein. Danach muss jeder Text zu sehen sein, ohne Skript sofort.
    const verdeckt = [];
    for (const [wie, einstellung] of [['nach dem Scrollen', {}], ['ohne Skript', { javaScriptEnabled: false }], ['ohne Bewegung', { reducedMotion: 'reduce' }]]) {
      const probe = await browser.newPage({ viewport: { width: 390, height: 844 }, ...einstellung });
      await probe.goto(basis + name);
      const hoehe = await probe.evaluate(() => document.documentElement.scrollHeight);
      for (let y = 0; wie === 'nach dem Scrollen' && y < hoehe; y += 500) {
        await probe.evaluate(oben => scrollTo({ top: oben, behavior: 'instant' }), y);
        await probe.waitForTimeout(60);
      }
      await ruhe(probe);
      const weg = await probe.evaluate(() => [...document.querySelectorAll('body *')]
        .filter(e => [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()) && e.offsetParent && !e.closest('.sprung, .strich'))
        .filter(e => { for (let k = e; k; k = k.parentElement) { const s = getComputedStyle(k); if (+s.opacity < 1 || s.clipPath !== 'none') return true; } return false; })
        .map(e => e.textContent.trim().slice(0, 30)));
      if (weg.length) verdeckt.push(`${wie}: ${weg.join(' | ')}`);
      await probe.close();
    }
    melde(!verdeckt.length, 'kein Text bleibt unsichtbar', verdeckt.join('; '));
  }

  console.log('\nLaden');
  melde(!fremd.size, 'nichts kommt von fremden Servern', [...fremd].join(', '));
  melde(!kaputt.size, 'keine fehlenden Dateien', [...kaputt].join(', '));

  await browser.close();
  server.close();
  console.log(fehler ? `\n${fehler} Fehler` : '\nAlles in Ordnung');
  process.exit(fehler ? 1 : 0);
})();
