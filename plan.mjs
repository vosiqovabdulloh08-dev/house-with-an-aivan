// Единый источник размеров: отсюда строятся и 3D-модель (через plan.json), и чертёж.
// Метры. x: запад → восток, y: юг (улица) → север. Этаж 0 = первый.
import fs from 'node:fs';
const W = (x, w, sill, head) => ({ at: x, w, sill, head, kind: 'win' });
const Dg = (x, w, head = 2.75) => ({ at: x, w, sill: 0, head, kind: 'glassdoor' });
const Dr = (x, w = .9) => ({ at: x, w, sill: 0, head: 2.2, kind: 'door' });
const Op = (x, w, head = 2.7) => ({ at: x, w, sill: 0, head, kind: 'open' });
// стена: a → b вдоль оси, at у проёма = координата его центра по этой оси
const H = (y, x0, x1, out, o = []) => ({ dir: 'x', c: y, a: x0, b: x1, out, o });
const V = (x, y0, y1, out, o = []) => ({ dir: 'y', c: x, a: y0, b: y1, out, o });
const plan = {
  site: { x0: -14, x1: 14, y0: -18, y1: 18, street: 6 },
  z: { floor: [.45, 4.05], ceil: [3.75, 7.35], roof: 7.65 }, tOut: .4, tIn: .2, cut: 1.5,
  floors: [
    { name: 'Ground floor',
      walls: [
        H(4, -8, 3, 'S', [Dg(-5.9, 2.6), Dg(-2.6, 2.6), { ...Dr(1, 1.8), head: 2.75, kind: 'main' }]),
        V(3, -3, 4, 'W', [Dg(-1.2, 1.9), Dg(1.4, 1.9)]), H(-3, 3, 9, 'S', [W(4.6, 1.3, .3, 2.75), W(6, 1.3, .3, 2.75), W(7.4, 1.3, .3, 2.75)]),
        V(9, -3, 14, 'E', [W(-1, 1.6, .9, 2.75), W(2, 1.6, .9, 2.75), W(6.2, 2.2, .9, 2.75), W(11.2, 1.8, .9, 2.75)]),
        H(14, -8, 9, 'N', [W(-6, 2, .9, 2.75), W(-3, 2, .9, 2.75), W(1, 1.4, 1.9, 3.1), W(4.2, .8, 1.7, 2.75), W(7.3, 1.8, .9, 2.75)]),
        V(-8, 4, 14, 'W', [W(6.8, 3, .3, 2.75), W(11.8, 2.4, .9, 2.75)]),
        V(-1, 4, 14, 0, [Op(6.8, 1.8), Op(11, 1.2, 2.4)]), V(3, 4, 14, 0, [Dr(7.6), Dr(9.05, .8)]), H(9.7, -8, -1, 0, [Op(-2.2, 1.6)]),
        H(8.5, 3, 9, 0, []), H(4, 3, 9, 'IN', [Dr(3.95, 1)]), V(5.4, 9.6, 14, 0, []), H(9.6, 3, 9, 0, [Dr(4.6, .8), Dr(7.6)])],
      rooms: [['Living room', -8, 4, -1, 9.7], ['Kitchen', -8, 9.7, -1, 14], ['Hall', -1, 4, 3, 14], ['Study', 3, 4, 9, 8.5], ['Guest hall', 3, -3, 9, 4], ['Corridor', 3, 8.5, 9, 9.6], ['Bathroom', 3, 9.6, 5.4, 14], ['Guest bedroom', 5.4, 9.6, 9, 14]] },
    { name: 'First floor',
      walls: [
        H(4, -8, 9, 'S', [Dg(-5.9, 2.6), Dg(-2.6, 2.6), Dg(1, 2.2), Dg(6, 2.6)]),
        V(9, 4, 14, 'E', [W(6.2, 2.2, .6, 2.75), W(11.6, 1.8, .6, 2.75)]),
        H(14, -8, 9, 'N', [W(-6.2, 1.4, 1.6, 2.75), W(-2.7, 1.4, 1.6, 2.75), W(1, 2.6, .3, 2.75), W(4.2, .8, 1.7, 2.75), W(7.3, 1.8, .6, 2.75)]),
        V(-8, 4, 14, 'W', [W(6.8, 3, .3, 2.75), W(11.8, 1.2, 1.6, 2.75)]),
        V(-1, 4, 14, 0, [Dr(8.6, 1)]), V(3, 4, 14, 0, [Dr(7.6), Dr(9.05, .8)]), H(9.7, -8, -1, 0, [Dr(-6.2), Dr(-2.6)]), V(-4.4, 9.7, 14, 0, []),
        H(8.5, 3, 9, 0, []), V(5.4, 9.6, 14, 0, []), H(9.6, 3, 9, 0, [Dr(4.6, .8), Dr(7.6)])],
      rooms: [['Master bedroom', -8, 4, -1, 9.7], ['Dressing room', -8, 9.7, -4.4, 14], ['Master bath', -4.4, 9.7, -1, 14], ['Hall', -1, 4, 3, 14], ['Bedroom 1', 3, 4, 9, 8.5], ['Corridor', 3, 8.5, 9, 9.6], ['Bathroom', 3, 9.6, 5.4, 14], ['Bedroom 2', 5.4, 9.6, 9, 14]] }],
  stairs: { x0: -.9, x1: 2.9, w: 1.25, y0: 9.7, y1: 12.75, n: 11 },
  aivan: { x0: -8, x1: 3, y0: 1, y1: 4, cols: [-7.7, -5.0, -2.3, .4, 2.75], cy: 1.25 },
  terrace: { x0: 3, x1: 9, y0: -3, y1: 4 }, balcony: { y0: 2.7 },
  pool: { x0: -7.6, x1: -.2, y0: -6, y1: -2.2 }, gate: { x: 1.9, w: 1.6 }, garage: { x0: 6.6, x1: 12.4, y0: -17.2, y1: -10.6 },
  pergola: { x0: -12.9, x1: -9.6, y0: -13.5, y1: -4 }, bench: { x: -5.6, y: -11.2, r: 2.5 },
  trees: [['plane', -5.6, -11.2, 1.0], ['plane', 11.5, 15.6, .95], ['plane', -11.4, 15, 1.05], ['fruit', 5, -7.6, 1], ['fruit', 11.7, -5.2, .95], ['fruit', 11.8, .4, 1.05], ['fruit', -11.6, 1.6, 1.1], ['fruit', -11.3, 7.2, .95], ['fruit', 4.7, -13.2, .9], ['street', -11.8, -21, 1], ['street', -5.2, -21, .85]],
};
export default plan;
if (process.argv[1]?.endsWith('plan.mjs')) {
  const assert = (await import('node:assert')).default;
  for (const f of plan.floors) {
    for (const w of f.walls) { let p = w.a; for (const o of [...w.o].sort((a, b) => a.at - b.at)) { assert(o.at - o.w / 2 >= p + .1, `${f.name}: проём ${o.at} не влезает в стену ${w.dir}${w.c}`); p = o.at + o.w / 2; } assert(p <= w.b - .1, `${f.name}: ${w.dir}${w.c}`); }
    // в каждую комнату есть вход
    for (const [n, x0, y0, x1, y1] of f.rooms) assert(f.walls.some(w => w.o.some(o => o.kind !== 'win' && (w.dir === 'x' ? (Math.abs(w.c - y0) < .01 || Math.abs(w.c - y1) < .01) && o.at > x0 && o.at < x1 : (Math.abs(w.c - x0) < .01 || Math.abs(w.c - x1) < .01) && o.at > y0 && o.at < y1))) || n === 'Corridor', `${f.name}: нет входа в «${n}»`);
    const cover = f.rooms.reduce((s, [, a, b, c, d]) => s + (c - a) * (d - b), 0); console.log(f.name, cover, 'м²');
  }
  fs.writeFileSync(new URL('./plan.json', import.meta.url), JSON.stringify(plan)); console.log('plan ok');
}
