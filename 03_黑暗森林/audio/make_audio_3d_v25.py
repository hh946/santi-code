# 黑暗森林 · 3D 全片 v7 声音：全部合成，事件时间读自 黑暗森林_3D全片_v25_cues.json（由 node 黑暗森林_3D全片_v25_数据.js 导出，和画面同一份数据）。
# 声音元件沿用 make_audio_v1.py；v12：草丛里亮起两只眼睛时一声很轻的下滑低音。v11：黑域一声下沉的低音 + 被吸进去的风声；二向箔细细的玻璃音 + 铺开的沙沙声；小孩长一点时一声亮音；结尾整体后移 1 秒。v10：后拉途中那阵星际战争用更重的光矛声（飞过去的嘶声 + 落点的脆爆），之后长时间安静；画外射手那一击最重。v9：后拉途中镜头旁的天体被击中——一道射线声 + 近处的闷爆。v8：化开途中的互射用太空闷击；恒星广播每圈波纹一声“嗡”、说“有人吗？”一声闷响加电台音；炸完后低鸣一路拉到片尾。v7：人化成星系分三步出声——身上亮起来时一层慢慢升起的和声，碎成光点时细碎的闪烁声，旋成星系时一阵旋转的风声，散开到太空时整片涌起。
# 用法（在 02_HTML工程 目录下）：
#   node 黑暗森林_3D全片_v25_数据.js > audio/黑暗森林_3D全片_v25_cues.json
#   uv run -q --with numpy --with scipy python audio/make_audio_3d_v7.py
# 层次：森林风声 + 低频铺底 → 太空低鸣（变形段交叉淡化）；脚步、火把、枪声（远近不同的低通与回声）、倒地、心跳、台词弹出的闷响；
# 连锁击杀一下一下越来越密；关键枪声前真正静音约 0.2 秒；最后两遍 loudnorm 到 -14 LUFS。
import json, os, subprocess, tempfile
import numpy as np
import scipy.signal as sg
from scipy.io import wavfile

HERE = os.path.dirname(os.path.abspath(__file__))
C = json.load(open(os.path.join(HERE, '黑暗森林_3D全片_v25_cues.json')))
T = C['T']
SR, DUR = 48000, C['DUR']
N = int(SR * DUR)
t_ = np.arange(N) / SR
rng = np.random.default_rng(20261023)
L = np.zeros(N); R = np.zeros(N)

def sos(kind, f, order=4): return sg.butter(order, f, kind, fs=SR, output='sos')
def lp(x, f, o=4): return sg.sosfilt(sos('low', f, o), x)
def hp(x, f, o=2): return sg.sosfilt(sos('high', f, o), x)
def bp(x, lo, hi, o=2): return sg.sosfilt(sos('band', (lo, hi), o), x)
def noise(n): return rng.standard_normal(n)
def env(n, a, d):   # 线性起音 a 秒 + 指数衰减时间常数 d 秒
    tt = np.arange(n) / SR
    return np.minimum(1, tt / max(a, 1e-4)) * np.exp(-tt / d)
def add(x, t0, g=1.0, pan=0.0):
    i = int(t0 * SR)
    if i >= N: return
    if i < 0: x = x[-i:]; i = 0
    x = x[:N - i]
    gl, gr = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    L[i:i + len(x)] += x * g * gl * 1.414; R[i:i + len(x)] += x * g * gr * 1.414
def sstep(a, b, x): k = np.clip((x - a) / (b - a), 0, 1); return k * k * (3 - 2 * k)

IR = noise(int(SR * 2.2)) * np.exp(-np.arange(int(SR * 2.2)) / SR / 0.55)   # 森林回声：指数衰减噪声当混响
IR = lp(IR, 3000); IR /= np.sqrt(np.sum(IR ** 2))
IR_SP = noise(int(SR * 3.5)) * np.exp(-np.arange(int(SR * 3.5)) / SR / 1.2); IR_SP = lp(IR_SP, 1800); IR_SP /= np.sqrt(np.sum(IR_SP ** 2))
def verb(x, ir, wet):
    y = np.concatenate([x, np.zeros(len(ir))]) * (1 - wet); w = sg.fftconvolve(x, ir) * wet * 0.5
    y[:len(w)] += w; return y

