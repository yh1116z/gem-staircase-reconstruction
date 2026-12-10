// GEM Grand Staircase navigation demo (three.js r160).
// Environment, route and exhibits all use the gem-great-hall-demo-v1 frame (metres, Y up),
// so JSON positions are used directly as three.js world coordinates.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';

const MODEL = new URLSearchParams(location.search).get('model') || '../gem_polished_draco.glb';
const META = '../gem_polished_coordinates.json';
const EST_TINT = new THREE.Color(0xff8a3d);
const ROUTE_COLOR = 0x31c4f3, EXHIBIT_COLOR = 0xe3b04b;

const $ = (id) => document.getElementById(id);
const demo = window.__demo = { loaded: false };

// ---------- renderer / scene
const renderer = new THREE.WebGLRenderer({ canvas: $('c'), antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.setSize(innerWidth, innerHeight);
renderer.outputColorSpace = THREE.SRGBColorSpace;
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x1b1a18);
const camera = new THREE.PerspectiveCamera(55, innerWidth / innerHeight, 0.1, 800);
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true; controls.dampingFactor = 0.08; controls.maxPolarAngle = Math.PI * 0.495;
// Lighting only affects the architecture layer (scan + completion are unlit with their photo colours).
scene.add(new THREE.HemisphereLight(0xfff6e8, 0xcfc0a4, 1.6));
const sun = new THREE.DirectionalLight(0xfff1dc, 1.1); sun.position.set(25, 60, 40); scene.add(sun);          // daylight through the clerestory (+z side)
const bounce = new THREE.DirectionalLight(0xffe9cc, 0.9); bounce.position.set(-20, -40, -30); scene.add(bounce); // floor bounce: makes the ceiling facets read
addEventListener('resize', () => { camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); renderer.setSize(innerWidth, innerHeight); });

// ---------- load metadata + model
const meta = await (await fetch(META)).json();
const loader = new GLTFLoader();
const draco = new DRACOLoader(); draco.setDecoderPath('https://unpkg.com/three@0.160.0/examples/jsm/libs/draco/gltf/');
loader.setDRACOLoader(draco);
const t0 = performance.now();
const gltf = await new Promise((res, rej) => loader.load(MODEL, res,
  (e) => { if (e.total) $('bar').firstElementChild.style.width = (100 * e.loaded / e.total).toFixed(0) + '%';
           $('lt').textContent = `Loading scan… ${(e.loaded / 1048576).toFixed(1)} MB`; }, rej));
demo.loadMs = Math.round(performance.now() - t0);
const env = gltf.scene; scene.add(env);
$('loading').remove();

// layers
const layers = {};
const LAYER_NAMES = ['scan_objects', 'scan_floor_surface', 'completion', 'architecture_stairs', 'architecture_walls', 'architecture_clerestory', 'architecture_ceiling'];
for (const name of LAYER_NAMES) layers[name] = env.getObjectByName(name);
const estMats = [];
// estimated layers (tintable). Walls/ceiling stay single-sided so the overview sees inside like a cut-away model.
for (const k of ['completion', 'architecture_walls', 'architecture_clerestory', 'architecture_ceiling']) {
  layers[k]?.traverse(o => { if (o.isMesh) { o.material = o.material.clone(); /* mirrored parts share the scan's texture material: clone so tint never touches the real scan */ o.material.userData.base = o.material.color.clone(); estMats.push(o.material); } });
}
{ const o = env.getObjectByName('scan_outside_room'); if (o) o.visible = false; }
if (layers.scan_floor_surface) layers.scan_floor_surface.visible = false;
document.querySelectorAll('input[data-layer]').forEach(cb => cb.addEventListener('change', () => {
  const l = layers[cb.dataset.layer]; if (l) l.visible = cb.checked;
}));
$('tint').addEventListener('change', (e) => estMats.forEach(m => m.color.copy(e.target.checked ? EST_TINT : m.userData.base)));

let tris = 0; env.traverse(o => { if (o.isMesh) tris += (o.geometry.index ? o.geometry.index.count : o.geometry.attributes.position.count) / 3; });
demo.tris = tris;

