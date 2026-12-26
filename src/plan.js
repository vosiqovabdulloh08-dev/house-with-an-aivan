import plan from '../plan.json';
const near = (a, b) => Math.abs(a - b) < .01;
// Чистый размер комнаты: от линии стены отступаем внутрь на её толщину (наружная 0,4 м, внутренняя 0,2 м пополам).
export function clear(fi, [, x0, y0, x1, y1]) {
  const t = (dir, c, a, b) => plan.floors[fi].walls.some(w => w.dir === dir && near(w.c, c) && 'NSEW'.includes(w.out || '-') && w.a < b && w.b > a) ? plan.tOut : plan.tIn / 2;
  return [x0 + t('y', x0, y0, y1), y0 + t('x', y0, x0, x1), x1 - t('y', x1, y0, y1), y1 - t('x', y1, x0, x1)];
}
export const area = (fi, r) => { const [a, b, c, d] = clear(fi, r); return (c - a) * (d - b); };
export const total = fi => plan.floors[fi].rooms.reduce((s, r) => s + area(fi, r), 0);
export const num = (n, k = 1) => n.toLocaleString('en-US', { minimumFractionDigits: k, maximumFractionDigits: k });
export default plan;
