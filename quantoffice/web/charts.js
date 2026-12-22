/* Kleine Helfer zum Bauen von HTML und SVG. */
(function () {
  'use strict';
  const NS = 'http://www.w3.org/2000/svg';
  const el = (tag, attrs = {}, ...kids) => { const e = document.createElementNS(NS, tag); for (const k in attrs) if (attrs[k] !== undefined) e.setAttribute(k, attrs[k]); e.append(...kids); return e; };
  const glue = k => typeof k === 'string' ? k.replace(/(\d) (?=[%$€])/g, '$1\u00a0') : k;            // „6 %“ bricht nie um
  const h = (tag, cls, ...kids) => { const e = document.createElement(tag); if (cls) e.className = cls; e.append(...kids.filter(k => k !== null && k !== undefined).map(glue)); return e; };
  window.OfficeCharts = { h, el };
})();
