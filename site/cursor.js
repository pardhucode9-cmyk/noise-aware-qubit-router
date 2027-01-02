// Gold and blue sparks that follow the mouse, and a ripple where you touch or click.
export function startCursor(calm) {
  if (calm) return;
  const c = document.querySelector('#sparks'), g = c.getContext('2d'); let W, H, dpr, live = false;
  const size = () => { dpr = Math.min(devicePixelRatio || 1, 2); W = innerWidth; H = innerHeight; c.width = W * dpr; c.height = H * dpr; g.setTransform(dpr, 0, 0, dpr, 0, 0); };
  size(); addEventListener('resize', size);
  const bits = [], rings = []; let x = -99, y = -99, rx = -99, ry = -99, big = 0, want = 0, mouse = false;
  const wake = () => { if (!live) { live = true; requestAnimationFrame(draw); } };
  const spark = (px, py, n, power) => { for (let i = 0; i < n && bits.length < 160; i++) { const a = Math.random() * 6.28, v = Math.random() * power; bits.push({ x: px, y: py, vx: Math.cos(a) * v, vy: Math.sin(a) * v, t: 1, d: 0.018 + Math.random() * 0.03, s: 0.7 + Math.random() * 1.9, gold: Math.random() < 0.6 }); } };
  addEventListener('pointermove', (e) => {
    const touch = e.pointerType === 'touch', d = Math.hypot(e.clientX - x, e.clientY - y); if (x < 0) { rx = e.clientX; ry = e.clientY; }
    x = e.clientX; y = e.clientY; mouse = !touch; want = e.target.closest?.('a,button,.hit') ? 1 : 0; if (d > 3) spark(x, y, touch ? 2 : 1 + (d > 24), 0.7); wake();
  }, { passive: true });
  addEventListener('pointerdown', (e) => { rings.push({ x: e.clientX, y: e.clientY, t: 0 }); spark(e.clientX, e.clientY, 22, 3.4); wake(); }, { passive: true });
  document.documentElement.addEventListener('pointerleave', () => { mouse = false; wake(); });
  function draw() {
    g.clearRect(0, 0, W, H); g.globalCompositeOperation = 'lighter';
    for (let i = bits.length - 1; i >= 0; i--) { const b = bits[i]; b.x += b.vx; b.y += b.vy; b.vx *= 0.96; b.vy *= 0.96; b.t -= b.d; if (b.t <= 0) { bits.splice(i, 1); continue; } g.fillStyle = b.gold ? `rgba(255,196,92,${b.t})` : `rgba(110,178,255,${b.t})`; g.beginPath(); g.arc(b.x, b.y, b.s * b.t, 0, 7); g.fill(); }
    for (let i = rings.length - 1; i >= 0; i--) { const r = rings[i]; r.t += 0.03; if (r.t >= 1) { rings.splice(i, 1); continue; } const k = 1 - Math.pow(1 - r.t, 3); for (const [m, col] of [[70, '110,178,255'], [42, '255,196,92']]) { g.strokeStyle = `rgba(${col},${(1 - r.t) * 0.9})`; g.lineWidth = 1.6; g.beginPath(); g.arc(r.x, r.y, 4 + k * m, 0, 7); g.stroke(); } }
    rx += (x - rx) * 0.2; ry += (y - ry) * 0.2; big += (want - big) * 0.2;
    if (mouse) {
      const R = 15 + big * 11, h = g.createRadialGradient(rx, ry, 0, rx, ry, 70); h.addColorStop(0, 'rgba(90,165,255,.16)'); h.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = h; g.fillRect(rx - 70, ry - 70, 140, 140);
      g.strokeStyle = `rgba(255,200,105,${0.65 + big * 0.35})`; g.lineWidth = 1.3; g.beginPath(); g.arc(rx, ry, R, 0, 7); g.stroke();
    }
    if (bits.length || rings.length || Math.hypot(x - rx, y - ry) > 0.3 || Math.abs(want - big) > 0.01) requestAnimationFrame(draw); else live = false;
  }
}
