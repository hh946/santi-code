# 二向箔样片的声音设计：全部用合成生成，和画面共用同一套事件时间（cues.json）。
# 用法：uv run -q --with numpy --with scipy python make_audio.py   → 输出 二向箔音效.wav、cues.json
import json, os
import numpy as np
import scipy.signal as sg
from scipy.io import wavfile

HERE = os.path.dirname(os.path.abspath(__file__))
SR, DUR = 48000, 22.55
N = int(SR * DUR)
T = np.arange(N) / SR
rng = np.random.default_rng(20261021)

# ---------- 与网页一致的事件时间 ----------
T_HIT, F, BOX, PULL_L = 4.4, (48.86, -17.79), (0.55, 0.95), 18.0
# 行星：名称、轨道半径、开场相位（度）、半径；公转按开普勒比例、俯视逆时针，二向箔展开后约 3 秒内停住（与网页同一公式）
BODIES = [('太阳', 0, 0, 7), ('水星', 14, 33.2, 0.75), ('金星', 20, 25.0, 1.2), ('地球', 27, -2.4, 1.8),
          ('火星', 34, 2.7, 1.15), ('木星', 50, 1.4, 4.2), ('土星', 60, 87.1, 3.5),
          ('天王星', 68, 45.9, 2.3), ('海王星', 76, 125.0, 2.3)]
def orb_t(t): return t if t < T_HIT else T_HIT + 1.5 * (1 - np.exp(-(t - T_HIT) / 1.5))
def center(a, th0, t):
    if a == 0: return (0.0, 0.0)
    g = np.radians(th0 - 4 * (27 / a) ** 1.5 * orb_t(t)); return (a * np.cos(g), a * np.sin(g))
def sdbox(x, z):
    dx, dz = abs(x - F[0]) - BOX[0], abs(z - F[1]) - BOX[1]
    return np.hypot(max(dx, 0), max(dz, 0)) + min(max(dx, dz), 0)
def t_of(r): return T_HIT if r <= 0 else T_HIT + 10 * (r / 110) ** (1 / 1.6)
def solve(a, th0, r, off):
    h = T_HIT
    for _ in range(30): c = center(a, th0, h); h = t_of(sdbox(*c) - r - off)
    return h
CUES = []
for name, a, th0, r in BODIES:
    c = center(a, th0, 99)
    CUES.append({'name': name, 'r': r, 'pull': round(solve(a, th0, r, PULL_L), 3), 'hit': round(solve(a, th0, r, 0), 3), 'pan': float(np.clip(c[1] / 40, -0.8, 0.8))})
CUES.sort(key=lambda c: c['hit'])
SUN = next(c for c in CUES if c['name'] == '太阳')
T_LINE = 18.5
T_FLY = 14.4
T_PASS = 0.8                                   # 纸条从镜头前掠过

# ---------- 工具 ----------
def sos(kind, f, order=4): return sg.butter(order, f, kind, fs=SR, output='sos')
def lp(x, f, o=4): return sg.sosfilt(sos('low', f, o), x)
def hp(x, f, o=2): return sg.sosfilt(sos('high', f, o), x)
def bp(x, lo, hi, o=2): return sg.sosfilt(sos('band', (lo, hi), o), x)
def lpv(x, fc):                               # 截止频率随时间变化的低通：几档固定低通按对数频率交叉淡化
    cuts = np.array([60, 120, 240, 480, 960, 1920, 3840, 7680])
    outs = [lp(x, c) for c in cuts]
    pos = np.clip(np.interp(np.log2(np.maximum(fc, 1)), np.log2(cuts), np.arange(len(cuts))), 0, len(cuts) - 1.001)
    k = np.floor(pos).astype(int); fr = pos - k
    return np.choose(k, outs[:-1]) * (1 - fr) + np.choose(k, outs[1:]) * fr
def env(pts): xs, ys = zip(*pts); return np.interp(T, xs, ys)
def norm(x): return x / (np.max(np.abs(x)) + 1e-9)
def noise(n=N): return rng.standard_normal(n)
def osc(freq):                                # 频率可随时间变化的正弦
    return np.sin(2 * np.pi * np.cumsum(freq) / SR)

