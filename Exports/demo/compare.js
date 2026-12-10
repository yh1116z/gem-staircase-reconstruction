// Before / after viewer: baseline scene (v0.1-baseline) vs polished v2, one shared camera.
// Both models use the gem-great-hall-demo-v1 frame (metres, Y up), so they overlay exactly.
// Modes: Slider (drag the split), Side by side (two halves, same camera), Flip (whole view, Space key).
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';

const OLD = '../gem_environment_draco.glb', NEW = '../gem_polished_draco.glb';
const VIEWS = [
  { name: 'Overview (cut-away)', pos: [-13.02, 110, -81.43], target: [-20.36, 5.55, 3.26] },
  { name: 'Ground hall towards the stairs', pos: [34.87, 1.94, 3.02], target: [-10.39, 6.2, 4.12] },
  { name: 'Lower flight from the bottom', pos: [7.01, 1.61, -11.44], target: [-19.24, 8.05, -9.7] },
  { name: 'Shared landing to the upper flights', pos: [-31.18, 8.9, 12.36], target: [-56.95, 13.6, 20.16] },
  { name: 'Upper flights', pos: [-48.72, 10.02, 17.86], target: [-72.15, 15.73, 21.86] },
  { name: 'Looking back down', pos: [-71.9, 14.96, 18.87], target: [-10.39, 0.2, 4.12] },
  { name: 'Along the clerestory wall', pos: [-8.0, 3.65, 34.44], target: [-43.65, 15.36, 40.38] },
  { name: 'Close-up: relief shrine', pos: [-68.976, 14.72, 30.284], target: [-72.26, 14.32, 30.0] },
  { name: 'Close-up: open naos', pos: [-72.321, 15.17, 27.125], target: [-76.88, 14.77, 26.73] },
  { name: 'Close-up: gateway with sphinxes', pos: [-31.784, 9.71, -0.382], target: [-37.65, 9.31, -0.89] },
  { name: 'Close-up: column kiosk', pos: [-43.607, 11.9, 21.239], target: [-51.45, 11.5, 20.56] },
  { name: 'Close-up: seated statue', pos: [-9.272, 6.74, -13.296], target: [-14.74, 6.34, -13.77] },
];
const $ = (id) => document.getElementById(id);
const cmp = window.__cmp = { loaded: false };

const renderer = new THREE.WebGLRenderer({ canvas: $('c'), antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2)); renderer.setSize(innerWidth, innerHeight);
renderer.outputColorSpace = THREE.SRGBColorSpace; renderer.setScissorTest(true);
const camera = new THREE.PerspectiveCamera(55, innerWidth / innerHeight, 0.1, 800);
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true; controls.dampingFactor = 0.08; controls.maxPolarAngle = Math.PI * 0.495;

function makeScene() {   // identical lighting in both (only the polished architecture is lit; scans are unlit photo colour)
  const s = new THREE.Scene(); s.background = new THREE.Color(0x1b1a18);
  s.add(new THREE.HemisphereLight(0xfff6e8, 0xcfc0a4, 1.6));
  const sun = new THREE.DirectionalLight(0xfff1dc, 1.1); sun.position.set(25, 60, 40); s.add(sun);
  const bounce = new THREE.DirectionalLight(0xffe9cc, 0.9); bounce.position.set(-20, -40, -30); s.add(bounce);
  return s;
}
const sceneOld = makeScene(), sceneNew = makeScene();

const loader = new GLTFLoader();
const draco = new DRACOLoader(); draco.setDecoderPath('https://unpkg.com/three@0.160.0/examples/jsm/libs/draco/gltf/');
loader.setDRACOLoader(draco);
const prog = { [OLD]: 0, [NEW]: 0 }, tot = { [OLD]: 1, [NEW]: 1 };
const load = (url) => new Promise((res, rej) => loader.load(url, res, (e) => {
  prog[url] = e.loaded; if (e.total) tot[url] = e.total;
  const done = prog[OLD] + prog[NEW], all = tot[OLD] + tot[NEW];
  $('pb').style.width = (100 * done / all).toFixed(0) + '%'; $('lt').textContent = `Loading both scenes… ${(done / 1048576).toFixed(0)} MB`;
}, rej));
const t0 = performance.now();
const [gOld, gNew] = await Promise.all([load(OLD), load(NEW)]);
sceneOld.add(gOld.scene); sceneNew.add(gNew.scene);
for (const n of ['scan_outside_room', 'scan_floor_surface']) { const o = gNew.scene.getObjectByName(n); if (o) o.visible = false; }   // as in the polished demo defaults
cmp.loadMs = Math.round(performance.now() - t0);
$('loading').remove();

