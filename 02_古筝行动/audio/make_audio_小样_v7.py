# 古筝行动小样 v7（分镜 v8，全片）音效 + 知识科普默认背景音乐：uv run -q --with numpy --with scipy python make_audio_小样_v7.py
# 时间轴读 ../古筝行动_小样_v7_数据.js（与页面同源）；倍速曲线、各事件（吊灯、人、救生艇、桅杆、曲轴、撞岸、各片停住）的时刻都用与页面相同的公式算
# 丝切东西本身没有声音：只有吊灯落地、人倒地这些后果有声音
import json, re, os, subprocess, tempfile
import numpy as np
from scipy.signal import butter, sosfilt
from scipy.io import wavfile

HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, '..', '古筝行动_小样_v7_数据.js'), encoding='utf-8').read()
FD = json.loads(re.search(r'const FD = (\{.*?\});', src).group(1))
SR, DUR = 48000, FD['DUR']
N = int(SR * DUR)
t = np.arange(N) / SR
rng = np.random.default_rng(20261026)
L = np.zeros(N); Rch = np.zeros(N)

def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], 'band', fs=SR, output='sos'), x)
def lp(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def sst(a, b, x): u = np.clip((x - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)
def put(sig, t0, gain=1.0, pan=0.0):
    i = int(round(t0 * SR)); j = max(0, -i); i = max(i, 0); n = min(len(sig) - j, N - i)
    if n <= 0: return
    L[i:i + n] += sig[j:j + n] * gain * np.sqrt((1 - pan) / 2); Rch[i:i + n] += sig[j:j + n] * gain * np.sqrt((1 + pan) / 2)
def noise(n): return rng.standard_normal(n)
def tt_(d): n = int(d * SR); return n, np.arange(n) / SR

# ---- 与页面同一公式 ----
K = FD['RATE_KEYS']; C = [0.0]
for i in range(1, len(K)): C.append(C[-1] + 0.5 * (K[i - 1][1] + K[i][1]) * (K[i][0] - K[i - 1][0]))
def tau(x):
    for i in range(1, len(K)):
        if x <= K[i][0]:
            d = x - K[i - 1][0]; s = (K[i][1] - K[i - 1][1]) / (K[i][0] - K[i - 1][0]); return C[i - 1] + K[i - 1][1] * d + 0.5 * s * d * d
    return C[-1] + x - K[-1][0]
def t_of_tau(x):
    a, b = 0.0, 60.0
    for _ in range(60):
        m = (a + b) / 2
        if tau(m) < x: a = m
        else: b = m
    return (a + b) / 2
V, WALK, GAIT = FD['V'], FD['WALK'], FD['GAIT']
T_CUT = FD['T_CUT']; TAU_C = tau(T_CUT)
TAU_LAMP = tau(FD['T_LAMP']); TAU_LAMP_LAND = TAU_LAMP + np.sqrt(2 * FD['LAMP_H'] / 9.8)
T_CROSS = t_of_tau(TAU_C - 0.35 / (V + WALK))                                              # 身体最前面碰到丝
T_LAND = t_of_tau(TAU_C + FD['E_FALL'] + np.sqrt(FD['TH_MAX'] / FD['TH_ACC'])); T_HIT = T_LAND + 0.15
T_ARM = t_of_tau(TAU_C + 0.06)
STEPS = [t_of_tau(x) for x in (TAU_C + GAIT * ((np.pi / 2 + k * np.pi - FD['PHI_C']) / (2 * np.pi)) for k in range(-8, 1)) if 0 <= x < TAU_C - 0.05]
print('切开', round(T_CUT, 3), '灯断', round(TAU_LAMP, 3), '灯落地', round(TAU_LAMP_LAND, 3), '穿过丝', round(T_CROSS, 3), '倒地', round(T_LAND, 3), '拉开', round(T_HIT, 3), '脚步', [round(x, 2) for x in STEPS])

slow = sst(T_CROSS - 0.15, T_CROSS, t) * (1 - sst(T_LAND - 0.3, T_HIT, t))               # 慢放段
suck = 1 - 0.92 * sst(T_CROSS - 0.1, T_CROSS + 0.05, t) * (1 - sst(T_CUT + 0.6, T_LAND - 0.6, t) * 0.7)   # 他碰到丝：所有声音抽空，之后慢慢回来一点
gapL = 1 - 0.9 * sst(T_LAND - 0.28, T_LAND - 0.06, t) * (1 - sst(T_LAND, T_LAND + 0.05, t))   # 倒地前一拍静音

# 1. 铺底：船的低沉轰鸣 + 甲板上的风；慢放时更低更闷
drone = 0.2 * np.sin(2 * np.pi * 38 * t + 0.4 * np.sin(2 * np.pi * 0.2 * t)) + 0.08 * np.sin(2 * np.pi * 57 * t) + 0.12 * lp(noise(N), 110)
wind = bp(noise(N), 300, 2400) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.35 * t + 1) ** 2) * 0.08
wind = wind * (1 - slow) + lp(wind, 500) * 1.2 * slow
_xs0 = 0.2 - FD['XM0'] - (V + WALK) * TAU_C; T_ENG = t_of_tau((110 - _xs0) / V + FD['CRANK_DT'])   # 曲轴飞出去以后主机停了
bed = (drone * (1 - 0.85 * sst(T_ENG, T_ENG + 1.0, t)) + wind) * suck * gapL
L += bed * 0.95; Rch += bed