# ---------- 声音元件 ----------
def gunshot(dist=0.0, big=False):
    """dist 0 近 → 1 远：越远越闷、越轻、回声占比越大。"""
    n = int(SR * 0.5)
    crack = hp(noise(n), 900) * env(n, 0.0005, 0.012)
    body = lp(noise(n), 2600 - 1800 * dist) * env(n, 0.001, 0.06 + 0.03 * big)
    tt = np.arange(n) / SR
    thump = np.sin(2 * np.pi * np.cumsum(55 + 90 * np.exp(-tt / 0.03)) / SR) * env(n, 0.002, 0.12 + 0.1 * big)
    x = crack * (0.6 - 0.45 * dist) + body * 0.8 + thump * (0.9 + 0.6 * big)
    if big:   # 小孩那一枪：带一声能量下扫
        zap = np.sin(2 * np.pi * np.cumsum(1300 * np.exp(-tt / 0.08) + 120) / SR) * env(n, 0.001, 0.15)
        x += lp(zap, 3500) * 0.35
    x = lp(x, 7000 - 4000 * dist)
    return verb(x, IR, 0.25 + 0.5 * dist) * (1.0 - 0.6 * dist)

def space_shot(side=False):
    n = int(SR * 0.6); tt = np.arange(n) / SR
    zap = np.sin(2 * np.pi * np.cumsum(900 * np.exp(-tt / 0.05) + 90) / SR) * env(n, 0.002, 0.09)
    thump = np.sin(2 * np.pi * np.cumsum(48 + 60 * np.exp(-tt / 0.04)) / SR) * env(n, 0.003, 0.2)
    x = lp(zap, 2500) * 0.35 + thump * 0.9 + lp(noise(n), 900) * env(n, 0.002, 0.05) * 0.4
    return verb(x, IR_SP, 0.5) * (0.45 if side else 1.0)

def thud(g=1.0):
    n = int(SR * 0.4); tt = np.arange(n) / SR
    return (lp(noise(n), 400) * env(n, 0.003, 0.05) + np.sin(2 * np.pi * 70 * tt) * env(n, 0.002, 0.09)) * g

def step():
    n = int(SR * 0.14)
    return lp(noise(n), 350) * env(n, 0.004, 0.025) * 0.9 + bp(noise(n), 1800, 4200) * env(n, 0.002, 0.02) * 0.12

def pop():   # 台词弹出：闷闷的一下，不刺耳
    n = int(SR * 0.3); tt = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(90 + 60 * np.exp(-tt / 0.02)) / SR) * env(n, 0.002, 0.07) + lp(noise(n), 1500) * env(n, 0.001, 0.01) * 0.3

def heartbeat():
    n = int(SR * 0.45); tt = np.arange(n) / SR
    one = lambda: np.sin(2 * np.pi * 52 * tt) * env(n, 0.006, 0.06)
    x = one(); x[int(0.17 * SR):] += one()[:n - int(0.17 * SR)] * 0.7
    return lp(x, 200)

def chime(f0):
    n = int(SR * 1.6); tt = np.arange(n) / SR
    return (np.sin(2 * np.pi * f0 * tt) + 0.5 * np.sin(2 * np.pi * f0 * 1.5 * tt) + 0.25 * np.sin(2 * np.pi * f0 * 2 * tt)) * env(n, 0.02, 0.45)

def whoosh(dur, lo, hi, rise=True):
    n = int(SR * dur); tt = np.arange(n) / SR
    x = noise(n); k = tt / dur if rise else 1 - tt / dur
    out = np.zeros(n); seg = int(SR * 0.05)
    for i in range(0, n, seg):   # 分段改变带通中心，做出扫频
        f = lo * (hi / lo) ** k[i]
        out[i:i + seg] = bp(x[max(0, i - 2000):i + seg], f * 0.7, min(f * 1.4, SR / 2 - 100))[-len(out[i:i + seg]):]
    return out * (np.sin(np.pi * np.clip(k, 0, 1)) ** 1.2 if not rise else k ** 1.5)

def boom(dur=3.5):
    n = int(SR * dur); tt = np.arange(n) / SR
    return (np.sin(2 * np.pi * np.cumsum(32 + 50 * np.exp(-tt / 0.15)) / SR) * env(n, 0.004, 0.9)
            + lp(noise(n), 700) * env(n, 0.002, 0.5) * 0.8 + lp(noise(n), 3000) * env(n, 0.001, 0.08) * 0.4)


def heart_kid():
    n = int(SR * 0.3); tt = np.arange(n) / SR; one = lambda: np.sin(2 * np.pi * 70 * tt) * env(n, 0.004, 0.04)
    x = one(); x[int(0.12 * SR):] += one()[:n - int(0.12 * SR)] * 0.6; return lp(x, 260)

