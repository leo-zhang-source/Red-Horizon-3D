(() => {
  const DEFAULT_SEED = 20260912;
  const FULL = [480, 270], LOW = [240, 135];
  const M_PER_PX = 5; // at full resolution: 480 px = 2.4 km
  const cv = document.getElementById('seedmap');
  const ctx = cv.getContext('2d');
  const input = document.getElementById('seed');
  const readout = document.getElementById('readout');
  let seed = DEFAULT_SEED, world = null, cx = 0, cz = 0, pending = 0, drag = null;

  const sm = (a, b, x) => { const t = Math.min(Math.max((x - a) / (b - a), 0), 1); return t * t * (3 - 2 * t); };
  const smin = (a, b, k) => { const h = Math.min(Math.max(0.5 + 0.5 * (b - a) / k, 0), 1); return b + (a - b) * h - k * h * (1 - h); };
  function mulberry32(a) {
    return () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  }
  function hash(s, a, b, c) {
    let h = Math.imul(s ^ 0x9E3779B9, 0x85EBCA6B) ^ Math.imul(a, 0xC2B2AE35) ^ Math.imul(b, 0x27D4EB2F) ^ Math.imul(c, 0x165667B1);
    h = Math.imul(h ^ (h >>> 15), 0x2C1B3C6D); h = Math.imul(h ^ (h >>> 12), 0x297A2D39); h ^= h >>> 15;
    return (h >>> 0) / 4294967296;
  }
  // 2D simplex noise with a seeded permutation table.
  function simplex(s) {
    const rand = mulberry32(s), p = new Uint8Array(512), base = new Uint8Array(256);
    for (let i = 0; i < 256; i++) base[i] = i;
    for (let i = 255; i > 0; i--) { const j = Math.floor(rand() * (i + 1)); const t = base[i]; base[i] = base[j]; base[j] = t; }
    for (let i = 0; i < 512; i++) p[i] = base[i & 255];
    const gx = [1, -1, 1, -1, 1, -1, 0, 0], gy = [1, 1, -1, -1, 0, 0, 1, -1];
    const F2 = 0.5 * (Math.sqrt(3) - 1), G2 = (3 - Math.sqrt(3)) / 6;
    return (x, y) => {
      const s2 = (x + y) * F2, i = Math.floor(x + s2), j = Math.floor(y + s2), t = (i + j) * G2;
      const x0 = x - (i - t), y0 = y - (j - t), i1 = x0 > y0 ? 1 : 0, j1 = 1 - i1;
      const x1 = x0 - i1 + G2, y1 = y0 - j1 + G2, x2 = x0 - 1 + 2 * G2, y2 = y0 - 1 + 2 * G2;
      const ii = i & 255, jj = j & 255;
      let n = 0, a, g;
      a = 0.5 - x0 * x0 - y0 * y0; if (a > 0) { g = p[ii + p[jj]] & 7; a *= a; n += a * a * (gx[g] * x0 + gy[g] * y0); }
      a = 0.5 - x1 * x1 - y1 * y1; if (a > 0) { g = p[ii + i1 + p[jj + j1]] & 7; a *= a; n += a * a * (gx[g] * x1 + gy[g] * y1); }
      a = 0.5 - x2 * x2 - y2 * y2; if (a > 0) { g = p[ii + 1 + p[jj + 1]] & 7; a *= a; n += a * a * (gx[g] * x2 + gy[g] * y2); }
      return 70 * n;
    };
  }
  function makeWorld(s) {
    const nb = simplex(s), nm = simplex(s + 11), nk = simplex(s + 23), ns = simplex(s + 37),
      nw = simplex(s + 41), nr = simplex(s + 53), nt = simplex(s + 67);
    const fbm = (f, x, y, o) => { let a = 0, amp = 1, fr = 1, nn = 0;
      for (let k = 0; k < o; k++) { a += amp * f(x * fr, y * fr); nn += amp; amp *= 0.5; fr *= 2; } return a / nn; };
    const wx = Math.cos(0.61), wz = Math.sin(0.61);
    function craters(x0, z0, x1, z1) {
      const out = [];
      for (const [cell, rmin, rmax, chance, salt] of [[640, 40, 180, 0.45, 10], [200, 8, 34, 0.5, 20]]) {
        const m = rmax * 1.7;
        for (let j = Math.floor((z0 - m) / cell); j <= Math.floor((z1 + m) / cell); j++)
          for (let i = Math.floor((x0 - m) / cell); i <= Math.floor((x1 + m) / cell); i++) {
            if (hash(s, i, j, salt) > chance) continue;
            const r = rmin + (rmax - rmin) * Math.pow(hash(s, i, j, salt + 1), 3);
            out.push([(i + hash(s, i, j, salt + 2)) * cell, (j + hash(s, i, j, salt + 3)) * cell, r]);
          }
      }
      return out;
    }
    function height(x, z, list) {
      let h = fbm(nb, x / 2500, z / 2500, 4) * 60;
      const mm = sm(0.55, 0.8, nm(x / 9000, z / 9000) * 0.5 + 0.5);
      if (mm > 0) { const r = 1 - Math.abs(fbm(nk, x / 1800, z / 1800, 3)); h += r * r * 180 * mm; }
      const sand = sm(0.4, 0.65, ns(x / 6000, z / 6000) * 0.5 + 0.5);
      if (sand > 0) { const p = (x * wx + z * wz) / 90 + nw(x / 700, z / 700) * 2, f = p - Math.floor(p);
        h += (f < 0.75 ? sm(0, 0.75, f) : 1 - sm(0.75, 1, f)) * 12 * sand; }
      const rug = sm(0.45, 0.75, nr(x / 7000, z / 7000) * 0.5 + 0.5);
      if (rug > 0) { const m = (nt(x / 900, z / 900) * 0.5 + 0.5) * 4, lv = Math.floor(m); h += (lv + sm(0.8, 1, m - lv)) * 18 * rug; }
      let floor = 0;
      for (const c of list) {
        const dx = x - c[0], dz = z - c[1], R = c[2];
        if (Math.abs(dx) > R * 1.7 || Math.abs(dz) > R * 1.7) continue;
        const d = Math.sqrt(dx * dx + dz * dz) / R;
        if (d >= 1.7) continue;
        const shape = -smin(-smin(d * d - 1, 0.35 * Math.min(d - 1.7, 0) ** 2, 0.25), 0.55, 0.25);
        h += shape * R * 0.3 * (1 - sand * 0.7);
        if (d < 1) floor = Math.max(floor, 1 - d);
      }
      return [h, sand, rug, mm, floor];
    }
    return { height, craters };
  }
  function render(res) {
    const [w, h] = res;
    if (cv.width !== w) { cv.width = w; cv.height = h; }
    const mpp = M_PER_PX * FULL[0] / w, x0 = cx - (w / 2) * mpp, z0 = cz - (h / 2) * mpp;
    const list = world.craters(x0, z0, x0 + w * mpp, z0 + h * mpp);
    const W = w + 2, H = h + 2, hs = new Float32Array(W * H), sd = new Float32Array(W * H),
      rg = new Float32Array(W * H), mt = new Float32Array(W * H), fl = new Float32Array(W * H);
    for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) {
      const r = world.height(x0 + (i - 1) * mpp, z0 + (j - 1) * mpp, list), k = j * W + i;
      hs[k] = r[0]; sd[k] = r[1]; rg[k] = r[2]; mt[k] = r[3]; fl[k] = r[4];
    }
    const img = ctx.createImageData(w, h), px = img.data, L = [-0.55, 0.72, -0.42], ln = Math.hypot(...L);
    for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
      const k = (j + 1) * W + i + 1;
      const nx = -(hs[k + 1] - hs[k - 1]) / (2 * mpp), nz = -(hs[k + W] - hs[k - W]) / (2 * mpp);
      const shade = 0.42 + 0.78 * Math.max(0, (nx * L[0] + L[1] + nz * L[2]) / (Math.hypot(nx, 1, nz) * ln));
      const s = sd[k];
      let R = 128 + 40 * s, G = 77 + 27 * s, B = 51 + 13 * s;
      const rock = Math.min(1, rg[k] * 0.35 + mt[k] * 0.45 + Math.min(1, Math.hypot(nx, nz) * 1.2) * 0.35);
      R += (92 - R) * rock; G += (66 - G) * rock; B += (54 - B) * rock;
      const hi = sm(40, 160, hs[k]) * 0.25;
      R += (186 - R) * hi; G += (140 - G) * hi; B += (104 - B) * hi;
      const f = 1 - fl[k] * 0.18, o = (j * w + i) * 4;
      px[o] = Math.min(255, R * f * shade); px[o + 1] = Math.min(255, G * f * shade); px[o + 2] = Math.min(255, B * f * shade); px[o + 3] = 255;
    }
    ctx.putImageData(img, 0, 0);
    ctx.strokeStyle = 'rgba(255,255,255,.22)'; ctx.lineWidth = 1; ctx.beginPath();
    for (let g = Math.ceil(x0 / 128) * 128; g < x0 + w * mpp; g += 128) { const p = Math.round((g - x0) / mpp) + 0.5; ctx.moveTo(p, 0); ctx.lineTo(p, h); }
    for (let g = Math.ceil(z0 / 128) * 128; g < z0 + h * mpp; g += 128) { const p = Math.round((g - z0) / mpp) + 0.5; ctx.moveTo(0, p); ctx.lineTo(w, p); }
    ctx.stroke();
    const mx = w / 2, my = h / 2, rr = w / 60;
    ctx.strokeStyle = '#F3F3EF'; ctx.lineWidth = Math.max(1, w / 240); ctx.beginPath();
    ctx.arc(mx, my, rr, 0, Math.PI * 2);
    for (const [a, b] of [[-1, 0], [1, 0], [0, -1], [0, 1]]) { ctx.moveTo(mx + a * rr, my + b * rr); ctx.lineTo(mx + a * rr * 2, my + b * rr * 2); }
    ctx.stroke();
    readout.textContent = `种子 ${seed} · 中心 X ${(cx / 1000).toFixed(2)} km · Z ${(cz / 1000).toFixed(2)} km · 画面 ${(w * mpp / 1000).toFixed(1)} × ${(h * mpp / 1000).toFixed(2)} km · 格线 = 128 m 地块`;
  }
  function setSeed(s) { seed = (s >>> 0) || 1; input.value = seed; world = makeWorld(seed); render(FULL); }
  cv.addEventListener('pointerdown', (e) => { drag = { x: e.clientX, y: e.clientY }; cv.setPointerCapture(e.pointerId); });
  cv.addEventListener('pointermove', (e) => {
    if (!drag) return;
    const k = M_PER_PX * FULL[0] / cv.getBoundingClientRect().width;
    cx -= (e.clientX - drag.x) * k; cz -= (e.clientY - drag.y) * k; drag = { x: e.clientX, y: e.clientY };
    if (!pending) pending = requestAnimationFrame(() => { pending = 0; render(LOW); });
  });
  const end = () => { if (!drag) return; drag = null; if (pending) { cancelAnimationFrame(pending); pending = 0; } render(FULL); };
  cv.addEventListener('pointerup', end);
  cv.addEventListener('pointercancel', end);
  cv.addEventListener('keydown', (e) => {
    const d = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
    if (!d) return;
    e.preventDefault(); cx += d[0] * 200; cz += d[1] * 200; render(FULL);
  });
  document.getElementById('seed-random').addEventListener('click', () => setSeed(Math.floor(Math.random() * 1e9)));
  document.getElementById('seed-default').addEventListener('click', () => { cx = 0; cz = 0; setSeed(DEFAULT_SEED); });
  input.addEventListener('change', () => setSeed(parseInt(input.value, 10) || DEFAULT_SEED));
  setSeed(DEFAULT_SEED);
})();
