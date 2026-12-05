# 人列计算机 v2 原创配乐：numpy 合成（弦乐铺底、低音弦乐断奏、太鼓、古筝拨弦、铜管、人声“啊”），不用任何素材，无版权问题。
# 段落按画面事件写，时间点全部从 ../人列计算机_v2_数据.js 读，和页面、音效同源。D 小调 / D 大调。
# 用法：uv run -q --with numpy --with scipy python make_music_v2.py → 人列计算机配乐_v2.wav（峰值归一，响度由 make_audio_v2.py 混音时统一处理）
import json, math, os
import numpy as np
from scipy.signal import butter, sosfilt, lfilter
from scipy.io import wavfile

HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, '..', '人列计算机_v2_数据.js'), encoding='utf-8').read()
JT = json.loads(src[src.index('{'):src.rindex('}') + 1])
SR = 48000
DUR = JT['DUR']
N = int(DUR * SR)
t = np.arange(N) / SR
rng = np.random.default_rng(1105)
L = np.zeros(N); Rc = np.zeros(N)


def sstep(a, b, x):
    u = np.clip((x - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


def lp(x, f, o=2): return sosfilt(butter(o, f, btype='low', fs=SR, output='sos'), x)
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], btype='band', fs=SR, output='sos'), x)
def hz(n): return 440 * 2 ** ((n - 69) / 12)            # MIDI 音高 → 频率


def add(sig, i0, pan=0.0, g=1.0):
    i0 = int(i0);
    if i0 >= N: return
    if i0 < 0: sig = sig[-i0:]; i0 = 0
    n = min(len(sig), N - i0); a = (pan + 1) * math.pi / 4
    L[i0:i0 + n] += sig[:n] * g * math.cos(a); Rc[i0:i0 + n] += sig[:n] * g * math.sin(a)


def saw(f, n, ph=0.0):
    x = (np.arange(n) / SR * f + ph) % 1.0
    return 2 * x - 1


def adsr(n, a, r, sus=1.0):
    e = np.ones(n) * sus; na, nr = int(a * SR), int(r * SR)
    e[:na] = np.linspace(0, sus, na) if na else e[:na]
    if nr: e[-nr:] *= np.linspace(1, 0, nr)
    return e


def strings(notes, t0, t1, a=0.8, r=0.8, cut=1800, g=1.0, pan=0.0):   # 弦乐组：每个音三根略走音的锯齿，带颤音
    n = int((t1 - t0) * SR); tt = np.arange(n) / SR; out = np.zeros(n)
    for m in notes:
        f = hz(m)
        for d in (-0.08, 0.0, 0.07):
            vib = 1 + 0.004 * np.sin(2 * np.pi * (5.2 + d * 10) * tt + rng.random() * 6)
            ph = np.cumsum(f * (1 + d / 100 * 12) * vib) / SR
            out += 2 * (ph % 1) - 1
    out = lp(out, cut, 2) * adsr(n, a, r) / (len(notes) * 3) ** 0.6
    add(out, t0 * SR, pan, g)


def choir(notes, t0, t1, a=1.2, r=1.2, g=1.0):                     # 人声“啊”：锯齿过两个共振峰
    n = int((t1 - t0) * SR); tt = np.arange(n) / SR; out = np.zeros(n)
    for m in notes:
        for d in (-0.1, 0.1):
            ph = np.cumsum(hz(m) * (1 + d / 100 * 6) * (1 + 0.005 * np.sin(2 * np.pi * 4.8 * tt + rng.random() * 6))) / SR
            out += 2 * (ph % 1) - 1
    out = bp(out, 550, 900) + 0.6 * bp(out, 1000, 1400) + 0.15 * bp(out, 2400, 3000)
    out *= adsr(n, a, r) / (len(notes) * 2) ** 0.6
    add(out, t0 * SR, -0.15, g * 0.8); add(out, t0 * SR + 400, 0.15, g * 0.8)


def brass(notes, t0, t1, a=0.35, r=0.6, g=1.0):                    # 铜管：滤波器随包络打开
    n = int((t1 - t0) * SR); out = np.zeros(n)
    for m in notes: out += saw(hz(m), n) + 0.5 * saw(hz(m) * 1.003, n, 0.3)
    env = adsr(n, a, r)
    lo = lp(out, 500); hi = lp(out, 2600)
    out = (lo * (1 - env) + hi * env) * env / len(notes) ** 0.6
    add(out, t0 * SR, 0, g)


def pluck(m, t0, g=1.0, pan=0.0, dur=2.2, bright=0.5):              # 古筝：Karplus-Strong 拨弦
    f = hz(m); D = int(SR / f); n = int(dur * SR)
    x = np.zeros(n); x[:D] = rng.uniform(-1, 1, D)
    x[:D] = lp(x[:D], 1500 + 6000 * bright, 1) if D > 12 else x[:D]
    a = 0.996
    y = lfilter([1], np.r_[1, np.zeros(D - 1), -a * 0.5, -a * 0.5], x)
    y *= np.exp(-np.arange(n) / SR / (dur * 0.45))
    bend = y + 0.3 * np.sin(2 * np.pi * f * 2 * np.arange(n) / SR) * np.exp(-np.arange(n) / SR / 0.08)   # 拨弦的“铮”
    add(bend / (np.max(np.abs(bend)) + 1e-9), t0 * SR, pan, g)