# ---------- 铺底：森林风声 + 低频（对峙时收紧）→ 太空低鸣 ----------
wind = lp(noise(N), 500) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.11 * t_) * np.sin(2 * np.pi * 0.07 * t_ + 1))
drone = np.sin(2 * np.pi * 44 * t_) + 0.6 * np.sin(2 * np.pi * 44.7 * t_) + 0.3 * np.sin(2 * np.pi * 66 * t_)
tension = np.maximum.reduce([sstep(T['TORCH_ON'], T['SHOT1'], t_) * (1 - sstep(T['SHOT1'], T['SHOT1'] + 3, t_)),
                             sstep(T['FACE_OFF'], T['A_LOWER'], t_) * (1 - sstep(T['B_SHOOT'], T['B_SHOOT'] + 3, t_)),
                             sstep(T['RUSTLE'], T['B_AIM_KID'] + 0.5, t_) * (1 - sstep(T['B_SPARE'], T['B_SPARE'] + 1.5, t_)),
                             sstep(T['GROW0'], T['KID_SHOOT'], t_) * (1 - sstep(T['KID_SHOOT'], T['KID_SHOOT'] + 2, t_))])
forest = wind * 0.05 + drone * (0.05 + 0.07 * tension)
space = (np.sin(2 * np.pi * 36 * t_) + 0.5 * np.sin(2 * np.pi * 54.3 * t_)) * 0.07 + bp(noise(N), 2500, 6000) * 0.006 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.2 * t_))
xf = sstep(T['MORPH0'], T['MORPH1'], t_)
bed = forest * (1 - xf) + space * xf
duck = np.ones(N)
for a, b, depth in [(T['SHOT1'] - 0.2, T['SHOT1'], 0.08), (T['HUSH'], T['B_SHOOT'], 0.03), (T['KID_SHOOT'] - 0.22, T['KID_SHOOT'], 0.04),
                    (T['CHAIN_END'] + 0.3, T['BROAD0'] - 0.2, 0.35), (T['PHOTOID0'] - 0.3, T['IMPACT'], 0.12)]:
    duck = np.minimum(duck, 1 - (1 - depth) * (sstep(a - 0.06, a, t_) * (1 - sstep(b, b + 0.4, t_))))
add(bed * duck, 0, 1.0)

# ---------- 第一幕 ----------
for s in C['stepsA']: add(step(), s, 0.5 if s < T['CUT_CLEARING'] else 0.7, -0.1)
add(whoosh(0.5, 300, 1800), T['GLOW0'] - 0.2, 0.1, 0.5)
for s in C['stepsTM']: add(step(), s, 0.18, 0.5)
n = int(SR * (T['SHOT1'] + 2.2 - T['GLOW0']))
crk = np.zeros(n); idx = rng.integers(0, n - 400, 80); crk[idx] = rng.uniform(0.3, 1, 80)
add(lp(sg.lfilter([1], [1, -0.97], crk) * 0.05 + lp(noise(n), 900) * 0.02, 3000) * (1 - sstep(T['SHOT1'] + 0.9, T['SHOT1'] + 2.2, T['GLOW0'] + np.arange(n) / SR)) * sstep(T['GLOW0'], T['TM_OUT1'], T['GLOW0'] + np.arange(n) / SR) ** 0.5, T['GLOW0'], 1.0, 0.4)
add(pop(), T['TORCH_CALL'], 0.3, 0.3)
add(gunshot(0.55), T['SHOT1'], 1.0, 0.6)
add(thud(0.45), T['SHOT1'] + 0.55, 1, 0.3)
add(thud(0.7), T['DROP'] + 0.15, 0.6, 0)
add(bp(noise(int(SR * 0.4)), 800, 3500) * env(int(SR * 0.4), 0.02, 0.1), T['DROP'], 0.3, 0)
# 心跳全部读自 cues['heart']（和画面的震动、收暗同一份时间）
for h in C['heart']: add(heart_kid() if h.get('kid') else heartbeat(), h['t'], h['a'])

# ---------- 对峙 ----------
for s in C['stepsB']: add(step(), s, 0.42, 0.3 if s < T['CUT_LOOT'] else 0.1)
cock = hp(noise(int(SR * 0.1)), 1500) * env(int(SR * 0.1), 0.0005, 0.008)
for d, p in [(0.0, -0.3), (0.12, 0.3), (0.2, -0.3), (0.3, 0.3)]: add(cock, T['FACE_OFF'] + d, 0.5, p)
for l in C['LINES']: add(pop(), l['t'], 0.55, -0.1 if l['who'] == 'A' else 0.15)
add(gunshot(0.0), T['B_SHOOT'], 1.15, 0.05)
add(thud(1.0), T['B_SHOOT'] + 0.75, 1, -0.2)

