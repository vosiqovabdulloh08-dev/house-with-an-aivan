// Обходит всё, куда можно дойти от калитки, и проверяет, что доступна каждая комната. node src/walk.test.mjs
import assert from 'node:assert'; import plan from '../plan.mjs'; import { PLACES, free, boxes } from './walk.js';
const s = .15, seen = new Map(), q = [[13, -128, 0]]; const id = (i, j, z) => `${i},${j},${Math.round(z / .5)}`;   // (1.95, -19.2) у калитки
assert(free(13 * s, -128 * s, 0) !== null, 'старт занят'); seen.set(id(...q[0]), 1);
for (let h = 0; h < q.length; h++) { const [i, j, z] = q[h]; for (const [a, b] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const p = { x: i * s, y: j * s, z }; if (free(p.x + a * s / 2, p.y + b * s / 2, z) === null) continue; const g = free(p.x + a * s, p.y + b * s, free(p.x + a * s / 2, p.y + b * s / 2, z)); if (g === null) continue; const k = id(i + a, j + b, g); if (!seen.has(k)) { seen.set(k, 1); q.push([i + a, j + b, g]); } } }
const at = (x0, y0, x1, y1, z) => q.filter(([i, j, g]) => i * s > x0 && i * s < x1 && j * s > y0 && j * s < y1 && Math.abs(g - z) < .3).length * s * s, bad = [];
plan.floors.forEach((f, k) => f.rooms.forEach(([n, x0, y0, x1, y1]) => { const m = at(x0, y0, x1, y1, plan.z.floor[k]); console.log(f.name, n, m.toFixed(1), 'м²'); if (m < (n === 'Corridor' ? 1.5 : 2)) bad.push(n + k); }));
for (const [n, ...r] of [['Terrace', 3, -3, 9, 4, 4.05], ['Balcony', -8, 2.7, 3, 4, 4.05], ['Garden', -14, -18, 14, 0, 0], ['Aivan', -8, 1, 3, 4, .45]]) { const m = at(...r); console.log(n, m.toFixed(1)); if (m < 2) bad.push(n); }
assert(!q.some(([i, j, z]) => i * s > -7.5 && i * s < -.3 && j * s > -5.9 && j * s < -2.3), 'можно зайти в бассейн'); assert(!q.some(([, , z]) => z > 4.6), 'можно залезть на крышу');
for (const [n, [x, y, z]] of Object.entries(PLACES)) if (free(x, y, z) === null) bad.push('точка ' + n);
assert(!bad.length, 'не пройти: ' + bad); console.log('walk ok', q.length, boxes.length);