def taiko(t0, g=1.0, f0=62, f1=44, dec=0.7, pan=0.0):              # 太鼓：音高下滑的低音 + 皮面的噪声
    n = int((dec * 4) * SR); tt = np.arange(n) / SR
    body = np.sin(2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-tt / 0.06)) / SR) * np.exp(-tt / dec)
    skin = lp(rng.standard_normal(n), 900) * np.exp(-tt / 0.05) * 0.6
    add(body + skin, t0 * SR, pan, g)


def ostinato(t0, t1, bpm0, bpm1, notes, g=1.0, cut=1400, accent=4):  # 低音弦乐断奏（八分音符），速度可以渐快
    tt = t0; k = 0
    while tt < t1:
        bpm = bpm0 + (bpm1 - bpm0) * (tt - t0) / max(t1 - t0, 1e-6); step = 60 / bpm / 2
        m = notes[k % len(notes)]; n = int(min(step * 0.9, 0.3) * SR)
        s = (saw(hz(m), n) + saw(hz(m) * 1.004, n, 0.5) + 0.5 * saw(hz(m + 12), n)) * np.exp(-np.arange(n) / SR / 0.11)
        add(lp(s, cut) * (1.25 if k % accent == 0 else 0.85), tt * SR, 0, g * 0.5)
        tt += step; k += 1


FIRE, D0, D1 = JT['FIRE'], JT['DIVE0'], JT['DIVE1']
P0, P1, RUN0, TL0, TL1, DONE, RISE0 = JT['PULL0'], JT['PULL1'], JT['RUN0'], JT['TL0'], JT['TL1'], JT['DONE'], JT['RISE0']
SIL0, SIL1, CUT, LIFT0, AIR0, AIR1 = JT['SIL0'], JT['SIL1'], JT['CUT_F'], JT['LIFT0'], JT['AIR0'], JT['AIR1']
UP0, E1, E2, E3 = JT['UP0'], JT['TXT_END1'], JT['TXT_END2'], JT['TXT_END3']
D2, A2, D3, F3, A3, C4, D4, E4, F4, G4, A4, C5, D5 = 38, 45, 50, 53, 57, 60, 62, 64, 65, 67, 69, 72, 74

# 一、号令（0–3.5）：太鼓 + 铜管强奏，弦乐 D 小调铺开，低音断奏推进
taiko(FIRE, 1.0, 70, 42, 0.9)
brass([D3, A3, D4], FIRE, FIRE + 1.6, 0.03, 0.9, 0.55)
strings([D2, A2, D3, F3, A3], 0.0, D1 - 0.2, 0.25, 1.2, 1500, 0.6)
ostinato(FIRE + 0.6, D0 + 0.9, 104, 112, [D2, D2, A2, D2, F3 - 12, D2, A2, C4 - 24], 0.9)
for k, tb in enumerate([FIRE + 0.6 + 1.15 * i for i in range(3)]): taiko(tb, 0.45 + 0.1 * k, 60, 45, 0.5)

# 二、俯冲 → 与门（3.5–9）：落地后只剩弦乐长音和古筝，每次举旗拨一下
strings([D3, A3], D1 - 0.4, P0 + 0.6, 0.6, 0.6, 1100, 0.35)
DEMO = [[1, 1], [0, 1], [1, 0]]
for k, T in enumerate(JT['RAISE']):
    pluck(A3 if DEMO[k][0] else E4, T, 0.32, -0.4); pluck(A3 if DEMO[k][1] else E4, T + 0.015, 0.32, 0.4)
    out = DEMO[k][0] & DEMO[k][1]
    pluck(D3 if out else A4, T + JT['OUT_DELAY'], 0.42, 0, 2.6, 0.7)
pluck(D4, 8.65, 0.25, -0.2); pluck(F4, 8.85, 0.22, 0.1); pluck(A4, 9.05, 0.22, 0.3)

# 三、计算（9.35–16.15）：断奏回来、越来越快，和声 Dm → B♭ → C → A，太鼓落在强拍，计算完成时一刀切断
taiko(RUN0, 0.8, 66, 42, 0.8)
ostinato(RUN0, DONE, 112, 168, [D2, D3, A2, D3, F3 - 12, D3, A2, D3], 0.85, 1700)
prog = [([D2, D3, F3, A3], RUN0, 11.2), ([34, 46, 50, 53], 11.2, 12.9), ([36, 48, 52, 55], 12.9, 14.5), ([33, 45, 49, 52], 14.5, DONE)]
for notes, a, b in prog: strings(notes, a, b + 0.15, 0.35, 0.15, 1300 + 400 * (a - RUN0) / 6, 0.5)
tb = RUN0 + 1.2
while tb < DONE - 0.2:
    taiko(tb, 0.38, 58, 44, 0.4); tb += 1.2 - 0.55 * (tb - RUN0) / (DONE - RUN0)
