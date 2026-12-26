import plan, { area, clear, num, total } from './plan';

// Всё рисуется из plan.json, поэтому чертёж и 3D-модель не могут разойтись. В SVG ось Y смотрит вниз: север = минус.
const Rect = ({ x0, y0, x1, y1, ...p }) => <rect x={x0} y={-y1} width={x1 - x0} height={y1 - y0} {...p} />;
const along = (w, a, b, lo, hi) => w.dir === 'x' ? { x0: a, x1: b, y0: lo, y1: hi } : { x0: lo, x1: hi, y0: a, y1: b };

function Wall({ w }) {
  const inn = 'SW'.includes(w.out || '-') ? 1 : -1, ext = 'NSEW'.includes(w.out || '-');
  const [lo, hi] = ext ? [Math.min(w.c, w.c + inn * plan.tOut), Math.max(w.c, w.c + inn * plan.tOut)] : [w.c - plan.tIn / 2, w.c + plan.tIn / 2], mid = (lo + hi) / 2;
  const os = [...w.o].sort((a, b) => a.at - b.at), out = []; let p = w.a;
  for (const o of [...os, null]) { const a = o ? o.at - o.w / 2 : w.b; if (a > p) out.push(<Rect key={'w' + p} {...along(w, p, a, lo, hi)} className="wall" />); if (o) p = o.at + o.w / 2; }
  for (const o of os) {
    const a = o.at - o.w / 2, b = o.at + o.w / 2, k = 'o' + o.at;
    if (o.kind === 'win' || o.kind === 'glassdoor') out.push(<g key={k} className="glass"><Rect {...along(w, a, b, lo, hi)} />{o.kind === 'win' ? <><Rect {...along(w, a, b, mid - .05, mid + .05)} /></> : <><Rect {...along(w, a, o.at + .06, mid - .07, mid)} /><Rect {...along(w, o.at - .06, b, mid, mid + .07)} /></>}</g>);
    if (o.kind === 'door' || o.kind === 'main') {   // полотно и дуга открывания
      const leaf = (h, r, s) => { const P = (u, v) => w.dir === 'x' ? `${u} ${-v}` : `${v} ${-u}`; const sweep = (s > 0) === (w.dir === 'x') ? 1 : 0; return <path key={h} className="door" d={`M${P(h, mid)}L${P(h, mid + r)}A${r} ${r} 0 0 ${sweep} ${P(h + s * r, mid)}`} />; };
      out.push(<g key={k}>{o.kind === 'main' ? [leaf(a, o.w / 2, 1), leaf(b, o.w / 2, -1)] : leaf(a, o.w, 1)}</g>);
    }
  }
  return out;
}
// цепочка размеров: точки вдоль оси, dir 'x' под планом или 'y' сбоку
function Dims({ pts, at, dir, k = 1 }) {
  const P = [...new Set(pts.map(v => +v.toFixed(2)))].sort((a, b) => a - b), X = (u, v) => dir === 'x' ? [u, -v] : [v, -u];
  const L = (a, b) => { const [x1, y1] = a, [x2, y2] = b; return { x1, y1, x2, y2 }; };
  return <g className="dim"><line {...L(X(P[0] - .25, at), X(P.at(-1) + .25, at))} />
    {P.map(p => { const [x, y] = X(p, at); return <g key={p}><line {...L(X(p, at - .3), X(p, at + .3))} /><line className="tick" x1={x - .14 * k} y1={y + .14 * k} x2={x + .14 * k} y2={y - .14 * k} /></g>; })}
    {P.slice(1).map((p, i) => { const [x, y] = X((p + P[i]) / 2, at); return <text key={p} fontSize={.36 * k} transform={`translate(${x} ${y})${dir === 'y' ? ' rotate(-90)' : ''} translate(0 ${-.13 * k})`}>{Math.round((p - P[i]) * 1000)}</text>; })}</g>;
}
const North = ({ x, y, s = 1 }) => <g transform={`translate(${x} ${-y}) scale(${s})`} className="north"><circle r=".7" /><path d="M0-.95L.26.3L0 .1L-.26.3Z" /><text y="-1.15" fontSize=".5">N</text></g>;
const Tree = ({ x, y, r }) => <g className="tree"><circle cx={x} cy={-y} r={r} />{[0, 1, 2, 3, 4, 5].map(i => <line key={i} x1={x} y1={-y} x2={x + r * .8 * Math.cos(i * 1.047)} y2={-y + r * .8 * Math.sin(i * 1.047)} />)}<circle cx={x} cy={-y} r=".14" className="dot" /></g>;

