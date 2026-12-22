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
      bedienung: [...document.querySelectorAll('script:not([type="application/ld+json"]),form,button,input,select,textarea,details,iframe')].map(e => e.tagName.toLowerCase()),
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
      const da = await seite.evaluate(() => [...document.querySelectorAll('main a[href^="tel:"]')].some(a => {
        const k = a.getBoundingClientRect(); return k.height >= 44 && k.top >= 0 && k.bottom <= innerHeight; }));
      if (!da) daneben.push(`${width} × ${height}`);
    }
    melde(!daneben.length, 'Anrufen steht im ersten Bildschirm', daneben.join(', '));
  }

  console.log('\nLaden');
  melde(!fremd.size, 'nichts kommt von fremden Servern', [...fremd].join(', '));
  melde(!kaputt.size, 'keine fehlenden Dateien', [...kaputt].join(', '));

  await browser.close();
  server.close();
  console.log(fehler ? `\n${fehler} Fehler` : '\nAlles in Ordnung');
  process.exit(fehler ? 1 : 0);
})();
