# 水滴（Claude 版）v15 声音：同 v13，只把起步呼啸最响的时刻对准 v15 的切点 T_GO+0.45。
# v13 声音：在 v8 基础上只改第二幕——4.0–4.9 秒飞来一段减速的呼啸，掉头声移到停稳后（4.9 秒），
# 起步加一记低频重击和一段一路加速的呼啸（到 T_GO+0.5 切镜头时最响）。新加的声音用独立随机数，其余声音波形与 v8 相同。
# v8 声音（在 v5 基础上补齐穿透、掉头、逃离的对位）：全部合成，事件时间读自 水滴_Claude版_v8_cues.json（由 node ../水滴_Claude版_v8_数据.js 导出，和画面同一份数据，已换算成画面时间）。
# 用法：先 node 水滴_Claude版_v8_数据.js > audio/水滴_Claude版_v8_cues.json，再 uv run -q --with numpy --with scipy python audio/make_waterdrop_audio_claude_v15.py（v8 数据时间轴同 v5）
# v8 相对 v5：水滴头部触舰（6.95 秒）一记金属撞击、撕裂从触舰开始且更响、尾部离舰（7.70 秒）一声破口；
# 掉头时一声柔和的低滑音；逃离的引擎声对准逃离镜头开头。
# v5 相对 v3：开场就有低频铺底并一路收紧；起步前 0.2 秒真正静音；第一击拉长成慢放里的金属撕裂；
# 连锁爆炸改成一下一下、越来越密的独立重击（其余垫成低吼）；最后用 ffmpeg 两遍 loudnorm 归一到 -14 LUFS。
import json, os, subprocess, tempfile
import numpy as np
import scipy.signal as sg
from scipy.io import wavfile

HERE = os.path.dirname(os.path.abspath(__file__))
C = json.load(open(os.path.join(HERE, '水滴_Claude版_v8_cues.json')))
SR, DUR = 48000, C['DUR']
N = int(SR * DUR)
T = np.arange(N) / SR
rng = np.random.default_rng(20261022)
T_GO, T_PASS, T_END = C['T_GO'], C['T_PASS'], C['T_END']
S0, S1 = C['SLOW_HOLD']                       # 子弹时间区间（画面时间）
EV = C['events']
FIRST = next(e for e in EV if e['first'])
T_CUT = T_GO - 0.2                            # 起步前的静音从这里开始
T_CONTACT, T_OUT = C['T_CONTACT'], C['T_OUT']   # 水滴头部触到首舰舰体 / 尾部离开舰体（画面时间）
T_TURN = 4.9                                  # v13：停稳后才掉头（画面里的 T_ARR）
T_ARR, S4 = 4.0, T_GO + 0.45                   # 飞来镜头起点、起步镜头切走的时刻
rng2 = np.random.default_rng(20261023)         # v13 新加的声音用这个，不打乱 v8 原有声音的随机序列

# ---------- 工具（同二向箔声音脚本）----------
def sos(kind, f, order=4): return sg.butter(order, f, kind, fs=SR, output='sos')
def lp(x, f, o=4): return sg.sosfilt(sos('low', f, o), x)
def hp(x, f, o=2): return sg.sosfilt(sos('high', f, o), x)
def bp(x, lo, hi, o=2): return sg.sosfilt(sos('band', (lo, hi), o), x)
def env(pts): xs, ys = zip(*pts); return np.interp(T, xs, ys)
def noise(n=N): return rng.standard_normal(n)
def osc(freq): return np.sin(2 * np.pi * np.cumsum(freq) / SR)
def seg(sec): n = int(sec * SR); return n, np.arange(n) / SR
L, Rr = np.zeros(N), np.zeros(N)
def put(x, t0, gain=1.0, pan=0.0):
    i = int(round(t0 * SR)); n = min(len(x), N - i)
    if n <= 0: return
    L[i:i + n] += x[:n] * gain * np.sqrt(0.5 * (1 - pan)); Rr[i:i + n] += x[:n] * gain * np.sqrt(0.5 * (1 + pan))
def boom(sec, cut, decay):                    # 闷响：低通噪声 + 一记次声
    n, tt = seg(sec)
    return lp(noise(n), cut) * (1 - np.exp(-tt * 80)) * np.exp(-tt * decay) * 3 + np.sin(2 * np.pi * (48 - 18 * tt) * tt) * np.exp(-tt * decay * 0.8)

