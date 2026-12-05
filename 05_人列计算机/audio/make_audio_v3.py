# 人列计算机 v3 音效：v2 音效，计算段改成低空掠过（贴着队列的风声 + 一面面旗子扑过耳边）和拉起爬升的呼啸；配乐沿用 人列计算机配乐_v2.wav（事件时刻没变）。
# 以下为 v2 说明：人列计算机 v2 音效 + 配乐混音：v1 的合成音效 + 开场塔坡上士兵合唱传令 + 混入原创配乐 人列计算机配乐_v2.wav（先跑 make_music_v2.py）。时间点从 ../人列计算机_v2_数据.js 读。
# 用法：uv run -q --with numpy --with scipy python make_audio_v3.py（配乐没变时不用重跑 make_music_v2.py）
# 输出：人列计算机音效_v3.wav（48 kHz 立体声；末尾两遍 loudnorm 到 I=-14 / TP=-1 / LRA=9）
import json, math, os, re, subprocess, tempfile
import numpy as np
from scipy.signal import butter, sosfilt
from scipy.io import wavfile

HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, '..', '人列计算机_v3_数据.js'), encoding='utf-8').read()
JT = json.loads(src[src.index('{'):src.rindex('}') + 1])
SR = 48000
DUR = JT['DUR']
N = int(DUR * SR)
t = np.arange(N) / SR
rng = np.random.default_rng(20261105)
L = np.zeros(N); Rch = np.zeros(N)


