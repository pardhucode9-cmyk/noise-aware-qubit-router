// The quantum computer: a dilution refrigerator, built from simple shapes.
// Every moving part has two positions, assembled (e = 0) and taken apart (e = 1).
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import { mergeGeometries, toCreasedNormals } from 'three/examples/jsm/utils/BufferGeometryUtils.js';

const V = (x, y, z) => new THREE.Vector3(x, y, z);
const polar = (a, r, y) => V(Math.cos(a) * r, y, Math.sin(a) * r);
export const lerp = (a, b, t) => a + (b - a) * t;
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };

// y, radius and thickness of each stage, warmest at the top
export const STAGES = [
  { y: 5.0, r: 2.55, h: 0.26, metal: 'steel' },
  { y: 3.55, r: 2.3, h: 0.16, metal: 'gold' },
  { y: 2.1, r: 2.05, h: 0.16, metal: 'gold' },
  { y: 0.75, r: 1.78, h: 0.14, metal: 'gold' },
  { y: -0.45, r: 1.56, h: 0.13, metal: 'gold' },
  { y: -1.65, r: 1.38, h: 0.16, metal: 'gold' },
];
const APART = [7.5, 5.1, 2.75, 0.5, -1.7, -3.8];
const CHIP_Y = [-2.75, -6.3];
const PORT = 0.42; // direction of the open port that the signal flies through
const PORT_R = 0.86;
const stageY = (i, e) => lerp(STAGES[i].y, APART[i], e);

// A small seeded random generator, so the machine looks the same on every visit
function seeded(s) { return () => ((s = (s * 16807) % 2147483647) - 1) / 2147483646; }

function brushed(rings) {
  const c = document.createElement('canvas'); c.width = c.height = 512;
  const g = c.getContext('2d'), rnd = seeded(7);
  g.fillStyle = '#8c8c8c'; g.fillRect(0, 0, 512, 512);
  for (let i = 0; i < 620; i++) {
    const v = 105 + rnd() * 90; g.strokeStyle = `rgba(${v},${v},${v},.35)`; g.lineWidth = 0.5 + rnd() * 1.4;
    g.beginPath();
    if (rings) g.arc(256, 256, rnd() * 362, 0, 7); else { const y = rnd() * 512; g.moveTo(0, y); g.lineTo(512, y); }
    g.stroke();
  }
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8;
  return t;
}

// Gold needs something to reflect: a dark studio with warm and cold light panels
function studio(renderer) {
  const s = new THREE.Scene(); s.background = new THREE.Color(0x020306);
  const panel = (color, power, w, h, x, y, z) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(power), side: 2 }));
    m.position.set(x, y, z); m.lookAt(0, 0, 0); s.add(m);
  };
  panel(0xffd39a, 7, 3, 12, -9, 3, 6); panel(0xfff1da, 12, 1.2, 14, 8, 2, 7); panel(0x3f8dff, 9, 1, 13, 11, 0, -5);
  panel(0x3f8dff, 8, 0.9, 12, -11, -1, -5); panel(0xffdca6, 1.7, 16, 7, 0, 11, 3); panel(0xffd08a, 1.1, 7, 5, 6, 10, -8);
  panel(0xffc27a, 1.7, 18, 9, 0, -11, 2); panel(0xffe0b0, 3, 2, 8, -7, -9, -6); panel(0xffc46b, 6, 0.6, 12, -3, 0, 12);
  panel(0xffffff, 8, 0.4, 10, 3.5, 1, 12); panel(0xffcf8a, 1.8, 4, 10, 0, 1, -13);
  const pm = new THREE.PMREMGenerator(renderer), t = pm.fromScene(s, 0.02).texture; pm.dispose();
  return t;
}

