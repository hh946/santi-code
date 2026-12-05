// 古筝行动小样 v7（全片）时间轴，页面与 audio/make_audio_小样_v7.py 共用；等号后面是合法 JSON，脚本按 JSON 读
// 剧情时间 τ：倍速按 RATE_KEYS 分段线性变化（[片子秒, 倍速]），τ 是倍速对片子时间的积分。人穿过丝时 0.12 倍；船慢慢穿过丝阵那几段快进；撞岸以后不放慢
// 丝的平面固定在世界 x = 0；船沿 +x 以 V 米/秒“徐徐驶过”，船体中心开头在世界 x = XS0；船一直直着走，不转向
// 前 8 秒（分镜 v5）：船员在船体坐标 x = XM0 + WALK·τ 处朝船首走；片子 T_CUT 秒时整个人刚穿过丝；吊灯片子 T_LAMP 秒时被切
// 丝：第 k 根高 W0 + 0.5k（k = 0…49），甲板 DECK = 12.32
// 救生艇：船头吊索过丝后艇头下沉，绕船尾吊点荡下（角度 boatPhi）；船尾吊索也过丝后整条艇掉进河里
// 船尾过丝后 CRANK_DT 秒，曲轴从船尾右舷撞出，主机停了，船靠惯性直着漂
// 河道在前面往右（+z）缓缓拐弯（半径 BEND_R），船没拐：片子 T_CRASH 秒时船首左舷正好擦上左岸，CRASH_STOP 秒内停下；拐弯起点 XB 由此解出
// 撞岸以后：吃水线以上 STUB 片以下卡在岸里不动；上面各片是硬的钢板，按自下而上的顺序先后起步（第 s 片晚 ST_STEP·(s−STUB−1) 秒），往前滑 D、同时绕船尾往岸那边（左舷）偏 ψ，像一叠被推开的牌散成扇形
const FD = {"DUR": 29.5, "RATE_KEYS": [[0, 1], [2.0, 1], [2.25, 0.12], [3.7, 0.12], [4.3, 0.45], [4.9, 0.75], [5.3, 1], [8.2, 1], [8.8, 4], [9.475, 4], [10.075, 1], [16.3, 1], [16.8, 3.6], [17.717, 3.6], [18.217, 1], [60, 1]], "T_CUT": 3.0, "V": 2.5, "WALK": 1.4, "XM0": -60, "ZM": -13.0, "W0": 0.12, "NW": 50, "DECK": 12.32, "GAIT": 1.1, "PHI_C": 0.3, "E_LOOK0": 0.04, "E_LOOK1": 0.15, "E_FALL": 0.22, "TH_ACC": 4.0, "TH_MAX": 1.45, "T_LAMP": 0.8, "LAMP_DZ": 2.5, "LAMP_H": 1.65, "MAST_X": -92, "MAST_DT": 1.0, "BOAT_XF": -84.3, "BOAT_XR": -90.3, "BOAT_Z": 16.8, "BOAT_TOP": 17.3, "BOAT_H": 1.6, "SW_W": 2.6, "SW_Z": 1.3, "CRANK_DT": 0.6, "T_CRASH": 21.3, "BEND_R": 320, "CRASH_STOP": 0.6, "SLIDE_DELAY": 0.25, "STUB": 10, "PX": 110, "ST_STEP": 0.055, "DH": 40, "DS": 26, "PSI_H": 0.17, "PSI_S": 0.06, "PIV_X": -110, "TS": 0.55, "T_TXT2": 7.0, "T_TXT3": 22.3, "T_TITLE": 26.6, "BGM_AT": 0.0};
{
  const K = FD.RATE_KEYS, C = [0];
  for (let i = 1; i < K.length; i++) C.push(C[i - 1] + 0.5 * (K[i - 1][1] + K[i][1]) * (K[i][0] - K[i - 1][0]));
  FD.tau = t => { for (let i = 1; i < K.length; i++) if (t <= K[i][0]) { const d = t - K[i - 1][0], s = (K[i][1] - K[i - 1][1]) / (K[i][0] - K[i - 1][0]); return C[i - 1] + K[i - 1][1] * d + 0.5 * s * d * d; } return C[C.length - 1] + (t - K[K.length - 1][0]); };
  FD.tOfTau = x => { let a = 0, b = 60; for (let i = 0; i < 60; i++) { const m = (a + b) / 2; if (FD.tau(m) < x) a = m; else b = m; } return (a + b) / 2; };
}
FD.TAU_C = FD.tau(FD.T_CUT);
FD.XS0 = 0.2 - FD.XM0 - (FD.V + FD.WALK) * FD.TAU_C;                       // 船体中心开头的世界 x
FD.TAU_LAMP = FD.tau(FD.T_LAMP);
FD.LAMP_X = -FD.XS0 - FD.V * FD.TAU_LAMP;
FD.LAMP_Z = FD.ZM + FD.LAMP_DZ;
FD.TAU_LAMP_LAND = FD.TAU_LAMP + Math.sqrt(2 * FD.LAMP_H / 9.8);
FD.T_LAND = FD.tOfTau(FD.TAU_C + FD.E_FALL + Math.sqrt(FD.TH_MAX / FD.TH_ACC));
FD.T_HIT = FD.T_LAND + 0.15;
FD.TAU_MAST = (-FD.MAST_X - FD.XS0) / FD.V + FD.MAST_DT;                   // 桅杆过丝后晃了一下，上半截才从切口滑倒
FD.TAU_BOAT_F = (-FD.BOAT_XF - FD.XS0) / FD.V;                            // 救生艇船头那根吊索过丝：艇头一沉，吊在船尾那根上荡下来
FD.TAU_BOAT_R = (-FD.BOAT_XR - FD.XS0) / FD.V;                            // 船尾那根也断：整条艇掉进河里
FD.boatPhi = e => e <= 0 ? 0 : Math.PI / 2 * (1 - Math.cos(FD.SW_W * e) * Math.exp(-FD.SW_Z * e));   // 艇绕后吊点往下荡的角度
{ const ph = FD.boatPhi(FD.TAU_BOAT_R - FD.TAU_BOAT_F), L = 6, h = FD.BOAT_H, ymin = Math.min(0, -L * Math.sin(ph), -h * Math.cos(ph), -L * Math.sin(ph) - h * Math.cos(ph));
  FD.BOAT_YMIN = ymin; FD.TAU_SPLASH = FD.TAU_BOAT_R + Math.sqrt(2 * (FD.BOAT_TOP + ymin) / 9.8); }