def sstep(a, b, x):
    u = np.clip((x - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


def bp(x, lo, hi, order=2): return sosfilt(butter(order, [lo, hi], btype='band', fs=SR, output='sos'), x)
def lp(x, f, order=2): return sosfilt(butter(order, f, btype='low', fs=SR, output='sos'), x)
def hp(x, f, order=2): return sosfilt(butter(order, f, btype='high', fs=SR, output='sos'), x)


def add(sig, pan=0.0, gain=1.0):
    global L, Rch
    a = (pan + 1) * math.pi / 4
    L += sig * gain * math.cos(a); Rch += sig * gain * math.sin(a)


def env_at(t0, attack, decay):
    e = np.zeros(N); i0 = int(t0 * SR)
    if i0 >= N: return e
    tt = t[i0:] - t0
    e[i0:] = np.minimum(tt / max(attack, 1e-4), 1) * np.exp(-tt / decay)
    return e


def win(t0, t1, fi=0.05, fo=0.05): return sstep(t0, t0 + fi, t) * (1 - sstep(t1 - fo, t1, t))


def tone(f, phase=0.0): return np.sin(2 * np.pi * f * t + phase)


noise = rng.standard_normal(N); noise2 = rng.standard_normal(N); noise3 = rng.standard_normal(N)
FIRE, M0 = JT['FIRE'], JT['MORPH0']
D0, D1 = JT['DIVE0'], JT['DIVE1']
P0, P1, RUN0 = JT['PULL0'], JT['PULL1'], JT['RUN0']
TL0, TL1, DONE, RISE0 = JT['TL0'], JT['TL1'], JT['DONE'], JT['RISE0']
CH0, CH1, SIL0, SIL1 = JT['CHEER0'], JT['CHEER1'], JT['SIL0'], JT['SIL1']
CUT, G0, GZ, LIFT0, AIR0, AIR1 = JT['CUT_F'], JT['G0'], JT['GZERO'], JT['LIFT0'], JT['AIR0'], JT['AIR1']
UP0, E1, E2, E3 = JT['UP0'], JT['TXT_END1'], JT['TXT_END2'], JT['TXT_END3']

# 大气被抽走：之后只剩低频（原著：空气散失，声音也不存在了）
airK = 1 - sstep(AIR0, AIR1, t)
# 真静音：日出之后、“可那不是一颗太阳”之前，连混响尾巴一起压掉
sil = 1 - sstep(SIL0 - 0.06, SIL0, t) * (1 - sstep(SIL1, SIL1 + 0.02, t))

# ---- 1. 铺底：开场就有的低频，古老、厚重 ----
drone = 0.5 * tone(36.7) + 0.35 * tone(55, 1) + 0.18 * tone(73.4, 2) + 0.12 * tone(110, 0.5) * (0.6 + 0.4 * tone(0.21))
drone += 0.6 * lp(noise, 120)
dg = 0.9 * (1 - 0.5 * sstep(D1 - 0.3, D1 + 0.5, t) * (1 - sstep(P0, P0 + 1, t))) * (1 - sstep(DUR - 0.7, DUR, t))
add(drone * sstep(0, 0.03, t) * dg, 0, 0.09)

# ---- 2. 号令：鼎火齐燃，一记大鼓 + 青铜的长鸣 ----
boom = np.sin(2 * np.pi * np.cumsum(38 + 70 * np.exp(-np.maximum(t - FIRE, 0) / 0.05)) / SR) * env_at(FIRE, 0.004, 0.9)
add(boom, 0, 1.2); add(lp(noise, 200) * env_at(FIRE, 0.002, 0.25), 0, 0.9)
gong = sum(a * tone(f, i) for i, (f, a) in enumerate([(98, 1), (146.6, 0.6), (211, 0.4), (277, 0.25), (369, 0.18), (523, 0.1)])) * env_at(FIRE + 0.01, 0.03, 2.6)
add(gong, -0.1, 0.16); add(gong, 0.1, 0.12)
add(bp(noise2, 2000, 8000) * env_at(FIRE, 0.002, 0.6), 0, 0.18)                   # 火焰呼地燃起

# ---- 2b. 塔坡上的士兵用宏大的合唱把号令传下去：“成计算机队列——”（锯齿 + 共振峰，很多人略微走音）----
ch = np.zeros(N)
for k in range(14):
    f0 = 98 * 2 ** (rng.normal(0, 0.012)) * (1 if k % 3 else 2)
    ph = np.cumsum(f0 * (1 + 0.006 * np.sin(2 * np.pi * (4 + k * 0.3) * t + k)) * (1 - 0.06 * sstep(FIRE + 1.0, FIRE + 1.7, t))) / SR
    ch += 2 * (ph % 1) - 1
vow = bp(ch, 500, 850) + 0.5 * bp(ch, 900, 1300)
syll = sum(sstep(FIRE + 0.25 + 0.24 * i, FIRE + 0.3 + 0.24 * i, t) * (1 - sstep(FIRE + 0.43 + 0.24 * i, FIRE + 0.48 + 0.24 * i, t)) for i in range(4))
syll += sstep(FIRE + 1.21, FIRE + 1.27, t) * (1 - sstep(FIRE + 1.7, FIRE + 2.3, t))   # 最后一个字拖长
add(vow * syll / 14, -0.2, 0.5); add(np.roll(vow, 1700) * syll / 14, 0.2, 0.5)

# ---- 3. 三千万人换队形：沙沙的脚步声潮，从中间向外推 ----
steps = bp(noise3, 400, 4000) * (0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 3.1 * t)))
add(steps * win(M0, M0 + 2.6, 0.5, 1.0), -0.3, 0.32); add(np.roll(steps, 900) * win(M0, M0 + 2.6, 0.5, 1.0), 0.3, 0.32)
add(lp(noise, 300) * win(M0, M0 + 2.4, 0.4, 0.9), 0, 0.4)
add(hp(noise2, 5000) * win(M0 + 0.6, M0 + 2.6, 0.5, 0.8) * (0.5 + 0.5 * np.sin(2 * np.pi * 9 * t)), 0, 0.06)   # 旗面的细碎抖动
chime = (tone(880) + 0.5 * tone(1320, 1) + 0.25 * tone(1760, 2)) * env_at(1.0, 0.01, 1.3)
add(chime, 0, 0.05)

# ---- 4. 俯冲：一口气落下去 ----
add(bp(noise, 200, 3000) * sstep(D0 - 0.2, D0 + 1.2, t) * (1 - sstep(D1 - 0.5, D1, t)), 0, 0.5)
add(np.sin(2 * np.pi * np.cumsum(300 - 220 * sstep(D0, D1, t)) / SR) * win(D0, D1, 0.6, 0.4), 0, 0.05)
add(lp(noise3, 160) * env_at(D1 - 0.05, 0.03, 0.5), 0, 0.5)
# 近处：风声、旗面
add(bp(noise3, 300, 1500) * win(D1 - 0.3, P0 + 0.6, 0.4, 0.6) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.4 * t)), 0.2, 0.09)