dryL, dryR, sendL, sendR = (np.zeros(N) for _ in range(4))
def put(x, t0, gain=1.0, pan=0.0, send=0.0):
    i0 = int(t0 * SR); x = x[: max(0, N - i0)] * gain; i1 = i0 + len(x)
    gl, gr = np.cos((pan + 1) * np.pi / 4) * np.sqrt(2), np.sin((pan + 1) * np.pi / 4) * np.sqrt(2)
    dryL[i0:i1] += x * gl; dryR[i0:i1] += x * gr
    sendL[i0:i1] += x * gl * send; sendR[i0:i1] += x * gr * send
def local(dur): return np.arange(int(dur * SR)) / SR

# ---------- 1. 宇宙底噪：极低频轰鸣 + 冷风 ----------
bed_env = env([(0, 0), (0.6, 0.55), (4.4, 0.7), (7, 0.9), (10, 1.1), (12.5, 0.7), (16.5, 0.55), (T_LINE, 0.25), (23, 0.12), (25, 0)])
for side, seed_pan in ((0, -0.6), (1, 0.6)):
    rumble = norm(lp(hp(np.cumsum(noise()), 18), 110)) * 0.45
    wind = bp(noise(), 350, 1400) * (0.5 + 0.5 * lp(noise(), 0.3, 2) * 40).clip(0, 1.5) * 0.05
    put((rumble + wind) * bed_env, 0, pan=seed_pan, send=0.15)
drone = sum(a * osc(np.full(N, f)) * (0.75 + 0.25 * np.sin(2 * np.pi * (0.07 + 0.03 * k) * T + k))
            for k, (f, a) in enumerate([(27.5, 0.35), (41.2, 0.22), (55.0, 0.18), (82.4, 0.08)]))
put(drone * bed_env, 0, send=0.1)

# ---------- 2. 二向箔漂入：玻璃般的高频闪光 + 下滑哨音 ----------
shim = np.zeros(N)
for f in (2093, 2637, 3136, 3951, 5274):
    am = np.clip(lp(noise(), 1.5, 2) * 60 + 0.5, 0, 1)
    shim += osc(np.full(N, f * (1 + rng.uniform(-0.002, 0.002)))) * am
put(shim * env([(0, 0), (0.3, 0.02), (T_PASS, 0.07), (T_PASS + 0.6, 0.025), (3.0, 0.02), (T_HIT - 0.15, 0.04), (T_HIT - 0.05, 0), (25, 0)]), 0, pan=0.3, send=0.8)
# 掠过镜头：多普勒——逼近时音调升高、擦肩而过后急速下滑，声像从左后方甩到右前方
d = local(1.7); tt0 = T_PASS - 0.6; rel = d - 0.6
dop = 1 / (1 + 0.55 * np.tanh(rel * 6))
pas = np.exp(-(rel / 0.22) ** 2)
x = osc(2400 * dop) * 0.5 + osc(3600 * dop) * 0.25 + bp(noise(len(d)), 1500, 7000) * 1.2
x = x * (0.15 + pas) * np.clip(d / 0.4, 0, 1) * np.clip((1.7 - d) / 0.6, 0, 1) * 0.22
thump = osc(55 + 40 * np.exp(-np.clip(rel, 0, None) * 8)) * np.exp(-np.clip(rel, 0, None) / 0.25) * (rel > 0) * 0.35
for k, (seg, pan) in enumerate(((slice(0, int(0.6 * SR)), -0.6), (slice(int(0.6 * SR), len(d)), 0.7))):
    put(x[seg] + thump[seg], tt0 + seg.start / SR, pan=pan, send=0.5)

# ---------- 3. 接触前的“吸气”：反向涌起，0.06 秒全静 ----------
u = local(1.15); n = noise(len(u))
swell = (lp(n, 300) * (1 - u / 1.15) + hp(n, 1200) * (u / 1.15)) * (u / 1.15) ** 3 * 0.28
swell += osc(60 + 140 * (u / 1.15) ** 2) * (u / 1.15) ** 3 * 0.12
put(swell, T_HIT - 1.21, send=0.3)