# 2. 脚步
for i, x in enumerate(STEPS):
    n, tt = tt_(0.35)
    put(lp(np.sin(2 * np.pi * 85 * tt) * np.exp(-tt * 25) + bp(noise(n), 200, 1500) * np.exp(-tt * 35) * 0.5, 2500) * 0.35, x, 1.0, 0.15)

# 4. 吊灯：吊索断“嘣”一下；落地“哐”+ 玻璃碎 + 碎片叮叮当当
n, tt = tt_(0.3); put((np.sin(2 * np.pi * 900 * tt) * np.exp(-tt * 40) + hp(noise(n), 3000) * np.exp(-tt * 90)) * 0.06, TAU_LAMP, 1.0, -0.4)
n, tt = tt_(1.2)
crash = np.sin(2 * np.pi * (160 * tt - 30 * tt * tt)) * np.exp(-tt * 14) * 0.5 + bp(noise(n), 400, 3000) * np.exp(-tt * 20) * 0.5 + hp(noise(n), 4000) * np.exp(-tt * 9) * 0.35
put(crash, TAU_LAMP_LAND, 1.0, 0.3)
for k in range(14):
    n, tt = tt_(0.15); f = rng.uniform(4000, 8000)
    put(np.sin(2 * np.pi * f * tt) * np.exp(-tt * 60) * 0.05, TAU_LAMP_LAND + 0.04 + rng.uniform(0, 0.45), 1.0, rng.uniform(-0.8, 0.1))

# 5. 他穿过丝：一声长长的冷弦音（高音、慢慢往下滑），横跨整段慢放
d = T_LAND - T_CROSS; n, tt = tt_(d + 0.3)
f = 1175 * (1 - 0.06 * sst(0, d, tt))
ph = 2 * np.pi * np.cumsum(f) / SR
string = (np.sin(ph) * 0.5 + np.sin(2 * ph) * 0.18 + np.sin(3.01 * ph) * 0.08) * (1 - np.exp(-tt * 60)) * np.exp(-tt * 0.7) * (1 + 0.1 * np.sin(2 * np.pi * 5 * tt))
put(string * 0.11 * (1 - sst(d - 0.3, d - 0.05, tt)), T_CROSS)

# 6. 胳膊滑脱：湿闷的一声“嗒”
n, tt = tt_(0.5); put(lp(bp(noise(n), 200, 1800) * np.exp(-tt * 25) * 0.4 + np.sin(2 * np.pi * 120 * tt) * np.exp(-tt * 18) * 0.2, 1500), T_ARM, 1.0, 0.2)

# 8. 倒地：静一拍，然后一记钝的闷响 + 几段先后着地的轻磕
n, tt = tt_(1.0)
put(lp(np.sin(2 * np.pi * (58 * tt - 10 * tt * tt)) * (1 - np.exp(-tt * 80)) * np.exp(-tt * 6) * 0.9 + bp(noise(n), 120, 900) * np.exp(-tt * 14) * 0.5, 1000), T_LAND)
for k, dx in enumerate([0.05, 0.11, 0.2]):
    n, tt = tt_(0.3); put(lp(bp(noise(n), 200, 1500) * np.exp(-tt * 30) * 0.28, 1500), T_LAND + dx, 1.0, [0.3, -0.25, 0.1][k])