# ---- 5. 与门：入1、入2 举旗（左右），出 隔 0.38 秒回应；黑旗（1）低音，白旗（0）高音 ----
DEMO = [[1, 1], [0, 1], [1, 0]]
for k, T in enumerate(JT['RAISE']):
    for pan, dt in ((-0.45, 0.0), (0.45, 0.015)):
        add(bp(noise, 900, 5000) * env_at(T + dt, 0.002, 0.05), pan, 0.55)          # 旗面一甩
        add(lp(noise2, 400) * env_at(T + dt, 0.003, 0.08), pan, 0.25)
    To = T + JT['OUT_DELAY']; out = DEMO[k][0] & DEMO[k][1]
    add(bp(noise3, 900, 5000) * env_at(To, 0.002, 0.06), 0, 0.6)
    f = 196 if out else 784
    add((tone(f) + 0.4 * tone(f * 2.01, 1)) * env_at(To + 0.02, 0.005, 0.55 if out else 0.35), 0, 0.1 if out else 0.06)
add((tone(392) + 0.6 * tone(587.3, 1) + 0.4 * tone(784, 2)) * env_at(8.15 + 0.5, 0.01, 1.0), 0, 0.06)   # “与门”字出现

# ---- 6. 拉起、计算启动：总线上的马蹄、CPU 区像火药一样噼啪 ----
LF0, LF1 = JT['LF0'], JT['LF1']
add(bp(noise, 300, 4000) * sstep(P0, P0 + 0.5, t) * (1 - sstep(LF0 - 0.1, LF0 + 0.3, t)), 0, 0.3)          # 退后抬头
air = bp(noise, 500, 5000) * sstep(LF0 - 0.2, LF0 + 0.4, t) * (1 - sstep(LF1 - 0.1, LF1 + 0.25, t)) * (0.5 + 0.5 * sstep(LF0, LF1, t))
add(air, 0, 0.36)                                                                                      # 贴着队列飞：风声越来越急
fl = rng.random(64)
for i in range(64):                                                                                    # 一面面旗子从耳边扑过去（越飞越快，间隔越来越短）
    T = LF0 + 0.1 + (LF1 - LF0 - 0.2) * math.sqrt(i / 64)
    add(bp(noise2, 900, 6000) * env_at(T, 0.004, 0.05), (fl[i] - 0.5) * 1.6, 0.12 + 0.1 * fl[i])
add(bp(noise3, 200, 3500) * sstep(LF1 - 0.15, LF1 + 0.25, t) * (1 - sstep(LF1 + 0.9, 13.6, t)), 0, 0.55)   # 拉起爬升的呼啸
add(np.sin(2 * np.pi * np.cumsum(140 + 300 * sstep(LF1, 13.4, t)) / SR) * win(LF1 - 0.1, 13.6, 0.3, 0.8), 0, 0.045)
start = np.sin(2 * np.pi * np.cumsum(45 + 30 * np.exp(-np.maximum(t - RUN0, 0) / 0.1)) / SR) * env_at(RUN0, 0.005, 1.0)
add(start, 0, 0.8)
run = sstep(RUN0, RUN0 + 1.0, t) * (1 - sstep(DONE - 0.03, DONE, t))
speed = 1 + 6 * sstep(TL0, TL0 + 0.6, t) * (1 - sstep(TL1 - 0.4, TL1, t))
clk = np.cumsum(speed) / SR
gal = lp(noise2, 500) * (0.5 + 0.5 * np.maximum(np.sin(2 * np.pi * 2.6 * clk), 0) ** 4)   # 马蹄
add(gal * run, -0.2, 0.35)
ticks = (rng.random(N) < (0.0008 + 0.004 * (speed - 1) / 6)) * 1.0
tk = hp(lp(ticks * rng.choice([-1, 1], N), 7000), 1500)
add(tk * run, -0.3, 1.5); add(np.roll(tk, 731) * run, 0.3, 1.5)
add(bp(noise3, 150, 900) * run * (0.6 + 0.4 * np.sin(2 * np.pi * 1.3 * clk)), 0, 0.12)
# 延时：每个昼夜一阵呼啸
for k in range(5):
    tc = TL0 + (k + 0.5) / 1.25
    add(bp(noise, 400, 3000) * np.exp(-((t - tc) / 0.28) ** 2), 0.4 * math.sin(k * 2.1), 0.5)
    add(lp(noise2, 120) * env_at(tc - 0.4, 0.01, 0.4), 0, 0.3)