# ---------- 冲击 ----------
def impact(t0, size, pan=0.0, ring=False, warm=False, boost=1.0):
    d = local(min(7.0, 2.0 + size)); i = d
    sub = osc(22 + (60 + 25 * size) * np.exp(-i * 5)) * np.exp(-i / (1.2 + 0.5 * size))
    body = lp(noise(len(i)), 700 + 200 * size) * np.exp(-i / (0.18 + 0.08 * size))
    crack = hp(noise(len(i)), 2500) * np.exp(-i / 0.04)
    x = sub * 0.9 + body * 0.55 + crack * (0.15 if not warm else 0.08)
    if ring:                                  # 薄膜振动：圆膜泛音比，音高被慢慢拉低
        for k, m in enumerate((1, 1.593, 2.136, 2.296, 2.653, 2.918)):
            x += osc(180 * m * (1 - 0.18 * (1 - np.exp(-i / 1.6)))) * np.exp(-i / (4.5 - 0.5 * k)) * 0.07
    g = min(1.0, 0.25 + 0.11 * size) * boost
    put(np.tanh(x * 1.6) * g, t0, pan=pan, send=0.55)

impact(T_HIT, 6.5, ring=True, boost=1.6)
# 展开那一瞬：空间被扯开的撕裂声——宽频噪声从极高处急速扫到低处，左右各一份
i = local(1.4); u = i / 1.4
for pan in (-0.8, 0.8):
    tear = lpv(hp(noise(len(i)), 200), 9000 * (1 - u) ** 2.5 + 250) * np.exp(-i / 0.45) * np.clip(i / 0.01, 0, 1) * 0.5
    put(tear, T_HIT + 0.01, pan=pan, send=0.5)

# ---------- 4. 展开：无尽下坠的音调（谢泼德）+ 时空撕裂的噼啪声 ----------
shep = np.zeros(N); rate = 0.11
for k in range(8):
    octv = (k - rate * T) % 8
    f = 32 * 2 ** octv
    amp = np.exp(-0.5 * ((np.log2(f) - np.log2(240)) / 1.25) ** 2)
    shep += osc(f) * amp
shep = lp(shep, 2500)
put(shep * env([(0, 0), (T_HIT, 0), (T_HIT + 0.4, 0.03), (7, 0.07), (10, 0.12), (13, 0.12), (14.5, 0), (25, 0)]), 0, send=0.4)
dens = env([(0, 0), (T_HIT, 0), (6, 6), (8, 25), (10.2, 55), (12.5, 25), (14.5, 0), (25, 0)])
clk = local(0.012); click = hp(noise(len(clk)), 1800) * np.exp(-clk / 0.0025)
tt = T_HIT
while tt < 14.5:
    d = dens[int(tt * SR)]
    if d > 0.1:
        put(click, tt, gain=rng.uniform(0.04, 0.16), pan=rng.uniform(-0.9, 0.9), send=0.35)
        tt += rng.exponential(1 / d)
    else:
        tt += 0.05

# ---------- 5. 每颗行星：被拉扯时的低吼 → 落进平面的撞击 ----------
def groan(t0, t1, size, pan):
    dur = max(0.3, t1 - t0); i = local(dur); u = i / dur
    f0 = 70 / np.sqrt(max(size, 0.5)) + 18
    f = f0 * (1 - 0.4 * u ** 2)
    saw = sum(osc(f * k) / k for k in range(1, 14))
    x = lpv(saw, 140 + 500 * u ** 2) * u ** 2.2
    x += lpv(noise(len(i)), 250 + 900 * u) * u ** 3 * 0.5
    put(x * min(1.0, 0.25 + size / 7) * 0.55, t0, pan=pan, send=0.4)

for c in CUES:
    if c['name'] == '太阳':
        continue
    groan(c['pull'], c['hit'], c['r'], c['pan'])
    impact(c['hit'], max(c['r'] * 1.2, 2.6), pan=c['pan'], boost=1.25)

# ---------- 6. 地球落下时的一层哀歌和声 ----------
earth = next(c for c in CUES if c['name'] == '地球')
pad = np.zeros(N)
for f in (110, 164.8, 220, 261.6, 329.6, 493.9):
    for det in (-0.003, 0.003):
        pad += osc(np.full(N, f * (1 + det))) + 0.3 * osc(np.full(N, 2 * f * (1 + det)))
pad = lp(pad, 1800)
put(pad * env([(0, 0), (earth['pull'], 0), (earth['hit'], 0.012), (earth['hit'] + 1.5, 0.016), (SUN['hit'] + 1.5, 0.01), (14.5, 0), (25, 0)]), 0, send=0.8)