# 9. 拉开：一记低沉的重音 + 一声古筝似的拨弦（D3），尾音拖进拉开
n, tt = tt_(2.2)
put(np.sin(2 * np.pi * (46 * tt - 8 * tt * tt)) * (1 - np.exp(-tt * 40)) * np.exp(-tt * 2.5) * 0.8, T_HIT)
def pluck(f, d, decay=0.996):
    n = int(d * SR); p = int(SR / f); buf = rng.uniform(-1, 1, p); out = np.zeros(n)
    for i in range(n):
        out[i] = buf[i % p]; buf[i % p] = decay * 0.5 * (buf[i % p] + buf[(i + 1) % p])
    return out
pl = pluck(146.8, 2.6) * 0.32 + pluck(293.7, 2.6, 0.994) * 0.12
tt = np.arange(len(pl)) / SR
pl = pl * (1 + 0.15 * np.sin(2 * np.pi * 5.2 * tt) * sst(0.3, 0.8, tt))
put(pl + np.sin(2 * np.pi * 2349 * tt) * np.exp(-tt * 3) * 0.02, T_HIT + 0.01, 1.0, 0.1)

# 9b. 片名处再拨一次（低八度）
pl2 = pluck(73.4, 3.0, 0.997) * 0.35 + pluck(146.8, 3.0, 0.995) * 0.15
PL2 = pl2  # 片名时刻在后半段算出后放

# 10. 拉开：船照常开——轰鸣回来，加一层推浪的水声
after = sst(T_HIT + 0.2, T_HIT + 1.2, t) * (1 - 0.8 * sst(FD['T_CRASH'], FD['T_CRASH'] + 1.0, t))
wash = bp(noise(N), 180, 1800) * 0.07 * after + 0.1 * lp(noise(N), 120) * after
L += wash * 0.9; Rch += wash


# ---- 后半段：与页面同一公式 ----
XS0 = 0.2 - FD['XM0'] - (V + WALK) * TAU_C
TAU_STERN = (110 - XS0) / V; TAU_CRANK = TAU_STERN + FD['CRANK_DT']
TAU_MAST = (-FD['MAST_X'] - XS0) / V + FD['MAST_DT']; TAU_MAST_LAND = TAU_MAST + 0.85
TAU_CRANK_LAND = TAU_CRANK + (9 + np.sqrt(81 + 4 * 4.9 * 3.8)) / 9.8
TBF = (-FD['BOAT_XF'] - XS0) / V; TBR = (-FD['BOAT_XR'] - XS0) / V
ph = np.pi / 2 * (1 - np.cos(FD['SW_W'] * (TBR - TBF)) * np.exp(-FD['SW_Z'] * (TBR - TBF)))
ymin = min(0, -6 * np.sin(ph), -FD['BOAT_H'] * np.cos(ph), -6 * np.sin(ph) - FD['BOAT_H'] * np.cos(ph))
TAU_SPLASH = TBR + np.sqrt(2 * (FD['BOAT_TOP'] + ymin) / 9.8)
TAU_CRASH = tau(FD['T_CRASH']); TAU_SLIDE = TAU_CRASH + FD['SLIDE_DELAY']
STUB = FD['STUB']
def slice_start(s): return 1e9 if s <= STUB else FD['ST_STEP'] * (s - STUB - 1) if s <= 25 else FD['ST_STEP'] * (25 - STUB - 1) + 0.02 * (s - 25)
LANDS = [t_of_tau(TAU_SLIDE + slice_start(s_) + 3.5 * FD['TS']) for s_ in range(STUB + 1, 26)]   # 每片滑到头停住
E = {k: t_of_tau(v) for k, v in dict(deck=(82 - XS0) / V, boatF=TBF, boatR=TBR, splash=TAU_SPLASH, roof1=(91 - XS0) / V, roof2=(93.5 - XS0) / V, mast=TAU_MAST, mastL=TAU_MAST_LAND,
     stern=TAU_STERN, crank=TAU_CRANK, crankL=TAU_CRANK_LAND, crash=TAU_CRASH, slide=TAU_SLIDE).items()}
E['slideEnd'] = max(LANDS) + 0.3
print('各片停住', [round(x, 2) for x in LANDS])
T_TITLE = FD['T_TITLE']
print({k: round(v, 2) for k, v in E.items()})
def boom(d, f0, f1, dec, g=1.0):
    n, tt = tt_(d); return np.sin(2 * np.pi * (f0 * tt - (f0 - f1) / (2 * d) * tt * tt)) * (1 - np.exp(-tt * 60)) * np.exp(-tt * dec) * g
