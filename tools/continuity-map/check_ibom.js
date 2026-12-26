#!/usr/bin/env node
// Check that an ibom page highlights exactly the pads of pins.json.
//   check_ibom.js ibom.html pins.json
const fs = require('fs');
const [, , page, json] = process.argv;
if (!json) { console.error('check_ibom.js ibom.html pins.json'); process.exit(1); }
const html = fs.readFileSync(page, 'utf8'), pins = JSON.parse(fs.readFileSync(json));
const line = html.match(/var pcbdata = ([^\n]*)/)[1];
let data;
if (line.startsWith('JSON.parse')) {
  const from = html.indexOf('var LZString'), to = html.indexOf('\n///', from);
  const LZString = new Function(html.slice(from, to > 0 ? to : undefined) + ';return LZString')();
  data = JSON.parse(LZString.decompressFromBase64(line.match(/decompressFromBase64\("([^"]*)"\)/)[1]));
} else data = JSON.parse(line.replace(/;?\s*$/, ''));
const want = new Set(Object.entries(pins).flatMap(([r, v]) => v.split(',').map(p => r + '.' + p)));
const lit = new Set();
for (const f of data.footprints) {
  const h = new Set((f.highlights || '').split(',').map(x => x.trim()).filter(Boolean));
  for (const p of f.pads) if (h.has(p.pinName)) lit.add(f.ref + '.' + p.pinName);
}
const miss = [...want].filter(x => !lit.has(x)), extra = [...lit].filter(x => !want.has(x));
console.log('lit ' + lit.size + ', expected ' + want.size);
if (miss.length) console.log('not lit: ' + miss.join(', '));
if (extra.length) console.log('extra: ' + extra.join(', '));
process.exit(miss.length || extra.length ? 1 : 0);