// ---------- route
const nodes = meta.navigation.nodes.map(n => new THREE.Vector3(...n.position));
demo.routeNodes = nodes.length;
const routeGroup = new THREE.Group(); scene.add(routeGroup);
const arrowGeo = new THREE.ConeGeometry(0.28, 0.7, 14); arrowGeo.rotateX(Math.PI / 2);   // points along +Z
const routeMat = new THREE.MeshBasicMaterial({ color: ROUTE_COLOR });
const arrowMat = new THREE.MeshBasicMaterial({ color: 0xffffff });
let active = null;   // { curve, length, arrows }
function showRoute(points) {
  clearRoute();
  const lifted = points.map(p => p.clone().add(new THREE.Vector3(0, 0.12, 0)));
  const curve = new THREE.CatmullRomCurve3(lifted, false, 'centripetal');
  const length = curve.getLength();
  const tube = new THREE.Mesh(new THREE.TubeGeometry(curve, Math.max(20, Math.round(length * 2)), 0.09, 8, false), routeMat);
  routeGroup.add(tube);
  const n = Math.max(2, Math.floor(length / 3)); const arrows = [];
  for (let i = 0; i < n; i++) { const a = new THREE.Mesh(arrowGeo, arrowMat); a.position.y = 0.15; routeGroup.add(a); arrows.push(a); }
  const end = new THREE.Mesh(new THREE.TorusGeometry(0.6, 0.07, 8, 32), routeMat); end.rotation.x = Math.PI / 2;
  end.position.copy(lifted[lifted.length - 1]); routeGroup.add(end);
  active = { curve, length, arrows };
  demo.activeRouteLength = +length.toFixed(1);
  return active;
}
function clearRoute() { routeGroup.clear(); active = null; demo.activeRouteLength = 0; }
function animateArrows(t) {
  if (!active) return;
  const { curve, arrows } = active; const n = arrows.length;
  for (let i = 0; i < n; i++) {
    const u = ((i / n) + t * 0.05) % 1;
    const p = curve.getPointAt(u), d = curve.getTangentAt(u);
    arrows[i].position.set(p.x, p.y + 0.12, p.z); arrows[i].lookAt(p.x + d.x, p.y + 0.12 + d.y, p.z + d.z);
  }
}

// ---------- exhibits
const exGroup = new THREE.Group(); scene.add(exGroup);
const headGeo = new THREE.SphereGeometry(0.28, 16, 12), poleGeo = new THREE.CylinderGeometry(0.035, 0.035, 1, 6);
const exMat = new THREE.MeshBasicMaterial({ color: EXHIBIT_COLOR }), exSel = new THREE.MeshBasicMaterial({ color: 0xffffff });
const heads = [];
const exhibits = meta.points_of_interest.map((e, i) => {
  const base = new THREE.Vector3(...e.position); const topY = Math.max(e.top_height, base.y + 1.2) + 0.6;
  const pole = new THREE.Mesh(poleGeo, exMat); pole.scale.y = topY - base.y; pole.position.set(base.x, (base.y + topY) / 2, base.z);
  const head = new THREE.Mesh(headGeo, exMat); head.position.set(base.x, topY, base.z); head.userData.index = i;
  exGroup.add(pole, head); heads.push(head);
  // nearest route node (prefer horizontal distance)
  let best = 0, bd = Infinity;
  nodes.forEach((n, k) => { const d = Math.hypot(n.x - base.x, n.z - base.z) + 2 * Math.abs(n.y - base.y); if (d < bd) { bd = d; best = k; } });
  return { ...e, base, head, routeIndex: best, label: `${e.id.replace('exhibit_', 'Exhibit ')} · ${e.position[1] < 0.6 ? 'ground hall' : e.position[1] < 7.6 ? 'lower flight' : 'upper flights'} · ${e.object_height_m} m tall` };
});
demo.exhibits = exhibits.length;
$('showEx').addEventListener('change', (e) => exGroup.visible = e.target.checked);

// destinations
const dest = $('dest');
const special = [
  { value: 'landing', label: 'Shared landing (end of lower flight)', target: () => nodeNear(7.18) },
  { value: 'top', label: 'Top of upper flight', target: () => nodes.length - 1 },
];
for (const s of special) dest.add(new Option(s.label, s.value));
[...exhibits].sort((a, b) => a.routeIndex - b.routeIndex).forEach(e => dest.add(new Option(e.label, 'ex:' + exhibits.indexOf(e))));
dest.addEventListener('change', () => $('go').disabled = !dest.value);
function nodeNear(y) { let k = 0, bd = Infinity; nodes.forEach((n, i) => { const d = Math.abs(n.y - y); if (d < bd) { bd = d; k = i; } }); return k; }
function routeTo(value) {
  let pts;
  if (value.startsWith('ex:')) {
    const e = exhibits[+value.slice(3)];
    pts = nodes.slice(0, e.routeIndex + 1);
    const approach = e.base.clone(); const last = pts[pts.length - 1];
    const dir = approach.clone().sub(last); dir.y = 0; const dist = dir.length();
    if (dist > 1.2) { dir.setLength(dist - 1.0); pts.push(new THREE.Vector3(last.x + dir.x, e.base.y, last.z + dir.z)); }
    select(e);
  } else {
    const s = special.find(s => s.value === value); pts = nodes.slice(0, s.target() + 1);
  }
  if (pts.length < 2) pts = [nodes[0], nodes[1]];
  const r = showRoute(pts);
  const end = pts[pts.length - 1];
  flyTo(end.clone().add(new THREE.Vector3(14, 16, 14)), end);
  $('status').textContent = `Route: ${r.length.toFixed(0)} m, about ${Math.ceil(r.length / 1.2 / 60)} min walk`;
}
$('go').addEventListener('click', () => dest.value && routeTo(dest.value));
$('clear').addEventListener('click', () => { clearRoute(); select(null); $('status').textContent = ''; });