# 开场第一帧：一记重击 + 镜面的玻璃泛音（钩子）
put(boom(3.0, 120, 1.6), 0.0, 1.0)
n, tt = seg(3.0); put((np.sin(2 * np.pi * 2637 * tt) * 0.5 + np.sin(2 * np.pi * 3951 * tt) * 0.3) * np.exp(-tt * 0.9) * np.minimum(tt / 0.02, 1), 0.0, 0.12)
# 舰队的低频铺底：开场就在，一路推高；起步前 0.2 秒掐断；子弹时间后回来，余波里渐弱
hum = lp(noise(), 90) * 3 + 0.25 * osc(np.full(N, 41.0)) + 0.12 * osc(np.full(N, 61.5))
put(hum * env([(0, 0.35), (2.0, 0.5), (4.0, 0.6), (T_CUT - 0.02, 0.75), (T_CUT, 0.0), (S1, 0.0), (S1 + 0.5, 0.35), (T_PASS, 0.3), (T_END, 0.12), (DUR, 0)]), 0, 0.5)
# 镜面的金属嗡鸣：开场到推拉变焦，一层很细的高频拍音，让镜面“不对劲”
f0 = 1320 + 6 * np.sin(2 * np.pi * 0.7 * T)
put((osc(f0) + 0.6 * osc(f0 * 1.007)) * env([(0, 0), (0.3, 0.05), (4.0, 0.07), (T_CUT - 0.02, 0.1), (T_CUT, 0), (DUR, 0)]), 0, 0.5)
# 升降镜头掠过近处舰体：几声低沉的呼啸
for t0, p in [(2.1, -0.6), (2.6, -0.2), (3.2, 0.3)]:
    n, tt = seg(0.9); put(bp(noise(n), 80, 400) * np.sin(np.pi * tt / 0.9) ** 2 * 1.5, t0, 0.5, p)
# 掉头：一声柔和的低滑音（不刺耳），跟着它侧过身
n, tt = seg(1.1); f = np.interp(tt, [0, 1.1], [180, 120]); put((osc(f) * 0.6 + bp(noise(n), 150, 900) * 0.5) * np.sin(np.pi * tt / 1.1) ** 2, T_TURN, 0.22, 0.2)
# 推拉变焦：一路升高的张力音，到 T_CUT 戛然而止
f = np.interp(T, [4.0, T_CUT], [55, 240]); riser = (osc(f) + 0.5 * osc(f * 1.5) + 0.3 * bp(noise(), 200, 2000)) * env([(0, 0), (4.0, 0), (T_CUT - 0.1, 0.55), (T_CUT - 0.005, 0.6), (T_CUT, 0), (DUR, 0)])
put(riser, 0, 0.4)
# 起步：冷而干的一声抽打
n, tt = seg(0.6); put(hp(noise(n), 2500) * np.exp(-tt * 18) * 0.6 + np.sin(2 * np.pi * (60 - 25 * tt) * tt) * np.exp(-tt * 5) * 1.2, T_GO, 0.8)
# v13 飞来：一段从近到停的气流声，中心频率往下走、越来越轻，停稳时收住
n, tt = seg(0.95); fly = sum(sg.sosfilt(sos('band', (lo, hi), 2), rng2.standard_normal(n)) for lo, hi in [(300, 1200), (900, 3000)])
put(fly * np.minimum(tt / 0.05, 1) * (1 - tt / 0.95) ** 2 * 1.4, T_ARR, 0.5, 0.3)
# v13 起步加强：一记次声重击 + 一路加速、升高的呼啸，切镜头时最响，随后很快收掉
n, tt = seg(1.2); put((sg.sosfilt(sos('low', 110), rng2.standard_normal(n)) * 3 * (1 - np.exp(-tt * 120)) + np.sin(2 * np.pi * (52 - 20 * tt) * tt) * 1.6) * np.exp(-tt * 3.2), T_GO, 1.0)
n, tt = seg(0.75); ww = np.zeros(n)
for lo, hi in [(400, 1500), (1200, 4000), (3000, 8000)]: ww += sg.sosfilt(sos('band', (lo, hi), 2), rng2.standard_normal(n))
ramp = np.clip(tt / (S4 - T_GO), 0, 1) ** 2.2 * np.exp(-np.clip(tt - (S4 - T_GO), 0, None) * 18)
put(ww * ramp * 1.3, T_GO, 0.7, -0.2)
# 子弹时间：时间被拉长成一层很低的嗡声
put(lp(noise(), 70) * 4 * env([(0, 0), (S0 - 0.15, 0), (S0 + 0.1, 0.45), (T_CONTACT - 0.05, 0.45), (T_CONTACT + 0.05, 0.25), (S1 - 0.3, 0.3), (S1, 0), (DUR, 0)]), 0, 0.6)   # 触舰时让出位置给撞击和撕裂
# 头部触舰：一记短促沉重的金属撞击；尾部离舰：一声清脆的破口
n, tt = seg(1.4); clang = (sum(np.sin(2 * np.pi * f * tt) * np.exp(-tt * d) for f, d in [(196, 3), (311, 4), (523, 6), (877, 9)]) * 0.5 + bp(noise(n), 600, 4000) * np.exp(-tt * 30)) * np.minimum(tt / 0.003, 1)
put(clang, T_CONTACT, 0.7, -0.2)
n, tt = seg(0.5); put(bp(noise(n), 1200, 6000) * np.exp(-tt * 14) * np.minimum(tt / 0.002, 1), T_OUT, 1.1, 0.2)
# 第一艘被穿透：慢放里一声被拉长、往下沉的金属撕裂，持续到爆开
n, tt = seg(FIRST['t'] - T_CONTACT + 0.3)
tear = (bp(noise(n), 300, 1400) * (0.6 + 0.4 * np.sin(2 * np.pi * 7 * tt)) + 0.7 * osc(np.interp(tt, [0, tt[-1]], [180, 70])) + 0.4 * osc(np.interp(tt, [0, tt[-1]], [271, 104])))
tear *= np.minimum(tt / 0.04, 1) * np.interp(tt, [0, 0.4, tt[-1] - 0.3, tt[-1]], [1, 0.7, 0.9, 0])
u_out = T_OUT - T_CONTACT; tear *= np.interp(tt, [u_out - 0.03, u_out, u_out + 0.12, u_out + 0.3], [1, 0.25, 0.25, 1])   # 尾部离舰那一刻让出位置给破口声
put(tear, T_CONTACT, 0.8, -0.2)
# 其余击穿：正常速度下是一声短促的“嗒”
n, tt = seg(0.05); tick = bp(noise(n), 1800, 7000) * np.exp(-tt * 90)
for e in EV:
    if e['direct'] and not e['first']: put(tick * (0.6 + 0.4 * rng.random()), e['th'], 0.3, float(np.clip(e['x'], -0.9, 0.9)))