# 计算完成：嘀嗒骤停 → 一声清亮
add((tone(523.3) + 0.6 * tone(784, 1) + 0.4 * tone(1046.5, 2)) * env_at(DONE, 0.005, 1.6), 0, 0.13)

# ---- 7. 日出：温暖的和声升起；海潮般的欢呼 ----
pad = sum(a * tone(f, i) for i, (f, a) in enumerate([(130.8, 1), (196, 0.8), (261.6, 0.6), (329.6, 0.5), (392, 0.35), (523.3, 0.2)]))
pad *= sstep(RISE0 - 0.2, RISE0 + 1.8, t) * (1 - sstep(SIL0 - 0.25, SIL0, t)) * (0.85 + 0.15 * tone(0.5))
add(pad, 0, 0.13)
add(bp(noise3, 200, 1800) * sstep(RISE0 - 0.5, RISE0 + 1.2, t) * (1 - sstep(RISE0 + 1.2, CH0 + 0.6, t)), 0, 0.3)   # 日出前一口气的上扬
crowd = bp(noise, 250, 2500) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.7 * t) * np.sin(2 * np.pi * 1.9 * t + 1))
crowd += 0.5 * bp(noise2, 600, 4000) * (0.6 + 0.4 * np.sin(2 * np.pi * 3.3 * t))
add(crowd * sstep(CH0 - 0.2, CH0 + 1.0, t) * (1 - sstep(SIL0 - 0.35, SIL0, t)), -0.2, 0.42)
add(np.roll(crowd, 2400) * sstep(CH0, CH0 + 1.2, t) * (1 - sstep(SIL0 - 0.35, SIL0, t)), 0.2, 0.42)

# ---- 8. 静音之后：“可那不是一颗太阳”——低沉的不协和、高处的玻璃声 ----
ZE = SIL1
add(np.sin(2 * np.pi * np.cumsum(30 + 40 * np.exp(-np.maximum(t - ZE, 0) / 0.08)) / SR) * env_at(ZE, 0.004, 1.8), 0, 1.1)
omin = (tone(55) + 0.7 * tone(58.3, 1) + 0.4 * tone(82.4, 2) + 0.3 * tone(116.5, 3)) * sstep(ZE, ZE + 1.5, t) * (1 - sstep(CUT - 0.1, CUT, t))
add(omin, 0, 0.13)
glass = (tone(1661) + 0.7 * tone(1760, 1) + 0.5 * tone(2217, 2)) * (0.6 + 0.4 * tone(5.3)) * sstep(ZE + 0.3, 23.3, t) * (1 - sstep(CUT - 0.15, CUT, t))
add(glass, -0.3, 0.025); add(np.roll(glass, 1200), 0.3, 0.025)
add(np.sin(2 * np.pi * np.cumsum(34 + 30 * np.exp(-np.maximum(t - 23.0, 0) / 0.1)) / SR) * env_at(23.0, 0.005, 1.2), 0, 0.6)

# ---- 9. 三日连珠：切到地面的一声重击；重力减小 → 地鸣、裂响 → 离地，越飞越快的呼啸 ----
add(np.sin(2 * np.pi * np.cumsum(28 + 60 * np.exp(-np.maximum(t - CUT, 0) / 0.05)) / SR) * env_at(CUT, 0.003, 1.5), 0, 1.2)
add(lp(noise, 250) * env_at(CUT, 0.002, 0.4), 0, 0.8)
rumble = lp(noise3, 90) * sstep(G0, LIFT0 + 0.5, t) * (1 - sstep(AIR0, AIR1 + 1.5, t) * 0.85)
add(rumble, 0, 1.0)
for k in range(9):                                                               # 地面裂开：一声声脆响，越来越密
    tc = G0 + 1.0 + 2.4 * (1 - (1 - k / 9) ** 1.6)
    add(bp(noise2, 1500, 7000) * env_at(tc, 0.001, 0.07 + 0.03 * (k % 3)) * airK, 0.6 * math.sin(k * 1.7), 0.5)
    add(lp(noise, 200) * env_at(tc, 0.003, 0.25), 0, 0.35)
