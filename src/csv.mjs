// Minimal CSV reader that handles quoted fields (filter labels contain commas).
import { readFileSync } from 'node:fs';

export function parseCsvText(text) {
  const t = text.replace(/^\uFEFF/, '').trim();
  const rows = [];
  let row = [];
  let cur = '';
  let quoted = false;
  for (let i = 0; i < t.length; i++) {
    const c = t[i];
    if (quoted) {
      if (c === '"') {
        if (t[i + 1] === '"') { cur += '"'; i++; } else quoted = false;
      } else cur += c;
    } else if (c === '"') quoted = true;
    else if (c === ',') { row.push(cur); cur = ''; }
    else if (c === '\n') { row.push(cur); rows.push(row); row = []; cur = ''; }
    else if (c !== '\r') cur += c;
  }
  row.push(cur);
  rows.push(row);
  const header = rows[0];
  return rows.slice(1).map((r) => {
    const o = {};
    header.forEach((k, i) => {
      const v = r[i];
      o[k] = v === '' || v === undefined ? v : v === 'inf' ? Infinity : isNaN(+v) ? v : +v;
    });
    return o;
  });
}

export function parseCsv(path) {
  return parseCsvText(readFileSync(path, 'utf8'));
}