pluck(A4, DONE, 0.35, 0, 2.4, 0.8); pluck(D5, DONE + 0.01, 0.3, 0.2, 2.4, 0.8)

# 四、日出（16.9–20.9）：D 大调全奏升起，人声、铜管
strings([D2, A2, D3, 54, A3, D4, 66], RISE0 - 0.3, SIL0, 1.4, 0.25, 2200, 0.75)
brass([D3, 54, A3], RISE0 + 0.8, SIL0, 1.0, 0.25, 0.4)
choir([D4, 66, A4], RISE0 + 0.5, SIL0, 1.4, 0.25, 0.5)
taiko(RISE0, 0.6, 62, 44, 0.9)
for k in range(5): taiko(JT['CHEER0'] + 0.62 * k, 0.3, 58, 44, 0.45)
pluck(A4, RISE0 + 0.2, 0.28, -0.3); pluck(D5, RISE0 + 0.5, 0.28, 0.3); pluck(66 + 12, RISE0 + 0.8, 0.25, 0)

# 五、三颗太阳（21.12–24.8）：静音后低音不协和 + 高音弦乐颤音，像心跳的低鼓越来越慢
strings([D2, 39], SIL1, CUT, 0.08, 0.1, 700, 0.6)
trem = np.zeros(int((CUT - SIL1) * SR)); tt = np.arange(len(trem)) / SR
for m in (86, 87): trem += saw(hz(m), len(trem)) * (0.6 + 0.4 * np.sin(2 * np.pi * 11 * tt))
add(lp(trem, 5000) * adsr(len(trem), 1.2, 0.1) * 0.12, SIL1 * SR, 0.2, 1.0)
hb = SIL1 + 0.9
for k in range(4): taiko(hb, 0.4, 50, 40, 0.5); taiko(hb + 0.22, 0.25, 50, 40, 0.4); hb += 0.85 + 0.12 * k

# 六、三日连珠（24.8–30.6）：太鼓越来越密，断奏加速，弦乐半音一路往上爬，铜管顶上去
taiko(CUT, 1.0, 72, 40, 1.0)
ostinato(CUT + 0.3, AIR0, 120, 176, [D2, D2, 39, D2, A2, D2, 44, D2], 0.9, 1600)
for k, (m, a) in enumerate([(50, CUT), (51, 26.2), (52, 27.2), (53, 28.0), (54, 28.7), (55, 29.4)]):
    strings([m, m + 7, m + 12], a, (CUT if k == 0 else a) + (1.4 if k == 0 else 0.8) + 0.2, 0.2, 0.15, 1800, 0.45)
brass([D3, A3, D4], 28.0, AIR0 + 0.4, 1.6, 0.6, 0.55)
tb = CUT + 0.8
while tb < AIR0:
    taiko(tb, 0.5, 60, 42, 0.4, 0.3 * math.sin(tb * 7)); tb += max(0.16, 0.7 - 0.12 * (tb - CUT))

# 七、真空（30.6–35.4）：乐队被抽走，只剩一缕高音人声
choir([A4 + 12], AIR0 + 0.4, UP0 + 0.8, 1.5, 1.0, 0.18)

# 八、结尾（35.4–42）：人声 + 弦乐的挽歌，Dm → B♭ → Gm → Dm（空五度收尾）
choir([D3, A3, D4], UP0, 37.9, 1.6, 0.4, 0.55); strings([D2, A2, D3], UP0, 37.9, 1.8, 0.4, 1200, 0.5)
choir([46, 53, 58], 37.7, 39.5, 0.4, 0.4, 0.55); strings([34, 46, 53], 37.7, 39.5, 0.4, 0.4, 1200, 0.5)
choir([43, 50, 55], 39.3, 40.4, 0.4, 0.4, 0.5); strings([31, 43, 50], 39.3, 40.4, 0.4, 0.4, 1200, 0.45)
choir([D3, A3, D4], 40.2, DUR, 0.5, 1.6, 0.55); strings([D2, A2, D3, A3], 40.2, DUR, 0.5, 1.6, 1100, 0.5)
taiko(E1, 0.55, 56, 40, 1.0); taiko(E2, 0.65, 56, 40, 1.0)
pluck(D4, E3, 0.3, -0.2, 3.0); pluck(A4, E3 + 0.25, 0.26, 0.2, 3.0); pluck(D5, E3 + 0.5, 0.24, 0, 3.0)

mix = np.stack([L, Rc], 1)
mix = sosfilt(butter(1, 30, btype='high', fs=SR, output='sos'), mix, axis=0)
mix /= np.max(np.abs(mix)) + 1e-9
wavfile.write(os.path.join(HERE, '人列计算机配乐_v2.wav'), SR, (mix * 0.95 * 32767).astype(np.int16))
print('配乐', os.path.join(HERE, '人列计算机配乐_v2.wav'), f'{DUR} 秒')