# ---------- 背走枪和包、翻出吃的吃下去、一圈金光变强；小孩露头 → 缩回 → 举手站起 → 给吃的 ----------
add(bp(noise(int(SR * 1.2)), 600, 3000) * env(int(SR * 1.2), 0.1, 0.4) * 0.5, T['LOOT0'] + 0.1, 0.3, 0)
add(bp(noise(int(SR * 0.35)), 1200, 4000) * env(int(SR * 0.35), 0.02, 0.1), T['FOOD_TAKE'] - 0.15, 0.22, 0)
for i in range(4): add(bp(noise(int(SR * 0.09)), 700, 2200) * env(int(SR * 0.09), 0.004, 0.025), T['B_EAT'] + 0.08 + 0.17 * i, 0.22, 0)
pn = int(SR * 1.3); pt = np.arange(pn) / SR
warm = sum(np.sin(2 * np.pi * f * pt) * a for f, a in [(110, 1), (165, 0.6), (220, 0.5), (330, 0.25)])
add(warm * sstep(0, 0.35, pt) * np.exp(-np.maximum(0, pt - 0.4) / 0.35) * 0.35, T['B_POWER'] - 0.05, 1, 0); add(whoosh(0.7, 200, 2500), T['B_POWER'] - 0.05, 0.25, 0)
add(chime(523), T['B_POWER'] + 0.3, 0.07, 0)
for i in range(6): add(chime(1568 + 220 * i) * 0.4, T['B_POWER'] + 0.4 + 0.05 * i, 0.03, 0)   # 金光圈散成火星，细碎几下
n = int(SR * 0.35); add(bp(noise(n), 1500, 4500) * env(n, 0.04, 0.12), T['KID_PEEK'], 0.12, -0.35)
n = int(SR * 0.6); add(bp(noise(n), 1500, 4000) * env(n, 0.05, 0.25) * (1 + np.sin(2 * np.pi * 18 * np.arange(n) / SR)), T['RUSTLE'], 0.35, -0.3)
# 草丛里亮起两只眼睛：一声很轻的低音往下滑（不安），眨眼时极轻的一下
n = int(SR * 2.2); tt = np.arange(n) / SR
add(np.sin(2 * np.pi * np.cumsum(98 - 12 * sstep(0, 2.0, tt)) / SR) * env(n, 0.4, 0.9) * 0.22 + np.sin(2 * np.pi * np.cumsum(104 - 12 * sstep(0, 2.0, tt)) / SR) * env(n, 0.4, 0.9) * 0.12, T['KID_PEEK'], 1, -0.3)
n = int(SR * 0.08); add(bp(noise(n), 2000, 5000) * env(n, 0.005, 0.02) * 0.15, T['EYES_BLINK'], 1, -0.3)
add(cock, T['B_AIM_KID'], 0.55, 0.1); add(cock, T['B_AIM_KID'] + 0.09, 0.45, 0.1)
n = int(SR * 0.5); add(bp(noise(n), 900, 3500) * env(n, 0.05, 0.18), T['KID_UP'], 0.22, -0.2)
add(whoosh(0.5, 400, 1500, rise=False), T['FOOD'], 0.09, -0.1)
add(thud(0.15), T['FOOD'] + 0.55, 1, -0.2)
for i in range(4): add(bp(noise(int(SR * 0.08)), 900, 2500) * env(int(SR * 0.08), 0.005, 0.02), T['EAT0'] + 0.1 + 0.16 * i, 0.12, -0.2)
for s in C['stepsC']: add(step(), s, 0.22, -0.2)