export function buildMachine(renderer, scene, lite) {
  const root = new THREE.Group(); scene.add(root);
  scene.environment = studio(renderer);
  const rnd = seeded(42), ringTex = brushed(true), lineTex = brushed(false);
  ringTex.repeat.set(0.2, 0.2); ringTex.offset.set(0.5, 0.5);
  const std = (color, roughness, extra = {}) => new THREE.MeshStandardMaterial({ color, metalness: 1, roughness, ...extra });
  const M = {
    gold: std(0xffb240, 0.58, { roughnessMap: ringTex, envMapIntensity: 0.45 }), goldSide: std(0xffb63f, 0.55, { roughnessMap: lineTex }),
    goldBright: std(0xffc65c, 0.16), steel: std(0xc9d0da, 0.5, { roughnessMap: ringTex }), silver: std(0xdfe7f2, 0.2),
    copper: std(0xe2854a, 0.28), dark: std(0x39424f, 0.4),
  };
  const ice = new THREE.MeshBasicMaterial({ color: new THREE.Color(0x4aa3ff).multiplyScalar(2.2) });
  const moving = []; // {obj, a, b, ra, rb, t0, t1}
  const move = (obj, a, b, spin = [0, 0, 0], t0 = 0, t1 = 1) => { root.add(obj); moving.push({ obj, a, b, spin, t0, t1 }); return obj; };
  const wireSlots = [];
  const WIRES = lite ? 16 : 34;
  for (let i = 0; i < WIRES; i++) {
    const a = PORT + 0.55 + (i / (WIRES - 1)) * (Math.PI * 2 - 1.1);
    wireSlots.push({ a, r: [1.17, 0.99, 1.08][i % 3] });
  }

  // ---------- stages: real plates with real holes ----------
  const seg = lite ? 64 : 120;
  const ports = [[PORT, PORT_R, 0.3], [PORT + 2.15, 0.62, 0.2], [PORT + 4.1, 0.62, 0.24]];
  const boltSpots = [], flanges = [], nuts = [];
  STAGES.forEach((s, i) => {
    const shape = new THREE.Shape(); shape.absarc(0, 0, s.r, 0, Math.PI * 2);
    const hole = (x, z, r) => { const p = new THREE.Path(), n = r > 0.1 ? 56 : 14; for (let k = 0; k <= n; k++) { const b = (-k / n) * Math.PI * 2, u = x + Math.cos(b) * r, v = -z + Math.sin(b) * r; if (k) p.lineTo(u, v); else p.moveTo(u, v); } shape.holes.push(p); };
    ports.forEach(([a, r, size]) => hole(Math.cos(a) * r, Math.sin(a) * r, size));
    wireSlots.forEach((w) => hole(Math.cos(w.a) * w.r, Math.sin(w.a) * w.r, 0.045));
    const n = 30 - i * 2; // lightening holes near the rim
    for (let k = 0; k < n; k++) { const a = (k + 0.5) / n * Math.PI * 2; if (s.r > 1.5) hole(Math.cos(a) * (s.r - 0.3), Math.sin(a) * (s.r - 0.3), 0.05); }
    let g = new THREE.ExtrudeGeometry(shape, { depth: s.h, bevelEnabled: true, bevelSize: 0.025, bevelThickness: 0.025, bevelSegments: 1, curveSegments: seg });
    g.rotateX(-Math.PI / 2); g.translate(0, -s.h / 2, 0);
    g = toCreasedNormals(g, 0.6); // round edges smoothly, but keep the flat faces perfectly flat
    { const at = g.attributes.position, nm = g.attributes.normal, cap = s.h / 2 + 0.024; for (let k = 0; k < at.count; k += 3) if (Math.abs(at.getY(k)) > cap && Math.abs(at.getY(k + 1)) > cap && Math.abs(at.getY(k + 2)) > cap) for (let j = k; j < k + 3; j++) nm.setXYZ(j, 0, Math.sign(at.getY(j)), 0); }
    const plate = new THREE.Group();
    plate.add(new THREE.Mesh(g, s.metal === 'steel' ? [M.steel, M.steel] : [M.gold, M.goldSide]));
    const lip = new THREE.Mesh(new THREE.TorusGeometry(s.r + 0.02, 0.018, 8, seg * 1.5), M.silver); lip.rotation.x = Math.PI / 2; plate.add(lip);
    const light = new THREE.Mesh(new THREE.TorusGeometry(s.r - 0.13, 0.008, 6, seg * 1.5), ice); light.rotation.x = Math.PI / 2; light.position.y = -s.h / 2 - 0.03; plate.add(light);
    ports.forEach(([a, r, size]) => {
      const f = new THREE.Mesh(new THREE.TorusGeometry(size + 0.035, 0.03, 10, 48), M.silver); f.rotation.x = Math.PI / 2;
      f.position.copy(polar(a, r, s.h / 2 + 0.03)); plate.add(f); flanges.push(f);
      for (let k = 0; k < 8; k++) { const b = (k / 8) * Math.PI * 2, c = polar(a, r, 0); nuts.push({ i, x: c.x + Math.cos(b) * (size + 0.1), z: c.z + Math.sin(b) * (size + 0.1), y: s.h / 2 + 0.03, out: 0.25, r: 0.6 }); }
    });
    // amplifiers, clamps and cable ties bolted to the plate
    const bits = { gold: [], silver: [], dark: [] }, put = (list, geo, a, r, y, turn = 0) => { geo.rotateY(-a + turn); const c = polar(a, r, y); geo.translate(c.x, c.y, c.z); list.push(geo); };
    const top = s.h / 2 + 0.03, under = -s.h / 2 - 0.03, count = lite ? 6 : 11;
    for (let k = 0; k < count; k++) {
      const a = PORT + 0.5 + (k / count) * 5.5 + rnd() * 0.12, r = s.r - 0.52 - (k % 2) * 0.05; if (r < 0.95) continue;
      const w = 0.13 + rnd() * 0.07, h = 0.07 + rnd() * 0.05, face = k % 3 ? top + h / 2 : under - h / 2;
      put(k % 4 === 1 ? bits.dark : k % 4 === 2 ? bits.silver : bits.gold, new RoundedBoxGeometry(0.1, h, w, 2, 0.012), a, r + 0.12, face);
      for (const e of [-1, 1]) { const c = new THREE.CylinderGeometry(0.014, 0.014, 0.06, 10); c.rotateZ(Math.PI / 2); c.translate(0.07, 0, e * w * 0.28); put(bits.gold, c, a, r + 0.12, face); }
    }
    for (let k = 0; k < (lite ? 20 : 44); k++) { const a = PORT + 0.5 + (k / 44) * 5.4, c = new THREE.CylinderGeometry(0.018, 0.022, 0.07, 8); put(bits.gold, c, a, 0.8 + (k % 2) * 0.05, under - 0.03); }
    for (const e of [1, -1]) { const ring = new THREE.TorusGeometry(s.r * 0.56, 0.012, 6, 90); ring.rotateX(Math.PI / 2); ring.translate(0, e * (s.h / 2 + 0.03), 0); bits.gold.push(ring.toNonIndexed()); }
    for (const [name, mat] of [['gold', M.goldBright], ['silver', M.silver], ['dark', M.dark]]) if (bits[name].length) plate.add(new THREE.Mesh(mergeGeometries(bits[name].map((b) => (b.index ? b.toNonIndexed() : b))), mat));
    const rim = lite ? 24 : 48;
    for (let k = 0; k < rim; k++) { const a = (k / rim) * Math.PI * 2; boltSpots.push({ i, x: Math.cos(a) * (s.r - 0.12), z: Math.sin(a) * (s.r - 0.12), y: s.h / 2 + 0.035, out: 0.5 + rnd() * 0.9, r: 1 }); }
    move(plate, V(0, s.y, 0), V(0, APART[i], 0), [0, (i % 2 ? 1 : -1) * 0.35, 0]);
    s.plate = plate; s.light = light;
  });

  // ---------- bolts: one drawn shape, many copies ----------
  const hexG = mergeGeometries([new THREE.CylinderGeometry(0.036, 0.036, 0.04, 6), new THREE.CylinderGeometry(0.05, 0.05, 0.012, 14).translate(0, -0.024, 0)]);
  const bolts = [...boltSpots, ...nuts], boltMesh = new THREE.InstancedMesh(hexG, M.silver, bolts.length);
  boltMesh.frustumCulled = false; root.add(boltMesh);

  // ---------- rods between stages ----------
  for (let i = 0; i < 5; i++) {
    const lo = STAGES[i + 1], len = STAGES[i].y - lo.y - 0.2, rad = lo.r - 0.2;
    for (let k = 0; k < 3; k++) {
      const a = k / 3 * Math.PI * 2 + 1.25 + (i % 2) * 0.5, rod = new THREE.Group(), my = (STAGES[i].y + lo.y) / 2;
      rod.add(new THREE.Mesh(new THREE.CylinderGeometry(0.045, 0.045, len, 20), i < 2 ? M.silver : M.goldBright));
      for (const e of [-1, 1]) {
        const collar = new THREE.Mesh(new THREE.CylinderGeometry(0.085, 0.1, 0.1, 24), M.goldBright); collar.position.y = e * (len / 2 - 0.06); rod.add(collar);
        const ring = new THREE.Mesh(new THREE.TorusGeometry(0.05, 0.012, 8, 24), M.silver); ring.rotation.x = Math.PI / 2; ring.position.y = e * (len / 2 - 0.2); rod.add(ring);
      }
      const mid = (APART[i] + APART[i + 1]) / 2;
      move(rod, polar(a, rad, my), polar(a, rad + 2.3, mid), [0.35 * Math.sin(a), 0, -0.35 * Math.cos(a)], 0.05 * k, 0.9 + 0.03 * k);
    }
  }

  // ---------- pulse tube cooler: two ribbed steel columns ----------
  for (const [a, d] of [[PORT + 2.15, 0.17], [PORT + 4.1, 0.2]]) for (let i = 0; i < 2; i++) {
    const len = STAGES[i].y - STAGES[i + 1].y - 0.18, pts = [];
    for (let k = 0; k <= 60; k++) { const t = k / 60; pts.push(new THREE.Vector2(d + (t > 0.25 && t < 0.75 ? 0.018 * Math.cos(k * 2.1) : 0.012), (t - 0.5) * len)); }
    const tube = new THREE.Mesh(new THREE.LatheGeometry(pts, 40), M.silver);
    move(tube, polar(a, 0.62, (STAGES[i].y + STAGES[i + 1].y) / 2), polar(a, 3.3, (APART[i] + APART[i + 1]) / 2), [0.2, 0, 0.35]);
  }
  // motor head and hoses on top
  const head = new THREE.Group();
  head.add(new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.5, 0.5, 48), M.steel));
  const cap = new THREE.Mesh(new THREE.CylinderGeometry(0.3, 0.38, 0.28, 48), M.goldBright); cap.position.y = 0.38; head.add(cap);
  for (let k = 0; k < 10; k++) { const fin = new THREE.Mesh(new THREE.TorusGeometry(0.47, 0.014, 6, 48), M.silver); fin.rotation.x = Math.PI / 2; fin.position.y = -0.2 + k * 0.044; head.add(fin); }
  move(head, polar(PORT + 3.1, 1.15, 5.42), polar(PORT + 3.1, 2.6, 8.7), [0.3, 0.6, 0]);

  // ---------- still, heat exchangers, mixing chamber ----------
  const can = (r, h, mat) => {
    const g = new THREE.Group(), pts = [[0, -h / 2], [r * 0.92, -h / 2], [r, -h / 2 + 0.05], [r, h / 2 - 0.05], [r * 0.92, h / 2], [0, h / 2]].map((p) => new THREE.Vector2(...p));
    g.add(new THREE.Mesh(new THREE.LatheGeometry(pts, 56), mat));
    for (const e of [-1, 1]) { const t = new THREE.Mesh(new THREE.TorusGeometry(r + 0.01, 0.022, 8, 56), M.silver); t.rotation.x = Math.PI / 2; t.position.y = e * (h / 2 - 0.12); g.add(t); }
    return g;
  };
  move(can(0.4, 0.5, M.goldBright), V(0, 0.35, 0), V(-3.0, 1.5, -0.9), [0.3, 0, 0.5]);
  move(can(0.46, 0.55, M.silver), V(0, -2.05, 0), V(-2.7, -5.0, -0.5), [0.2, 0, -0.45]);
  const coil = (turns, r, h, t) => { const p = []; for (let k = 0; k <= turns * 20; k++) { const a = k / 20 * Math.PI * 2; p.push(V(Math.cos(a) * r, (k / (turns * 20) - 0.5) * h, Math.sin(a) * r)); } return new THREE.TubeGeometry(new THREE.CatmullRomCurve3(p), turns * (lite ? 18 : 30), t, 8); };
  move(new THREE.Mesh(coil(7, 0.34, 0.62, 0.026), M.silver), V(0, -0.98, 0), V(2.9, -2.6, -1.3), [0.5, 0, 0.3]);
  move(new THREE.Mesh(coil(5, 0.24, 0.55, 0.022), M.copper), V(0, -0.98, 0), V(-2.8, -2.9, 1.0), [-0.4, 0, 0.5]);
  for (let k = 0; k < 4; k++) { // silver heat-exchanger blocks
    const a = PORT + 1.3 + k * 1.25, b = new THREE.Mesh(new THREE.BoxGeometry(0.26, 0.2, 0.16), M.silver); b.rotation.y = -a;
    const g = new THREE.Group(); g.add(b); move(g, polar(a, 0.62, -0.95 - 0.05 * k), polar(a, 2.9, -2.2 - 0.4 * k), [0.3, 0.4, 0]);
  }

  // ---------- cables: stretch between stages as they separate ----------
  const sides = lite ? 5 : 8, along = lite ? 24 : 40, groups = { silver: [], goldBright: [], copper: [], thin: [] }, clips = [];
  const cable = (i, a, r, turn, bulge, e) => {
    const y0 = stageY(i, e) - 0.05, y1 = stageY(i + 1, e) + 0.05, d = y0 - y1, rr = Math.min(r, STAGES[i + 1].r - 0.15), b = bulge * (1 + 0.9 * e);
    return new THREE.CatmullRomCurve3([polar(a, r, y0), polar(a, r, y0 - d * 0.14), polar(a + turn, rr + b, y0 - d * 0.36), polar(a - turn * 0.8, rr + b * 0.75, y0 - d * 0.62), polar(a, rr, y0 - d * 0.86), polar(a, rr, y1)], false, 'centripetal');
  };
  for (let i = 0; i < 5; i++) wireSlots.forEach((w, k) => {
    const turn = (k % 2 ? 1 : -1) * (0.05 + 0.05 * rnd()), bulge = 0.1 + 0.16 * rnd(), t = k % 5 === 0 ? 0.02 : 0.014;
    const A = cable(i, w.a, w.r, turn, bulge, 0), B = cable(i, w.a, w.r, turn, bulge, 1);
    const g = new THREE.TubeGeometry(A, along, t, sides), h = new THREE.TubeGeometry(B, along, t, sides);
    g.morphAttributes.position = [h.attributes.position]; g.morphAttributes.normal = [h.attributes.normal];
    groups[k % 5 === 0 ? 'copper' : k % 3 === 1 ? 'goldBright' : 'silver'].push(g);
    clips.push({ A, B, t: 0.5, s: 1 }, { A, B, t: 0.1, s: 0.62 }, { A, B, t: 0.9, s: 0.62 });
  });
  for (let i = 0; i < 5; i++) for (let k = 0; k < (lite ? 8 : 20); k++) {
    const a = PORT + 0.75 + (k / 20) * 4.9, turn = (k % 2 ? 0.1 : -0.1) * (1 + rnd()), A = cable(i, a, 0.8 + (k % 2) * 0.05, turn, 0.02 + rnd() * 0.05, 0), B = cable(i, a, 0.8 + (k % 2) * 0.05, turn, 0.1, 1);
    const g = new THREE.TubeGeometry(A, along, 0.008, 5), h = new THREE.TubeGeometry(B, along, 0.008, 5); g.morphAttributes.position = [h.attributes.position]; g.morphAttributes.normal = [h.attributes.normal];
    groups.thin.push(g);
  }
  M.thin = M.silver;
  const cables = Object.entries(groups).map(([m, list]) => { const mesh = new THREE.Mesh(mergeGeometries(list), M[m]); mesh.frustumCulled = false; root.add(mesh); return mesh; });
  // attenuators and connectors sitting on the cables
  const clipG = mergeGeometries([new THREE.CylinderGeometry(0.032, 0.032, 0.17, 12), new THREE.CylinderGeometry(0.043, 0.043, 0.035, 6).translate(0, 0.08, 0), new THREE.CylinderGeometry(0.043, 0.043, 0.035, 6).translate(0, -0.08, 0)]);
  const clipMesh = new THREE.InstancedMesh(clipG, M.goldBright, clips.length); clipMesh.frustumCulled = false; root.add(clipMesh);

  // ---------- the signal line: one continuous wire from the top to the chip ----------
  const signalPath = (e) => {
    const p = [polar(PORT, PORT_R, stageY(0, e) + 3.4), polar(PORT, PORT_R, stageY(0, e) + 1.2)];
    for (let i = 0; i < 6; i++) {
      const y = stageY(i, e); p.push(polar(PORT, PORT_R, y + 0.35), polar(PORT, PORT_R, y - 0.35));
      if (i < 5) { const d = stageY(i, e) - stageY(i + 1, e), s = i % 2 ? 1 : -1, w = 0.16 + 0.2 * e; p.push(polar(PORT + s * w, PORT_R + 0.12 + 0.3 * e, y - d * 0.4), polar(PORT - s * w * 0.7, PORT_R + 0.06 + 0.2 * e, y - d * 0.63)); }
    }
    const c = lerp(CHIP_Y[0], CHIP_Y[1], e); p.push(polar(PORT, PORT_R + 0.02, lerp(-2.2, -4.9, e)), polar(PORT, PORT_R, c + 0.35), polar(PORT, PORT_R - 0.05, c + 0.1), polar(PORT, 0.72, c + 0.05));
    return new THREE.CatmullRomCurve3(p, false, 'centripetal');
  };
  const sigA = signalPath(0), sigB = signalPath(1), n = lite ? 420 : 800;
  const tube = (r, k) => { const g = new THREE.TubeGeometry(sigA, n, r, k), h = new THREE.TubeGeometry(sigB, n, r, k); g.morphAttributes.position = [h.attributes.position]; g.morphAttributes.normal = [h.attributes.normal]; return g; };
  const line = new THREE.Mesh(tube(0.022, 10), M.goldBright); line.frustumCulled = false; root.add(line);
  const glow = new THREE.Mesh(tube(0.03, 8), new THREE.ShaderMaterial({
    uniforms: { head: { value: -1 }, on: { value: 0 } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: '#include <morphtarget_pars_vertex>\nvarying float u; void main(){ u=uv.x; vec3 transformed=position;\n#include <morphtarget_vertex>\n gl_Position=projectionMatrix*modelViewMatrix*vec4(transformed,1.); }',
    fragmentShader: 'uniform float head,on; varying float u; void main(){ float d=head-u; float tail=d>0.?exp(-d*26.):0.; float dash=.55+.45*sin(u*900.-head*700.); gl_FragColor=vec4(mix(vec3(.25,.6,1.),vec3(1.,.95,.85),tail*tail)*3.4*tail*dash,tail)*on; }',
  })); glow.frustumCulled = false; root.add(glow);
  const comet = new THREE.Mesh(new THREE.SphereGeometry(0.045, 20, 14), new THREE.MeshBasicMaterial({ color: new THREE.Color(0xbfe0ff).multiplyScalar(2.6) })); comet.visible = false; root.add(comet);
  const cometLight = new THREE.PointLight(0x6db4ff, 0, 5, 1.6); root.add(cometLight);

  // ---------- gold can that hides the chip ----------
  const shield = new THREE.Group();
  const sp = [[0.98, 0.55], [1.0, 0.5], [1.0, -0.55], [0.94, -0.66], [0.0, -0.7]].map((p) => new THREE.Vector2(...p));
  const body = new THREE.Mesh(new THREE.LatheGeometry(sp, 96), M.goldSide.clone()); body.material.side = 2; shield.add(body);
  for (const y of [0.5, 0.1, -0.5]) { const t = new THREE.Mesh(new THREE.TorusGeometry(1.015, 0.022, 8, 96), y === 0.1 ? ice : M.silver); t.rotation.x = Math.PI / 2; t.position.y = y; shield.add(t); }
  move(shield, V(0, -2.85, 0), V(0, -11.5, 0), [0, 0.8, 0], 0, 0.8);

  // ---------- drifting dust ----------
  const dustN = lite ? 180 : 420, dp = new Float32Array(dustN * 3);
  for (let i = 0; i < dustN; i++) dp.set([(rnd() - 0.5) * 22, (rnd() - 0.5) * 30, (rnd() - 0.5) * 22], i * 3);
  const dg = new THREE.BufferGeometry(); dg.setAttribute('position', new THREE.BufferAttribute(dp, 3));
  scene.add(new THREE.Points(dg, new THREE.PointsMaterial({ color: 0x8db9ff, size: 0.028, transparent: true, opacity: 0.55, depthWrite: false })));

  // ---------- flashes of light at the joints ----------
  const fc = document.createElement('canvas'); fc.width = fc.height = 128; const fx = fc.getContext('2d');
  const gr = fx.createRadialGradient(64, 64, 0, 64, 64, 64); gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.12, 'rgba(170,210,255,.8)'); gr.addColorStop(0.4, 'rgba(60,130,255,.18)'); gr.addColorStop(1, 'rgba(0,0,0,0)');
  fx.fillStyle = gr; fx.fillRect(0, 0, 128, 128); fx.globalCompositeOperation = 'lighter';
  for (const [w, h] of [[128, 1.6], [1.6, 128]]) { fx.fillStyle = 'rgba(200,225,255,.55)'; fx.fillRect(64 - w / 2, 64 - h / 2, w, h); }
  const flareTex = new THREE.CanvasTexture(fc), flares = [];
  for (let i = 0; i < (lite ? 9 : 18); i++) {
    const st = i % 6, a = rnd() * 6.28, s = new THREE.Sprite(new THREE.SpriteMaterial({ map: flareTex, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true }));
    root.add(s); flares.push({ s, st, a, r: STAGES[st].r, speed: 0.5 + rnd() * 1.1, phase: rnd() * 10 });
  }

  const key = new THREE.PointLight(0xffc77a, 24, 30, 1.8); key.position.set(5, 5, 8); scene.add(key);
  const rim = new THREE.PointLight(0x3f8dff, 46, 30, 1.8); rim.position.set(-6, -2, -7); scene.add(rim);

  // ---------- put everything where it belongs for a given e ----------
  const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), up = V(0, 1, 0), P = V(0, 0, 0), Q = V(0, 0, 0), T = V(0, 0, 0), eu = new THREE.Euler(), one = V(1, 1, 1);
  const signal = { a: sigA, b: sigB, at(t, e, out) { sigA.getPoint(t, P); sigB.getPoint(t, Q); return out.lerpVectors(P, Q, e); } };
  let last = -1;
  function setApart(e) {
    if (Math.abs(e - last) < 1e-5) return; last = e;
    for (const p of moving) { const k = smooth(p.t0, p.t1, e); p.obj.position.lerpVectors(p.a, p.b, k); p.obj.rotation.set(p.spin[0] * k, p.spin[1] * k, p.spin[2] * k); }
    bolts.forEach((b, i) => {
      const s = STAGES[b.i].plate, turn = s.rotation.y, c = Math.cos(turn), d = Math.sin(turn), f = Math.sin(Math.PI * clamp(e)) * b.out * b.r * 0.8 + e * b.out * 0.25;
      eu.set(0, e * 9 * b.out, 0); q.setFromEuler(eu); m4.compose(P.set(b.x * c + b.z * d, s.position.y + b.y + f, -b.x * d + b.z * c), q, one); boltMesh.setMatrixAt(i, m4);
    });
    boltMesh.instanceMatrix.needsUpdate = true;
    clips.forEach((c, i) => {
      c.A.getPoint(c.t, P); c.B.getPoint(c.t, Q); c.A.getTangent(c.t, T); const tb = c.B.getTangent(c.t); T.lerp(tb, e).normalize();
      q.setFromUnitVectors(up, T); m4.compose(P.lerp(Q, e), q, one.setScalar(c.s)); clipMesh.setMatrixAt(i, m4); one.setScalar(1);
    });
    clipMesh.instanceMatrix.needsUpdate = true;
    for (const c of [...cables, line, glow]) c.morphTargetInfluences[0] = e;
  }
  const tmp = V(0, 0, 0);
  function flicker(time, e, power, eye) {
    const beat = 0.75 + 0.25 * Math.sin(time * 1.7);
    ice.color.set(0x4aa3ff).multiplyScalar(1.4 + 1.6 * beat * power);
    for (const f of flares) { const v = Math.pow(Math.max(0, Math.sin(time * f.speed + f.phase)), 14) * power; f.s.visible = v > 0.01; f.s.position.copy(polar(f.a, f.r, stageY(f.st, e) + 0.05)); f.s.scale.setScalar((0.25 + 1.5 * v) * Math.min(1, f.s.position.distanceTo(eye) / 9)); f.s.material.opacity = v; }
  }
  function setPulse(t, e) {
    const on = t > 0.001 && t < 0.999; comet.visible = on; cometLight.intensity = on ? 3.2 : 0; glow.material.uniforms.on.value = on ? 1 : 0; glow.material.uniforms.head.value = t;
    if (on) { signal.at(t, e, tmp); comet.position.copy(tmp); cometLight.position.copy(tmp); }
  }
  // once we are at the chip, hide what hangs above it so nothing blocks the view
  const above = () => root.children.filter((c) => ![line, glow, comet, cometLight].includes(c) && !c.userData.chip);
  const showAbove = (v) => above().forEach((c) => { if (c.isSprite) { if (!v) c.visible = false; } else c.visible = v; });
  return { root, M, showAbove, ice, setApart, flicker, setPulse, signal, stageY, chipY: (e) => lerp(CHIP_Y[0], CHIP_Y[1], e), flareTex, polar, PORT, PORT_R };
}