// ---------- views
const sel = $('view');
VIEWS.forEach((v, i) => sel.add(new Option(v.name, i)));
function view(pos, target) { camera.position.set(...pos); controls.target.set(...target); controls.update(); }
sel.addEventListener('change', () => { const v = VIEWS[+sel.value]; view(v.pos, v.target); });
view(VIEWS[2].pos, VIEWS[2].target); sel.value = 2;
cmp.view = view; cmp.views = VIEWS.length;

// ---------- modes
let mode = 'slider', split = 0.5, flipped = false;
function setMode(m) {
  mode = m; document.body.className = m === 'slider' ? '' : m;
  for (const [id, k] of [['mSlider', 'slider'], ['mSide', 'side'], ['mFlip', 'flip']]) $(id).classList.toggle('on', k === m);
  if (m === 'flip') flipped = false;
  layout();
}
$('mSlider').onclick = () => setMode('slider'); $('mSide').onclick = () => setMode('side');
$('mFlip').onclick = () => { if (mode === 'flip') { flipped = !flipped; layout(); } else setMode('flip'); };
addEventListener('keydown', (e) => { if (e.code === 'Space' && mode === 'flip') { e.preventDefault(); flipped = !flipped; layout(); } });
cmp.setMode = setMode; cmp.setSplit = (x) => { split = x; layout(); }; cmp.flip = () => { flipped = !flipped; layout(); };

function layout() {
  const x = (mode === 'side' ? 0.5 : split) * innerWidth;
  $('divider').style.left = x + 'px'; $('handle').style.left = x + 'px';
  $('divider').style.display = mode === 'flip' ? 'none' : '';
  $('tagL').style.display = mode === 'flip' && flipped ? 'none' : '';
  $('tagR').style.display = mode === 'flip' && !flipped ? 'none' : '';
  if (mode === 'flip') { $('tagL').style.left = '14px'; $('tagR').style.right = '14px'; }
}
// drag the split
let dragging = false;
$('handle').addEventListener('pointerdown', (e) => { dragging = true; controls.enabled = false; $('handle').setPointerCapture(e.pointerId); });
$('handle').addEventListener('pointermove', (e) => { if (dragging) { split = Math.min(0.98, Math.max(0.02, e.clientX / innerWidth)); layout(); } });
$('handle').addEventListener('pointerup', () => { dragging = false; controls.enabled = true; });
addEventListener('resize', () => { renderer.setSize(innerWidth, innerHeight); layout(); });
layout();

// ---------- render
function draw(scene, x, w, aspect) {
  renderer.setViewport(x, 0, w, innerHeight); renderer.setScissor(x, 0, w, innerHeight);
  camera.aspect = aspect; camera.updateProjectionMatrix(); renderer.render(scene, camera);
}
let frames = 0, fpsT = performance.now();
renderer.setAnimationLoop(() => {
  controls.update();
  const W = innerWidth, H = innerHeight;
  if (mode === 'flip') draw(flipped ? sceneNew : sceneOld, 0, W, W / H);
  else if (mode === 'side') { draw(sceneOld, 0, Math.floor(W / 2), (W / 2) / H); draw(sceneNew, Math.floor(W / 2), W - Math.floor(W / 2), (W / 2) / H); }
  else {   // slider: same full-width projection, each scene shown on its side of the split
    const sx = Math.round(split * W);
    camera.aspect = W / H; camera.updateProjectionMatrix();
    renderer.setViewport(0, 0, W, H);
    renderer.setScissor(0, 0, sx, H); renderer.render(sceneOld, camera);
    renderer.setScissor(sx, 0, W - sx, H); renderer.render(sceneNew, camera);
  }
  frames++; const now = performance.now();
  if (now - fpsT > 1000) { cmp.fps = Math.round(frames * 1000 / (now - fpsT)); frames = 0; fpsT = now; }
  cmp.loaded = true;
});