# ---------- 果实、长大、反杀 ----------
# 灵草：地下一声闷响和碎土 → 往上升的一缕亮音 → 结果时叮一下 → 嗡嗡地亮着直到被摘
add(thud(0.25), T['SPROUT0'], 0.7, -0.2)
crk = np.zeros(int(SR * 0.6)); crk[rng.integers(0, len(crk) - 200, 30)] = rng.uniform(0.2, 1, 30)
add(bp(sg.lfilter([1], [1, -0.9], crk), 600, 3000) * 0.4, T['SPROUT0'] + 0.05, 0.3, -0.2)
gn2 = int(SR * 1.2); g2 = np.arange(gn2) / SR
add(np.sin(2 * np.pi * np.cumsum(300 + 600 * (g2 / g2[-1]) ** 1.5) / SR) * sstep(0, 0.2, g2) * (1 - sstep(0.9, 1.2, g2)) * 0.05, T['SPROUT0'] + 0.25, 1, -0.2)
add(chime(880), T['SPROUT0'] + 1.5, 0.12, -0.2)
n = int(SR * (T['PICK'] - T['SPROUT0'] - 1.5)); tt = np.arange(n) / SR
add(np.sin(2 * np.pi * 740 * tt) * np.sin(2 * np.pi * 3 * tt) ** 2 * sstep(0, 0.4, tt) * 0.016, T['SPROUT0'] + 1.5, 1, -0.2)
add(chime(988), T['PICK'], 0.1, -0.2)
for i in range(3): add(bp(noise(int(SR * 0.08)), 900, 2500) * env(int(SR * 0.08), 0.005, 0.02), T['EAT'] + 0.08 + 0.15 * i, 0.12, -0.2)
gn = int(SR * (T['KID_SHOOT'] - 0.25 - T['GROW0'])); gt = np.arange(gn) / SR
rise = np.sin(2 * np.pi * np.cumsum(38 + 90 * (gt / gt[-1]) ** 2) / SR) * sstep(0, 0.3, gt) * (1 - sstep(gt[-1] - 0.25, gt[-1], gt))
add(rise * 0.4 + whoosh(gn / SR, 200, 3000) * 0.25, T['GROW0'], 1, -0.1)
add(bp(noise(int(SR * 0.3)), 500, 2500) * env(int(SR * 0.3), 0.02, 0.08), T['B_TURN'], 0.25, 0.1)
# v19：长大三下猛长——每下一声往上冲的低频“轰”+ 两道光圈的上扬嘶声；最后地面冲击波一声闷爆
for i, ts in enumerate(C['surges']):
    n = int(SR * 0.7); tt = np.arange(n) / SR
    add(np.sin(2 * np.pi * np.cumsum(45 + 25 * i + 60 * sstep(0, 0.25, tt)) / SR) * env(n, 0.01, 0.25) * (0.5 + 0.15 * i), ts - 0.05, 1, -0.1)
    for k in range(2): add(whoosh(0.5, 600 + 300 * i, 5000), ts - 0.14 + 0.12 * k, 0.12, -0.1)
add(lp(boom(1.5), 900) * 0.5, T['GROW1'] - 0.15, 0.55, 0)
# 脉冲枪凝成：粒子汇聚的细碎沙沙 + 一路升高的充能音，凝成后线圈蓄能的脉动嗡声
n = int(SR * (T['GUN1'] - T['GUN0'] + 0.2)); tt = np.arange(n) / SR
add(hp(noise(n), 4000) * (0.5 + 0.5 * np.sin(2 * np.pi * 23 * tt)) * sstep(0, 0.3, tt) * (1 - sstep(tt[-1] - 0.2, tt[-1], tt)) * 0.06, T['GUN0'] - 0.1, 1, 0.1)
add(np.sin(2 * np.pi * np.cumsum(300 + 900 * (tt / tt[-1]) ** 2) / SR) * sstep(0, 0.2, tt) * (1 - sstep(tt[-1] - 0.1, tt[-1], tt)) * 0.035, T['GUN0'] - 0.1, 1, 0.1)
n = int(SR * (T['KID_SHOOT'] - T['GUN1'])); tt = np.arange(n) / SR
add(np.sin(2 * np.pi * 1200 * tt) * np.maximum(0, np.sin(2 * np.pi * 2.9 * tt)) ** 4 * 0.03 + np.sin(2 * np.pi * 80 * tt) * 0.05 * sstep(0, tt[-1], tt), T['GUN1'], 1, 0.1)
add(cock, T['B_TURN'] + 0.2, 0.5, 0.1)
add(gunshot(0.0, big=True), T['KID_SHOOT'], 1.25, 0)
add(thud(1.0), T['KID_SHOOT'] + 0.6, 0.8, 0.1)

# ---------- 照亮森林：一声沉下去的低鸣 ----------
n = int(SR * 3.2); tt = np.arange(n) / SR
add((np.sin(2 * np.pi * 34 * tt) + 0.5 * np.sin(2 * np.pi * 51 * tt)) * env(n, 0.3, 1.4) * 0.5 + lp(noise(n), 300) * env(n, 0.2, 0.9) * 0.3, T['CUT_REVEAL'] - 0.05, 0.9, 0)

# ---------- 人化成星系：亮起来（和声升起）→ 碎成光点（细碎闪烁）→ 旋成星系（旋转的风声）→ 散开到太空（整片涌起） ----------
n = int(SR * (T['MORPH1'] - T['M_GLOW'] + 1.5)); tt = np.arange(n) / SR
pad = sum(np.sin(2 * np.pi * f * tt * (1 + 0.002 * np.sin(2 * np.pi * 0.3 * tt + k))) for k, f in enumerate([523, 659, 784, 1046, 1318]))
add(pad * sstep(0, T['M_DIS'] - T['M_GLOW'] + 0.3, tt) * (1 - sstep(tt[-1] - 1.5, tt[-1], tt)) * 0.012, T['M_GLOW'], 1, 0)
n2 = int(SR * (T['MORPH1'] - T['M_DIS'] + 1.0)); t2 = np.arange(n2) / SR
spk = np.zeros(n2); idx = rng.integers(0, n2 - 2000, 320); spk[idx] = rng.uniform(0.2, 1, 320)
add(bp(sg.lfilter([1], [1, -0.995], spk), 2500, 9000) * sstep(0, 0.5, t2) * (1 - sstep(t2[-1] - 1.2, t2[-1], t2)) * 0.035, T['M_DIS'], 1, 0)
sw = whoosh(T['BLOOM0'] - T['M_FORM'] + 0.8, 300, 2500); ts = np.arange(len(sw)) / SR
L_ = sw * (0.6 + 0.4 * np.sin(2 * np.pi * 1.6 * ts)); R_ = sw * (0.6 - 0.4 * np.sin(2 * np.pi * 1.6 * ts))   # 左右来回转
add(L_ * 0.18, T['M_FORM'] - 0.2, 1, -0.8); add(R_ * 0.18, T['M_FORM'] - 0.2, 1, 0.8)

