import { createRoot } from 'react-dom/client';
import { useEffect, useRef, useState } from 'react';
import '@fontsource/prata/latin-400.css';
import '@fontsource/golos-text/latin-400.css';
import '@fontsource/golos-text/latin-500.css';
import './style.css';
import SplitText from './SplitText';
import Drawing, { SHEETS } from './Drawing';
import { createHouse } from './scene';
import { PLACES } from './walk';

const TABS = [['walk', 'Walk'], ['out', 'Outside'], ['2', 'Upstairs'], ['1', 'Downstairs'], ['plan', 'Plans']];
const touch = matchMedia('(pointer: coarse)').matches;
const HINT = { out: touch ? 'Drag to go around the house. Pinch to zoom' : 'Drag to go around the house. Scroll to zoom', 2: 'Roof lifted off: the first floor', 1: 'Cut through the ground floor', walk: touch ? 'Use the stick to walk, drag to look around. The gate is open' : 'W A S D or arrows to walk, drag to look, Shift to run. The gate is open' };

function Stick({ stick }) {                       // круглый джойстик для телефона
  const [k, setK] = useState([0, 0]), set = (x, y) => { const l = Math.max(1, Math.hypot(x, y)); setK([x / l, y / l]); stick.x = x / l; stick.y = -y / l; };
  const mv = e => { if (e.type !== 'pointerdown' && !e.currentTarget.hasPointerCapture(e.pointerId)) return; if (e.type === 'pointerdown') e.currentTarget.setPointerCapture(e.pointerId); const r = e.currentTarget.getBoundingClientRect(); set((e.clientX - r.left - r.width / 2) / 44, (e.clientY - r.top - r.height / 2) / 44); };
  return <div className="stick" aria-hidden="true" onPointerDown={mv} onPointerMove={mv} onPointerUp={() => set(0, 0)} onPointerCancel={() => set(0, 0)}><i style={{ transform: `translate(${k[0] * 34}px,${k[1] * 34}px)` }} /></div>;
}
function App() {
  const [house, setHouse] = useState(null), [load, setLoad] = useState(0), [error, setError] = useState(''), [tab, setTab] = useState(null), [sheet, setSheet] = useState(0), [used, setUsed] = useState(false), [w, setW] = useState({}), box = useRef(null), timer = useRef(0);
  useEffect(() => {
    const paint = list => {                       // подписи двигаем напрямую, без перерисовки React на каждый кадр
      const b = box.current; if (!b) return; while (b.children.length < list.length) b.append(document.createElement('span'));
      [...b.children].forEach((e, i) => { const l = list[i]; e.hidden = !l; if (l) { if (e.textContent !== l[0]) e.textContent = l[0]; e.style.transform = `translate(${l[1].toFixed(1)}px,${l[2].toFixed(1)}px) translate(-50%,-50%)`; } });
    };
    createHouse(document.getElementById('view'), { onProgress: setLoad, onTouch: () => setUsed(true), onLabels: paint, onWalk: setW, onLost: () => setError('The graphics card stopped drawing the house. Refresh the page.') }).then(setHouse)
      .catch(e => { console.error(e); setError('The house could not be opened. Refresh the page or try another browser with WebGL support.'); });
  }, []);
  if (error) return <div className="err" role="alert">{error}</div>;
  const open = (t, place = 'Gate') => { clearTimeout(timer.current); setTab(t); setUsed(false); house.pause(false); if (t === 'walk') house.enter(place); else if (t === 'plan') { house.goto('top', 1.2); timer.current = setTimeout(() => house.pause(true), 2000); } else house.goto(t); };
  const orbit = tab && tab !== 'plan' && tab !== 'walk';
  return <>
    <div className={'intro' + (tab ? ' off' : '')} inert={!!tab}>
      <SplitText text="House with an aivan" tag="h1" splitType="words" effect="blur" trigger="load" delay={140} duration={1.1} textAlign="left" />
      <p>Tashkent. Two floors, a pool, a vineyard and a garden with a bench around the plane tree.</p>
      {house ? <div className="row"><button className="go" onClick={() => open('walk')}>Walk in</button><button className="go ghost" onClick={() => open('out')}>View from outside</button></div> : <button className="go" disabled>{`Loading ${Math.round(load * 100)}%`}</button>}
      <small className="by">Directed and made by Abdulloh</small>
    </div>
    <div className="labels" ref={box} aria-hidden="true" hidden={!orbit} />
    <div className={'sheet' + (tab === 'plan' ? ' on' : '')} inert={tab !== 'plan'}>
      <div className="sheets" role="group" aria-label="Sheet">{SHEETS.map(([n, d], i) => <button key={n} aria-pressed={sheet === i} onClick={() => setSheet(i)}>{n}<small>{d}</small></button>)}</div>
      <div className="paper"><Drawing sheet={sheet} /></div>
      <p className="note">Sizes in millimetres, areas in m². This is a concept: building it needs an engineer's calculations.<br />Car: <a href="https://github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models/CarConcept" target="_blank" rel="noreferrer">Car Concept</a> by Eric Chadwick, Darmstadt Graphics Group, <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noreferrer">CC BY 4.0</a>, simplified. Other models: Poly Haven.</p>
    </div>
    {tab === 'walk' && <div className="where"><strong aria-live="polite">{w.room}</strong><label>Go to <select value="" onChange={e => { house.enter(e.target.value); e.target.blur(); }}><option value="" disabled>choose a place</option>{Object.keys(PLACES).map(p => <option key={p}>{p}</option>)}</select></label></div>}
    {tab === 'walk' && touch && <Stick stick={house.stick} />}
    {tab && <div className="bar">
      {tab !== 'plan' && !(tab === 'walk' && w.near) && <p aria-live="polite" className={used ? 'gone' : ''}>{HINT[tab]}</p>}
      {tab === 'walk' && w.near && <div className="row">{w.held ? <><button className="go" onClick={house.toggleTV}>{w.tv ? 'Turn TV off' : 'Turn TV on'}</button><button className="go ghost" onClick={() => house.drop()}>Put remote down</button></> : <button className="go" onClick={house.take}>Take the remote</button>}</div>}
      <div className="row">
        {orbit && <button className="turn" aria-label="Turn the house left" onClick={() => house.turn(-1)}><svg viewBox="0 0 24 24"><path d="M15 5l-7 7 7 7" /></svg></button>}
        <div className="tabs" role="group" aria-label="View">{TABS.map(([k, n]) => <button key={k} aria-pressed={tab === k} onClick={() => open(k)}>{n}</button>)}</div>
        {orbit && <button className="turn" aria-label="Turn the house right" onClick={() => house.turn(1)}><svg viewBox="0 0 24 24"><path d="M9 5l7 7-7 7" /></svg></button>}
      </div>
    </div>}
  </>;
}
createRoot(document.getElementById('ui')).render(<App />);