def thud(t0, g, pan=0.0):
    n, tt = tt_(0.4); put(lp(bp(noise(n), 100, 900) * np.exp(-tt * 22) * 0.5 + np.sin(2 * np.pi * 70 * tt) * np.exp(-tt * 15) * 0.4, 900) * g, t0, 1.0, pan)
def snap(t0, g, pan=0.0):
    n, tt = tt_(0.4); put((np.sin(2 * np.pi * 700 * tt) * np.exp(-tt * 30) + hp(noise(n), 2500) * np.exp(-tt * 80)) * g, t0, 1.0, pan)
def splash(t0, g, d=2.0, pan=0.0):
    n, tt = tt_(d); put((bp(noise(n), 300, 5000) * (1 - np.exp(-tt * 40)) * np.exp(-tt * 2.2) * 0.7 + lp(noise(n), 250) * np.exp(-tt * 5) * 0.6 + np.sin(2 * np.pi * 55 * tt) * np.exp(-tt * 8) * 0.5) * g, t0, 1.0, pan)
def whoosh(t0, t1, g):
    d = t1 - t0; n, tt = tt_(d); env = np.sin(np.pi * tt / d) ** 2
    f = 300 + 2500 * tt / d; sig = bp(noise(n), 200, 3000) * env
    put(sig * g, t0)
# 快进：一段“呼”地被拉快的风声
for a, b in [(8.2, 10.1), (16.3, 18.25)]: whoosh(a, b, 0.09)
# 甲板上看河的船员、顶上两人塌下去（远处的闷响）
for k, g in [('deck', 0.12), ('roof1', 0.14), ('roof2', 0.14)]: thud(E[k] + 0.12, g, 0.4)
# 救生艇：前吊索“嘣”→ 艇头一沉、吊臂吱呀 → 后吊索“嘣”→ 落水
snap(E['boatF'], 0.07, 0.5)
n, tt = tt_(2.0); put(bp(noise(n), 300, 900) * np.sin(2 * np.pi * 1.2 * tt) ** 2 * np.exp(-tt * 1.2) * 0.06 + np.sin(2 * np.pi * (220 + 40 * np.sin(2 * np.pi * 1.3 * tt)) * tt) * np.exp(-tt * 1.5) * 0.03, E['boatF'] + 0.15, 1.0, 0.5)
snap(E['boatR'], 0.07, 0.5)
splash(E['splash'], 0.55, 2.4, 0.5)
# 桅杆：吱一声，砸在顶上“哐”
n, tt = tt_(0.5); put(bp(noise(n), 1500, 4000) * np.exp(-tt * 6) * 0.03, E['mast'], 1.0, -0.1)
n, tt = tt_(1.6); put((np.sin(2 * np.pi * 410 * tt) + 0.6 * np.sin(2 * np.pi * 1113 * tt) + 0.4 * np.sin(2 * np.pi * 1890 * tt)) * np.exp(-tt * 4) * 0.12 + bp(noise(n), 500, 4000) * np.exp(-tt * 25) * 0.3, E['mastL'])
# 机舱：船尾一出丝阵，机器声越来越乱（金属打滑、撞击）→ 曲轴撞穿船壳“嘭”+ 撕裂 → 落水
d = E['crank'] - E['stern'] + 0.05; n, tt = tt_(d)
grind = bp(noise(n), 600, 3500) * (tt / d) ** 2 * 0.25 + np.sin(2 * np.pi * (60 + 90 * tt / d) * tt) * (tt / d) * 0.25
for k in range(int(d * 14)):
    i = int(rng.uniform(0, n - 2000)); grind[i:i + 1500] += np.sin(2 * np.pi * rng.uniform(800, 2500) * np.arange(1500) / SR) * np.exp(-np.arange(1500) / SR * 60) * 0.25 * (i / n)