# ---------- 中弹：子弹打进身体那一下（开枪后 0.05 秒）——一声闷的肉响 + 碎屑沙沙飞溅 ----------
def hit_snd(big=False):
    n = int(SR * 0.6); tt = np.arange(n) / SR
    body = np.sin(2 * np.pi * np.cumsum(70 + 90 * np.exp(-tt / 0.03)) / SR) * env(n, 0.001, 0.07)
    smack = bp(noise(n), 400, 2500) * env(n, 0.0005, 0.02)
    spray = hp(noise(n), 2500) * env(n, 0.01, 0.18) * (0.6 + 0.4 * np.sin(2 * np.pi * 37 * tt)) * 0.35
    return (body * (1.3 if big else 1) + smack * 0.8 + spray * (1.6 if big else 1)) * 0.6
add(hit_snd(), T['SHOT1'] + 0.05, 0.55, 0.5)
add(hit_snd(), T['B_SHOOT'] + 0.05, 0.9, -0.1)
add(hit_snd(True), T['KID_SHOOT'] + 0.05, 1.0, 0.1)
for s in C['chain']:
    if not s['space']: add(hit_snd(), s['t'] + 0.05, 0.4, s['pan'])

# ---------- 连锁：森林里一下一下的枪声，太空里换成闷击 + 冷光 ----------
for i, s in enumerate(C['chain']):
    if not s['space']:
        add(gunshot(0.3 + 0.25 * (i % 3) / 2), s['t'], 0.85, s['pan'])
        add(thud(0.3), s['t'] + 0.5, 1, s['pan'])
    else:
        add(space_shot(s['side']), s['t'], 0.65, s['pan'])
        if s.get('lance'):   # 光矛：飞过去的嘶声 + 0.22 秒后落点一声脆爆
            n = int(SR * 0.25); tt = np.arange(n) / SR
            add(bp(noise(n), 1500, 7000) * sstep(0, 0.2, tt) * 0.35, s['t'], 1, s['pan'])
            n = int(SR * 0.5); add(verb(bp(noise(n), 200, 3000) * env(n, 0.002, 0.1), IR_SP, 0.4), s['t'] + 0.22, 0.8, s['pan']); add(lp(thud(0.6), 300), s['t'] + 0.22, 0.4, s['pan'])
add(whoosh(2.0, 150, 5000) * 0.25, T['BLOOM0'], 1, 0)
# 小孩吃了 B 给的东西：轻轻一声上扬的亮音，长一点
add(chime(660), T['EAT0'] + 0.45, 0.25, -0.2)   # 胀开那一下，之后让它安静

