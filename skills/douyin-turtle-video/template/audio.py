"""混音：配音（按 timeline 摆放）+ 代码合成的轻快底乐 + 转场音效 → mix.wav"""
import json, os, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 44100
tl = json.load(open(os.path.join(HERE, "timeline.json"), encoding="utf-8"))
N = int(tl["total"] * SR)


def read_wav(p):
    with wave.open(p) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    return a


def env(n, attack=0.005, decay=0.4):
    t = np.arange(n) / SR
    return np.minimum(t / attack, 1) * np.exp(-t / decay)


def note(freq, dur, vol, decay=0.35):
    """木琴/马林巴感的拨弦音：基频 + 弱泛音，指数衰减"""
    n = int(dur * SR); t = np.arange(n) / SR
    w = np.sin(2 * np.pi * freq * t) + 0.25 * np.sin(2 * np.pi * freq * 4 * t) * np.exp(-t / 0.05)
    return w * env(n, decay=decay) * vol


def add(buf, sig, at):
    i = int(at * SR)
    if i >= len(buf): return
    sig = sig[: len(buf) - i]
    buf[i:i + len(sig)] += sig


voice = np.zeros(N, np.float32)
for s in tl["segments"]:
    add(voice, read_wav(s["wav"]) * 1.0, s["voiceStart"])

# ---------- 底乐：C 大调 I-V-vi-IV，108 BPM，八分音符琶音 + 低音 ----------
bgm = np.zeros(N, np.float32)
bpm = 108; beat = 60 / bpm; eighth = beat / 2
f = lambda m: 440 * 2 ** ((m - 69) / 12)
chords = [[60, 64, 67, 72], [55, 59, 62, 67], [57, 60, 64, 69], [53, 57, 60, 65]]  # C G Am F
pattern = [0, 1, 2, 3, 2, 1, 2, 3]
t = 0.0; bar = 0
while t < tl["total"]:
    ch = chords[bar % 4]
    add(bgm, note(f(ch[0] - 24), beat * 4, 0.22, decay=0.9), t)          # 低音
    for k, idx in enumerate(pattern):
        add(bgm, note(f(ch[idx] + 12), eighth * 2, 0.07 + (0.03 if k % 2 == 0 else 0)), t + k * eighth)
    t += beat * 4; bar += 1
# 开头淡入、结尾淡出
fade_in = np.minimum(np.arange(N) / (1.0 * SR), 1)
fade_out = np.clip((tl["total"] - np.arange(N) / SR) / 2.0, 0, 1)
bgm *= fade_in * fade_out


# ---------- 音效 ----------
def pop():
    n = int(0.14 * SR); t = np.arange(n) / SR
    fr = 500 + 900 * (t / t[-1])
    return np.sin(2 * np.pi * np.cumsum(fr) / SR) * env(n, 0.002, 0.05) * 0.35


def ding():
    return (note(1568, 0.6, 0.18, 0.25) + note(2093, 0.6, 0.12, 0.2))


def whoosh():
    n = int(0.35 * SR); rng = np.random.default_rng(1)
    noise = rng.standard_normal(n).astype(np.float32)
    # 简单低通 + 包络
    k = np.ones(30) / 30
    noise = np.convolve(noise, k, mode="same")
    shape = np.sin(np.linspace(0, np.pi, n)) ** 2
    return noise * shape * 0.5


sfx = np.zeros(N, np.float32)
for i, s in enumerate(tl["segments"]):
    if i > 0: add(sfx, whoosh(), s["start"] - 0.3)   # 换标题
    add(sfx, pop(), s["start"] - 0.1)
seg = {s["id"]: s for s in tl["segments"]}
for ci in (1, 2, 4):                                    # 清单逐条出现
    add(sfx, ding(), seg["tips"]["captions"][ci]["start"] - 0.1)
add(sfx, ding(), seg["end"]["start"] + 0.3)

# ---------- 混音：人声说话时底乐自动压低（ducking） ----------
win = int(0.25 * SR)
level = np.convolve(np.abs(voice), np.ones(win) / win, mode="same")
duck = 1 - 0.55 * np.clip(level / 0.05, 0, 1)
mix = voice * 1.0 + bgm * duck + sfx
mix /= max(1.0, np.abs(mix).max() / 0.95)

out = os.path.join(HERE, "mix.wav")
with wave.open(out, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix * 32767).astype(np.int16).tobytes())
print("mix.wav", round(N / SR, 2), "s")