# ---------- 6b. 画卷：飞越二维太阳系时的宏大和声（像远处的人声合唱）+ 两次掠过的风声 ----------
choir = np.zeros(N)
for f in (55, 82.4, 110, 164.8, 196, 246.9, 329.6, 392):
    vib = 1 + 0.004 * np.sin(2 * np.pi * (4.6 + rng.uniform(-0.4, 0.4)) * T + rng.uniform(0, 6))
    saw = sum(osc(f * k * vib) / k for k in range(1, 9))
    choir += bp(saw, 500, 900) * 0.9 + bp(saw, 1000, 1400) * 0.5     # 两个元音共振峰，听起来像“啊”
choir = lp(choir, 3000)
put(choir * env([(0, 0), (T_FLY - 0.4, 0), (T_FLY + 1.8, 0.05), (17, 0.06), (T_LINE, 0.02), (21, 0), (25, 0)]), 0, send=0.9)
def whoosh(t0, dur, pan0, pan1, gain):
    i = local(dur); u = i / dur; n = noise(len(i))
    x = lpv(n, 300 + 4500 * np.sin(np.pi * u) ** 2) * np.sin(np.pi * u) ** 2 * gain
    for k, (a, b) in enumerate(((pan0, pan1),)):
        pan = a + (b - a) * u
        L = x * np.cos((pan + 1) * np.pi / 4) * np.sqrt(2); Rr = x * np.sin((pan + 1) * np.pi / 4) * np.sqrt(2)
        i0 = int(t0 * SR); dryL[i0:i0 + len(x)] += L; dryR[i0:i0 + len(x)] += Rr
        sendL[i0:i0 + len(x)] += L * 0.4; sendR[i0:i0 + len(x)] += Rr * 0.4
whoosh(5.0, 1.8, 0.6, -0.6, 0.12)      # 拉开并转向
whoosh(6.6, 3.6, -0.2, 0.2, 0.13)      # 沿行星列冲向太阳
whoosh(10.6, 2.2, -0.7, 0.7, 0.16)     # 贴着太阳环绕
whoosh(13.5, 2.4, 0.5, -0.4, 0.14)     # 拉高看全局
whoosh(16.4, 1.8, -0.3, 0.3, 0.12)     # 下降

# ---------- 7. 太阳：越来越大的咆哮 → 停顿 → 巨响 → 长长的余震 ----------
dur = SUN['hit'] - SUN['pull']; i = local(dur); u = i / dur
roar = sum(osc((f0 * (1 - 0.25 * u ** 2)) * k) / k for f0 in (36, 48, 54, 72) for k in range(1, 9))
roar = lpv(roar, 200 + 1600 * u ** 2) * u ** 2.5 * 0.35
roar += (lpv(noise(len(i)), 400 + 3000 * u ** 2) * u ** 3) * 0.6
roar *= np.clip((SUN['hit'] - 0.12 - (SUN['pull'] + i)) / 0.05, 0, 1)   # 撞击前 0.12 秒静默
put(np.tanh(roar * 1.5) * 0.8, SUN['pull'], send=0.35)
impact(SUN['hit'], 14, warm=True)
tail = local(7); put(osc(34 * (1 - 0.1 * (1 - np.exp(-tail / 3)))) * np.exp(-tail / 2.8) * 0.45, SUN['hit'], send=0.3)

# ---------- 8. 成线：一条极细的高音 ----------
ln = local(DUR - T_LINE)
line = (osc(np.full(len(ln), 2637)) + 0.5 * osc(np.full(len(ln), 2640.5)) + 0.25 * osc(np.full(len(ln), 5274))) \
       * np.clip(ln / 0.8, 0, 1) * np.exp(-ln / 2.6) * 0.03
put(line, T_LINE, send=0.6)

# ---------- 混响 + 母带 ----------
ir_t = np.arange(int(5.0 * SR)) / SR
def ir(): return lp(noise(len(ir_t)), 5000) * np.exp(-ir_t / 1.3) * (1 - np.exp(-ir_t / 0.01))
wetL, wetR = sg.fftconvolve(sendL, ir())[:N], sg.fftconvolve(sendR, ir())[:N]
wetL, wetR = wetL / np.max(np.abs(wetL)) * 0.5, wetR / np.max(np.abs(wetR)) * 0.5
mixL, mixR = dryL + wetL, dryR + wetR