lift = bp(noise, 200, 2500) * sstep(LIFT0 - 0.3, LIFT0 + 2.5, t) * airK
add(lift, -0.2, 0.55); add(np.roll(lift, 3000), 0.2, 0.55)
add(np.sin(2 * np.pi * np.cumsum(60 + 360 * sstep(LIFT0, AIR1, t)) / SR) * sstep(LIFT0, LIFT0 + 1, t) * airK, 0, 0.07)
add(hp(noise3, 3000) * (rng.random(N) > 0.97) * sstep(LIFT0, LIFT0 + 1.5, t) * airK, 0, 0.2)   # 碎石、旗杆相撞
add(bp(noise2, 250, 2000) * win(28.3, 31.4, 0.5, 1.2) * airK, 0, 0.3)            # 远处的人声被风吹散

# ---- 10. 真空：只剩低频和一缕高音；三颗太阳的“眼睛”，结尾字 ----
vac = (tone(41.2) + 0.6 * tone(61.7, 1) + 0.25 * tone(82.4, 2)) * sstep(AIR0 + 1, AIR1 + 1, t) * (1 - sstep(DUR - 0.8, DUR, t))
add(vac, 0, 0.16)
thin = (tone(1318.5) + 0.5 * tone(1975.5, 1)) * sstep(AIR1, UP0 + 2, t) * (1 - sstep(DUR - 1.0, DUR, t)) * (0.7 + 0.3 * tone(0.8))
add(thin, 0, 0.02)
choir = sum(a * tone(f, i) * (0.8 + 0.2 * tone(0.3 + 0.1 * i, i)) for i, (f, a) in enumerate([(110, 1), (164.8, 0.7), (220, 0.55), (261.6, 0.4), (329.6, 0.3)]))
add(choir * sstep(UP0, UP0 + 2.5, t) * (1 - sstep(DUR - 1.0, DUR, t)), 0, 0.06)
for T, g in ((E1, 0.7), (E2, 0.8)):
    add(np.sin(2 * np.pi * np.cumsum(32 + 30 * np.exp(-np.maximum(t - T, 0) / 0.1)) / SR) * env_at(T, 0.006, 1.6), 0, g)
add((tone(659.3) + 0.6 * tone(987.8, 1) + 0.3 * tone(1318.5, 2)) * env_at(E3, 0.01, 1.8) * (1 - sstep(DUR - 0.4, DUR, t)), 0, 0.08)

# ---- 配乐：按整体 RMS 的固定比例混进来（音效为主、配乐垫底）----
_, mus = wavfile.read(os.path.join(HERE, '人列计算机配乐_v2.wav')); mus = mus.astype(float) / 32768
mus = mus[:N] if len(mus) >= N else np.vstack([mus, np.zeros((N - len(mus), 2))])
k = 0.62 * np.sqrt(((L ** 2 + Rch ** 2) / 2).mean()) / (np.sqrt((mus ** 2).mean()) + 1e-9)
L += mus[:, 0] * k; Rch += mus[:, 1] * k

# ---- 混合、静音、限幅、两遍 loudnorm ----
L *= sil; Rch *= sil
mix = np.stack([L, Rch], 1)
mix /= max(1e-9, np.percentile(np.abs(mix), 99.9))
mix = np.tanh(mix * 1.2) * 0.95
tmp = tempfile.mkdtemp()
raw = os.path.join(tmp, 'raw.wav'); wavfile.write(raw, SR, (mix * 32767).astype(np.int16))
outp = os.path.join(HERE, '人列计算机音效_v3.wav')
FF = 'ffmpeg'
r = subprocess.run([FF, '-hide_banner', '-i', raw, '-af', 'loudnorm=I=-14:TP=-1:LRA=9:print_format=json', '-f', 'null', '-'], capture_output=True, text=True)
m = json.loads(re.findall(r'\{[^{}]*\}', r.stderr)[-1])
af = f"loudnorm=I=-14:TP=-1:LRA=9:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true"
subprocess.run([FF, '-hide_banner', '-loglevel', 'error', '-y', '-i', raw, '-af', af, '-ar', str(SR), outp], check=True)
r = subprocess.run([FF, '-hide_banner', '-i', outp, '-af', 'loudnorm=print_format=json', '-f', 'null', '-'], capture_output=True, text=True)
m2 = json.loads(re.findall(r'\{[^{}]*\}', r.stderr)[-1])
print('输出', outp, '响度', m2['input_i'], 'LUFS  峰值', m2['input_tp'], '  LRA', m2['input_lra'])
