// Scroll drives everything: one number (how far down the page you are) decides the camera,
// how far the machine is taken apart, and what the chip shows. Stop scrolling and it stops.
import * as THREE from 'three';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js';
import { buildMachine, clamp, lerp, smooth } from './machine.js';
import { buildChip } from './chip.js';
import { startCursor } from './cursor.js';

const $ = (s) => document.querySelector(s), $$ = (s) => [...document.querySelectorAll(s)];
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
const data = JSON.parse($('#data').textContent);

startCursor(calm);
const seen = new IntersectionObserver((list) => list.forEach((e) => e.isIntersecting && (e.target.classList.add('in'), seen.unobserve(e.target))), { threshold: 0.2 });
$$('.reveal').forEach((el) => seen.observe(el));
$$('.hit').forEach((el) => {
  const tip = $('#tip'), show = () => { const r = el.getBoundingClientRect(); tip.textContent = el.dataset.tip; tip.style.opacity = 1; tip.style.left = clamp(r.left + r.width / 2 - tip.offsetWidth / 2, 8, innerWidth - tip.offsetWidth - 8) + 'px'; tip.style.top = Math.max(8, r.top - 40) + 'px'; }, hide = () => (tip.style.opacity = 0);
  el.addEventListener('pointerenter', show); el.addEventListener('focus', show); el.addEventListener('pointerleave', hide); el.addEventListener('blur', hide);
});

let renderer;
try { renderer = new THREE.WebGLRenderer({ canvas: $('#stage'), antialias: true, powerPreference: 'high-performance' }); } catch { /* no 3D here */ }
if (!renderer) document.documentElement.classList.add('no3d');
else run();

