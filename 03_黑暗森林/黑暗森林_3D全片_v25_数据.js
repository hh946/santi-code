// 黑暗森林 · 3D 全片 v6 的时间轴：走位、关键时刻、台词、隐藏猎人、山野远处的猎人、连锁击杀、恒星系、星系。画面和声音共用。
//   node 黑暗森林_3D全片_v25_数据.js > audio/黑暗森林_3D全片_v10_cues.json
// 世界坐标：大家沿 -z 方向前进；侧面机位在 +x 一侧朝 -x 看，所以画面右边 = -z。
// v10 相对 v9：人化成的星系不再飞散到全空间，整团像发面一样从自己的中心慢慢胀开、变厚（星系也小一些）；
// 战争的节奏：林子里密集 → 后拉途中一阵短促的星际战争（攻击更猛：粗光矛、冲击环；镜头旁那团被看不见的射手从画外击穿）→ 长时间安静 →
// 广播"有人吗？" → 光粒打破平静 → 片名紧跟着出来，之后几乎没有动静。小孩吃果子后长得比 B 还高。
// v11 相对 v10：小孩一开始是个还在爬的小不点，跪着合手求饶；B 给了吃的才长大一点、站起来走路；后来吃灵果技术爆炸。
// 中枪的人朝子弹飞去的方向倒。后拉途中的攻击按《三体》里的武器一级级升：光矛 → 画外射手 → 黑域（降低光速，光被困住）→ 二向箔（降维成一幅画）。
// v12 相对 v11：B 蹲下翻吃的时，背后草丛里亮起两只眼睛（看不清是什么），预告那里有人；开头角落淡淡一个小标题；
// 林子里的猎人有大有小（最大的比长大后的小孩还高），小孩开枪后满林都是亮着的眼睛和轮廓，手机上也看得见。
// 广播的是一个像太阳系的恒星系：借太阳把信号放大发出去；光粒直接打中太阳，冲击波把行星一颗颗掀走。之后的时间整体后移 1 秒，安静段更长。
// v14 相对 v13：A 先发现 B（猛停、抬头、眼里一闪，镜头顺着他的目光摇过去，雾里 B 的眼睛反光），再飞快举枪；
// 草丛里的眼睛离 B 远得多（小孩藏在远处的草丛里，爬出来跪在远处求饶，B 把吃的抛过去）；B 走得快些，不挡住灵草长出来；
// 后拉途中镜头从一片大战场旁经过（几十个文明互射、接连爆炸，先密后疏）。
// v13 相对 v12：猎人按体型化成不同尺度的天体——小个子成行星系统、星系、搅过的水一样的涡旋；中等的成星系群、星云、星河；
// 大个子成星系团、超星系团（宇宙网）、混沌的星河。化开时整团在上下也散开，不再挤成一条线；同时它们上方下方、四周的空间里
// 一层层显出别的天体（有疏有密、有大有小，离得越远尺度越大），还有单独的星球在飞。全部用粒子画出形状。
(function () {
  const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
  const lerp = (a, b, k) => a + (b - a) * k;
  const sstep = (a, b, t) => { const k = clamp((t - a) / (b - a), 0, 1); return k * k * (3 - 2 * k); };
  function rng(seed) { return () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let x = Math.imul(seed ^ seed >>> 15, 1 | seed); x = x + Math.imul(x ^ x >>> 7, 61 | x) ^ x; return ((x ^ x >>> 14) >>> 0) / 4294967296; }; }
  // 关键帧（匀速）；同一时刻写两次表示镜头切走时的瞬移
  function kfl(keys, t) {
    if (t <= keys[0][0]) return keys[0][1];
    for (let i = 1; i < keys.length; i++) { const [t1, v1] = keys[i]; if (t < t1) { const [t0, v0] = keys[i - 1]; return t1 === t0 ? v1 : lerp(v0, v1, (t - t0) / (t1 - t0)); } }
    return keys[keys.length - 1][1];
  }

  const T = {
    // 第一幕：一开场石头后就透出火光 → 举火把的人走出来 → 一枪 → 伏低
    GLOW0: 0.25, STOP0: 0.9, STOP: 1.2, TM_OUT0: 1.0, TORCH_ON: 1.4, TM_OUT1: 2.0, TORCH_CALL: 2.3, SHOT1: 3.6, DROP: 3.75,
    // 对峙
    CUT_CLEARING: 5.5, B_ENTER: 6.5, A_SPOT: 7.25, FACE_OFF: 8.0, CUT_OTS: 8.8,
    A_LOWER: 14.2, HUSH: 14.95, B_SHOOT: 15.2, CUT_LOOT: 16.6,
    // 手伸进 A 的尸体里掏出吃的、吃下去变强；小孩露头 → 缩回去 → B 举枪 → 小孩举手站起来 → 放下枪、给吃的
    LOOT0: 18.3, FOOD_TAKE: 18.95, KID_PEEK: 18.85, EYES_BLINK: 19.9, EYES_SHIFT: 20.7, B_EAT: 19.55, B_POWER: 20.35,
    RUSTLE: 21.6, B_AIM_KID: 21.75, CUT_AIM: 21.95, KID_UP: 22.5, CUT_KIDPOV: 23.65, B_SPARE: 24.0, CUT_SPARE: 24.4,
    FOOD: 24.8, EAT0: 25.4, B_LEAVE: 26.3,
    // 两条路：小孩脚边长出灵草 → 摘果子吃 → 长大 → 反杀
    CUT_PATHS: 27.9, SPROUT0: 29.3, KID_STOP: 30.0, KID_SEE: 30.9, PICK: 31.4, EAT: 32.0, GROW0: 32.5,
    B_HEAR: 33.1, CUT_DUEL: 33.4, B_TURN: 33.5, GROW1: 33.8, KID_SHOOT: 34.05,
    // 小孩长大分三下猛长（SURGES），每下冲起两道青色光圈；脉冲枪 GUN0 → GUN1 由粒子从枪托到枪口一节节凝出来
    SURGES: [32.72, 33.12, 33.52], GUN0: 32.8, GUN1: 33.7,
    // 照亮森林、连锁；镜头往后拉，树隐去；人先亮 → 碎成粒子扭着旋起来（途中还在互射）→ 旋成星系 → 长大、散开到太空
    CUT_REVEAL: 34.2, CHAIN0: 34.75, MORPH0: 37.4, M_GLOW: 37.7, M_DIS: 38.3, M_FORM: 39.1, BLOOM0: 39.8, MORPH1: 42.6, BLOOM1: 46.0, CHAIN_END: 42.4,
    // 镜头继续后拉：一颗恒星从镜头旁经过后进画 → 向外广播（波纹 + "有人吗？"）→ 光粒 → 炸开；继续拉远，星系之间互射，画面渐暗，片名
    // 后拉途中从镜头旁边进画的天体：t 镜头经过它的时刻，ang 它在镜头周围哪个方向（度，0 = 右，90 = 上），kill 被击中的时刻
    ENTRIES: [
      // weapon：blind 画外射手的光束；domain 黑域（光速被降低，光出不来，整团被一个黑球吞掉）；foil 二向箔（一小片飘过来，碰到后整团塌成一幅平面的画往外铺开）
      { t: 40.3, type: 'cluster', ang: 205, kill: 41.55, weapon: 'blind' }, { t: 41.0, type: 'nebula', ang: 330, kill: 42.35, weapon: 'domain' }, { t: 41.9, type: 'spiral', ang: 140, kill: 43.25, weapon: 'foil' }, { t: 42.9, type: 'nebula2', ang: 35 },
      { t: 50.9, type: 'andromeda', ang: 160 }, { t: 52.8, type: 'nebula', ang: 60 },
    ],
    WAR0: 41.8, WAR1: 44.6, TRI_PASS: 43.3,   // 三体星系：镜头在 TRI_PASS 擦过它，之后它在左上方不远不近地留几秒
      // 后拉途中经过的战场
    STAR_PASS: 45.0, BROAD0: 46.2, SAY0: 46.5, PHOTOID0: 49.4, IMPACT: 49.9, GALWAR0: 53.6, DARK0: 51.5,
    TITLE: 51.1,
  };
  const DUR = 56.2;   // 故事时间的终点：片名 → 《三体》 → 结尾一问 → 下一期，停在最后一帧
  // 成片在两处镜头切换上直接跳过一段故事时间（看不出跳）：A 倒下后直接切到 B 已经走到尸体边；B 走开那段在暗一下时跳过
  const SKIPS = [[16.25, 17.65], [27.3, T.CUT_PATHS]];
  const OUT_DUR = +(DUR - SKIPS.reduce((a, k) => a + k[1] - k[0], 0)).toFixed(3);
  const storyT = o => { let s = o; for (const [a, b] of SKIPS) if (s >= a) s += b - a; return s; };
  const STRIDE = 0.75, RUN_STRIDE = 1.05, KID_STRIDE = 0.5;

  const A_Z = [[0, -2.88], [T.STOP0, -3.96], [T.STOP, -4.14], [T.CUT_CLEARING, -4.14], [T.CUT_CLEARING, -7.6], [T.A_SPOT, -14.9], [T.A_SPOT + 0.3, -15.4], [T.FACE_OFF, -15.5]];   // 第二幕半蹲快跑过来，发现 B 猛地刹住
  const B_Z = [[0, -30], [T.B_ENTER, -30], [T.FACE_OFF - 0.1, -24.0], [15.8, -24.0], [T.LOOT0, -15.85], [T.B_LEAVE, -15.85], [T.CUT_PATHS, -18.2], [T.CUT_PATHS, -28.8], [29.15, -32.4], [T.B_HEAR - 0.1, -34.5]];   // 两条路：B 先快步走过灵草的位置，不挡住它长出来
  // 小孩藏在离 B 10 米远的草丛里：贴地机位里正好在画面中间、大石头脚下，眼睛一亮观众立刻看到；爬出来一点跪着求饶；B 走后跟上去
  const B_LOOT = [0, -15.85];
  const KB = [-10.4, -14.6], KBEG = [-9.6, -14.7], KFOL = [-8.4, -15.6];
  const C_Z = [[0, KB[1]], [T.KID_UP, KB[1]], [T.KID_UP + 0.45, KBEG[1]], [T.B_LEAVE + 0.5, KBEG[1]], [T.CUT_PATHS, KFOL[1]], [T.CUT_PATHS, -26.2], [T.KID_STOP, -29.9]];
  const C_X = [[0, KB[0]], [T.KID_UP, KB[0]], [T.KID_UP + 0.45, KBEG[0]], [T.B_LEAVE + 0.5, KBEG[0]], [T.CUT_PATHS, KFOL[0]], [T.CUT_PATHS, -3.2]];
  const TORCH_POS = [-14, 0, -12], SNIPER_POS = [-21.3, 1.7, -27.5];
  // 举火把的人原本藏在一块大石头后面：石头在 A 看过去的视线上偏一点，他从石头后横着走出来
  const A_STOP = [0, -4.14];
  const dirAT = (() => { const dx = TORCH_POS[0] - A_STOP[0], dz = TORCH_POS[2] - A_STOP[1], l = Math.hypot(dx, dz); return [dx / l, dz / l]; })();
  const perpAT = [-dirAT[1], dirAT[0]];
  const ROCK = [TORCH_POS[0] + perpAT[0] * 1.9 + dirAT[0] * 0.9, 0, TORCH_POS[2] + perpAT[1] * 1.9 + dirAT[1] * 0.9];
  // 藏的方向按开场侧面机位算（镜头在 A 右侧 +x 处），保证一开始只看得见光、看不见人和火苗
  const CAM0 = [5, -3.6], dC = (() => { const dx = ROCK[0] - CAM0[0], dz = ROCK[2] - CAM0[1], l = Math.hypot(dx, dz); return [dx / l, dz / l]; })(), pC = [-dC[1], dC[0]];
  const TM_START = [ROCK[0] + dC[0] * 1.8, ROCK[2] + dC[1] * 1.8];
  const TM_MID = [ROCK[0] - pC[0] * 1.7 + dC[0] * 0.5, ROCK[2] - pC[1] * 1.7 + dC[1] * 0.5];   // 绕到石头侧面，不穿过石头
  const TM_TM = T.TM_OUT0 + 0.45;
  const TM_X = [[0, TM_START[0]], [T.TM_OUT0, TM_START[0]], [TM_TM, TM_MID[0]], [T.TM_OUT1, TORCH_POS[0]]];
  const TM_Z = [[0, TM_START[1]], [T.TM_OUT0, TM_START[1]], [TM_TM, TM_MID[1]], [T.TM_OUT1, TORCH_POS[2]]];
  const BUSH_KID = [KB[0], 0, KB[1]];   // B 拿吃的时面朝 +z，草丛在他左手边远处
  const FRUIT = [-3.25, 0, -30.45];
  const DUEL_C = [-3.2, 0, -29.9], DUEL_B = [0, 0, -34.5];
  const CENTER = [-6, 0, -30];

  // ---------- 地形：脚下这片是平的，往外是连绵起伏的山 ----------
  function hgt(x, z) {
    const r = Math.hypot(x - CENTER[0], z - CENTER[2]), k = sstep(75, 190, r);
    if (k <= 0) return 0;
    const b = 13 * (1 + Math.sin(x * 0.012 + 1.3) * Math.cos(z * 0.014 + 0.4)) + 8 * Math.sin(x * 0.029 + z * 0.021 + 2) + 4 * Math.sin(z * 0.061 - x * 0.017) + 3 * Math.sin(x * 0.083 + 1) * Math.sin(z * 0.071);
    return k * Math.max(0, b + 8) * 2.2 + sstep(300, 900, r) * 90;
  }

  // ---------- 隐藏的猎人：小孩开枪照亮森林时才看得到 ----------
  const R = rng(20261023);
  const HUNTERS = [];
  {
    let tries = 0;
    while (HUNTERS.length < 46 && tries++ < 5000) {
      const x = -38 + R() * 52, z = -4 - R() * 58;
      if (x > 6) continue;                                                                       // 不挡揭示镜头（机位在 +x 一侧）
      if (Math.hypot(x - DUEL_C[0], z - DUEL_C[2]) < 6 || Math.hypot(x - DUEL_B[0], z - DUEL_B[2]) < 5) continue;
      if (x > -6 && x < 3 && z > -38 && z < -12) continue;                                    // 两条路附近不站人
      if (HUNTERS.some(h => Math.hypot(h.x - x, h.z - z) < 3.2)) continue;
      const yaw = Math.atan2(-(DUEL_C[0] - x), -(DUEL_C[2] - z));                              // 枪口对着小孩
      HUNTERS.push({ id: 'H' + HUNTERS.length, x, z, yaw: yaw + (R() - 0.5) * 0.5, crouch: R() < 0.35 ? 0.8 : R() * 0.3, s: 0.92 + R() * 0.16 });
    }
    // 体型有大有小：多数常人，一些高大的，少数巨大的（比长大后的小孩还高）。用另一个随机数，不打乱后面的布局
    const Rs = rng(777);
    for (const h of HUNTERS) { const r = Rs(); h.s = r < 0.55 ? 0.85 + Rs() * 0.35 : r < 0.84 ? 1.35 + Rs() * 0.55 : 2.2 + Rs() * 0.9; h.ph = Rs() * 6.28; }
  }
  // 化开之后镜头退到的位置（恒星系要避开它）
  const CAM_SPACE = [150, 70, 50];
  const SPACE_LOOK = [-14, 2, -34], nrm = v => { const l = Math.hypot(...v); return v.map(x => x / l); };
  const PULL_DIR = nrm([1, 0.2, 0.1]), END_DIR = nrm([1, 0.32, 0.3]);
  // ---------- 连锁：有人打死小孩 → 开枪的人暴露 → 被下一个人打死……越来越密 ----------
  const SHOTS = [];   // { t, from, to }
  const SYSTEMS = [];
  {
    const used = new Set();
    const P = s => s.fx !== undefined ? { x: s.fx, y: s.fy, z: s.fz } : { x: s.x, y: 1.3, z: s.z };
    const pos = id => id === 'C' ? { x: DUEL_C[0], y: 1, z: DUEL_C[2] } : P(SYSTEMS.find(s => s.id === id) || HUNTERS.find(h => h.id === id));
    const dist = (a, b) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
    const pick = (list, from, lo, hi) => {
      const p = pos(from), c = list.filter(h => !used.has(h.id) && h.id !== from && dist(P(h), p) > lo && dist(P(h), p) < hi);
      return c.length ? c[Math.floor(R() * c.length)] : list.find(h => !used.has(h.id) && h.id !== from);
    };
    let prev = 'C', t = T.CHAIN0, gap = 0.85;
    while (t < T.M_GLOW - 0.1) {                            // 人开始发亮前，林子里的枪声先告一段落
      const h = pick(HUNTERS, prev, 6, 30); used.add(h.id);
      SHOTS.push({ t: +t.toFixed(3), from: h.id, to: prev });
      prev = h.id; t += gap; gap = Math.max(0.16, gap * 0.86);
    }
    // 星系：活着的人各自变成一个（就在他站的地方升起、长大），再加上更深处本来就有的。化开时整片按同一个比例绽开，再各自在上下方向散开
    const dead = new Set(SHOTS.map(s => s.to));
    const EXP = 7;
    // 天体类型和大小：小个子 → 行星系统 / 星系 / 涡旋；中等 → 星系群 / 星云 / 星河 / 大星系；大个子 → 星系团 / 超星系团 / 混沌星河 / 大星云
    const Rt = rng(1313), pickW = L => L[Math.floor(Rt() * L.length)];
    const GR = { planetary: [1.6, 2.4], spiral: [2.8, 4.4], barred: [2.8, 4.2], elliptical: [2.4, 3.6], irregular: [2.4, 3.6], vortex: [3, 4.5],
      group: [9, 12], nebula: [8, 11], river: [10, 13], cluster: [15, 19], web: [19, 25], lone: [0.5, 0.9] };
    const typeFor = hs => hs < 1.25 ? pickW(['planetary', 'planetary', 'spiral', 'barred', 'elliptical', 'irregular', 'vortex', 'planetary'])
      : hs < 2.05 ? pickW(['group', 'group', 'nebula', 'river', 'spiral', 'group']) : pickW(['cluster', 'web', 'river', 'nebula', 'cluster']);
    const sizeFor = (type, hs) => { const [a, b] = GR[type]; return (a + Rt() * (b - a)) * (type === 'spiral' && hs >= 1.25 ? 1.5 : type === 'nebula' && hs >= 2.05 ? 1.4 : type === 'vortex' && hs >= 1.25 ? 1.6 : 1); };
    const CLS = {}; for (const h of HUNTERS) { const type = typeFor(h.s); CLS[h.id] = { type, gr: sizeFor(type, h.s), hs: h.s }; }
    // 镜头后拉的路线（从 SPACE_LOOK 沿 PULL_DIR 往外）附近不放星系，免得糊到镜头上
    const onPath = (x, y, z) => { const dx = x - SPACE_LOOK[0], dy = y - SPACE_LOOK[1], dz = z - SPACE_LOOK[2]; let best = 1e9;
      for (const d of [PULL_DIR, END_DIR]) { const k = dx * d[0] + dy * d[1] + dz * d[2]; if (k > 20) best = Math.min(best, Math.hypot(dx - d[0] * k, dy - d[1] * k, dz - d[2] * k) - k * 0.12); }
      return best < 70; };
    const nearCam = (x, y, z) => onPath(x, y, z);
    // 胀开：以这群人的中心为原点整体放大 2.6 倍，上下各自散开一些（变厚），再加一点随机；镜头后拉的路线附近的推开
    const alive0 = HUNTERS.filter(h => !dead.has(h.id)), CX = alive0.reduce((a, h) => a + h.x, 0) / alive0.length, CZ = alive0.reduce((a, h) => a + h.z, 0) / alive0.length;
    const bloom = s => {
      for (let k = 0; k < 40; k++) {
        let fx = CX + (s.x - CX) * 2.6 + (R() - 0.5) * 10, fy = 1 + (R() + R() + R() - 1.5) * 44, fz = CZ + (s.z - CZ) * 2.6 + (R() - 0.5) * 10;   // 上下也散开，不挤成一条线
        const dx = fx - SPACE_LOOK[0], dy = fy - SPACE_LOOK[1], dz = fz - SPACE_LOOK[2], kk = dx * PULL_DIR[0] + dy * PULL_DIR[1] + dz * PULL_DIR[2];
        if (kk > 10) { const px = dx - PULL_DIR[0] * kk, py = dy - PULL_DIR[1] * kk, pz = dz - PULL_DIR[2] * kk, pd = Math.hypot(px, py, pz), need = 16;
          if (pd < need) { const m = (need - pd) / Math.max(pd, 0.1); fx += px * m; fy += py * m; fz += pz * m; } }
        if (!SYSTEMS.some(o => Math.hypot(o.fx - fx, o.fy - fy, o.fz - fz) < 0.55 * ((o.gr0 || 3) + (s.gr0 || 3)))) { s.fx = fx; s.fy = fy; s.fz = fz; return true; }
      }
      return false;
    };
    for (const h of HUNTERS) if (!dead.has(h.id)) { const s = { id: h.id, x: h.x, gy: 1.3, z: h.z, kind: 'hunter', gr0: CLS[h.id].gr }; if (bloom(s)) SYSTEMS.push(s); }
    for (let n = 0, tries = 0; n < 240 && tries < 30000; tries++) {
      const u = R() * 2 - 1, a = R() * 6.283, r = 220 + Math.pow(R(), 0.7) * 900, q = Math.sqrt(1 - u * u);
      const x = CENTER[0] + q * Math.cos(a) * r, y = u * r * 0.7, z = CENTER[2] + q * Math.sin(a) * r;
      if (nearCam(x, y, z) || SYSTEMS.some(s => Math.hypot(s.fx - x, s.fy - y, s.fz - z) < 40)) continue;
      SYSTEMS.push({ id: 'S' + n, x, gy: y, z, fx: x, fy: y, fz: z, kind: 'deep' }); n++;
    }
    const TYPES = ['spiral', 'spiral', 'spiral', 'barred', 'elliptical', 'elliptical', 'irregular', 'nebula'];
    for (const s of SYSTEMS) { s.type = TYPES[Math.floor(R() * TYPES.length)]; s.gr = s.kind === 'hunter' ? 2.6 + R() * 2.2 : 6 + R() * 10; s.r = s.gr; s.orbits = 2 + Math.floor(R() * 3); s.tilt = (R() - 0.5) * 1.4; s.ph = R() * 6.28; s.warm = R(); }
    for (const s of SYSTEMS) if (s.kind === 'hunter') { const c = CLS[s.id]; s.type = c.type; s.gr = s.r = c.gr; s.hs = c.hs; delete s.gr0; }
    // 楼上楼下：人化开时，他们上方、下方、四周的空间里一层层显出别的天体。随机分布、有疏有密；离这片林子越远，尺度越大；还有单独的星球在飞
    {
      const Rl = rng(2468), FC = [CX, 1, CZ];
      const offPath = (x, y, z, need) => { const dx = x - SPACE_LOOK[0], dy = y - SPACE_LOOK[1], dz = z - SPACE_LOOK[2]; let best = 1e9;
        for (const d of [PULL_DIR, END_DIR]) { const k = dx * d[0] + dy * d[1] + dz * d[2]; if (k > -5) best = Math.min(best, Math.hypot(dx - d[0] * k, dy - d[1] * k, dz - d[2] * k) - Math.max(0, k) * 0.1); }
        return best > need; };
      const pickL = L => L[Math.floor(Rl() * L.length)];
      // 近处一圈（就在人群正上方、正下方）小尺度的多，再往外一圈中等，最外一圈大尺度
      for (let n = 0, tries = 0; n < 85 && tries < 30000; tries++) {
        const ring = n < 32 ? 0 : n < 60 ? 1 : 2, sg = Rl() < 0.5 ? -1 : 1;
        const x = FC[0] + (Rl() - 0.7) * [110, 240, 420][ring], z = FC[2] + (Rl() - 0.5) * [120, 260, 460][ring];
        const near = Math.hypot(x - FC[0], z - FC[2]) < 70;
        const y = FC[1] + sg * ((near ? 14 : 0) + Math.pow(Rl(), 1.2) * [60, 140, 260][ring]);
        const d = Math.hypot(x - FC[0], y - FC[1], z - FC[2]);
        if ((ring === 0 && d > 80) || (ring === 1 && (d < 60 || d > 170)) || (ring === 2 && d < 140)) continue;
        const type = d < 70 ? pickL(['planetary', 'planetary', 'spiral', 'elliptical', 'irregular', 'vortex', 'barred'])
          : d < 150 ? pickL(['spiral', 'barred', 'group', 'nebula', 'vortex', 'elliptical', 'river']) : pickL(['group', 'cluster', 'web', 'river', 'cluster', 'nebula']);
        const [a, b] = GR[type], gr = (a + Rl() * (b - a)) * (d > 150 ? 2.2 : d > 70 ? 1.6 : 1.2);
        if (!offPath(x, y, z, 10 + gr * 1.3) || SYSTEMS.some(o => Math.hypot(o.fx - x, o.fy - y, o.fz - z) < 0.9 * (o.gr + gr))) continue;
        SYSTEMS.push({ id: 'L' + n, x, gy: y, z, fx: x, fy: y, fz: z, kind: 'layer', type, gr, r: gr, app: +(T.M_DIS + 0.2 + Math.min(1, d / 230) * 3.0 + Rl() * 0.7).toFixed(2) }); n++;
      }
      for (let n = 0; n < 60; n++) {   // 单独的星球：近处飞过，方向各不相同
        const u = Rl() * 2 - 1, a = Rl() * 6.283, q = Math.sqrt(1 - u * u), r = 12 + Rl() * 110, x = FC[0] + q * Math.cos(a) * r, y = FC[1] + u * r * 0.8, z = FC[2] + q * Math.sin(a) * r;
        if (!offPath(x, y, z, 6)) continue;
        const v = [Rl() - 0.5, (Rl() - 0.5) * 0.5, Rl() - 0.5], vl = Math.hypot(...v), sp = 1.5 + Rl() * 4;
        SYSTEMS.push({ id: 'P' + n, x, gy: y, z, fx: x, fy: y, fz: z, kind: 'layer', type: 'lone', gr: 0.5 + Rl() * 0.5, r: 0.7, v: v.map(c => +(c / vl * sp).toFixed(2)), app: +(T.M_DIS + 0.3 + Rl() * 2.2).toFixed(2) });
      }
    }
    // 化开途中：光点人之间还在互射，被打中的当场炸散（距离按林子里的位置算）
    {
      const hs = SYSTEMS.filter(s => s.kind === 'hunter');
      t = Math.max(t, T.M_DIS + 0.25); gap = 0.28;
      while (t < T.BLOOM0 - 0.1) {
        const p = SYSTEMS.find(s => s.id === prev) || { x: DUEL_C[0], z: DUEL_C[2] };
        const c = hs.filter(h => !used.has(h.id) && h.id !== prev && Math.hypot(h.x - p.x, h.z - p.z) > 4 && Math.hypot(h.x - p.x, h.z - p.z) < 40);
        const h = c.length ? c[Math.floor(R() * c.length)] : hs.find(x => !used.has(x.id) && x.id !== prev); if (!h) break;
        used.add(h.id); SHOTS.push({ t: +t.toFixed(3), from: h.id, to: prev, space: true, morph: true });
        prev = h.id; t += gap * (0.7 + R() * 0.6);
      }
    }
    // 后拉途中一阵短促的星际战争（在这团星系里）：先密后疏，之后安静
    for (const tt of [40.0, 40.25, 40.45, 40.62, 40.8, 41.1]) {
      const h = pick(SYSTEMS.filter(x => x.kind === 'hunter'), prev, 6, 90); if (!h) break; used.add(h.id);
      SHOTS.push({ t: tt, from: h.id, to: prev, space: true, lance: true }); prev = h.id;
    }
    SHOTS.sort((a, b) => a.t - b.t);
  }
  // ---------- 拉远后：星系之间互相开火（被打中的那个暗下去） ----------
  const GAL_SHOTS = [];
  {
    const Rw = rng(4242), hit = new Set(SHOTS.map(x => x.to)); let t = T.GALWAR0;
    const alive = () => SYSTEMS.filter(s => !hit.has(s.id));
    for (const tt of [T.GALWAR0, T.GALWAR0 + 1.9]) {   // 片名之后只剩远处偶尔一闪
      const A = alive(), a = A[Math.floor(Rw() * A.length)];
      const B = A.filter(b => b !== a && b.kind === 'deep' && Math.hypot(b.fx - a.fx, b.fy - a.fy, b.fz - a.fz) < 420); const b = B[Math.floor(Rw() * B.length)];
      if (b) { GAL_SHOTS.push({ t: tt, from: a.id, to: b.id }); hit.add(b.id); }
    }
  }
  // ---------- 后拉途中经过的战场：几十个文明挤在一起互射，接连有被打爆的；先密后疏 ----------
  const WAR = { n: 28, shots: [] };
  {
    const Rw = rng(9090), alive = [...Array(WAR.n).keys()]; let t = T.WAR0, gap = 0.012;
    while (t < T.WAR1 && alive.length > 3) {
      const a = alive[Math.floor(Rw() * alive.length)]; let b = a; while (b === a) b = alive[Math.floor(Rw() * alive.length)];
      const kill = Rw() < 0.12; if (kill) alive.splice(alive.indexOf(b), 1);
      WAR.shots.push({ t: +t.toFixed(3), a, b, kill, pan: +((Rw() - 0.5) * 1.6).toFixed(2) });
      t += gap * (0.5 + Rw()); gap = Math.min(0.3, gap * 1.032);
    }
  }
  for (const s of SYSTEMS) { const a = SHOTS.find(x => x.to === s.id), b = GAL_SHOTS.find(x => x.to === s.id); s.die = a ? a.t + (a.lance ? 0.22 : 0) : b ? b.t + 0.4 : 1e9; }   // 被打中的时刻（光矛飞 0.22 秒，星系之间的光束飞 0.4 秒）
  const firstShotAt = id => { const s = SHOTS.find(x => x.to === id); return s ? s.t : Infinity; };

  // ---------- 声音事件表 ----------
  function steps(keys, t0, t1, stride) {
    const out = []; let last = null, lastV = null;
    for (let t = t0; t < t1; t += 1 / 480) {
      const v = kfl(keys, t), k = Math.floor(v / stride);
      if (last !== null && k !== last && Math.abs(v - lastV) < 0.2) out.push(+t.toFixed(3));
      last = k; lastV = v;
    }
    return out;
  }
  const LINES = [
    { t: 9.1, who: 'A', text: '放下枪！' },
    { t: 9.75, who: 'B', text: '你先放下！' },
    { t: 10.35, who: 'A', text: '你先放下！' },
    { t: 11.0, who: 'B', text: '你放下，我就放下。' },
    { t: 11.9, who: 'A', text: '我放下了，你打我怎么办？' },
    { t: 13.0, who: 'B', text: '我怎么知道，我放下了你不打我？' },
    { t: T.A_LOWER, who: 'A', text: '我是好人，我不会杀人！' },
  ];
  // 心跳：画面（镜头一顿一顿地震、画面边缘一下下收暗）和声音用同一份时间。a 轻重，kid 小孩那段更快更轻
  const HEART = (() => {
    const h = [];
    for (let i = 0; i < 3; i++) h.push({ t: T.DROP + 0.7 + 0.62 * i, a: 0.6 - 0.1 * i });
    h.push({ t: T.A_SPOT + 0.05, a: 0.7 });
    h.push({ t: T.A_SPOT + 0.62, a: 0.55 });
    for (let tb = T.FACE_OFF + 0.4; tb < T.HUSH - 0.1;) { const k = (tb - T.FACE_OFF) / (T.HUSH - T.FACE_OFF); h.push({ t: +tb.toFixed(3), a: +(0.45 + 0.45 * k).toFixed(3) }); tb += 60 / (66 + 74 * k); }
    for (let tb = T.CUT_AIM; tb < T.B_SPARE + 0.3; tb += 0.36) h.push({ t: +tb.toFixed(3), a: 0.55, kid: true });
    return h;
  })();
  function heartAt(t) {   // 0~1 的心跳脉冲：咚（大）—哒（小）
    let v = 0;
    for (const h of HEART) { const d = t - h.t; if (d < -0.05 || d > 0.6) continue; const g = d2 => d2 > 0 ? (1 - Math.exp(-d2 / 0.012)) * Math.exp(-d2 / 0.09) : 0; v += h.a * (g(d) + 0.6 * g(d - (h.kid ? 0.12 : 0.17))); }
    return Math.min(1, v);
  }
  function cues() {
    const panZ = z => clamp(-(z + 30) / 26, -1, 1);
    const tmD = []; for (let t = T.TM_OUT0 + 0.2; t < T.TM_OUT1; t += 0.34) tmD.push(+t.toFixed(3));
    return {
      DUR, OUT_DUR, SKIPS, T, LINES: LINES.map(l => ({ t: l.t, who: l.who })),
      stepsA: [...steps(A_Z, 0, T.CUT_CLEARING, STRIDE), ...steps(A_Z, T.CUT_CLEARING, T.FACE_OFF, RUN_STRIDE)], stepsB: steps(B_Z, T.B_ENTER, T.B_HEAR, STRIDE), stepsC: steps(C_Z, T.B_LEAVE, T.KID_STOP, KID_STRIDE), stepsTM: tmD,
      kills: T.ENTRIES.filter(e => e.kill).map(e => ({ t: e.kill, weapon: e.weapon, pan: +Math.cos(e.ang * Math.PI / 180).toFixed(2) })),
      chain: SHOTS.map(s => { const h = s.space ? SYSTEMS.find(x => x.id === s.from) : HUNTERS.find(x => x.id === s.from); return { t: s.t, pan: +(s.space ? clamp((h.fx + 6) / 300, -1, 1) : panZ(h.z)).toFixed(2), space: !!s.space, side: !!s.side, lance: !!s.lance }; }),
      war: WAR.shots.map(w => ({ t: w.t, kill: w.kill, pan: w.pan })), aSpot: T.A_SPOT, heart: HEART, surges: T.SURGES,
      galShots: GAL_SHOTS.map(g => { const a = SYSTEMS.find(x => x.id === g.to); return { t: g.t, pan: +clamp((a.fx - CENTER[0]) / 900, -1, 1).toFixed(2) }; }),
    };
  }

  const DF25 = { T, DUR, OUT_DUR, SKIPS, storyT, clamp, lerp, sstep, kfl, STRIDE, RUN_STRIDE, KID_STRIDE, A_Z, B_Z, C_Z, C_X, TM_X, TM_Z, ROCK, TORCH_POS, SNIPER_POS, BUSH_KID, B_LOOT, FRUIT, DUEL_C, DUEL_B, CENTER, hgt,
    HUNTERS, SHOTS, SYSTEMS, WAR, CAM_SPACE, SPACE_LOOK, PULL_DIR, END_DIR, GAL_SHOTS, LINES, firstShotAt, cues, HEART, heartAt };
  if (typeof window !== 'undefined') window.DF25 = DF25;
  if (typeof module !== 'undefined' && require.main === module) console.log(JSON.stringify(cues(), null, 1));
})();