# 三维 → 二维：声场宽度收成单声道，高频一起被压掉
col = env([(0, 0), (16.5, 0), (T_LINE, 1), (25, 1)])
M, S = (mixL + mixR) / 2, (mixL - mixR) / 2
S *= 1 - col
bands = [M, lp(M, 1800), lp(M, 450), lp(M, 160)]
w = np.clip(col * 3, 0, 3); k = np.floor(w).astype(int).clip(0, 2); fr = w - k
Mf = np.choose(k, bands[:3]) * (1 - fr) + np.choose(k, bands[1:]) * fr
Mf = np.where(T >= T_LINE, M, Mf)                      # 成线之后只留那条细高音
mixL, mixR = Mf + S, Mf - S

# ---------- 9. 穿过平面：吸气般的上扬 → 擦过一层薄膜的“嘶—嚓” → 低沉一击；之后远处的扩张声一直没停 ----------
T_CROSS = 18.7
xL, xR = np.zeros(N), np.zeros(N)
def put2(x, t0, panL=1.0, panR=1.0):
    i0 = int(t0 * SR); x = x[: max(0, N - i0)]; xL[i0:i0 + len(x)] += x * panL; xR[i0:i0 + len(x)] += x * panR
i = local(1.6); u = i / 1.6                                  # 上扬风声，越来越亮，到穿越点戛然而止
rise = lpv(noise(len(i)), 300 + 7000 * u ** 3) * u ** 2.5 * 0.35
put2(rise, T_CROSS - 1.6, 1.0, 0.4); put2(lpv(noise(len(i)), 300 + 7000 * u ** 3) * u ** 2.5 * 0.35, T_CROSS - 1.6, 0.4, 1.0)   # 左右各一份独立噪声，声场宽
i = local(1.2)                                               # 薄膜：极高的玻璃质感扫频 + 一层细碎的噼啪
glass = sum(osc(f * (1 + 0.6 * np.exp(-i / 0.15))) * np.exp(-i / 0.35) / (k + 1) for k, f in enumerate((3100, 4650, 6200, 2330)))
put2(glass * 0.10, T_CROSS, 1.0, 0.6); put2(glass * 0.10, T_CROSS + 0.012, 0.6, 1.0)
sizz = hp(noise(len(i)), 5000) * np.exp(-i / 0.12) * 0.22
put2(sizz, T_CROSS, 1.0, 1.0)
i = local(3.5)                                               # 低沉一击 + 下沉的尾音
thump = osc(55 * (1 - 0.45 * (1 - np.exp(-i / 0.4)))) * np.exp(-i / 0.9) * 0.55 + lp(noise(len(i)), 160) * np.exp(-i / 0.25) * 0.5
put2(np.tanh(thump * 1.5) * 0.5, T_CROSS + 0.02)
i = local(DUR - T_CROSS); u = i / (DUR - T_CROSS)              # 平面还在扩张：远处缓慢起伏的低吼，越来越宽
grow = lpv(noise(len(i)), 90 + 260 * u) * 0.5 + sum(osc(f * (1 + 0.003 * np.sin(2 * np.pi * 0.15 * i + k))) for k, f in enumerate((41, 61.5, 82))) * 0.06
grow *= np.clip(i / 1.5, 0, 1) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.25 * i) ** 2)
gR = np.roll(grow, int(0.013 * SR))                          # 右声道错开 13 毫秒，声场变宽
put2(grow * 0.55, T_CROSS + 0.4, 1.0, 0.0); put2(gR * 0.55, T_CROSS + 0.4, 0.0, 1.0)
mixL += xL; mixR += xR

duck = env([(0, 1), (T_HIT - 0.07, 1), (T_HIT - 0.06, 0.04), (T_HIT - 0.005, 0.04), (T_HIT, 1), (21.7, 1), (22.5, 0), (DUR, 0)])
mixL *= duck; mixR *= duck
pk = max(np.max(np.abs(mixL)), np.max(np.abs(mixR)))
mixL, mixR = np.tanh(mixL / pk * 1.4) / np.tanh(1.4) * 0.89, np.tanh(mixR / pk * 1.4) / np.tanh(1.4) * 0.89
wavfile.write(os.path.join(HERE, '二向箔音效.wav'), SR, (np.stack([mixL, mixR], 1) * 32767).astype(np.int16))
json.dump({'T_HIT': T_HIT, 'T_LINE': T_LINE, 'bodies': CUES}, open(os.path.join(HERE, 'cues.json'), 'w'), ensure_ascii=False, indent=1)
for c in CUES: print(f"{c['name']}: 拉扯 {c['pull']:.2f}s  落入 {c['hit']:.2f}s")
