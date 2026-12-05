// 黑暗森林 v9：照真实天文照片的样子，程序生成星系 / 星云 / 星团 / 银河带的贴图（canvas），加色混合贴在面片或精灵上。
// 每张图先在浮点缓冲里累加光（弥散光 + 一颗颗星 + 尘埃带压暗），最后按曝光曲线转成颜色；黑色 = 透明。
//   SpaceTex.galaxy(type, seed)   type: spiral / flocculent / barred / andromeda / elliptical / irregular
//   SpaceTex.nebula(type, seed)   type: orion / carina / rosette / veil
//   SpaceTex.cluster(seed)        昴星团式：几颗蓝白亮星 + 蓝色反射星云
//   SpaceTex.milkyWay(seed)       一条横向的银河带：密集星点、银心更亮、中间暗尘带
(function () {
  function rng(seed) { return () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let x = Math.imul(seed ^ seed >>> 15, 1 | seed); x = x + Math.imul(x ^ x >>> 7, 61 | x) ^ x; return ((x ^ x >>> 14) >>> 0) / 4294967296; }; }
  const sst = (a, b, x) => { const k = Math.max(0, Math.min(1, (x - a) / (b - a))); return k * k * (3 - 2 * k); };
  // 值噪声 + 分形
  function noise2(seed) {
    const P = new Float32Array(256 * 256), R = rng(seed); for (let i = 0; i < P.length; i++) P[i] = R();
    const g = (x, y) => P[(y & 255) * 256 + (x & 255)];
    const n = (x, y) => { const xi = Math.floor(x), yi = Math.floor(y), xf = x - xi, yf = y - yi, u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf);
      return (g(xi, yi) * (1 - u) + g(xi + 1, yi) * u) * (1 - v) + (g(xi, yi + 1) * (1 - u) + g(xi + 1, yi + 1) * u) * v; };
    const fbm = (x, y, oct) => { let s = 0, a = 0.5, f = 1; for (let i = 0; i < (oct || 5); i++) { s += a * n(x * f + i * 17.3, y * f - i * 9.1); a *= 0.5; f *= 2.03; } return s / (1 - Math.pow(0.5, oct || 5)); };
    return { n, fbm };
  }
  function Buf(w, h) {
    const b = new Float32Array(w * h * 3);
    return {
      w, h, b,
      add(i, r, g, bl) { b[i * 3] += r; b[i * 3 + 1] += g; b[i * 3 + 2] += bl; },
      // 高斯光点（星、亮结）
      splat(x, y, rad, c, amp) {
        const R3 = Math.ceil(rad * 3), x0 = Math.max(0, Math.floor(x - R3)), x1 = Math.min(w - 1, Math.ceil(x + R3)), y0 = Math.max(0, Math.floor(y - R3)), y1 = Math.min(h - 1, Math.ceil(y + R3)), k = 1 / (2 * rad * rad);
        for (let yy = y0; yy <= y1; yy++) for (let xx = x0; xx <= x1; xx++) { const e = amp * Math.exp(-((xx - x) * (xx - x) + (yy - y) * (yy - y)) * k); if (e > 0.002) { const i = (yy * w + xx) * 3; b[i] += c[0] * e; b[i + 1] += c[1] * e; b[i + 2] += c[2] * e; } }
      },
      toCanvas(expo, edge) {
        const cv = document.createElement('canvas'); cv.width = w; cv.height = h; const x = cv.getContext('2d'), id = x.createImageData(w, h), d = id.data;
        for (let i = 0; i < w * h; i++) {
          let m = 1; if (edge) { const px = i % w, py = (i / w) | 0; m = edge(px, py); }
          for (let c = 0; c < 3; c++) d[i * 4 + c] = 255 * Math.pow(1 - Math.exp(-b[i * 3 + c] * expo * m), 1 / 1.15);
          d[i * 4 + 3] = 255;
        }
        x.putImageData(id, 0, 0); return cv;
      },
    };
  }
  const S = 512, C = S / 2, RD = S * 0.45;
  const edgeRound = (px, py) => sst(1.0, 0.82, Math.hypot(px - C, py - C) / (S / 2));   // 贴图边缘一定要黑透，不出方框

  function galaxy(type, seed) {
    const R = rng(seed), N = noise2(seed + 1), B = Buf(S, S);
    const arms = type === 'barred' || type === 'andromeda' ? 2 : type === 'flocculent' ? 3 : 2 + (R() < 0.5 ? 1 : 0);
    const wind = type === 'andromeda' ? 5.5 : 3.0 + R() * 1.6, off = R() * 6.283, bar = type === 'barred', r0 = bar ? 0.24 : 0.07;
    const sharp = type === 'flocculent' ? 2 : type === 'andromeda' ? 3 : 6;
    const warm = [1, 0.84, 0.62], blue = [0.62, 0.78, 1], pale = [0.92, 0.9, 0.88];
    if (type === 'elliptical') {
      const q = 0.6 + 0.35 * R(), rot = R() * 3.14, cs = Math.cos(rot), sn = Math.sin(rot);
      for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
        const dx = (x - C) / RD, dy = (y - C) / RD, u = dx * cs + dy * sn, v = (-dx * sn + dy * cs) / q, r = Math.hypot(u, v);
        const I = Math.exp(-7.67 * (Math.pow(r / 0.3 + 0.002, 0.25) - 1)) * 0.1;      // 德沃古勒尔定律：中心极亮、外面很长的光晕
        B.add(y * S + x, I * 1.0, I * 0.82, I * 0.6);
      }
      for (let i = 0; i < 90; i++) { const a = R() * 6.283, r = RD * 0.25 * -Math.log(1 - R() * 0.95); B.splat(C + Math.cos(a) * r, C + Math.sin(a) * r * q, 0.8, warm, 0.5 * R()); }   // 球状星团
      return B.toCanvas(1.3, edgeRound);
    }
    if (type === 'irregular') {
      const cl = []; for (let i = 0; i < 7; i++) { const a = R() * 6.283, r = R() * 0.5; cl.push([Math.cos(a) * r, Math.sin(a) * r * 0.7, 0.12 + 0.18 * R()]); }
      for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
        const dx = (x - C) / RD, dy = (y - C) / RD; let d = 0; for (const [cx, cy, s] of cl) d += Math.exp(-((dx - cx) ** 2 + (dy - cy) ** 2) / (2 * s * s));
        const f = N.fbm(dx * 4, dy * 4), I = d * (0.4 + 0.9 * f * f) * 0.2; B.add(y * S + x, I * 0.75, I * 0.85, I * 1.0);
      }
      for (let i = 0; i < 1200; i++) { const c = cl[Math.floor(R() * cl.length)], a = R() * 6.283, r = Math.abs(R() + R() - 1) * c[2] * 1.6; B.splat(C + (c[0] + Math.cos(a) * r) * RD, C + (c[1] + Math.sin(a) * r) * RD, 0.7, R() < 0.06 ? [1, 0.45, 0.62] : blue, 0.1 + 0.3 * R()); }
      return B.toCanvas(1.4, edgeRound);
    }
    // 旋涡 / 棒旋 / 仙女座式：盘的弥散光 + 旋臂（带噪声变成一团团）+ 臂内侧的暗尘带 + 核球
    const wob = (r, th) => 0.9 * (N.fbm(Math.cos(th) * r * 3 + 11, Math.sin(th) * r * 3 - 4, 4) - 0.5);   // 旋臂歪一点、有分叉，不是规整的螺线
    const armAt = (r, th) => { const ph = th - wind * Math.log(Math.max(r, r0) / r0) - off + wob(r, th); return 0.5 + 0.5 * Math.cos(arms * ph); };
    for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
      const dx = (x - C) / RD, dy = (y - C) / RD, r = Math.hypot(dx, dy), th = Math.atan2(dy, dx);
      const w0 = wob(r, th), A = Math.pow(armAt(r, th), sharp), f = N.fbm(dx * 6, dy * 6), clump = 0.3 + 1.5 * f * f;
      const disk = Math.exp(-r / 0.3) * 0.11, armL = A * Math.exp(-r / 0.4) * sst(r0 * 0.6, r0 * 1.8, r) * 0.42 * clump;
      const bulge = Math.exp(-Math.pow(r / (type === 'andromeda' ? 0.09 : 0.06), 0.8)) * 0.5;
      let barL = 0; if (bar) { const u = dx * Math.cos(off) + dy * Math.sin(off), v = -dx * Math.sin(off) + dy * Math.cos(off); barL = Math.exp(-((u / 0.22) ** 2) - (v / 0.045) ** 2) * 0.18; }
      const dustA = Math.pow(0.5 + 0.5 * Math.cos(arms * (th - wind * Math.log(Math.max(r, r0) / r0) - off + w0) + 0.7), type === 'andromeda' ? 10 : 14);
      const dust = 1 - (type === 'andromeda' ? 0.75 : 0.6) * dustA * sst(0.06, 0.2, r) * sst(1.0, 0.5, r) * (0.6 + 0.6 * f);
      const out = sst(1.05, 0.7, r), k = sst(0.05, 0.5, r);
      const rr = (disk * (1 - k * 0.4) + bulge + barL) * warm[0] + armL * (k * blue[0] + (1 - k) * pale[0]) + disk * k * 0.4 * blue[0];
      const gg = (disk * (1 - k * 0.4) + bulge + barL) * warm[1] + armL * (k * blue[1] + (1 - k) * pale[1]) + disk * k * 0.4 * blue[1];
      const bb = (disk * (1 - k * 0.4) + bulge + barL) * warm[2] + armL * (k * blue[2] + (1 - k) * pale[2]) + disk * k * 0.4 * blue[2];
      B.add(y * S + x, rr * dust * out, gg * dust * out, bb * dust * out);
    }
    // 一颗颗星和粉红的电离氢区，按旋臂密度撒
    for (let i = 0, n = 0; n < 4200 && i < 40000; i++) {
      const r = 0.05 + 0.95 * Math.pow(R(), 0.8), th = R() * 6.283; if (R() > Math.pow(armAt(r, th), sharp * 0.6) * 0.9 + 0.08) continue;
      const x = C + Math.cos(th) * r * RD, y = C + Math.sin(th) * r * RD; n++;
      if (R() < 0.012) B.splat(x, y, 0.9 + 0.8 * R(), [1, 0.45, 0.62], 0.25 + 0.3 * R());
      else B.splat(x, y, 0.55, r < 0.25 ? warm : blue, (0.06 + 0.35 * R() * R()) * (1.2 - r));
    }
    return B.toCanvas(1.5, edgeRound);
  }

  function nebula(type, seed) {
    const R = rng(seed), N = noise2(seed + 7), N2 = noise2(seed + 13), B = Buf(S, S);
    const PAL = {
      orion: { a: [1, 0.3, 0.42], b: [0.45, 0.85, 0.95], core: [1, 0.95, 0.85] },
      carina: { a: [1, 0.48, 0.28], b: [0.9, 0.3, 0.4], core: [1, 0.9, 0.7] },
      rosette: { a: [1, 0.28, 0.38], b: [1, 0.5, 0.45], core: [0.8, 0.9, 1] },
      veil: { a: [0.35, 0.8, 0.95], b: [1, 0.35, 0.45], core: [0.8, 0.9, 1] },
    }[type];
    for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
      const dx = (x - C) / RD, dy = (y - C) / RD, r = Math.hypot(dx, dy);
      const wx = dx + 0.35 * (N2.fbm(dx * 2 + 3, dy * 2) - 0.5), wy = dy + 0.35 * (N2.fbm(dx * 2, dy * 2 + 5) - 0.5);   // 扭曲坐标，云就有卷曲的形状
      const f = N.fbm(wx * 3, wy * 3, 6);
      let shape;
      if (type === 'rosette') shape = Math.exp(-((r - 0.5) ** 2) / 0.045) * sst(0.15, 0.32, r);
      else if (type === 'veil') { const rid = 1 - Math.abs(2 * N2.fbm(wx * 2.5, wy * 2.5, 5) - 1); shape = Math.pow(rid, 6) * sst(1, 0.4, r); }
      else shape = Math.exp(-r * r / (type === 'carina' ? 0.22 : 0.16));
      let dens = shape * Math.pow(Math.max(0, f - 0.18) * 1.5, 1.4);
      const dark = 1 - 0.85 * sst(0.52, 0.72, N2.fbm(wx * 4 + 9, wy * 4, 5)) * sst(0.95, 0.3, r);      // 暗尘挡住的一条条黑带
      dens *= dark;
      const kb = sst(0.45, 0.05, r) * (type === 'orion' ? 1 : 0.5);   // 中心偏另一种颜色（猎户座中间偏青白）
      const core = type === 'orion' ? Math.exp(-r * r / 0.01) * 0.35 * dark : type === 'carina' ? Math.exp(-r * r / 0.01) * 0.2 : 0;
      const I = dens * 0.85;
      B.add(y * S + x, I * (PAL.a[0] * (1 - kb) + PAL.b[0] * kb) + core * PAL.core[0], I * (PAL.a[1] * (1 - kb) + PAL.b[1] * kb) + core * PAL.core[1], I * (PAL.a[2] * (1 - kb) + PAL.b[2] * kb) + core * PAL.core[2]);
    }
    for (let i = 0; i < 700; i++) { const a = R() * 6.283, r = RD * Math.pow(R(), 0.6); B.splat(C + Math.cos(a) * r, C + Math.sin(a) * r, 0.6, [0.9, 0.93, 1], 0.1 + 0.6 * R() * R()); }
    for (let i = 0; i < (type === 'orion' ? 4 : 8); i++) { const a = R() * 6.283, r = RD * (type === 'orion' ? 0.04 : 0.4) * R(); B.splat(C + Math.cos(a) * r, C + Math.sin(a) * r, 1.4, [0.85, 0.92, 1], 1.5); }   // 中间几颗年轻亮星
    return B.toCanvas(1.6, edgeRound);
  }

  function cluster(seed) {
    const R = rng(seed), N = noise2(seed + 3), B = Buf(S, S);
    const st = []; for (let i = 0; i < 9; i++) st.push([C + (R() - 0.5) * RD * 1.0, C + (R() - 0.5) * RD * 0.8]);
    for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
      let h = 0; for (const [sx, sy] of st) h += Math.exp(-((x - sx) ** 2 + (y - sy) ** 2) / (2 * (RD * 0.16) ** 2));
      const f = N.fbm((x - C) / RD * 5, (y - C) / RD * 2, 6), wisp = Math.pow(Math.max(0, f - 0.35) * 1.8, 1.3);   // 横向拉长的丝缕
      const I = h * wisp * 0.12; B.add(y * S + x, I * 0.45, I * 0.65, I * 1.0);
    }
    for (const [sx, sy] of st) { B.splat(sx, sy, 1.6, [0.82, 0.9, 1], 4); B.splat(sx, sy, 6, [0.6, 0.75, 1], 0.12); }
    for (let i = 0; i < 160; i++) B.splat(C + (R() - 0.5) * RD * 1.6, C + (R() - 0.5) * RD * 1.6, 0.7, [0.85, 0.9, 1], 0.2 + 0.6 * R() * R());
    return B.toCanvas(1.5, edgeRound);
  }

  function milkyWay(seed) {
    const W = 2048, H = 512, R = rng(seed), N = noise2(seed + 5), N2 = noise2(seed + 9), B = Buf(W, H);
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      const u = (x - W * 0.42) / W, v = (y - H / 2) / H;
      const wid = 0.1 + 0.12 * Math.exp(-u * u / 0.02), cy = 0.04 * Math.sin(u * 5) + 0.06 * (N2.fbm(u * 3, 1.3, 3) - 0.5);
      const band = Math.exp(-((v - cy) ** 2) / (2 * wid * wid)), bulge = Math.exp(-u * u / 0.012 - ((v - cy) ** 2) / 0.006);
      const f = N.fbm(x / 90, y / 90, 6), f2 = N.fbm(x / 22, y / 22, 4);
      const rift = 1 - 0.85 * sst(0.48, 0.66, N2.fbm(x / 70 + 7, y / 45, 5)) * Math.exp(-((v - cy - 0.01) ** 2) / (2 * (wid * 0.45) ** 2));   // 中间的暗尘带
      const I = (band * (0.3 + 0.9 * f * f2 * 1.6) * 0.22 + bulge * 0.3) * rift * sst(0, 0.12, x / W) * sst(1, 0.88, x / W);
      B.add(y * W + x, I * 1.0, I * (0.88 - 0.1 * bulge), I * (0.8 - 0.2 * bulge));
    }
    for (let i = 0; i < 26000; i++) {
      const x = R() * W, u = (x - W * 0.42) / W, wid = 0.1 + 0.12 * Math.exp(-u * u / 0.02), y = H / 2 + (R() + R() + R() - 1.5) * wid * H * 1.1;
      B.splat(x, y, 0.55, R() < 0.3 ? [1, 0.85, 0.7] : [0.85, 0.9, 1], 0.06 + 0.45 * Math.pow(R(), 3));
    }
    return B.toCanvas(1.6, (px, py) => sst(0, 0.15, px / W) * sst(1, 0.85, px / W) * sst(0, 0.2, py / H) * sst(1, 0.8, py / H));
  }

  window.SpaceTex = { galaxy, nebula, cluster, milkyWay };
})();