put(grind, E['stern'], 1.0, 0.3)
put(boom(1.8, 70, 35, 3.5, 1.0) + np.pad(bp(noise(int(0.8 * SR)), 800, 6000) * np.exp(-np.arange(int(0.8 * SR)) / SR * 5) * 0.5, (0, int(1.0 * SR))), E['crank'], 1.0, 0.35)
splash(E['crankL'], 0.35, 1.8, 0.6)
# 主机停了，船靠惯性漂向河道拐弯处：船体吱呀、水声
d = E['crash'] - E['crankL']; n, tt = tt_(d)
put(lp(noise(n), 120) * 0.35 * sst(0, d, tt) + bp(noise(n), 200, 600) * (np.sin(2 * np.pi * 0.7 * tt) ** 8) * 0.12, E['crankL'])
# 撞岸：一记巨响 + 泥土翻滚的长轰鸣
put(boom(3.5, 48, 26, 1.4, 1.4), E['crash'])
n, tt = tt_(4.0); put(lp(noise(n), 400) * (1 - np.exp(-tt * 20)) * np.exp(-tt * 0.9) * 0.9 + bp(noise(n), 300, 2000) * np.exp(-tt * 2.5) * 0.35, E['crash'] + 0.02)
# 停一拍 → 上半截一片片往前、往岸那边滑开：玻璃划过玻璃似的尖细摩擦声，底下钢铁低吟；每片滑到头停住一记闷响
d = E['slideEnd'] - E['slide']; n, tt = tt_(d)
f = 2600 * (1 + 0.04 * np.sin(2 * np.pi * 3 * tt)); ph_ = 2 * np.pi * np.cumsum(f) / SR
envS = sst(0, 0.25, tt) * (1 - sst(d - 0.8, d, tt))
scr = (np.sin(ph_) * 0.4 + np.sin(1.503 * ph_) * 0.2 + bp(noise(n), 2000, 7000) * 0.5) * envS * 0.08
groan = (np.sin(2 * np.pi * np.cumsum(40 + 15 * np.sin(2 * np.pi * 0.4 * tt)) / SR) * 0.4 + lp(noise(n), 150) * 0.6) * envS * 0.35
put(scr, E['slide'], 1.0, -0.2); put(scr * 0.8, E['slide'] + 0.013, 1.0, 0.3); put(groan, E['slide'])
for k, x in enumerate(LANDS):
    n, tt = tt_(0.8); put(lp(np.sin(2 * np.pi * (52 - 8 * tt) * tt) * (1 - np.exp(-tt * 80)) * np.exp(-tt * 7) * 0.6 + bp(noise(n), 120, 1500) * np.exp(-tt * 12) * 0.45, 1400) * 0.5, x, 1.0, rng.uniform(-0.4, 0.4))
# 片名：一记重音 + 拨弦
put(boom(2.5, 44, 30, 1.6, 0.7), T_TITLE)
put(PL2, T_TITLE + 0.02, 1.0, 0.1)

# 11. 背景音乐：从重拍起进，音效响的时候让开
BGM = os.path.join(HERE, '背景音乐.m4a')   # 换成你自己的配乐文件即可
raw_bgm = subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-ss', str(FD['BGM_AT']), '-t', str(DUR + 0.1), '-i', BGM, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
bg = np.frombuffer(raw_bgm, dtype=np.float32).reshape(-1, 2).astype(float)
bgN = np.zeros((N, 2)); i0 = int(T_HIT * SR); m = min(len(bg), N - i0); bgN[i0:i0 + m] = bg[:m]
env = lp(np.abs(L + Rch), 3)
duck = 1 - 0.5 * np.clip(env / (np.percentile(env, 98) + 1e-9), 0, 1)
gain = 0.3 * duck * sst(T_HIT + 0.05, T_HIT + 0.6, t)
L += bgN[:, 0] * gain; Rch += bgN[:, 1] * gain

fade = 1 - sst(DUR - 0.4, DUR - 0.02, t)
x = np.stack([L * fade, Rch * fade], axis=1)
x /= np.max(np.abs(x)) * 1.05
tmp = tempfile.mkdtemp(); raw = os.path.join(tmp, 'raw.wav'); outp = os.path.join(HERE, '古筝行动_小样_v7.wav')
wavfile.write(raw, SR, (x * 32767).astype(np.int16))
r = subprocess.run(['ffmpeg', '-hide_banner', '-i', raw, '-af', 'loudnorm=I=-14:TP=-1:LRA=9:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
mj = json.loads(r[r.rindex('{'):r.rindex('}') + 1])
af = f"loudnorm=I=-14:TP=-1:LRA=9:measured_I={mj['input_i']}:measured_TP={mj['input_tp']}:measured_LRA={mj['input_lra']}:measured_thresh={mj['input_thresh']}:offset={mj['target_offset']}:linear=true"
subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', raw, '-af', af, '-ar', str(SR), outp], check=True)
r = subprocess.run(['ffmpeg', '-hide_banner', '-i', outp, '-af', 'loudnorm=I=-14:TP=-1:LRA=9:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
mj = json.loads(r[r.rindex('{'):r.rindex('}') + 1])
print('输出', outp, '响度', mj['input_i'], 'LUFS，峰值', mj['input_tp'], '，LRA', mj['input_lra'])
