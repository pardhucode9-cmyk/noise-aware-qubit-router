// The chip: IBM Brisbane's real layout of 127 qubits and 144 connections.
// It lights up with the project's own saved results.
import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import { clamp, lerp, smooth } from './machine.js';

const GAP = 0.16;
const C = { idle: new THREE.Color(0.16, 0.26, 0.42), bad: new THREE.Color(2.1, 0.035, 0.02), blue: new THREE.Color(0.03, 0.34, 2.1), gold: new THREE.Color(1.9, 0.78, 0.07), white: new THREE.Color(0.55, 1.1, 2.3), dim: new THREE.Color(0.05, 0.08, 0.13), spark: new THREE.Color(1.15, 1.15, 1.15) };

function dieTexture() {
  const c = document.createElement('canvas'); c.width = c.height = 1024; const g = c.getContext('2d');
  const b = g.createLinearGradient(0, 0, 1024, 1024); b.addColorStop(0, '#0b1a33'); b.addColorStop(0.5, '#12264a'); b.addColorStop(1, '#0a1730'); g.fillStyle = b; g.fillRect(0, 0, 1024, 1024);
  g.strokeStyle = 'rgba(150,190,255,.10)'; g.lineWidth = 1;
  for (let i = 0; i < 1024; i += 8) { g.beginPath(); g.moveTo(i, 0); g.lineTo(i, 1024); g.moveTo(0, i); g.lineTo(1024, i); g.stroke(); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}

export function buildChip(machine, data, lite) {
  const g = new THREE.Group(), { M, flareTex } = machine; machine.root.add(g); g.userData.chip = true; g.scale.setScalar(0.5);
  const at = (q) => new THREE.Vector3((data.pos[q][0] - 7) * GAP, 0, (data.pos[q][1] - 6) * GAP);
  const add = (geo, mat, x = 0, y = 0, z = 0) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); g.add(m); return m; };

  // package: gold frame, dark board, die
  add(new RoundedBoxGeometry(3.7, 0.16, 3.4, 4, 0.06), M.goldSide, 0, -0.19);
  add(new RoundedBoxGeometry(3.3, 0.06, 3.0, 3, 0.03), new THREE.MeshStandardMaterial({ color: 0x0a0d13, metalness: 0.5, roughness: 0.45 }), 0, -0.1);
  add(new THREE.BoxGeometry(2.56, 0.05, 2.26), new THREE.MeshPhysicalMaterial({ map: dieTexture(), metalness: 0.12, roughness: 0.5, iridescence: 0.3, iridescenceIOR: 1.5, clearcoat: 0.55, clearcoatRoughness: 0.18, emissive: 0x0a2a66, emissiveIntensity: 0.5 }), 0, -0.055);
  for (const [w, d, x, z] of [[3.5, 0.1, 0, 1.58], [3.5, 0.1, 0, -1.58], [0.1, 3.06, 1.7, 0], [0.1, 3.06, -1.7, 0]]) add(new RoundedBoxGeometry(w, 0.14, d, 3, 0.03), M.goldBright, x, -0.06, z);

  // small repeated parts are merged into a few meshes to stay fast
  const gold = [], silver = [], box = (list, w, h, d, x, y, z, r = 0) => { const b = new THREE.BoxGeometry(w, h, d); b.rotateY(r); b.translate(x, y, z); list.push(b); };
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) { const s = new THREE.CylinderGeometry(0.07, 0.07, 0.05, 6); s.translate(sx * 1.7, 0.03, sz * 1.58); silver.push(s); }
  // bond wires and board tracks around the die
  const along = lite ? 34 : 58;
  for (let i = 0; i < along; i++) for (const s of [-1, 1]) {
    const x = lerp(-1.2, 1.2, i / (along - 1)), z = lerp(-1.05, 1.05, i / (along - 1));
    box(gold, 0.012, 0.006, 0.26, x, -0.066, s * 1.33); box(gold, 0.26, 0.006, 0.012, s * 1.47, -0.066, z);
    const arc = (a, b, c) => silver.push(new THREE.TubeGeometry(new THREE.QuadraticBezierCurve3(a, b, c), 5, 0.0035, 4));
    arc(new THREE.Vector3(x, -0.03, s * 1.1), new THREE.Vector3(x, 0.05, s * 1.16), new THREE.Vector3(x, -0.06, s * 1.22));
    arc(new THREE.Vector3(s * 1.25, -0.03, z), new THREE.Vector3(s * 1.31, 0.05, z), new THREE.Vector3(s * 1.37, -0.06, z));
  }
  // connectors on the frame
  for (let i = 0; i < 9; i++) for (const s of [-1, 1]) { const c = new THREE.CylinderGeometry(0.05, 0.06, 0.16, 16); c.translate(lerp(-1.45, 1.45, i / 8), 0.03, s * 1.58); gold.push(c); }
  // readout resonators: the little snakes next to each qubit
  data.pos.forEach((_, q) => {
    const p = at(q), s = q % 2 ? 1 : -1;
    for (let k = 0; k < 4; k++) { box(silver, 0.045, 0.003, 0.004, p.x + 0.058, -0.028, p.z + s * (0.03 + k * 0.013)); if (k < 3) box(silver, 0.004, 0.003, 0.013, p.x + 0.058 + (k % 2 ? -0.0225 : 0.0225), -0.028, p.z + s * (0.0365 + k * 0.013)); }
  });
  add(mergeGeometries(gold), M.goldBright); add(mergeGeometries(silver), M.silver);

  // qubits: cross-shaped metal islands
  const n = data.pos.length, cross = mergeGeometries([new THREE.BoxGeometry(0.066, 0.012, 0.022), new THREE.BoxGeometry(0.022, 0.012, 0.066), new THREE.CylinderGeometry(0.02, 0.02, 0.018, 16)]);
  const qubits = new THREE.InstancedMesh(cross, new THREE.MeshStandardMaterial({ metalness: 1, roughness: 0.2 }), n);
  const halo = new THREE.InstancedMesh(new THREE.TorusGeometry(0.045, 0.0035, 6, 36).rotateX(Math.PI / 2), new THREE.MeshBasicMaterial(), n);
  const m = new THREE.Matrix4(), col = new THREE.Color();
  for (let q = 0; q < n; q++) { const p = at(q); m.makeTranslation(p.x, -0.018, p.z); qubits.setMatrixAt(q, m); qubits.setColorAt(q, col.set(0xffc35a)); halo.setMatrixAt(q, m); halo.setColorAt(q, C.idle); }
  g.add(qubits, halo);

  // connections
  const L = data.links.length, links = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshBasicMaterial(), L);
  links.instanceMatrix.setUsage(THREE.DynamicDrawUsage); g.add(links);
  const ends = data.links.map(([a, b]) => [at(a), at(b)]), index = new Map(data.links.map(([a, b], i) => [`${a}-${b}`, i]));
  const width = new Float32Array(L).fill(0.009), now = data.links.map(() => C.idle.clone()), want = data.links.map(() => C.idle.clone()), wantW = new Float32Array(L).fill(0.009);
  const Q = new THREE.Quaternion(), S = new THREE.Vector3(), P = new THREE.Vector3();
  const route = (name) => data.example.routes[name].cnots.map(([a, b, k]) => { const x = data.example.qubits[a], y = data.example.qubits[b]; return { i: index.get(`${Math.min(x, y)}-${Math.max(x, y)}`), k }; });
  const routes = { fewest: route('cpsat-swaps'), aware: route('cpsat-noise') };
  const patch = new Set(data.example.qubits), badSet = new Set(data.bad), batchOf = new Map(); data.batches.forEach((b, k) => b.forEach((i) => batchOf.set(i, k)));
  const routeSet = { fewest: new Map(routes.fewest.map((r) => [r.i, r.k])), aware: new Map(routes.aware.map((r) => [r.i, r.k])) };

  // light pulses that run along connections
  const dots = [], MAX = 64;
  const dotMesh = new THREE.InstancedMesh(new THREE.SphereGeometry(0.0095, 12, 8), new THREE.MeshBasicMaterial(), MAX); dotMesh.frustumCulled = false; g.add(dotMesh);
  const lamp = new THREE.PointLight(0x7db7ff, 0, 4, 1.5); lamp.position.set(0, 0.5, 0); g.add(lamp);
  const flash = new THREE.Sprite(new THREE.SpriteMaterial({ map: flareTex, blending: THREE.AdditiveBlending, depthWrite: false, depthTest: false, transparent: true })); flash.position.set(0.9, 0.2, 0.5); g.add(flash);

  let mode = 'rest', batch = 0;
  function setMode(next, b = 0) { if (next === mode && b === batch) return; mode = next; batch = b; }
  function aim(time) {
    for (let i = 0; i < L; i++) {
      let c = C.idle, w = 0.009;
      if (mode === 'bad') { c = badSet.has(i) ? C.bad : C.idle; w = badSet.has(i) ? 0.024 : 0.008; }
      else if (mode === 'fewest' || mode === 'aware') {
        const k = routeSet[mode].get(i); c = C.dim; w = 0.006;
        if (k) { c = mode === 'aware' ? C.gold : badSet.has(i) ? C.bad : C.blue; w = 0.01 + 0.0034 * k; } else if (badSet.has(i)) { c = C.bad; w = 0.009; }
      } else if (mode === 'check') { const k = batchOf.get(i); c = k === batch ? C.white : k < batch ? (badSet.has(i) ? C.bad : C.idle) : C.dim; w = k === batch ? 0.02 : k < batch && badSet.has(i) ? 0.02 : 0.008; }
      want[i].copy(c); wantW[i] = w;
      if (c === C.bad) want[i].multiplyScalar(0.72 + 0.28 * Math.sin(time * 6 + i));
    }
  }
  function update(time, dt, arrive) {
    aim(time); const k = 1 - Math.exp(-dt * 9);
    for (let i = 0; i < L; i++) {
      now[i].lerp(want[i], k); width[i] += (wantW[i] - width[i]) * k; const [a, b] = ends[i];
      const flat = Math.abs(a.x - b.x) > Math.abs(a.z - b.z); S.set(flat ? GAP - 0.07 : width[i], 0.006 + width[i] * 0.3, flat ? width[i] : GAP - 0.07);
      m.compose(P.addVectors(a, b).multiplyScalar(0.5).setY(-0.02), Q, S); links.setMatrixAt(i, m); links.setColorAt(i, now[i]);
    }
    links.instanceMatrix.needsUpdate = true; links.instanceColor.needsUpdate = true;
    for (let q = 0; q < n; q++) { const on = (mode === 'fewest' || mode === 'aware') ? patch.has(q) : true; halo.setColorAt(q, on && mode !== 'rest' ? (mode === 'aware' ? C.gold : mode === 'fewest' ? C.blue : C.idle) : C.dim); }
    halo.instanceColor.needsUpdate = true;
    dots.length = 0;
    if (mode === 'fewest' || mode === 'aware') for (const r of routes[mode]) for (let j = 0; j < r.k; j++) dots.push([r.i, (time * 0.55 + j / r.k) % 1, C.spark]);
    if (mode === 'check') data.batches[batch].forEach((i) => dots.push([i, (time * 0.9 + i * 0.13) % 1, C.white]));
    for (let j = 0; j < MAX; j++) { const d = dots[j]; if (d) { const [a, b] = ends[d[0]]; P.lerpVectors(a, b, d[1]).setY(0.004); m.makeTranslation(P.x, P.y, P.z); dotMesh.setColorAt(j, d[2]); } else m.makeScale(0, 0, 0); dotMesh.setMatrixAt(j, m); }
    dotMesh.instanceMatrix.needsUpdate = true; if (dotMesh.instanceColor) dotMesh.instanceColor.needsUpdate = true;
    const f = Math.sin(Math.PI * clamp(arrive)); flash.scale.setScalar(0.01 + 3.4 * f); flash.material.opacity = 0.75 * f; lamp.intensity = 4 * f;
  }
  const center = new THREE.Vector3(); data.example.qubits.forEach((q) => center.add(at(q))); center.multiplyScalar(1 / data.example.qubits.length);
  return { group: g, setMode, update, patchCenter: center, qubits, at };
}