// selection + info panel
let selected = null;
function select(e) {
  if (selected) selected.head.material = exMat;
  selected = e;
  if (!e) { $('info').style.display = 'none'; return; }
  e.head.material = exSel;
  $('iTitle').textContent = e.id.replace('exhibit_', 'Exhibit ');
  $('iBody').innerHTML = `${e.kind}<br>Height ≈ ${e.object_height_m} m · ${Math.round(e.share_of_surface_completed * 100)} % of its surface completed (unscanned sides)<br>` +
    `Position (x, y, z): ${e.position.map(v => v.toFixed(2)).join(', ')} m`;
  $('info').style.display = 'block';
  $('iGo').onclick = () => { dest.value = 'ex:' + exhibits.indexOf(e); $('go').disabled = false; routeTo(dest.value); };
}
$('iClose').addEventListener('click', () => select(null));
const ray = new THREE.Raycaster(); const ndc = new THREE.Vector2(); let downAt = null;
renderer.domElement.addEventListener('pointerdown', (ev) => downAt = [ev.clientX, ev.clientY]);
renderer.domElement.addEventListener('pointerup', (ev) => {
  if (!downAt || Math.hypot(ev.clientX - downAt[0], ev.clientY - downAt[1]) > 6) return;
  ndc.set(ev.clientX / innerWidth * 2 - 1, -ev.clientY / innerHeight * 2 + 1);
  ray.setFromCamera(ndc, camera);
  const hit = exGroup.visible && ray.intersectObjects(heads, false)[0];
  if (hit) select(exhibits[hit.object.userData.index]);
});

// ---------- camera helpers, overview, tour
const box = new THREE.Box3().setFromObject(layers.scan_objects);
const center = box.getCenter(new THREE.Vector3()), size = box.getSize(new THREE.Vector3());
demo.bboxMin = box.min.toArray().map(v => +v.toFixed(2)); demo.bboxMax = box.max.toArray().map(v => +v.toFixed(2));
let fly = null;
function flyTo(pos, target, ms = 1400) { fly = { p0: camera.position.clone(), t0: controls.target.clone(), p1: pos, t1: target.clone(), s: performance.now(), ms }; }
function overview() { flyTo(new THREE.Vector3(center.x + size.x * 0.25, center.y + size.x * 0.55, center.z + size.z * 0.75), center); }
camera.position.set(center.x + size.x * 0.25, center.y + size.x * 0.55, center.z + size.z * 0.75); controls.target.copy(center); controls.update();
$('overview').addEventListener('click', () => { stopTour(); overview(); });

let tour = null;
const full = new THREE.CatmullRomCurve3(nodes.map(p => p.clone()), false, 'centripetal'); const fullLen = full.getLength();
function startTour() {
  showRoute(nodes); tour = { s: performance.now() }; controls.enabled = false; $('tour').textContent = '■ Stop';
}
function stopTour() { if (!tour) return; tour = null; controls.enabled = true; $('tour').textContent = '▶ Walk the staircase'; }
$('tour').addEventListener('click', () => tour ? stopTour() : startTour());

// ---------- loop
let frames = 0, fpsT = performance.now();
function loop(now) {
  requestAnimationFrame(loop);
  if (fly) {
    const k = Math.min(1, (now - fly.s) / fly.ms), e = k < .5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2;
    camera.position.lerpVectors(fly.p0, fly.p1, e); controls.target.lerpVectors(fly.t0, fly.t1, e); if (k >= 1) fly = null;
  }
  if (tour) {
    const dist = ((now - tour.s) / 1000) * 3.0;          // 3 m/s (accelerated walk)
    if (dist >= fullLen) stopTour();
    else {
      const u = dist / fullLen, ua = Math.min(1, (dist + 5) / fullLen);
      const p = full.getPointAt(u), a = full.getPointAt(ua);
      camera.position.set(p.x, p.y + 1.65, p.z); controls.target.set(a.x, a.y + 1.4, a.z); camera.lookAt(controls.target);
    }
  } else controls.update();
  animateArrows(now / 1000);
  renderer.render(scene, camera);
  frames++;
  if (now - fpsT > 2000) {
    demo.fps = Math.round(frames * 1000 / (now - fpsT)); frames = 0; fpsT = now;
    demo.drawCalls = renderer.info.render.calls; demo.textures = renderer.info.memory.textures;
    if (performance.memory) demo.jsHeapMB = Math.round(performance.memory.usedJSHeapSize / 1048576);
    if (!$('status').textContent.startsWith('Route')) $('status').textContent = `${(tris / 1000).toFixed(0)}k triangles · ${demo.fps} fps · loaded in ${(demo.loadMs / 1000).toFixed(1)} s`;
  }
}
requestAnimationFrame(loop);
demo.loaded = true;
demo.layers = Object.fromEntries(Object.entries(layers).map(([k, v]) => [k, !!v]));
demo.routeTo = routeTo; demo.select = (i) => select(exhibits[i]); demo.startTour = startTour; demo.stopTour = stopTour;
demo.view = (pos, target) => { stopTour(); fly = null; camera.position.set(...pos); controls.target.set(...target); controls.update(); };
