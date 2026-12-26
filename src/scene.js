import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import gsap from 'gsap';
import { tvGlsl } from './shaders';
import plan from './plan';
import { PLACES, free, move, ray } from './walk';

const calm = matchMedia('(prefers-reduced-motion: reduce)').matches, phone = matchMedia('(pointer: coarse)').matches;
const RAD = Math.PI / 180, EYE = 1.62, SUN = new THREE.Vector3(-.62, .70, .66).normalize();   // как в Blender: юго-запад
// виды снаружи: точка, расстояние, поворот вокруг дома (0 = с юга), угол от вертикали, высота среза
export const VIEWS = {
  out: { t: [.5, 1.6, .5], r: 38, a: 24, p: 66, cut: 12 },
  2: { t: [.5, 4, -6], r: 29, a: 8, p: 34, cut: plan.z.floor[1] + plan.cut },
  1: { t: [.5, .5, -4.6], r: 31, a: 8, p: 34, cut: plan.z.floor[0] + plan.cut },
  top: { t: [0, 0, 0], r: 62, a: 0, p: 1, cut: 12 },
};

export async function createHouse(canvas, { onProgress, onTouch, onLabels, onWalk, onLost }) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
  canvas.addEventListener('webglcontextlost', onLost);
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05; renderer.localClippingEnabled = true;
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(36, 1, .06, 450), controls = new OrbitControls(camera, canvas); scene.add(camera);
  const manager = new THREE.LoadingManager(); manager.onProgress = (_, a, b) => onProgress(a / b);
  const img = n => new THREE.TextureLoader(manager).loadAsync(`./${n}.webp`).then(t => { t.generateMipmaps = false; t.minFilter = THREE.LinearFilter; return t; });
  const lm = n => img(n).then(t => { t.channel = 1; t.flipY = false; return t; });
  const glb = n => new GLTFLoader(manager).setMeshoptDecoder(MeshoptDecoder).loadAsync(`./${n}.glb`);
  const [gltf, { scene: car }, sky, lmG, lmE, lm1, lm2, lmN] = await Promise.all([glb('house'), glb('car'), img('sky'), lm('lmG'), lm('lmE'), lm('lmI1'), lm('lmI2'), lm('lmN')]);
  sky.wrapS = THREE.RepeatWrapping;
  const u = { uTime: { value: 0 }, uSun: { value: SUN }, uTV: { value: 0 }, uPow: { value: 0 }, uIn: { value: 1 } }, knife = new THREE.Plane(new THREE.Vector3(0, -1, 0), 12);
  const HAZE = new THREE.Color(.60, .66, .72); scene.fog = new THREE.Fog(HAZE, 70, 330);

  // Свет запечён в Blender: у больших поверхностей в картинках (lightMap), у мебели и листвы в вершинах (vColor). Хранится корень из яркости / 6 (в картинках корень 4-й степени).
  const need = (s, a, b) => { if (!s.includes(a)) throw new Error('three.js сменил шейдеры: ' + a); return s.replace(a, b); };
  function patch(m, kind, inside) {
    m.onBeforeCompile = s => {
      Object.assign(s.uniforms, u);
      s.vertexShader = need(need(s.vertexShader, '#include <common>', '#include <common>\nvarying vec3 vWP; varying vec2 vScr; uniform float uTime;'), '#include <project_vertex>', `#include <project_vertex>
        vec4 wp = vec4(transformed, 1.);
        #ifdef USE_INSTANCING
          wp = instanceMatrix * wp;
        #endif
        wp = modelMatrix * wp; vWP = wp.xyz; vScr = uv;
        ${kind === 'leaf' && !calm ? `// ветер: метры в мире, только вбок, у земли ноль. Сетка сжата, поэтому двигать её собственные координаты нельзя
        vec2 sway = .015 * clamp(wp.y * .5, 0., 1.) * sin(uTime * vec2(1.1, 1.4) + wp.zx * 1.7);
        gl_Position += projectionMatrix * viewMatrix * vec4(sway.x, 0., sway.y, 0.);` : ''}`);
      const vert = kind === 'prop' || kind === 'leaf';
      const light = `
          vec3 lmv = ${vert ? 'vColor.rgb * vColor.rgb' : 'lightMapTexel.rgb * lightMapTexel.rgb * lightMapTexel.rgb * lightMapTexel.rgb'} * 6. * PI ${inside ? '* uIn' : ''};
          ${kind === 'grass' || kind === 'leaf' ? '' : `lmv *= clamp(1. + ${inside ? '.6' : '.9'} * dot(normal - nonPerturbedNormal, (viewMatrix * vec4(${inside ? '0., 1., 0.' : 'uSun'}, 0.)).xyz), .5, 1.6);`}
          ${inside === 1 ? `if (vWP.x < -1. && vWP.y < 3.8 && vWP.z < -4.) { vec3 tv = vec3(-5.3, 1.93, -9.5) - vWP; float d2 = dot(tv, tv) + .3; vec3 td = tv / sqrt(d2);
            lmv += vec3(.45, .65, 1.) * uTV * 3.2 * max(dot((viewMatrix * vec4(td, 0.)).xyz, normal), 0.) * max(-td.z, 0.) / d2; }` : ''}
          ${kind === 'leaf' ? 'lmv = lmv * .85 + vec3(.42, .50, .44) * PI;' : ''}   // рассеянный свет внутри кроны, иначе тень чёрная
          irradiance += lmv; float occ = clamp(dot(lmv, vec3(.33)) * ${inside ? '2.2' : '.8'}, ${inside ? '.3' : '.05'}, 1.);`;
      let L = THREE.ShaderChunk.lights_fragment_maps;
      L = vert ? need(L, '#ifdef USE_LIGHTMAP', light + '\n#ifdef USE_LIGHTMAP') : need(L, 'irradiance += lightMapIrradiance;', light);
      if (kind === 'glass' || kind === 'screen') L = THREE.ShaderChunk.lights_fragment_maps;
      L = need(L, 'irradiance += getIBLIrradiance( geometryNormal );', ''); L = need(L, 'radiance += iblRadiance;', kind === 'glass' || kind === 'screen' ? 'radiance += iblRadiance;' : kind === 'leaf' || kind === 'grass' ? '' : 'radiance += iblRadiance * occ;');
      let f = need(need(s.fragmentShader, '#include <common>', `#include <common>\nvarying vec3 vWP; varying vec2 vScr; uniform vec3 uSun; uniform float uTV, uIn, uTime, uPow;\n${kind === 'screen' ? tvGlsl : ''}`), '#include <lights_fragment_maps>', L);
      if (vert) f = need(f, '#include <color_fragment>', '');
      if (kind === 'leaf' || kind === 'grass') f = need(f, '#include <map_fragment>', `#include <map_fragment>\n${kind === 'grass' ? 'diffuseColor.rgb = vec3(.085, .17, .03) * (.6 + 5. * diffuseColor.g);' : 'diffuseColor.rgb /= pow(max(diffuseColor.a, .3), .8);'}`);   // под прозрачным картинка чёрная: убираем чёрную кромку
      if (kind === 'glass') f = need(f, '#include <opaque_fragment>', 'diffuseColor.a = .07 + .75 * pow(1. - abs(dot(normal, normalize(vViewPosition))), 3.);\n#include <opaque_fragment>');
      if (kind === 'screen') f = need(f, '#include <emissivemap_fragment>', 'totalEmissiveRadiance = tvPicture(vec2(vScr.x, 1. - vScr.y), uTime, uPow) * 1.5;');
      s.fragmentShader = f;
    };
    m.customProgramCacheKey = () => kind + (inside || 0);
  }
  const parts = {}, maps = { G: lmG, tufts: lmG, E: lmE, I1: lm1, I2: lm2, N: lmN }, CUT = new Set(['E', 'I1', 'I2', 'P1', 'P2', 'glass', 'pots', 'remote', 'screen']), inMats = [[], [], []];
  for (const root of [...gltf.scene.children]) {
    const n = root.name; parts[n] = root;
    root.traverse(o => {
      if (!o.isMesh || n === 'water') return; let m = o.material;
      if (/^(leaves|vine|bark|blades)/.test(m.name) || n === 'N') { const { name, map, color } = m; m = new THREE.MeshLambertMaterial({ name, map, color, vertexColors: true }); } else m = m.clone();   // у листвы и соседей нет бликов: простой материал быстрее
      if (m.transmission) m.transmission = 0; o.material = m; const leaf = /^(leaves|vine|bark)/.test(m.name), inside = n[1] === '1' || n === 'remote' || n === 'screen' ? 1 : n[1] === '2' ? 2 : 0;
      if (n === 'cap1' || n === 'cap2') { o.material = new THREE.MeshBasicMaterial({ color: 0x1b2f63 }); return; }
      if (/^(leaves|vine|blades|panjara)/.test(m.name)) { m.alphaTest = m.name === 'panjara' ? .5 : .4; m.transparent = false; m.depthWrite = true; m.side = THREE.DoubleSide; }
      if (maps[n]) { m.lightMap = maps[n]; m.lightMapIntensity = 1; m.vertexColors = false; }
      if (CUT.has(n)) { m.clippingPlanes = [knife]; if (n !== 'glass') m.side = THREE.DoubleSide; }
      if (n === 'glass') Object.assign(m, { color: new THREE.Color(.9, .95, .95), metalness: 1, roughness: .03, transparent: true, depthWrite: false });
      if (m.name === 'lamp') m.emissiveIntensity = 1.4;
      if (/glass/i.test(m.name) && !/^(glass|N)$/.test(n)) Object.assign(m, { transparent: true, opacity: .35, depthWrite: false });
      if (m.map) m.map.anisotropy = 8; if (m.normalMap) m.normalMap.anisotropy = 4;
      if (inside) inMats[inside].push(m);
      patch(m, leaf ? 'leaf' : n === 'glass' ? 'glass' : n === 'screen' ? 'screen' : m.name === 'blades' ? 'grass' : maps[n] ? 'map' : 'prop', inside);
      if (n === 'screen') { m.vertexColors = false; }
    });
  }
  // дальние деревья: рисуем как копии одной сетки, по четвертям участка, чтобы не считать те, что за спиной
  const far = new Map(); for (const [n, root] of Object.entries(parts)) if (n.startsWith('far')) { root.updateMatrixWorld(true); root.traverse(o => { if (!o.isMesh) return; const e = o.matrixWorld.elements, k = o.geometry.id + (e[12] > 0 ? 'x' : '') + (e[14] > 0 ? 'z' : ''); far.has(k) ? far.get(k).push(o) : far.set(k, [o]); }); gltf.scene.remove(root); }
  for (const list of far.values()) { const im = new THREE.InstancedMesh(list[0].geometry, list[0].material, list.length); list.forEach((o, i) => im.setMatrixAt(i, o.matrixWorld)); im.computeBoundingSphere(); scene.add(im); }
  // пульт крутим вокруг его середины: сжатие модели сдвигает центр
  const remote = new THREE.Group(); new THREE.Box3().setFromObject(parts.remote).getCenter(remote.position); gltf.scene.add(remote); remote.updateMatrixWorld(); remote.attach(parts.remote);
  scene.add(gltf.scene);

  // ---------- фото неба, внизу дымка
  const dome = new THREE.Mesh(new THREE.SphereGeometry(400, 32, 24), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, uniforms: { uSky: { value: sky }, uHaze: { value: HAZE } }, vertexShader: 'varying vec3 vD; void main(){ vD = position; gl_Position = projectionMatrix * viewMatrix * vec4(position + cameraPosition, 1.); }',
    fragmentShader: `varying vec3 vD; uniform sampler2D uSky; uniform vec3 uHaze;
      void main(){ vec3 d = normalize(vD); float el = asin(clamp(d.y, -1., 1.)), az = atan(-d.z, d.x) + 1.696; vec3 s = texture2D(uSky, vec2(fract(.5 - az / 6.28318530718), clamp(el / 1.5707963, .003, .997))).rgb; s = s * s * 6. * 1.6;
        gl_FragColor = vec4(mix(uHaze, s, smoothstep(-.005, .10, el)), 1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }` }));
  dome.frustumCulled = false; dome.renderOrder = 1; scene.add(dome);

  // ---------- снимки для отражений: сад, гостиная, холл наверху
  const pm = new THREE.PMREMGenerator(renderer), caps = [parts.cap1, parts.cap2]; caps.forEach(c => { c.visible = false; }); parts.water.visible = parts.glass.visible = false;
  function snap(x, y, z, size = 256) { const rt = new THREE.WebGLCubeRenderTarget(size, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter }), c = new THREE.CubeCamera(.1, 450, rt); c.position.set(x, z, -y); scene.add(c); c.update(renderer, scene); scene.remove(c); return rt; }
  const garden = snap(-3.5, -2, 1.5, 512); scene.environment = pm.fromCubemap(garden.texture).texture;
  for (const [i, x, y, z] of [[1, -4.2, 6.6, 1.9], [2, .9, 6.2, 5.5]]) { const rt = snap(x, y, z), e = pm.fromCubemap(rt.texture).texture; rt.dispose(); for (const m of inMats[i]) m.envMap = e; }
  // машина: краска с лаком, отражает то, что вокруг навеса. Те же место и поворот, что в build.py
  { car.updateMatrixWorld(true); const b = new THREE.Box3().setFromObject(car, true), c = b.getCenter(new THREE.Vector3()); car.position.set(-c.x, -b.min.y, -c.z); const p = new THREE.Group(); p.add(car); p.position.set(9.6, .036, 13.7); p.rotation.y = Math.PI; parts.car = p;
    const rt = snap(9.6, -13.7, 1.1), e = pm.fromCubemap(rt.texture).texture; rt.dispose(); scene.add(p);
    car.traverse(o => { if (!o.isMesh) return; const m = o.material; m.envMap = e; m.envMapIntensity = 1.6; if (m.map) m.map.anisotropy = 8; if (m.transmission) { Object.assign(m, { transmission: 0, transparent: true, depthWrite: false, metalness: 1, roughness: .02 }); m.color.set(.8, .86, .88); patch(m, 'glass', 0); } }); }
  pm.dispose(); parts.water.visible = parts.glass.visible = true;
  parts.water.traverse(o => { if (o.isMesh) o.material = new THREE.ShaderMaterial({ transparent: true, uniforms: { ...u, uEnv: { value: garden.texture } },
    vertexShader: 'varying vec3 vW; void main(){ vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
    fragmentShader: `varying vec3 vW; uniform samplerCube uEnv; uniform float uTime; uniform vec3 uSun;
      vec2 wv(vec2 p){ vec2 g = vec2(0.); float a = 1., f = 2.1; for (int i = 0; i < 6; i++){ float t = float(i) * 2.4 + .6; vec2 d = vec2(cos(t), sin(t)); g += d * cos(dot(p, d) * f + uTime * (.6 + .22 * float(i)) + sin(dot(p, d.yx) * f * .37)) * a; f *= 1.75; a *= .72; } return g; }
      void main(){ vec2 g = wv(vW.xz) * .012; vec3 n = normalize(vec3(g.x, 1., g.y)), v = normalize(vW - cameraPosition), r = reflect(v, n); r.y = abs(r.y);
        float f = .025 + .975 * pow(1. - max(dot(-v, n), 0.), 5.); vec3 e = textureCube(uEnv, vec3(-r.x, r.yz)).rgb; float sp = pow(max(dot(r, uSun), 0.), 1400.);
        vec3 c = mix(vec3(.012, .16, .19), e, f) + sp * vec3(14., 11., 7.); gl_FragColor = vec4(c, mix(.45, 1., f));
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }` }); });

  // ---------- вид снаружи
  Object.assign(controls, { enableDamping: true, dampingFactor: .07, minDistance: 6, maxDistance: 80, minPolarAngle: .01, rotateSpeed: .7, maxTargetRadius: 19, enabled: false });
  const sph = new THREE.Spherical(), off = new THREE.Vector3(); let ratio = Math.min(devicePixelRatio, phone ? 1.5 : 1.75), view = 'out', shot, mode = 'intro';
  const wide = () => Math.max(1, 1.25 / camera.aspect);
  const put = s => { controls.target.set(s.x, s.y, s.z); camera.position.copy(controls.target).add(off.setFromSpherical(sph.set(s.r, s.p, s.a))); camera.lookAt(controls.target); knife.constant = s.cut; };
  const now = () => { sph.setFromVector3(off.copy(camera.position).sub(controls.target)); return { x: controls.target.x, y: controls.target.y, z: controls.target.z, r: sph.radius, a: sph.theta, p: sph.phi, cut: knife.constant }; };
  const stop = () => { shot?.kill(); shot = null; };
  function fly(to, dur = 1.6) {
    stop(); const s = now(); to = { ...s, ...to }; to.a = s.a + Math.atan2(Math.sin(to.a - s.a), Math.cos(to.a - s.a)); controls.enabled = false;
    shot = gsap.to(s, { ...to, duration: calm ? 0 : dur, ease: 'power2.inOut', onUpdate: () => put(s), onComplete: () => { shot = null; controls.enabled = mode === 'orbit'; } });
  }
  function goto(v, dur) {
    view = v; const q = VIEWS[v], c = v === '1' || v === '2' ? .74 : 1, to = { x: q.t[0], y: q.t[1], z: q.t[2], r: q.r * Math.max(1, wide() * c), a: q.a * RAD, p: q.p * RAD, cut: q.cut };
    if (mode === 'walk') { drop(true); mode = 'orbit'; lens(); put({ ...to, r: to.r * 1.25, cut: 12 }); }
    mode = 'orbit'; fly(to, dur);
  }

  // ---------- прогулка
  const me = { x: 0, y: 0, z: 0 }, look = { yaw: 0, pitch: 0 }, aim = { yaw: 0, pitch: 0 }, vel = new THREE.Vector2(), keys = new Set(), stick = { x: 0, y: 0 }; let eye = 0, bob = 0, goal = null, best = Infinity, stuck = 0, down = null;
  const state = { held: false, tv: false, room: '', near: false }, tell = () => onWalk({ ...state });
  function enter(place) {
    const [x, y, z, yaw, pitch] = PLACES[place]; stop(); if (mode !== 'walk') { mode = 'walk'; controls.enabled = false; } Object.assign(me, { x, y, z }); me.z = free(x, y, z) ?? z; eye = me.z; look.yaw = aim.yaw = yaw * RAD; look.pitch = aim.pitch = pitch * RAD; vel.set(0, 0); goal = null; knife.constant = 12; lens(); sense(); canvas.focus();
  }
  const roomAt = () => { const k = me.z > 3.6 ? 1 : 0; if (me.z > .4) for (const [n, a, b, c, d] of plan.floors[k].rooms) if (me.x > a && me.x < c && me.y > b && me.y < d) return n; return me.z > 3.6 ? (me.x > 3 ? 'Roof terrace' : 'Balcony') : me.z > .4 ? 'Aivan' : me.y < -18 ? 'Street' : 'Garden'; };
  function sense() { const room = roomAt(), near = state.held || Math.hypot(me.x + 5.05, me.y - 7.3) < 4.6 && me.z < 1 && room === 'Living room'; if (room !== state.room || near !== state.near) { state.room = room; state.near = near; tell(); } }
  const indoors = () => me.z > .4 && plan.floors[me.z > 3.6 ? 1 : 0].rooms.some(([, a, b, c, d]) => me.x > a && me.x < c && me.y > b && me.y < d);
  const KEY = { KeyW: [0, 1], ArrowUp: [0, 1], KeyS: [0, -1], ArrowDown: [0, -1], KeyA: [-1, 0], ArrowLeft: [-1, 0], KeyD: [1, 0], ArrowRight: [1, 0] };
  function step(dt) {
    let ix = stick.x, iy = stick.y; for (const k of keys) if (KEY[k]) { ix += KEY[k][0]; iy += KEY[k][1]; }
    const w = new THREE.Vector2(), run = keys.has('ShiftLeft') || keys.has('ShiftRight') ? 4.2 : me.z < .3 ? 2.6 : 2, l = Math.hypot(ix, iy);
    if (l > .05) { goal = null; const s = Math.sin(look.yaw), c = Math.cos(look.yaw); w.set(ix * c - iy * s, ix * s + iy * c).multiplyScalar(run * Math.min(1, l) / l); }
    else if (goal) { w.set(goal.x - me.x, goal.y - me.y); const d = w.length(); if (d < best - .01) { best = d; stuck = 0; } else stuck += dt; if (d < .08 || stuck > .6) { goal = null; w.set(0, 0); } else w.setLength(Math.min(run, d * 2.6)); }
    vel.lerp(w, 1 - Math.exp(-dt * 9)); if (vel.length() > .01) { move(me, vel.x * dt, vel.y * dt); bob += vel.length() * dt; sense(); }
    const f = 1 - Math.exp(-dt * 16); look.yaw += (aim.yaw - look.yaw) * f; look.pitch += (aim.pitch - look.pitch) * f; eye += (me.z - eye) * (1 - Math.exp(-dt * 11));
    camera.position.set(me.x, eye + EYE + (calm ? 0 : Math.sin(bob * 7) * .012 * Math.min(1, vel.length())), -me.y); camera.rotation.set(look.pitch, look.yaw, 0, 'YXZ');
  }
  // клик: пульт, экран или место на полу
  const caster = new THREE.Raycaster(), ptr = new THREE.Vector2(), pad = new THREE.Mesh(new THREE.BoxGeometry(.2, .14, .34), new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false })); remote.add(pad);
  function hit(e) {
    ptr.set(e.clientX / innerWidth * 2 - 1, 1 - e.clientY / innerHeight * 2); caster.setFromCamera(ptr, camera); const o = caster.ray.origin, d = caster.ray.direction, w = ray({ x: o.x, y: -o.z, z: o.y }, { x: d.x, y: -d.z, z: d.y });
    const t = caster.intersectObjects([pad, parts.screen], true)[0]; if (t && (t.object === pad ? state.near : state.held) && t.distance < (w?.t ?? 99) + .25) return { on: t.object === pad ? 'remote' : 'screen' };
    return w && w.top ? { on: 'floor', x: w.x, y: w.y } : null;
  }
  canvas.addEventListener('pointerdown', e => {
    if (mode === 'orbit') { if (shot) { stop(); knife.constant = VIEWS[view].cut; controls.enabled = true; } onTouch(); return; }
    if (mode !== 'walk' || down) return; down = { id: e.pointerId, x: e.clientX, y: e.clientY, sx: e.clientX, sy: e.clientY }; try { canvas.setPointerCapture(e.pointerId); } catch { /* указатель уже отпущен */ }
  }, true);
  canvas.addEventListener('pointermove', e => {
    if (mode !== 'walk') return; if (!down) { if (state.near) canvas.classList.toggle('hot', /remote|screen/.test(hit(e)?.on)); return; } if (e.pointerId !== down.id) return;
    if (Math.hypot(e.clientX - down.sx, e.clientY - down.sy) > 6) down.drag = true;
    if (down.drag) { const k = (phone ? 3.4 : 2.6) / innerHeight; aim.yaw += (e.clientX - down.x) * k; aim.pitch = THREE.MathUtils.clamp(aim.pitch + (e.clientY - down.y) * k, -1.3, 1.3); } down.x = e.clientX; down.y = e.clientY;
  });
  const up = e => {
    if (!down || e.pointerId !== down.id) return; const click = !down.drag && e.type === 'pointerup'; down = null; onTouch(); if (!click || mode !== 'walk') return; const h = hit(e); if (!h) return;
    if (h.on === 'floor') { goal = h; best = Infinity; stuck = 0; } else if (h.on === 'screen' || state.held) toggleTV(); else take();
  };
  canvas.addEventListener('pointerup', up); canvas.addEventListener('pointercancel', up); canvas.addEventListener('wheel', () => { if (mode === 'orbit') onTouch(); }, { passive: true });
  addEventListener('keydown', e => {
    if (e.ctrlKey || e.metaKey || e.altKey || /SELECT|INPUT/.test(e.target.tagName)) return;
    if (mode === 'orbit' && e.target === canvas && /^Arrow(Left|Right)$/.test(e.code)) { e.preventDefault(); api.turn(e.code === 'ArrowLeft' ? -1 : 1); }
    if (mode !== 'walk') return; if (KEY[e.code] || /^Shift/.test(e.code)) { keys.add(e.code); if (KEY[e.code]) { e.preventDefault(); onTouch(); } } if (e.repeat) return;
    if ((e.code || e.key) === 'KeyE' || e.key === 'e') state.held ? toggleTV() : take(); if (e.code === 'KeyQ' || e.key === 'q') drop();
  });
  addEventListener('keyup', e => keys.delete(e.code)); addEventListener('blur', () => keys.clear());

  // ---------- пульт и телевизор
  const home = { p: remote.position.clone(), q: remote.quaternion.clone() }, dur = calm ? 0 : .8;
  function carry(parent, p, q, d = dur) { parent.attach(remote); gsap.killTweensOf(remote.position); const a = remote.quaternion.clone(), t = { k: 0 }; gsap.to(remote.position, { ...p, duration: d, ease: 'power3.inOut' }); gsap.to(t, { k: 1, duration: d, ease: 'power3.inOut', onUpdate: () => remote.quaternion.slerpQuaternions(a, q, t.k) }); }
  function take() { if (state.held || !state.near) return; state.held = true; tell(); carry(camera, { x: innerWidth < innerHeight ? .07 : .15, y: -.15, z: -.38 }, new THREE.Quaternion().setFromEuler(new THREE.Euler(.62, .22, -.08))); }
  function drop(fast) { if (!state.held) return; state.held = false; tell(); carry(gltf.scene, home.p, home.q, fast === true ? 0 : dur); }
  let audio;
  function toggleTV() {
    if (!state.held) return; state.tv = !state.tv; tell();
    audio ??= new AudioContext(); const o = audio.createOscillator(), g = audio.createGain(), t = audio.currentTime; o.frequency.setValueAtTime(state.tv ? 1500 : 1000, t); o.frequency.exponentialRampToValueAtTime(260, t + .035); g.gain.setValueAtTime(.09, t); g.gain.exponentialRampToValueAtTime(.0001, t + .06); o.connect(g).connect(audio.destination); o.start(t); o.stop(t + .07);
    gsap.killTweensOf(u.uPow); gsap.to(u.uPow, { value: state.tv ? 1 : 0, duration: calm ? 0 : state.tv ? 1.1 : .35, ease: state.tv ? 'power2.out' : 'power2.in' });
  }

  function lens() { const w = innerWidth < innerHeight; camera.fov = mode === 'walk' ? (w ? 76 : 64) : 36; camera.near = mode === 'walk' ? .06 : 1; camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); }
  function resize() { lens(); renderer.setPixelRatio(ratio); renderer.setSize(innerWidth, innerHeight, false); }
  addEventListener('resize', resize); resize();

  // ---------- подписи комнат на срезах
  const names = plan.floors.map((f, i) => f.rooms.map(([n, x0, y0, x1, y1]) => ({ n, p: new THREE.Vector3((x0 + x1) / 2, plan.z.floor[i] + .9, -(n === 'Hall' ? 7 : (y0 + y1) / 2)) }))), v3 = new THREE.Vector3();
  const labels = () => { const f = mode === 'orbit' && !shot && (view === '1' || view === '2') ? names[view - 1] : []; onLabels(f.map(({ n, p }) => { v3.copy(p).project(camera); return [n, (v3.x + 1) / 2 * innerWidth, (1 - v3.y) / 2 * innerHeight]; })); };

  const timer = new THREE.Timer(); timer.connect(document); let slow = 0, paused = false;
  function frame(ms) {
    timer.update(ms); const raw = timer.getDelta(), dt = Math.min(raw, .05); if (paused) return; const t = u.uTime.value += dt;
    if (mode === 'walk') step(dt);
    else if (!shot) { controls.maxPolarAngle = (84 - 14 * THREE.MathUtils.smoothstep(controls.getDistance(), 16, 40)) * RAD; controls.update(dt); if (controls.target.y < .3) controls.target.y = .3; }
    // мебель другого этажа не рисуем, когда её не видно
    const inn = mode === 'walk' && indoors(); parts.P2.visible = !inn || me.z > 1.4; parts.P1.visible = !inn || me.z < 3.6 || state.room === 'Hall'; parts.car.visible = !inn || me.x > 2;
    // глаз привыкает: в комнате картинка светлеет, на солнце темнеет
    const cut = knife.constant < 11, ex = inn ? 3 : 1.05; renderer.toneMappingExposure += (ex - renderer.toneMappingExposure) * (1 - Math.exp(-dt * 2.2)); u.uIn.value += ((cut ? 2.2 : 1) - u.uIn.value) * (1 - Math.exp(-dt * 4));
    u.uTV.value = u.uPow.value * (.85 + .06 * Math.sin(t * .7) + .04 * Math.sin(t * 2.3));
    for (const i of [1, 2]) parts['cap' + i].visible = Math.abs(knife.constant - VIEWS[i].cut) < .02;
    labels(); renderer.render(scene, camera);
    slow = raw > 1 / 34 && raw < 1 ? slow + 1 : Math.max(0, slow - 2);       // слабая видеокарта: понижаем чёткость, пока не станет плавно
    if (slow > 24 && ratio > .75) { ratio = Math.max(.75, ratio * .85); slow = 0; resize(); }
  }
  const api = { goto, enter, take, drop, toggleTV, stick, turn(k) { if (mode !== 'orbit') return; const s = now(); fly({ a: (Math.round((s.a / RAD - 24) / 45) + k) * 45 * RAD + 24 * RAD }, 1.1); }, pause(b) { paused = b; } };
  { const q = VIEWS.out, w = camera.aspect > 1.2; put({ x: q.t[0] - (w ? 7 : 0), y: q.t[1] + (w ? 2.5 : 5), z: q.t[2], r: q.r * 1.1 * wide(), a: -8 * RAD, p: 70 * RAD, cut: 12 }); }   // заголовок слева сверху, дом сдвинут от него
  canvas.tabIndex = 0;
  if (import.meta.env.DEV) window.__house = { api, renderer, scene, camera, controls, parts, u, me, look, aim, state, now, put, info: renderer.info, get mode() { return mode; }, get ratio() { return ratio; }, setRatio(r) { ratio = r; resize(); } };
  renderer.compile(scene, camera); renderer.setAnimationLoop(frame);
  return api;
}