# ---------- 后拉途中镜头旁的天体被击中：射线飞过来 → 近处一声闷爆 + 碎屑散开的沙沙声 ----------
for k in C['kills']:
    if k.get('weapon') == 'domain':   # 黑域：光速被降低——一声往下沉的低音 + 被吸进去的倒放风声，然后什么都没了
        n = int(SR * 2.0); tt = np.arange(n) / SR
        add(np.sin(2 * np.pi * np.cumsum(90 * np.exp(-tt / 0.5) + 28) / SR) * env(n, 0.02, 0.8) * 0.7, k['t'], 1.0, k['pan'] * 0.6)
        n = int(SR * 0.9); tt = np.arange(n) / SR; add(bp(noise(n), 300, 4000) * sstep(0, 0.85, tt) ** 2 * (tt < 0.88) * 0.5, k['t'] - 0.75, 1, k['pan'] * 0.6)
        continue
    if k.get('weapon') == 'foil':     # 二向箔：飘过来时一缕细细的玻璃音，碰上后一阵往外铺开的沙沙声 + 高处的长音
        n = int(SR * 1.6); tt = np.arange(n) / SR
        add(np.sin(2 * np.pi * 2350 * tt) * (0.6 + 0.4 * np.sin(2 * np.pi * 5 * tt)) * sstep(0, 1.4, tt) * 0.05, k['t'] - 1.6, 1, -k['pan'] * 0.5)
        n = int(SR * 3.0); tt = np.arange(n) / SR
        add(bp(noise(n), 3000, 9000) * env(n, 0.05, 1.2) * 0.3 + np.sin(2 * np.pi * np.cumsum(1800 - 900 * (1 - np.exp(-tt / 1.0))) / SR) * env(n, 0.02, 1.0) * 0.08, k['t'], 1, k['pan'] * 0.6)
        n = int(SR * 0.4); add(verb(bp(noise(n), 1500, 6000) * env(n, 0.001, 0.05), IR_SP, 0.4), k['t'], 0.9, k['pan'] * 0.6)
        continue
    add(space_shot(False), k['t'] - 0.3, 0.3, -k['pan'] * 0.6)
    add(verb(boom(2.2), IR_SP, 0.4), k['t'], 1.1, k['pan'] * 0.6)
    n = int(SR * 1.4); add(bp(noise(n), 2500, 8000) * env(n, 0.05, 0.5) * 0.25, k['t'] + 0.05, 1, k['pan'] * 0.6)
    n = int(SR * 0.6); add(verb(bp(noise(n), 250, 2500) * env(n, 0.002, 0.12), IR_SP, 0.4), k['t'], 2.0 if k['t'] < T['STAR_PASS'] else 1.2, k['pan'] * 0.6)   # 炸开那一下的脆响，别被低鸣盖住

# ---------- v14：A 发现 B——一声短促清亮的“叮”（眼里那一闪）+ 一下心跳；举枪时枪身一声金属摩擦 ----------
n = int(SR * 1.0); tt = np.arange(n) / SR
add((np.sin(2 * np.pi * 2093 * tt) + 0.4 * np.sin(2 * np.pi * 3140 * tt)) * env(n, 0.001, 0.25) * 0.09, C['aSpot'], 1, 0.0)
n = int(SR * 0.18); add(bp(noise(n), 2500, 7000) * env(n, 0.005, 0.04) * 0.25 + lp(thud(0.4), 400)[:n], C['aSpot'] + 0.2, 1, -0.1)
# ---------- v14：后拉途中经过的战场——远处一片密集的激光声、命中的噼啪，被打爆的几下闷炸；先密后疏 ----------
for w in C['war']:
    n = int(SR * 0.35); tt = np.arange(n) / SR; f0 = 1400 + 900 * rng.random()
    add(lp(np.sin(2 * np.pi * np.cumsum(f0 * np.exp(-tt / 0.04) + 200) / SR) * env(n, 0.001, 0.06), 4000) * 0.12, w['t'], 1, w['pan'])
    n = int(SR * 0.3); add(verb(bp(noise(n), 800, 5000) * env(n, 0.001, 0.03), IR_SP, 0.4) * 0.18, w['t'] + 0.18, 1, w['pan'])
    if w['kill']:
        add(verb(boom(1.6), IR_SP, 0.5), w['t'] + 0.18, 0.45, w['pan'])
n = int(SR * (C['war'][-1]['t'] - C['war'][0]['t'] + 1.5)); tt = np.arange(n) / SR
add(lp(noise(n), 260) * sstep(0, 0.4, tt) * (1 - sstep(tt[-1] - 1.5, tt[-1], tt)) * 0.12, C['war'][0]['t'], 1, 0)   # 战场的低频轰鸣

# ---------- 结尾：试探的闪光 → 静音 → 光粒 → 炸开 → 片名 ----------
# 恒星广播：每圈波纹一声柔和的“嗡——”往外散（像声呐），说“有人吗？”时一声和开头火把呼喊同样的闷响 + 一串上扬的电台音
for k in range(7):
    t0 = T['BROAD0'] + 0.42 * k
    if t0 >= T['PHOTOID0'] - 0.3: break
    n = int(SR * 1.6); tt = np.arange(n) / SR
    add(np.sin(2 * np.pi * np.cumsum(620 - 180 * (1 - np.exp(-tt / 0.6))) / SR) * env(n, 0.03, 0.55) * 0.22, t0, 0.5 * (0.85 ** k), 0.25)
