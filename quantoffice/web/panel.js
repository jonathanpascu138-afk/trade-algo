/* Die Akten: was man sieht, wenn man auf eine Figur, den Großbildschirm oder das Demo-Konto drückt.
   Jeder Reiter ist eine Liste von Abschnitten: [Name, Schlüssel, Bauplan]. Neu gebaut wird nur, wenn sich ein Schlüssel ändert. */
(function () {
  'use strict';
  const { h } = OfficeCharts, { pct, num, price, size } = OfficeModel.fmt;

  window.OfficePanel = function (M, app) {
    const D = M.D, d = M.demo, cash = M.cash, gain = x => h('span', 'num ' + M.tone(x), cash(x, true));
    const p = (...t) => h('p', '', ...t), small = (...t) => h('p', 'small', ...t), title = t => h('h3', '', t), wrap = (...k) => h('div', '', ...k);
    const link = (text, url) => { const a = h('a', '', text); a.href = url; a.target = '_blank'; a.rel = 'noopener'; return a; };
    const button = (cls, act, ...kids) => { const b = h('button', cls, ...kids); b.type = 'button'; b.addEventListener('click', act); return b; };
    const facts = rows => { const f = h('dl', 'facts'); for (const [k, v, note] of rows) f.append(h('div', '', h('dt', '', k), h('dd', '', v), note ? h('small', '', note) : null)); return f; };
    const list = rows => { const l = h('dl', 'pairs'); for (const [k, v] of rows) l.append(h('div', '', h('dt', '', k), h('dd', '', v))); return l; };
    const table = (head, rows, cls = '') => { const t = h('table', cls), tr = h('tr'); head.forEach((x, i) => { const th = h('th', i ? 'r' : '', x); th.scope = 'col'; tr.append(th); }); const b = h('tbody'); for (const r of rows) { const e = h('tr', r.cls || ''); r.forEach((c, i) => e.append(h('td', i ? 'r' : '', c))); b.append(e); } t.append(h('thead', '', tr), b); return h('div', 'scroll', t); };
    const side = s => s > 0 ? 'auf steigend' : 'auf fallend', names = a => a.map(w => w.name).join(', '), day = iso => `${iso.slice(8)}.${iso.slice(5, 7)}.${iso.slice(0, 4)}`;
    const more = (all, shown) => all > shown ? button('more', () => { app.state.more = !app.state.more; app.redraw(); }, app.state.more ? 'Weniger zeigen' : `Alle ${num(all)} zeigen`) : null;
    const status = key => ['status', app.status(key), () => app.status(key) ? p(app.status(key)) : null];

    // ---------- Demo-Konto bei Capital.com ----------
    const offline = () => p('Das Demo-Konto war beim letzten Durchgang nicht erreichbar. ', `Der nächste Versuch kommt gegen ${M.nextRun()} Uhr.`);
    const verb = o => `${o.n > 0 ? 'Gekauft' : 'Verkauft'}: ${size(o.n)} ${o.coin}`;
    const move = o => {
      const a = o.from, b = o.to, act = !b ? `${o.coin} geschlossen` : !a || a * b < 0 ? `${o.coin}: setzt ${side(b)}, ${size(b)} Stück` : `${o.coin} ${Math.abs(b) > Math.abs(a) ? 'vergrößert' : 'verkleinert'} auf ${size(b)} Stück`;
      return o.why ? `${act}. Nicht ausgeführt (${o.why === 'abgelehnt: LONG_ONLY' ? 'dort nur kaufen möglich' : o.why})` : act;
    };
    const account = () => {
      if (!d) return offline();
      return wrap(p('Hier handelt das Team mit Spielgeld auf deinem Demo-Konto bei Capital.com.'), facts([['Kontostand', cash(d.balance)], ['Offener Gewinn', gain(d.profit)], ['Stand', M.stamp(d.at)], ['Nächster Durchgang', `gegen ${M.nextRun()}`, 'alle vier Stunden']]));
    };
    const positions = () => !d ? null : wrap(title(M.positions.length ? `${M.positions.length} offene ${M.positions.length === 1 ? 'Position' : 'Positionen'}` : 'Keine offene Position'), M.positions.length ? table(['Coin', 'Einstieg', 'Kurs', 'Gewinn'], M.positions.map(q => [wrap(h('div', '', q.coin), small(side(q.side)), q.who.length ? small(`Idee von ${names(q.who)}`) : null), price(q.from), price(q.to), gain(q.gain)])) : null);
    const log = () => {
      if (!d) return offline(); const s = wrap(title('Letzter Durchgang')), ul = h('ul', 'plain'); for (const o of M.last) ul.append(h('li', '', move(o))); s.append(M.last.length ? ul : p('Nichts zu ändern, alles passte noch.'));
      if (M.orders.length) { const l = h('ul', 'log'); for (const o of M.orders.slice(0, app.state.more ? 999 : 20)) l.append(h('li', '', h('time', '', M.stamp(o.at)), h('span', '', verb(o) + (o.level ? ` zu ${price(o.level)}` : '')))); s.append(title('Alle Orders der letzten 7 Tage'), l, more(M.orders.length, 20) || ''); } return s;
    };
    const real = () => wrap(title('Echt'), h('ul', 'plain', h('li', '', 'Kontostand, Positionen und Orders: Sie kommen direkt von deinem Demo-Konto.'), h('li', '', 'Die Wetten der Figuren: Alle vier Stunden rechnen sie mit neuen Kursen und lernen weiter. Daraus entstehen die Orders.')), title('Gespielt'), h('ul', 'plain', h('li', '', 'Wege, Kaffee, Sport und Gesten. Gehen Figuren zu Emil, spielen sie eine echte Order der letzten Tage nach. Die Uhrzeit steht dabei.')), title('Nicht dabei'), h('ul', 'plain', h('li', '', 'Echtes Geld. Es ist ein Demo-Konto mit Spielgeld.'), h('li', '', 'Ein Versprechen. Ob das Team gut ist, zeigt sich erst nach vielen Wochen.')),
      small('Nicht jeden Coin gibt es bei Capital.com, und bei manchen darf man nur kaufen. Darum stehen nicht alle Wetten der Figuren im Demo-Konto.'));

    // ---------- Reiter einer Händler-Figur ----------
    const rules = (idea, rows, extra = [], source) => [['rules', 0, () => { const s = wrap(h('p', 'lead', idea), title('So läuft es ab')), ol = h('ol', 'rules'); for (const r of rows) ol.append(h('li', '', r)); s.append(ol); if (extra.length) s.append(list(extra)); if (source) s.append(small('Zum Nachlesen: ', link(source[0], source[1]))); return s; }]];
    const workerRules = w => rules(w.idea, w.rules, [['Entscheidet', w.step === 1 ? 'jede Stunde' : `um ${M.hours(w)} Uhr`], ['Gerade aktiv', `${num(w.used)} von ${num(w.variants)} Varianten`]], w.source);
    const why = (o, extra) => wrap(h('div', '', o.coin), small(side(o.side)), small(o.why), extra ? small(extra) : null);
    const worker = w => [status(w.key),
      ['bets', app.state.more, () => {
        if (!d) return offline(); if (w.pair) return h('div', 'note', p(h('b', '', 'Handelt nicht im Demo-Konto.'), ` ${w.name} braucht zwei Geschäfte gleichzeitig: den echten Coin und eine Wette dagegen. Das geht bei Capital.com nicht.`));
        if (!w.active) return h('div', 'note', p(h('b', '', 'Hat diesen Monat kein Budget.'), ' Die eigenen Regeln haben zuletzt zu wenig gebracht. Darum zählen die Wetten im Demo-Konto nicht mit.'));
        const a = M.bets(w); if (!a.length) return wrap(title('Keine Position im Demo-Konto'), p(w.holds.length ? 'Die eigenen Wetten stehen gerade nicht im Demo-Konto.' : 'Kein Coin passt gerade zu den Regeln.'));
        return wrap(title(`Setzt auf ${a.length} ${a.length === 1 ? 'Position' : 'Positionen'} im Demo-Konto`), table(['Coin', 'Gewinn'], a.map(q => { const rest = q.who.filter(o => o !== w); return [why(q, rest.length ? `Zusammen mit ${names(rest)}` : ''), gain(q.gain)]; })), small('Der Gewinn gehört zur ganzen Position. Meist setzen mehrere Figuren darauf.'));
      }],
      ['missing', app.state.more, () => { const a = d && w.active && !w.pair ? M.missing(w) : []; if (!a.length) return null; return wrap(title('Steht nicht im Demo-Konto'), small('Diese Wetten fehlen dort: Den Coin gibt es nicht, der Betrag ist zu klein oder andere Figuren setzen dagegen.'), table(['Coin'], a.slice(0, app.state.more ? 999 : 5).map(o => [why(o)])), more(a.length, 5)); }]];

    // ---------- Belegschaft ----------
    const staff = {
      henrik: [['now', 'Budgets', () => [status('henrik'), ['budgets', 0, () => { const rows = [...M.workers].sort((a, b) => b.budget - a.budget);
        return wrap(title(M.month), table(['Figur', 'Budget'], rows.map(w => Object.assign([button('name', () => app.select(w.key), w.name), w.pair ? 'nicht im Demo-Konto' : w.active ? pct(w.budget) : 'Ersatzbank'], { cls: w.active && !w.pair ? '' : 'off' })), 'budgets'), small('So viel vom Risiko trägt jede Figur.')); }]]],
        ['rules', 'Regeln', () => rules('Henrik entscheidet jeden Monat, wer wie viel Geld bewegt. Gefühle spielen keine Rolle, er rechnet nur.', ['Am Monatsersten rechnet er für jede Figur aus, was ihre Regeln seit dem ersten Übungstag gebracht haben.', 'Der Schnitt aller Varianten zählt, nicht nur die beste. Eine Figur, bei der nur Glückstreffer funktionieren, bekommt nichts.', 'Wer dabei ist, trägt ungefähr gleich viel zum Risiko bei. Figuren, die dasselbe machen, teilen sich einen Anteil. Mehr als 30 % bekommt niemand.'])]],
      ruth: [['now', 'Jetzt', () => [status('ruth'), ['facts', 0, () => facts([['Bremse', pct(D.brake), 'der normalen Größe'], ['Offene Positionen', num(M.positions.length)], ['Im Plus', num(M.positions.filter(q => q.gain > 0).length)], ['Im Minus', num(M.positions.filter(q => q.gain < 0).length)]])]]],
        ['rules', 'Regeln', () => rules('Ruth sorgt dafür, dass ein schlechter Monat das Konto nicht zerstört. Sie darf jede Figur überstimmen.', ['Läuft es für das Team schlecht, verkleinert sie alle Positionen. Sie beginnt bei 8 % Rückgang. Bei 20 % ist nur noch ein Drittel übrig. Gemessen wird das in der Rechnung im Hintergrund, nicht am Demo-Konto.', 'Ein einzelner kleiner Coin darf nie zu viel vom Konto ausmachen. Bei Bitcoin und Ethereum ist mehr erlaubt.', 'Für das Demo-Konto halbiert sie alle Einsätze, weil Capital.com mehr Sicherheit verlangt.', 'Erholt sich das Team, löst sie die Bremse wieder.'])]],
      emil: [['now', 'Orders', () => [status('emil'), ['log', app.state.more, log]]],
        ['rules', 'Regeln', () => rules('Emil fasst die Wünsche aller Figuren zusammen und schickt sie ans Demo-Konto.', ['Alle vier Stunden sammelt er ein, was sich ändern soll.', 'Gegenläufige Wünsche verrechnet er. Will Mira Bitcoin kaufen und Romy verkaufen, geht nur der Rest an die Börse.', 'Kleine Abweichungen lässt er in Ruhe. Das spart Gebühren.', 'Coins, bei denen Kauf- und Verkaufspreis zu weit auseinanderliegen, kauft er nicht.'])]],
      deniz: [['now', 'Daten', () => [['data', app.state.more, () => { const x = D.deniz; return wrap(p(app.status('deniz')), list([['Kerzen (je 1 Stunde)', num(x.candles)], ['Coins', num(x.coins)], ['Stichproben gegen die Rohdaten', `${num(x.checked)}, ${x.wrong} Fehler`]]), title('Coins, die nicht mehr gehandelt werden'), p('Manche sind abgestürzt wie LUNA, andere heißen nur neu. Beim Lernen bleiben sie dabei. Wer nur die heutigen Coins kennt, lernt etwas Falsches.'),
          table(['Coin', 'Letzter Handelstag'], [...x.dead].reverse().slice(0, app.state.more ? 999 : 8).map(([a, b]) => [a, day(b)])), more(x.dead.length, 8)); }]]],
        ['rules', 'Regeln', () => rules('Deniz besorgt die Kurse und passt auf, dass niemand in die Zukunft schaut.', ['Er lädt stündliche Kurse, Zinsen und Stimmungsdaten aus dem öffentlichen Archiv von Binance, dazu S&P 500 und VIX von der Cboe.', 'Das Archiv ist immer erst am nächsten Vormittag fertig. Die Stunden seither ergänzt er mit Live-Kursen.', 'Am Monatsersten steht fest, welche 40 Coins gehandelt werden dürfen: die meistgehandelten der 30 Tage davor.'])]],
      gina: [['now', 'Was fehlt', () => [['need', 0, () => { const ol = h('ol', 'rules'); ol.append(h('li', '', h('b', '', 'Optionsdaten zum Nasdaq 100. '), 'Einmal pro Handelstag nach 22:15 Uhr die Seite ', link('der Cboe', 'https://www.cboe.com/delayed_quotes/ndx/quote_table'), ' öffnen, bei „Options Range“ und „Expiration“ jeweils „All“ wählen und die CSV herunterladen. Die Cboe sperrt automatische Abrufe, darum geht das nur von Hand.'), h('li', '', h('b', '', 'Minutenkurse vom NQ-Future '), 'als CSV, zum Beispiel aus TopstepX, NinjaTrader oder Tradovate.')); return wrap(p('Gina soll aus Optionsdaten ablesen, wo große Händler den Nasdaq bremsen oder beschleunigen. Das nennt sich GEX. Ihr Programm liegt fertig auf einem eigenen Zweig deines Projekts. Es fehlen nur Daten, und die gibt es nicht frei im Netz.'), title('Zwei Dinge braucht sie von dir'), ol, p('Nach ein paar Wochen Sammeln kann sie trainieren wie die anderen. Bis dahin handelt sie nicht.')); }]]]],
      sami: [['now', 'Jetzt', () => [status('sami'), ['why', 0, () => h('div', 'note', p(h('b', '', 'Handelt nicht im Demo-Konto.'), ' Sami ist der Scalper aus deinem Projekt und macht viele kleine Trades im Minutentakt. Im Test verlor er dabei Geld, bis seine Notbremse griff. Seitdem kocht er Kaffee.'))]]]],
    };
    const team = [['now', 'Demo-Konto', () => [['account', M.nextRun(), account], ['positions', 0, positions]]], ['orders', 'Orders', () => [['log', app.state.more, log]]], ['real', 'Was ist echt?', () => [['real', 0, real]]]];

    // ---------- gemeinsamer Zugriff ----------
    const jobs = { henrik: ['Henrik', 'Chef, verteilt das Geld'], ruth: ['Ruth', 'Risikomanagerin'], emil: ['Emil', 'Orderdesk'], deniz: ['Deniz', 'Datentechniker'], gina: ['Gina', 'GEX-Azubi, wartet auf Daten'], sami: ['Sami', 'Praktikant, Scalper'], team: ['Team', 'Das Demo-Konto'] };
    return {
      verb, name: k => M.byKey[k]?.name || jobs[k][0], job: k => M.byKey[k]?.job || jobs[k][1],
      tabs: k => k === 'team' ? team : M.byKey[k] ? [['now', 'Wetten', () => worker(M.byKey[k])], ['rules', 'Regeln', () => workerRules(M.byKey[k])]] : staff[k],
      head(k) {                                                                // drei Zahlen im Kopf der Akte
        const w = M.byKey[k]; if (!w || !d || w.pair || !w.active) return null; const a = M.bets(w);
        return [['Im Demo-Konto', `${a.length} ${a.length === 1 ? 'Wette' : 'Wetten'}`], ['Im Plus', num(a.filter(q => q.gain > 0).length)], ['Budget', pct(w.budget)]];
      },
    };
  };
})();
