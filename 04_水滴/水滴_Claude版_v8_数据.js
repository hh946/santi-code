// 水滴（Claude 版）v8 共用数据（时间轴与 v5 相同，只多导出声音对位用的几个时刻）：舰队编队、水滴航线、每艘舰的击穿与爆炸时间、慢动作的时间映射。
// 网页直接引用；声音脚本经 node 读取（node 水滴_Claude版_v8_数据.js > audio/水滴_Claude版_v8_cues.json）。
// 两套时间：画面时间 t（成片里的秒数）；剧情时间 τ（世界里的秒数）。第一击时画面放慢，τ 走得比 t 慢。
// v5：起步提前到 5.9 秒；第一击改成分段子弹时间（穿透时 1/120、升温时 1/24）；余波提前收尾，全片 20 秒左右。
(function (root) {
  function rng(seed) { return function () { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let x = Math.imul(seed ^ seed >>> 15, 1 | seed); x = x + Math.imul(x ^ x >>> 7, 61 | x) ^ x; return ((x ^ x >>> 14) >>> 0) / 4294967296; }; }
  const R = rng(20261022);
  const sstep = (a, b, x) => { const u = Math.max(0, Math.min(1, (x - a) / (b - a))); return u * u * (3 - 2 * u); };
  let DUR = 30;                                          // 先给足长度算时间表，最后按收尾镜头截到真实片长
  const norm = a => { const l = Math.hypot(...a); return a.map(v => v / l); };

  // ---------- 舰队：100 列 × 20 行的矩形方阵，舰首朝 -z ----------
  const COLS = 100, ROWS = 20, SX = 5, SY = 5, N = COLS * ROWS;
  const gx = c => (c - (COLS - 1) / 2) * SX, gy = r => (r - (ROWS - 1) / 2) * SY;
  const shipC = i => [gx(i % COLS), gy(Math.floor(i / COLS)), 0];
  const FLEE = [0, 1];                                   // 方阵左下角两艘：没被卷进去，全速逃离
  const T_FLEE = 7.3;

  // ---------- 水滴：开场已静静悬在第 9 行左端外侧 → 原地掉头 → 骤然加速，沿折线直角拐弯穿过一行又一行 ----------
  const T_STOP = 0, T_TURN = 4.4, T_GO = 5.9, VMAX = 620, ACC = 120;   // 起步 s = ACC·u³，速度到 VMAX 后匀速
  const ROW0 = 9;
  const P0 = [gx(-7), gy(ROW0) + 1.5, -40];               // 悬停点：方阵左前方 40 个单位，正对着整面舰墙
  const WP = [[-1.2, ROW0], [103, ROW0], [103, 14], [-4, 14], [-4, 4], [103, 4], [103, 17], [-4, 17], [-4, 1], [103, 1]]
    .map(([c, r]) => [gx(c), gy(r), 0]);
  WP.unshift(P0);                                        // 起步先斜着扎向第 9 行最左端
  const EXIT_CAM = [70, 150, -560];                      // 全景的机位：水滴最后冲着它飞来
  { const last = WP[WP.length - 1], f = norm(last.map((v, i) => v - EXIT_CAM[i])), r = norm([f[2], 0, -f[0]]);   // 终点在镜头正前方 3 个单位、略偏一点：迎面飞来，擦肩而过
    WP.push(EXIT_CAM.map((v, i) => v + f[i] * 3 + r[i] * 1.2 - (i === 1 ? 0.8 : 0))); }
  const SEG = []; let L = 0;
  for (let k = 0; k + 1 < WP.length; k++) {
    const a = WP[k], b = WP[k + 1], d = b.map((v, i) => v - a[i]), len = Math.hypot(...d);
    SEG.push({ a, d: d.map(v => v / len), s0: L, len }); L += len;
  }
  const PATH_L = L;
  const uAcc = Math.sqrt(VMAX / (3 * ACC)), sAcc = ACC * uAcc ** 3;
  const sOf = t => { const u = t - T_GO; if (u <= 0) return 0; return u < uAcc ? ACC * u ** 3 : sAcc + (u - uAcc) * VMAX; };
  const tOfS = s => s <= 0 ? T_GO : s < sAcc ? T_GO + Math.cbrt(s / ACC) : T_GO + uAcc + (s - sAcc) / VMAX;
  function pathAt(s) {
    let g = SEG[SEG.length - 1];
    for (const q of SEG) if (s < q.s0 + q.len) { g = q; break; }
    const u = s - g.s0; return { p: g.a.map((v, i) => v + g.d[i] * u), d: g.d };
  }
  // τ 是剧情时间
  function dropAt(t) {
    if (t < T_GO) return { p: P0, d: [0, 0, 1], v: 0 };     // 起步前：悬停，头朝 +z（掉头在网页里按 T_TURN 处理）
    const s = sOf(t), q = pathAt(s), v = t > T_GO ? (s - sOf(t - 0.002)) / 0.002 : 0;
    return { p: q.p, d: q.d, v };
  }

  // ---------- 击穿：航线从舰体中心 1 个单位内穿过就算命中 ----------
  const th = new Float32Array(N).fill(1e9), te = new Float32Array(N).fill(1e9), hd = new Float32Array(N * 2);
  for (let i = 0; i < N; i++) {
    if (FLEE.includes(i)) continue;
    const c = shipC(i);
    for (const g of SEG) {
      const w = c.map((v, k) => v - g.a[k]), u = w[0] * g.d[0] + w[1] * g.d[1] + w[2] * g.d[2];
      if (u < 0 || u > g.len) continue;
      if (Math.hypot(w[0] - g.d[0] * u, w[1] - g.d[1] * u, w[2] - g.d[2] * u) > 1) continue;
      const t = tOfS(g.s0 + u);
      if (t < th[i]) { th[i] = t; hd[i * 2] = g.d[0]; hd[i * 2 + 1] = g.d[1]; }
    }
    if (th[i] < 1e8) te[i] = th[i] + 0.22 + 0.35 * R();   // 被穿透后，聚变堆稍后才失控爆开
  }
  const FIRST = ROW0 * COLS;                              // 第一艘：第 9 行最左
  te[FIRST] = th[FIRST] + 0.039;                         // 第一艘：慢放里先看清穿透和升温，再爆开
  const DIRECT = [...te].filter(v => v < 1e8).length;
  // ---------- 连锁：队形太密，爆炸会引爆相邻的舰（按最早被波及的时间传播）----------
  const done = new Uint8Array(N), heap = [];
  for (let i = 0; i < N; i++) if (te[i] < 1e8) heap.push(i);
  while (true) {
    let bi = -1;
    for (let k = 0; k < heap.length; k++) if (bi < 0 || te[heap[k]] < te[heap[bi]]) bi = k;
    if (bi < 0) break;
    const i = heap.splice(bi, 1)[0]; if (done[i]) continue; done[i] = 1;
    const c = i % COLS, r = Math.floor(i / COLS);
    for (let dr = -1; dr <= 1; dr++) for (let dc = -1; dc <= 1; dc++) {
      if (!dr && !dc) continue;
      const cc = c + dc, rr = r + dr; if (cc < 0 || cc >= COLS || rr < 0 || rr >= ROWS) continue;
      const j = rr * COLS + cc; if (done[j] || FLEE.includes(j)) continue;
      if (R() > (dr && dc ? 0.28 : 0.5)) continue;        // 不是每次都会波及
      const tj = te[i] + 0.55 + 1.1 * R();
      if (tj < te[j]) { te[j] = tj; heap.push(j); }
    }
  }
  for (let i = 0; i < N; i++) if (te[i] > 1e8 && !FLEE.includes(i)) te[i] = T_GO + 7.6 + 0.8 * R();   // 极少数漏网的，被最后一波扫到
  for (let i = 0; i < N; i++) if (te[i] < 1e8) te[i] = Math.min(te[i], T_GO + 8.2 + 0.6 * R());   // 连锁拖得太久的也在这一波里爆完，余波不拖
  const TE_SORTED = [...te].filter(v => v < 1e8).sort((a, b) => a - b);
  const aliveAt = t => { let lo = 0, hi = TE_SORTED.length; while (lo < hi) { const m = (lo + hi) >> 1; if (TE_SORTED[m] <= t) lo = m + 1; else hi = m; } return N - lo; };

  // ---------- 慢动作：分段子弹时间。以 a 为锚点（画面时间）：先放慢到 1/20，穿透时 1/120，升温时 1/24，爆开后回到正常 ----------
  const SLOW_K = [[-0.55, 1], [-0.3, 1 / 20], [-0.12, 1 / 120], [0.55, 1 / 120], [0.75, 1 / 24], [1.5, 1 / 24], [2.1, 1]];
  const SLOW = 1 / 120, TH_AT = 0.25;                     // 水滴中心穿过第一艘舰体中心的时刻 = a + 0.25
  const rate = (t, a) => { const u = t - a; if (u <= SLOW_K[0][0] || u >= SLOW_K[SLOW_K.length - 1][0]) return 1; let k = 0; while (u > SLOW_K[k + 1][0]) k++; const [u0, r0] = SLOW_K[k], [u1, r1] = SLOW_K[k + 1]; return r0 + (r1 - r0) * sstep(u0, u1, u); };
  const DT = 0.001;
  function table(a) { const n = Math.round(DUR / DT) + 1, s = new Float64Array(n); for (let i = 1; i < n; i++) s[i] = s[i - 1] + rate((i - 0.5) * DT, a) * DT; return s; }
  let lo = T_GO - 1, hi = T_GO + 4, TAB;
  for (let it = 0; it < 40; it++) { const a = (lo + hi) / 2; TAB = table(a); const mid = TAB[Math.round((a + TH_AT) / DT)]; if (mid < th[FIRST]) lo = a; else hi = a; }
  const SLOW_A = (lo + hi) / 2; TAB = table(SLOW_A);
  const simT = t => { const x = Math.max(0, Math.min(DUR, t)) / DT, i = Math.min(Math.floor(x), TAB.length - 2); return TAB[i] + (TAB[i + 1] - TAB[i]) * (x - i); };
  const screenT = tau => { let a = 0, b = TAB.length - 1; if (tau >= TAB[b]) return DUR + (tau - TAB[b]); while (b - a > 1) { const m = (a + b) >> 1; if (TAB[m] < tau) a = m; else b = m; } return (a + (tau - TAB[a]) / Math.max(TAB[b] - TAB[a], 1e-9)) * DT; };
  const SEG_T = SEG.map(g => tOfS(g.s0));                 // 每一段折线的起点（剧情时间）
  const T_EXIT = tOfS(SEG[SEG.length - 1].s0), T_PASS = screenT(T_EXIT + Math.hypot(...WP[WP.length - 1].map((v, i) => v - WP[WP.length - 2][i])) / VMAX);
  // 收尾三段（画面时间）：燃烧的方阵转过 → 两艘逃离 → 结尾字
  const T_ORBIT = T_PASS + 0.12, T_FLEESHOT = T_ORBIT + 1.7, T_END = T_FLEESHOT + 1.5;
  DUR = +(T_END + 2.3).toFixed(2);

  const WD = { DUR, COLS, ROWS, SX, SY, N, gx, gy, shipC, FLEE, T_FLEE, T_STOP, T_TURN, T_GO, P0, EXIT_CAM, PATH_L, WP, SEG_T, sOf, tOfS, dropAt, th, te, hd, FIRST, DIRECT, aliveAt,
    SLOW, SLOW_A, SLOW_HOLD: [SLOW_A + SLOW_K[1][0], SLOW_A + SLOW_K[SLOW_K.length - 1][0]], simT, screenT, T_EXIT, T_PASS, T_ORBIT, T_FLEESHOT, T_END };
  root.WD = WD;

  if (typeof module !== 'undefined' && require.main === module) {   // T_CONTACT / T_OUT：水滴头部触到首舰舰体、尾部离开（舰体半径 0.27 + 水滴半长 0.42）          // node：导出声音用的事件时间（已换算成画面时间）
    const S = x => +screenT(x).toFixed(3), ev = [];
    for (let i = 0; i < N; i++) if (te[i] < 1e8) ev.push({ t: S(te[i]), x: +(shipC(i)[0] / 250).toFixed(3), direct: th[i] < 1e8 ? 1 : 0, th: th[i] < 1e8 ? S(th[i]) : null, first: i === FIRST ? 1 : 0 });
    ev.sort((a, b) => a.t - b.t);
    console.log(JSON.stringify({ DUR, T_STOP: S(T_STOP), T_GO: S(T_GO), T_FLEE: S(T_FLEE), T_EXIT: S(WD.T_EXIT), T_PASS: +T_PASS.toFixed(3), T_END, T_TURN: S(T_TURN), T_FLEESHOT: +T_FLEESHOT.toFixed(3),
      T_CONTACT: S(tOfS(sOf(th[FIRST]) - 0.69)), T_OUT: S(tOfS(sOf(th[FIRST]) + 0.69)), SLOW_A, SLOW_HOLD: WD.SLOW_HOLD, SEG_T: SEG_T.map(S), DIRECT, events: ev }));
  }
})(typeof window !== 'undefined' ? window : globalThis);
