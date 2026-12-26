// Ходьба по дому. Каждая деталь модели = коробка [x0,y0,z0,x1,y1,z1] в сантиметрах (solid.json пишет build.py).
// На верх коробки можно встать, если он не выше шага; всё, что выше шага и ниже головы, не пускает.
import solid from './solid.json' with { type: 'json' };
export const R = .22, STEP = .32, HEAD = 1.75;
const cells = new Map(), key = (i, j) => i * 1000 + j;
export const boxes = solid.map(b => b.map(v => v / 100));
for (const b of boxes) for (let i = Math.floor(b[0] - R); i <= Math.floor(b[3] + R); i++) for (let j = Math.floor(b[1] - R); j <= Math.floor(b[4] + R); j++) { const k = key(i, j); cells.has(k) ? cells.get(k).push(b) : cells.set(k, [b]); }
const near = (x, y) => cells.get(key(Math.floor(x), Math.floor(y))) ?? [];
export function ground(x, y, z) { let g = 0; for (const b of near(x, y)) if (x >= b[0] && x <= b[3] && y >= b[1] && y <= b[4] && b[5] <= z + STEP && b[5] > g) g = b[5]; return g; }
export function free(x, y, z) {         // высота пола, если здесь можно стоять, иначе null
  if (x < -13.4 || x > 13.4 || y < -21.5 || y > 17.4) return null;
  const g = ground(x, y, z); if (z - g > .6) return null;
  for (const b of near(x, y)) if (b[5] > g + STEP && b[2] < g + HEAD) { const dx = x - Math.min(b[3], Math.max(b[0], x)), dy = y - Math.min(b[4], Math.max(b[1], y)); if (dx * dx + dy * dy < R * R) return null; }
  return g;
}
export function move(p, dx, dy) {       // скользим вдоль стен: пробуем обе оси вместе, потом по одной
  const n = Math.max(1, Math.ceil(Math.hypot(dx, dy) / .08)); let hit = false;
  for (let i = 0; i < n; i++) for (const [a, b] of [[dx / n, dy / n], [dx / n, 0], [0, dy / n]]) { const g = free(p.x + a, p.y + b, p.z); if (g !== null) { p.x += a; p.y += b; p.z = g; break; } hit = true; }
  return hit;
}
export function ray(o, d, max = 25) {   // куда попал клик: ближайшая коробка или земля
  let t = d.z < 0 ? -o.z / d.z : Infinity, top = true; t = t > max ? Infinity : t;
  for (const b of boxes) { let a = 0, c = t, up = false; for (let i = 0; i < 3; i++) { const oo = [o.x, o.y, o.z][i], dd = [d.x, d.y, d.z][i] || 1e-9; let u = (b[i] - oo) / dd, v = (b[i + 3] - oo) / dd; if (u > v) [u, v] = [v, u]; if (u > a) { a = u; up = i === 2 && dd < 0; } c = Math.min(c, v); } if (a > 0 && a < c && a < t) { t = a; top = up; } }
  return t === Infinity ? null : { t, top, x: o.x + d.x * t, y: o.y + d.y * t, z: o.z + d.z * t };
}
// куда можно перенестись: x, y (север), высота пола, поворот взгляда в градусах (0 = север, + влево), наклон
export const PLACES = {
  Gate: [1.9, -19.6, 0, 0, 3], Garden: [-1.2, -13.6, .04, 42, -4], Pool: [.3, -7.4, 0, 38, -6], 'Living room': [-1.7, 5.0, .45, 48, -6], Kitchen: [-1.6, 10.2, .45, 62, -8], 'Guest hall': [3.9, 3.3, .45, -145, -10],
  Study: [5.2, 5.0, .45, -38, -10], 'Master bedroom': [-1.4, 4.9, 4.05, 44, -10], 'Upstairs hall': [2.2, 5.8, 4.05, 25, -5], Car: [7.0, -9.6, 0, -146, -12], 'Roof terrace': [7.9, 2.6, 4.09, 150, -6],
};