add(pop(), T['SAY0'], 0.4, 0.2)
n = int(SR * 1.2); tt = np.arange(n) / SR
add(np.sin(2 * np.pi * np.cumsum(440 + 220 * np.floor(tt * 3) / 3) / SR) * (0.6 + 0.4 * np.sin(2 * np.pi * 7 * tt)) * env(n, 0.05, 0.5) * 0.1, T['SAY0'] + 0.05, 1, 0.2)
add(whoosh(T['IMPACT'] - T['PHOTOID0'], 1500, 9000), T['PHOTOID0'], 0.38, -0.4)
add(verb(boom(), IR_SP, 0.5), T['IMPACT'], 1.3, 0)
# 拉远：低频一路涌起；星系之间远远的互射
pn = int(SR * (DUR - T['IMPACT'] - 0.6)); pt = np.arange(pn) / SR
add(np.sin(2 * np.pi * np.cumsum(30 + 18 * sstep(0, pt[-1], pt)) / SR) * sstep(0, 1.5, pt) * (1 - sstep(pt[-1] - 3, pt[-1], pt)) * 0.12 * np.exp(-pt / 3.5), T['IMPACT'] + 0.6, 1, 0); wz = whoosh(pt[-1], 100, 3000); add(wz * (1 - sstep(pt[-1] - 3, pt[-1], pt[:len(wz)])), T['IMPACT'] + 0.6, 0.06, 0)
for g in C['galShots']:
    add(space_shot(False), g['t'], 0.35, g['pan'])
    add(lp(thud(0.5), 200), g['t'] + 0.45, 0.6, g['pan'])
n = int(SR * 3.6); tt = np.arange(n) / SR
add(np.sin(2 * np.pi * 41 * tt) * env(n, 0.05, 1.3) + np.sin(2 * np.pi * 61.5 * tt) * env(n, 0.05, 0.9) * 0.4, T['TITLE'], 0.55)

# v20：片名从黑暗里长出来——一阵往上长的细碎沙沙（像枝条抽长）+ 很低的上扬
n = int(SR * 1.8); tt = np.arange(n) / SR
add(bp(noise(n), 2500, 8000) * (0.5 + 0.5 * np.sin(2 * np.pi * (9 + 8 * tt) * tt)) * sstep(0, 0.6, tt) * (1 - sstep(1.2, 1.8, tt)) * 0.05, T['TITLE'] + 0.2, 1, 0)
add(np.sin(2 * np.pi * np.cumsum(55 + 30 * sstep(0, 1.6, tt)) / SR) * sstep(0, 0.5, tt) * (1 - sstep(1.2, 1.8, tt)) * 0.12, T['TITLE'] + 0.2, 1, 0)

# v23：三体星系进画——三颗太阳各一个低音，频率接近、互相拍打出不稳定的颤动
n = int(SR * 3.6); tt = np.arange(n) / SR
tri = sum(np.sin(2 * np.pi * f * tt + k) for k, f in enumerate([110, 113.5, 117.2])) * sstep(0, 0.8, tt) * (1 - sstep(2.6, 3.6, tt))
add(lp(tri, 600) * 0.05, T['TRI_PASS'] + 0.2, 1, -0.5)

# ---------- 收尾：淡出、限幅、两遍 loudnorm ----------
# 成片跳过的两段故事时间（和画面同一份 SKIPS）：剪掉，接口处 40 ms 交叉淡化
mixd = np.stack([L, R], 1); xf = int(SR * 0.04)
for a_, b_ in reversed(C['SKIPS']):
    ia, ib = int(a_ * SR), int(b_ * SR); r = np.linspace(0, 1, xf)[:, None]
    mixd = np.concatenate([mixd[:ia], mixd[ia:ia + xf] * (1 - r) + mixd[ib:ib + xf] * r, mixd[ib + xf:]])
mixd = mixd[:int(C['OUT_DUR'] * SR)]
to_ = np.arange(len(mixd)) / SR; mixd *= (1 - sstep(C['OUT_DUR'] - 0.6, C['OUT_DUR'], to_))[:, None]
mixd /= max(1e-9, np.abs(mixd).max()) / 0.9
tmp = tempfile.mktemp(suffix='.wav'); wavfile.write(tmp, SR, (mixd * 32767).astype(np.int16))
outp = os.path.join(HERE, '黑暗森林_3D全片_v25音效.wav')
# 只量一次响度，乘一个固定增益 + 前瞻限幅（alimiter）压住枪声峰值；不交给 loudnorm 第二遍，免得它退回动态模式把安静处抬上来
m = subprocess.run(['ffmpeg', '-hide_banner', '-i', tmp, '-af', 'loudnorm=I=-14:TP=-1:LRA=9:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
j = json.loads(m[m.rindex('{'):m.rindex('}') + 1])
gain = -14 - float(j['input_i']) + 4.4   # 限幅会吃掉一点响度（枪声峰值高），先多给 4.4 dB
subprocess.run(['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', '-i', tmp, '-af', f'volume={gain:.2f}dB,alimiter=limit=0.6:attack=3:release=80:level=disabled', '-ar', str(SR), outp], check=True)
os.remove(tmp)
print('写出', outp, '输入响度', j['input_i'], 'LUFS')