FD.TAU_STERN = (110 - FD.XS0) / FD.V;                                     // 船尾过丝
FD.TAU_MAST_LAND = FD.TAU_MAST + 0.85;                                     // 桅杆上半截砸在驾驶台顶上
FD.TAU_CRANK_LAND = FD.TAU_STERN + FD.CRANK_DT + (9 + Math.sqrt(81 + 4 * 4.9 * 3.8)) / 9.8;   // 曲轴从水线上 3.8 米的破洞以竖直 9 米/秒飞出，落进河里
FD.TAU_CRANK = FD.TAU_STERN + FD.CRANK_DT;
// 船：转向前直行，撞岸后 CRASH_STOP 秒内减速停下（速度按 (1 − e/CRASH_STOP)² 降）
FD.TAU_CRASH = FD.tau(FD.T_CRASH);
FD.TAU_SLIDE = FD.TAU_CRASH + FD.SLIDE_DELAY;
FD.shipPose = tau => {
  const e = tau - FD.TAU_CRASH, xc = FD.XS0 + FD.V * FD.TAU_CRASH;
  if (e <= 0) return [FD.XS0 + FD.V * tau, 0, 0];
  const k = Math.min(e / FD.CRASH_STOP, 1);
  return [xc + FD.V * FD.CRASH_STOP / 3 * (1 - Math.pow(1 - k, 3)), 0, 0];
};
// 河道中线：x < XB 是直的；之后按半径 BEND_R 往 +z 拐，拐到斜率 1.7 以后变直。左岸边线 z = zc − 75·√(1 + zc′²)
{
  const R = FD.BEND_R, dm = 1.7 * R;
  FD.zc = x => { const d = x - FD.XB; return d <= 0 ? 0 : d < dm ? d * d / (2 * R) : dm * dm / (2 * R) + dm / R * (d - dm); };
  FD.zcp = x => { const d = x - FD.XB; return d <= 0 ? 0 : Math.min(d, dm) / R; };
  FD.bankZ = x => FD.zc(x) - 75 * Math.sqrt(1 + FD.zcp(x) ** 2);         // 左岸边线
  const hw = x => x > 70 ? 15 * Math.sqrt(Math.max(0, 1 - ((x - 70) / 40) ** 2)) : 15;
  const xc = FD.XS0 + FD.V * FD.TAU_CRASH;                                 // 撞岸时船体中心
  const touch = () => { let m = -1e9; for (let x = 0; x <= 110; x += 0.5) m = Math.max(m, FD.bankZ(xc + x) + hw(x)); return m; };   // > 0：左舷有一点进了岸
  let a = -400, b = 400; for (let i = 0; i < 60; i++) { FD.XB = (a + b) / 2; if (touch() > 0) a = FD.XB; else b = FD.XB; }
  FD.XB = (a + b) / 2;
}
// 撞岸后第 s 片：起步晚 ST_STEP·(s−STUB−1) 秒，进度 g = 1 − (1 + x)·e^(−x)，x = (u − 起步)/TS；往前滑 D = Dmax·g，绕船尾（船体 x = PIV_X）往左舷偏 ψ = ψmax·g
// 越高的片滑得越远、偏得越多；每片随机多一点少一点，边缘参差，一眼看出是一片片
FD.sliceStart = s => s <= FD.STUB ? 1e9 : s <= 25 ? FD.ST_STEP * (s - FD.STUB - 1) : FD.ST_STEP * (25 - FD.STUB - 1) + 0.02 * (s - 25);
FD.sliceG = (s, u) => { if (s <= FD.STUB) return 0; const x = (u - FD.sliceStart(s)) / FD.TS; return x <= 0 ? 0 : 1 - (1 + x) * Math.exp(-x); };
FD.jit = s => ((s * 37) % 11) / 10 - 0.5;
FD.sliceD = (s, u) => {
  if (s <= FD.STUB) return 0;
  const h = Math.min(s - FD.STUB, 25 - FD.STUB) / (25 - FD.STUB);
  const Dm = (8 + (FD.DH - 8) * h) * (1 + 0.3 * FD.jit(s)) + (s > 25 ? FD.DS * Math.pow((s - 25) / 25, 1.1) * (1 + 0.45 * FD.jit(s)) : 0);
  return Dm * FD.sliceG(s, u);
};
FD.slicePsi = (s, u) => {
  if (s <= FD.STUB) return 0;
  const h = Math.min(s - FD.STUB, 25 - FD.STUB) / (25 - FD.STUB);
  const Pm = FD.PSI_H * Math.pow(h, 1.3) * (1 + 0.5 * FD.jit(s + 3)) + (s > 25 ? FD.PSI_S * (s - 25) / 25 : 0);
  return Pm * FD.sliceG(s, u);
};
FD.sliceStop = s => FD.TAU_SLIDE + FD.sliceStart(s) + 3.5 * FD.TS;        // 基本停住（g ≈ 0.86）