function Stairs({ up }) {
  const s = plan.stairs, st = (s.y1 - s.y0) / (s.n - 1), xs = [[s.x0, s.x0 + s.w], [s.x1 - s.w, s.x1]];
  return <g className="thin">{xs.map(([a, b]) => <g key={a}><Rect x0={a} x1={b} y0={s.y0} y1={s.y1} />{Array.from({ length: s.n - 2 }, (_, i) => <line key={i} x1={a} x2={b} y1={-(s.y0 + st * (i + 1))} y2={-(s.y0 + st * (i + 1))} />)}</g>)}
    <Rect x0={s.x0} x1={s.x1} y0={s.y1} y1={13.6} />
    <path className="arrow" d={`M${s.x0 + s.w / 2} ${-s.y0 - .1}V${-13.2}H${s.x1 - s.w / 2}V${-s.y0 - .5}m-.14-.28l.14.4l.14-.4`} /><text x={up ? s.x0 + s.w / 2 : s.x1 - s.w / 2} y={-s.y0 + .42} fontSize=".32">{up ? 'up' : 'down'}</text></g>;
}
function Floor({ fi }) {
  const f = plan.floors[fi], a = plan.aivan, t = plan.terrace, V = f.walls.filter(w => w.dir === 'y'), H = f.walls.filter(w => w.dir === 'x');
  const south = fi ? [-8, ...V.filter(w => w.a <= 4).map(w => w.c), 9] : [-8, 3, 9];
  return <svg viewBox="-11.6 -17.2 24.2 24" role="img" aria-label={`Plan: ${f.name}`}>
    {fi === 0 ? <><Rect x0={a.x0} y0={a.y0} x1={a.x1} y1={a.y1} className="deck" /><Rect x0={.2} y0={.2} x1={3} y1={.55} className="thin" /><Rect x0={.2} y0={.55} x1={3} y1={.9} className="thin" /></>
      : <><Rect x0={-8} y0={plan.balcony.y0} x1={3} y1={4} className="deck" /><Rect x0={t.x0} y0={t.y0} x1={t.x1} y1={t.y1} className="deck" /><Rect x0={t.x0 + .3} y0={t.y0 + .3} x1={t.x1 - .3} y1={t.y1} className="thin" /></>}
    {a.cols.map(x => <g key={x}><Rect x0={x - .24} x1={x + .24} y0={a.cy - .24} y1={a.cy + .24} className="thin" /><circle cx={x} cy={-a.cy} r=".16" className="wall" /></g>)}
    <Stairs up={!fi} />
    {f.walls.map((w, i) => <Wall key={i} w={w} />)}
    {f.rooms.map(r => { const [x0, y0, x1, y1] = clear(fi, r), hall = r[0] === 'Hall', cx = (x0 + x1) / 2, cy = hall ? 6.9 : (y0 + y1) / 2, w = x1 - x0, words = r[0].length * .27 > w ? r[0].split(/(?<=-)|\s/) : [r[0]], n = words.length, low = y1 - y0 < 1.5;
      return <text key={r[0]} x={cx} y={-cy} className="room">{words.map((s, i) => <tspan key={i} x={cx} dy={i ? '.52' : -.26 * (n - 1) - (low ? -.12 : .06)} fontSize=".44">{s}{low && ' ' + num(area(fi, r))}</tspan>)}{!low && <tspan x={cx} dy=".56" className="area" fontSize=".42">{num(area(fi, r))}</tspan>}</text>; })}
    <text className="room" x={fi ? -2.5 : -2.5} y={fi ? -3.2 : -2.35} fontSize=".44">{fi ? 'Balcony' : 'Aivan'}</text>{fi === 1 && <text className="room" x="6" y="-.4" fontSize=".44">Roof terrace</text>}
    <Dims dir="x" at={fi ? -4.1 : -4.1} pts={south} /><Dims dir="x" at={-5.1} pts={[-8, 9]} />
    <Dims dir="x" at={15} pts={[-8, ...V.filter(w => w.b >= 13.9).map(w => w.c), 9]} />
    <Dims dir="y" at={-9} pts={[...(fi ? [2.7] : [1]), 4, ...H.filter(w => w.a <= -7.9).map(w => w.c), 14]} /><Dims dir="y" at={-10.1} pts={[-3, 14]} />
    <Dims dir="y" at={10.4} pts={[-3, 4, ...H.filter(w => w.b >= 8.9).map(w => w.c), 14]} />
    <North x={11.3} y={-4.6} s={.8} />
  </svg>;
}
function Site() {
  const s = plan.site, p = plan.pool, g = plan.garage, v = plan.pergola, b = plan.bench, gx = plan.gate.x, a = plan.aivan;
  const L = (x, y, t, k = {}) => <text x={x} y={-y} fontSize=".72" className="room" {...k}>{t}</text>;
  return <svg viewBox="-18.6 -20.6 35.6 47.4" role="img" aria-label="Site plan">
    <Rect x0={-14} x1={14} y0={-24.6} y1={-22} className="road" /><Rect x0={-14} x1={14} y0={-20.5} y1={-20} className="pool" /><Rect x0={-14} x1={14} y0={-20} y1={-18} className="thin" />
    <Rect {...s} className="lawn" />
    {[[gx - .8, -17.8, gx + .8, .2], [-9.3, .9, -8, 15.6], [-8, 14, 10.4, 15.6], [9, -3.6, 10.4, 14], [-9, -.8, gx - .8, .9], [gx + .8, -4.4, 10.4, -3], [v.x1, -11.9, gx - .8, -10.5], [-9, -10.5, -8.2, -.8]].map((q, i) => <Rect key={i} x0={q[0]} y0={q[1]} x1={q[2]} y1={q[3]} className="path" />)}
    <Rect {...g} className="deck" /><circle cx={b.x} cy={-b.y} r={b.r} className="path" /><circle cx={b.x} cy={-b.y} r="1.18" className="benchline" />
    <Rect {...p} className="pool" /><Rect x0={p.x0 - .55} x1={p.x1 + .55} y0={p.y0 - .55} y1={p.y1 + .55} className="thin" />
    <path className="house" d="M-8-14H9V3H3V-4H-8Z" /><Rect {...a} className="deck" />
    <Rect {...v} className="deck" />
    {[[s.x0, s.y0, gx - 1, s.y0 + .3], [gx + 1, s.y0, g.x0, s.y0 + .3], [g.x1, s.y0, s.x1, s.y0 + .3], [s.x0, s.y0, s.x0 + .3, s.y1], [s.x1 - .3, s.y0, s.x1, s.y1], [s.x0, s.y1 - .3, s.x1, s.y1]].map((q, i) => <Rect key={i} x0={q[0]} y0={q[1]} x1={q[2]} y1={q[3]} className="wall" />)}
    {plan.trees.map(([k, x, y, z], i) => <Tree key={i} x={x} y={y} r={(k === 'plane' ? 2.9 : k === 'fruit' ? 1.6 : 1.9) * z} />)}
    {L(.5, 9.4, 'House')}<text x=".5" y="-8.2" fontSize=".66" className="room area">{num(total(0) + total(1), 0)} m² on two floors</text>{L(-2.5, 2.3, 'Aivan')}{L(-3.9, -4.3, 'Pool')}{L(9.5, -14.2, 'Carport')}
    <text className="room" fontSize=".72" transform={`translate(${(v.x0 + v.x1) / 2 + .25} ${-(v.y0 + v.y1) / 2}) rotate(-90)`}>Vineyard and tapchan</text>
    <path className="lead" d={`M${b.x + 1} ${-b.y + .6}L-2.6 14.2`} />{L(-2.4, -14.9, 'Bench')}{L(-6, -23.5, 'Street')}<text x={gx} y="17.2" fontSize=".6" className="room">Gate</text>
    <Dims dir="x" at={-25.6} pts={[-14, 14]} k={2} /><Dims dir="y" at={-15.4} pts={[-18, plan.terrace.y0, 14, 18]} k={2} /><Dims dir="x" at={18.9} pts={[-14, -8, 9, 14]} k={2} />
    <North x={-16.6} y={-22.6} s={1.2} />
  </svg>;
}
export const SHEETS = [['Site', '28 × 36 m, 1,008 m²'], ['Ground floor', `${num(total(0))} m² inside walls`], ['First floor', `${num(total(1))} m² inside walls`]];
export default function Drawing({ sheet }) { return sheet ? <Floor fi={sheet - 1} /> : <Site />; }