# 第一艘爆开：全片最响的一记
put(boom(4.0, 220, 0.9) * 2.2, FIRST['t'], 1.0, -0.3)
# 连锁：从爆炸里挑出一下一下的重击，间隔从 0.4 秒缩到 0.07 秒，越来越密；没挑中的垫成持续的低吼
booms = [boom(1.4, 140 + 200 * rng.random(), 3 + 3 * rng.random()) for _ in range(12)]
rest = [e for e in EV if not e['first']]
t_a, t_b = rest[0]['t'], T_PASS
last, k = -9.0, 0
for e in rest:
    gap = np.interp(e['t'], [t_a, t_b], [0.4, 0.07])
    pan = float(np.clip(e['x'], -0.9, 0.9))
    if e['t'] - last >= gap and e['t'] < T_PASS + 1.5:
        put(booms[k % 12], e['t'], 0.55 * (1.0 if e['t'] < T_PASS else 0.6), pan); last, k = e['t'], k + 1
    else:
        put(booms[k % 12], e['t'], 0.035, pan)
# 擦肩而过：一声从高到低的呼啸，从右扫到左
n, tt = seg(1.2); u = tt / 1.2
whoosh = np.zeros(n)
for lo, hi in [(3000, 8000), (1500, 4000), (600, 1800), (250, 800)]: whoosh += bp(noise(n), lo, hi)
kk = np.exp(-((tt - 0.6) / 0.12) ** 2)
put(whoosh * kk * 1.8 * (1 - u * 0.5), T_PASS - 0.6, 0.7, 0.6); put(whoosh * kk * 1.8 * u, T_PASS - 0.6, 0.7, -0.6)
# 两艘逃离：远处一声细长的引擎嘶鸣
n, tt = seg(1.6); put(bp(noise(n), 900, 2600) * np.sin(np.pi * tt / 1.6) ** 2 * 0.5, C['T_FLEESHOT'], 0.4, -0.5)
# 结尾字出现：一声很长的低音落下
n, tt = seg(DUR - T_END); put((np.sin(2 * np.pi * 55 * tt) + 0.4 * np.sin(2 * np.pi * 82.4 * tt)) * np.minimum(tt / 0.3, 1) * np.exp(-tt * 0.9) * 0.4, T_END, 1.0)

# 简单的空间感：短混响；静音段连混响尾巴也压掉
ir_n = int(1.8 * SR); ir = noise(ir_n) * np.exp(-np.arange(ir_n) / SR * 3.0) * 0.012
L2, R2 = L + sg.fftconvolve(L, ir)[:N], Rr + sg.fftconvolve(Rr, ir[::-1])[:N]
mix = np.stack([L2, R2], 1)
mix *= env([(0, 1), (T_CUT - 0.01, 1), (T_CUT + 0.02, 0.02), (T_GO - 0.005, 0.02), (T_GO, 1), (DUR, 1)])[:, None]
mix = np.tanh(mix / (np.max(np.abs(mix)) + 1e-9) * 1.8) * 0.89
mix *= np.minimum(1, (DUR - T) / 0.4)[:, None]

# 响度：两遍 loudnorm 归一到 -14 LUFS、峰值 -1 dBTP，同时把前后音量差收窄
out = os.path.join(HERE, '水滴_Claude版音效_v15.wav')
with tempfile.TemporaryDirectory() as d:
    raw = os.path.join(d, 'raw.wav'); wavfile.write(raw, SR, (mix * 32767).astype(np.int16))
    af = 'loudnorm=I=-14:TP=-1:LRA=9'
    st = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', raw, '-af', af + ':print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
    m = json.loads(st[st.rindex('{'):st.rindex('}') + 1])
    af2 = f"{af}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true"
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-af', af2, '-ar', str(SR), '-c:a', 'pcm_s16le', out], check=True)
print('ok', DUR, 'first', FIRST['th'], FIRST['t'], 'pass', T_PASS, 'chain hits', k)