function run() {
  const fixed = location.hash === '#full-quality';
  const small = Math.min(innerWidth, innerHeight) < 600, lite = !fixed && (small || (navigator.hardwareConcurrency || 8) <= 4);
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05;
  const scene = new THREE.Scene(); scene.background = new THREE.Color(0x000000); scene.fog = new THREE.FogExp2(0x000000, 0.016);
  const camera = new THREE.PerspectiveCamera(38, 1, 0.02, 90);
  const machine = buildMachine(renderer, scene, lite), chip = buildChip(machine, data, lite);
  const composer = new EffectComposer(renderer, new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: lite ? 2 : 4 })), bloom = new UnrealBloomPass(new THREE.Vector2(256, 256), 0.3, 0.5, 1.15);
  composer.addPass(new RenderPass(scene, camera)); composer.addPass(bloom); composer.addPass(new OutputPass());

  let quality = Math.min(devicePixelRatio || 1, lite ? 1.4 : 1.75), W = 0, H = 0, tall = false;
  function resize() {
    const box = $('#stage').parentElement; W = box.clientWidth; H = box.clientHeight; tall = W < H;
    renderer.setPixelRatio(quality); renderer.setSize(W, H, false); composer.setPixelRatio(quality); composer.setSize(W, H);
    camera.aspect = W / H; camera.fov = tall ? 56 : 38; camera.updateProjectionMatrix(); dirty = true;
  }

  // ---------- where the page is ----------
  const acts = { zoom: $('#act-machine'), fly: $('#act-signal'), chip: $('#act-chip') };
  const through = (el) => { const r = el.getBoundingClientRect(); return clamp(-r.top / Math.max(1, r.height - (el === acts.chip ? innerHeight : 0))); };
  const goal = { zoom: 0, fly: 0, chip: 0 }, cur = { zoom: 0, fly: 0, chip: 0 };
  const steps = $$('.step'), N = steps.length, labels = $$('.part').map((el) => ({ el, y: +el.dataset.stage, r: +el.dataset.r, side: el.dataset.side }));
  const heads = $$('.say'), startBtn = $('#start'), tabs = $$('#tabs button'), bar = $('#progress');
  const V = (x, y, z) => new THREE.Vector3(x, y, z), pos = V(0, 0, 0), look = V(0, 0, 0), A = V(0, 0, 0), B = V(0, 0, 0), D = V(0, 0, 0), E = V(0, 0, 0);
  let shown = -1, parallaxX = 0, parallaxY = 0, px = 0, py = 0, dirty = true, visible = true;
  if (!calm) addEventListener('pointermove', (e) => { if (e.pointerType !== 'touch') { parallaxX = e.clientX / innerWidth - 0.5; parallaxY = e.clientY / innerHeight - 0.5; } }, { passive: true });

  // camera stops for the first act: [progress, angle, distance, height, look height, sideways shift]
  const shots = [[0, 0.95, 19, 1.9, 1.75, 1], [0.2, 1.5, 11, 2.7, 1.9, 0.95], [0.4, 2.35, 6.2, 1.75, 1.2, 1.05], [0.56, 3.1, 5.4, 0.35, 0.1, 1.05], [0.8, 4.2, 21, 2.6, 0.9, 0], [1, 4.75, 26, 3.6, 0.75, 0]];
  function machineShot(p) {
    let i = 0; while (i < shots.length - 2 && p > shots[i + 1][0]) i++;
    const a = shots[i], b = shots[i + 1], t = smooth(a[0], b[0], p), s = a.map((v, k) => lerp(v, b[k], t)), far = tall ? 1.18 : 1;
    pos.set(Math.cos(s[1]) * s[2] * far, s[3], Math.sin(s[1]) * s[2] * far); look.set(0, s[4], 0);
    if (!tall) { D.subVectors(look, pos).normalize(); E.set(-D.z, 0, D.x).normalize(); look.addScaledVector(E, -s[5] * s[2] * 0.17); } else look.y -= s[5] * 3.3;
  }
  const chipShots = [[0, 1.75, 1.5, 0], [0, 1.75, 0.75, 0], [1, 0.62, 0.42, 0.1], [1, 0.62, 0.42, -0.1], [0, 1.8, 0.9, 0]]; // [on patch?, height, back, sideways]
  function chipShot(x) {
    const i = clamp(Math.floor(x), 0, chipShots.length - 1), j = Math.min(i + 1, chipShots.length - 1), t = smooth(0.62, 1, x - i), far = tall ? 1.55 : 1, y = machine.chipY(1);
    const mix = (k) => lerp(chipShots[i][k], chipShots[j][k], t), on = mix(0);
    look.copy(chip.patchCenter).multiplyScalar(0.5 * on); look.y += y; pos.set(look.x + mix(3), y + mix(1) * far, look.z + mix(2) * far);
    if (!tall) { const s = lerp(0.5, 0.17, on); look.x -= s; pos.x -= s; } else { const s = lerp(0.42, 0.17, on); look.z += s; pos.z += s; }
  }

  function frame(time, dt) {
    const p = cur.zoom, f = cur.fly, c = cur.chip, e = smooth(0.52, 0.94, p);
    machine.setApart(e);
    const arrive = smooth(0.9, 1, f) * (1 - smooth(0.0, 0.045, c) * 0.999);
    if (f <= 0) { machineShot(p); camera.up.set(0, 1, 0); }
    else {
      // fly along the signal wire, a little behind the pulse
      const t = smooth(0, 1, f) * 0.25 + f * 0.75, head = clamp(t * 1.02 + 0.012), eye = clamp(t - 0.016, 0, 1), out = 0.17;
      machine.signal.at(eye, 1, A); machine.signal.at(clamp(eye + 0.045), 1, B);
      const ang = machine.PORT; A.x += Math.cos(ang) * out; A.z += Math.sin(ang) * out; A.y += 0.1;
      machineShot(1); const enter = smooth(0, 0.1, f); pos.lerp(A, enter); look.lerp(B, enter);
      const end = smooth(0.84, 1, f); if (end > 0) { A.copy(pos); B.copy(look); chipShot(c * N * 0.9999); pos.lerpVectors(A, pos, end); look.lerpVectors(B, look, end); }
      machine.setPulse(f < 0.995 ? head : 1, 1);
    }
    if (f <= 0) machine.setPulse(((time * 0.11) % 1.25) * (calm ? 0 : 1), e);
    const k = f > 0 && f < 1 ? 0.06 : 0.35 * smooth(0, 1, pos.distanceTo(look) / 12) + 0.05;
    camera.position.copy(pos); camera.position.x += px * k * 2; camera.position.y -= py * k * 2; camera.lookAt(look);
    if (f > 0.05 && f < 0.88) camera.rotateZ(Math.sin(f * 16) * 0.16);
    const step = clamp(Math.floor(c * N), 0, N - 1), inside = c * N - step;
    if (f > 0.97 || c > 0) chip.setMode(['rest', 'bad', 'fewest', 'aware', 'check'][step], step === 4 ? clamp(Math.floor(inside * 4.6), 0, 3) : 0); else chip.setMode('rest');
    machine.showAbove(f < 0.93);
    chip.group.position.y = machine.chipY(e); chip.update(time, dt, arrive);
    machine.flicker(calm ? 0 : time, e, f > 0.9 ? 0.25 : 1, camera.position);
    bloom.strength = lerp(0.3, 0.42, smooth(0.9, 1, f));
    words(p, f, c, e, step);
  }

  function words(p, f, c, e, step) {
    heads.forEach((el) => { const a = +el.dataset.from, b = +el.dataset.to, v = smooth(a - 0.05, a, p) * (1 - smooth(b, b + 0.05, p)) * (1 - smooth(0, 0.06, f)); el.style.opacity = v; el.style.visibility = v > 0.02 ? 'visible' : 'hidden'; el.style.transform = `translateY(${(1 - v) * 18}px)`; });
    const lab = smooth(0.72, 0.9, p) * (1 - smooth(0, 0.07, f));
    labels.forEach((l) => {
      const y = machine.stageY(Math.min(l.y, 5), e) + (l.y > 5 ? machine.chipY(e) - machine.stageY(5, e) : 0); A.set(0, y, 0).addScaledVector(D.set(1, 0, 0).applyQuaternion(camera.quaternion), (l.side === 'left' ? -1 : 1) * (l.r + 0.12)).project(camera);
      l.el.style.opacity = lab; l.el.style.visibility = lab > 0.02 ? 'visible' : 'hidden';
      l.el.style.transform = `translate(${((A.x + 1) / 2) * W}px,${((1 - A.y) / 2) * H}px)`;
    });
    const ready = p > 0.9 && f < 0.03; startBtn.classList.toggle('ready', ready); startBtn.tabIndex = ready ? 0 : -1;
    steps.forEach((el, i) => { const on = f > 0.98 && i === step; el.classList.toggle('on', on); el.inert = !on; });
    if (step !== shown) { shown = step; tabs.forEach((b, i) => { b.setAttribute('aria-current', i === step ? 'step' : 'false'); if (i === step) b.parentElement.scrollLeft = b.offsetLeft - b.parentElement.clientWidth / 2 + b.offsetWidth / 2; }); } $('#tabs').classList.toggle('on', f > 0.98); $('#shade').style.opacity = f > 0.9 ? 1 : 0.75 * (1 - lab);
  }

  // ---------- Start: travel down the wire by scrolling the page for you ----------
  let ride = null;
  const stopRide = () => { ride = null; };
  for (const ev of ['wheel', 'touchstart', 'keydown']) addEventListener(ev, stopRide, { passive: true });
  function glide(to, ms) { if (calm) { scrollTo(0, to); return; } ride = { from: scrollY, to, t: 0, ms }; }
  const topOf = (el) => el.getBoundingClientRect().top + scrollY;
  startBtn.addEventListener('click', () => glide(topOf(acts.chip) + 4, 11000));
  $$('#tabs button').forEach((b, i) => b.addEventListener('click', () => glide(topOf(acts.chip) + (acts.chip.offsetHeight - innerHeight) * ((i + 0.3) / N), 900)));

  // ---------- the loop ----------
  const io = new IntersectionObserver((l) => { l.forEach((x) => (visible = x.isIntersecting)); }); io.observe($('#film'));
  let before = performance.now(), slow = 0, count = 0;
  function tick(nowMs) {
    requestAnimationFrame(tick);
    const dt = Math.min(0.05, (nowMs - before) / 1000), real = nowMs - before; before = nowMs;
    if (ride) { ride.t += real; const t = clamp(ride.t / ride.ms), s = ride.ms > 2000 ? t * t * (3 - 2 * t) * 0.35 + t * 0.65 : 1 - Math.pow(1 - t, 3); scrollTo(0, lerp(ride.from, ride.to, s)); if (t >= 1) ride = null; }
    if (!visible || document.hidden) return;
    for (const k in acts) { goal[k] = through(acts[k]); cur[k] = calm ? goal[k] : lerp(cur[k], goal[k], 1 - Math.exp(-Math.min(0.3, real / 1000) * 8)); if (Math.abs(cur[k] - goal[k]) < 0.0004) cur[k] = goal[k]; }
    if (goal.fly <= 0 && cur.fly < 0.002) cur.fly = 0;
    px = lerp(px, parallaxX, 1 - Math.exp(-dt * 4)); py = lerp(py, parallaxY, 1 - Math.exp(-dt * 4));
    bar.style.transform = `scaleX(${(cur.zoom + cur.fly + cur.chip) / 3})`;
    frame(nowMs / 1000, dt); composer.render();
    // if this computer struggles, draw fewer pixels instead of stuttering
    if (!fixed && ++count > 20 && real < 400) { slow = lerp(slow, real, 0.06); if (slow > 34 && quality > 0.7) { quality *= 0.8; slow = 18; count = 0; resize(); if (quality < 0.9) bloom.enabled = quality > 0.75; } }
  }
  addEventListener('resize', resize); resize(); document.documentElement.classList.add('ready3d'); requestAnimationFrame(tick);
  window.__film = { cur, goal, machine, chip, camera, renderer }; // handy for testing
}
