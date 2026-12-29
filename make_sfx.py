"""Make our own copyright-free SFX (synthesised, so they're ours) into assets/sfx/. 48 kHz mono WAV, peak -3 dBFS.

The set copies the *kinds* of sounds in @harrisonniap's "Steal my favorite SFX" (2026-12-09, 647K views):
metallic riser, camera click, ding, mouse click, charge chime, keyboard typing, gear ratchet, camera shutter,
punch-stop riser, cinematic impact. When to use each: Knowledge/sfx-library.md.

  C:/Users/swari/OpenMontage/.venv/Scripts/python.exe tools/make_sfx.py            all
  ... tools/make_sfx.py cinematic_impact gear                                         only these
  ... --seed 3                                                                        another variation
"""
import argparse, wave
from pathlib import Path

import numpy as np

SR = 48000
OUT = Path(__file__).resolve().parent.parent / "assets" / "sfx"
rng = np.random.default_rng(7)


def t(d):
    return np.arange(int(SR * d)) / SR


def env(n, a=0.002, r=0.1, shape=4.0):
    """attack then exponential decay, n samples"""
    x = np.arange(n) / SR
    att = np.clip(x / max(a, 1e-4), 0, 1)
    return att * np.exp(-shape * np.maximum(x - a, 0) / max(r, 1e-4))


def noise(n):
    return rng.standard_normal(n)


def hp(x, k=0.95):
    """one-pole high-pass"""
    y = np.zeros_like(x); p = 0.0; px = 0.0
    for i, v in enumerate(x):
        p = k * (p + v - px); px = v; y[i] = p
    return y


def lp(x, k=0.2):
    """one-pole low-pass (k = 0..1, higher = brighter)"""
    y = np.zeros_like(x); p = 0.0
    for i, v in enumerate(x):
        p += k * (v - p); y[i] = p
    return y


def bandnoise(n, f, q=30.0):
    """noise through a resonator at f Hz (2-pole)"""
    x = noise(n); y = np.zeros(n)
    r = 1 - np.pi * f / SR / q * 2
    c = 2 * r * np.cos(2 * np.pi * f / SR)
    y1 = y2 = 0.0
    for i in range(n):
        y0 = x[i] + c * y1 - r * r * y2
        y[i] = y0; y2, y1 = y1, y0
    return y / (np.max(np.abs(y)) + 1e-9)


def place(dst, src, at):
    i = int(at * SR); j = min(len(dst), i + len(src))
    dst[i:j] += src[: j - i]
    return dst


def reverb(x, tail=0.8, mix=0.25):
    """cheap feedback-comb reverb"""
    out = x.copy()
    for d, g in ((0.0297, 0.72), (0.0371, 0.70), (0.0411, 0.68), (0.0437, 0.66)):
        k = int(d * SR); y = np.concatenate([x, np.zeros(int(tail * SR))])
        for i in range(k, len(y)):
            y[i] += g * y[i - k]
        out = np.concatenate([out, np.zeros(len(y) - len(out))]) + mix / 4 * y / (np.max(np.abs(y)) + 1e-9)
    return out


# ---------------------------------------------------------------- the sounds
def metallic_riser():
    d = 2.6; x = t(d); u = x / d
    f0 = 180 * 2 ** (u * 2.2)                                  # pitch climbs ~2 octaves
    ph = 2 * np.pi * np.cumsum(f0) / SR
    s = sum(np.sin(ph * m) / (1 + i) for i, m in enumerate((1, 2.76, 5.40, 8.93)))   # inharmonic = metal
    s += 0.5 * hp(noise(len(x)), 0.98) * u ** 2
    return s * u ** 2.2 * (1 - np.clip((u - 0.985) / 0.015, 0, 1))


def camera_click():
    n = int(0.12 * SR); y = np.zeros(n)
    for at, g in ((0.0, 1.0), (0.045, 0.7)):                  # shutter open + close
        m = int(0.012 * SR)
        place(y, hp(noise(m), 0.9) * env(m, 0.0005, 0.004) * g + 0.5 * bandnoise(m, 3200, 8) * env(m, 0.0005, 0.006) * g, at)
    return y


def ding():
    x = t(1.6)
    s = sum(a * np.sin(2 * np.pi * f * x) * np.exp(-x * dcy) for f, a, dcy in
            ((1568, 1.0, 2.2), (3136, 0.35, 3.5), (4704, 0.12, 5), (2350, 0.18, 4)))
    return s * np.clip(x / 0.002, 0, 1)


def mouse_click():
    n = int(0.05 * SR); y = np.zeros(n)
    for at, g, f in ((0.0, 1.0, 2400), (0.018, 0.55, 1900)):  # press + release
        m = int(0.008 * SR)
        place(y, (0.6 * hp(noise(m), 0.85) + bandnoise(m, f, 6)) * env(m, 0.0003, 0.002) * g, at)
    return y


def charge_chime():
    """our own 'plugged in' blip (not Apple's sound): a quick soft two-note rise"""
    y = np.zeros(int(0.55 * SR))
    for at, f in ((0.0, 1046.5), (0.09, 1568.0)):
        x = t(0.42)
        tone = (np.sin(2 * np.pi * f * x) + 0.25 * np.sin(4 * np.pi * f * x)) * env(len(x), 0.004, 0.12, 3)
        place(y, tone, at)
    return y


def mac_typing():
    d = 1.8; y = np.zeros(int(d * SR)); at = 0.02
    while at < d - 0.06:
        m = int(0.025 * SR); f = rng.uniform(1500, 3200)
        k = (0.7 * hp(noise(m), 0.8) + bandnoise(m, f, 5)) * env(m, 0.0004, 0.004)
        k += 0.3 * bandnoise(m, rng.uniform(300, 500), 4) * env(m, 0.001, 0.008)     # the key bottoming out
        place(y, k * rng.uniform(0.5, 1.0), at)
        at += rng.uniform(0.06, 0.16) if rng.random() > 0.12 else rng.uniform(0.22, 0.32)
    return y


def gear():
    d = 1.1; y = np.zeros(int(d * SR)); at = 0.0; gap = 0.085
    while at < d - 0.05:
        m = int(0.03 * SR)
        tick = (bandnoise(m, 4200, 12) + 0.6 * bandnoise(m, 2100, 20)) * env(m, 0.0004, 0.006)
        place(y, tick, at)
        at += gap; gap *= 0.97
    return reverb(y, 0.3, 0.15)


def camera_shutter():
    y = np.zeros(int(0.3 * SR))
    m = int(0.015 * SR)
    place(y, (hp(noise(m), 0.9) + bandnoise(m, 2800, 8)) * env(m, 0.0004, 0.004), 0.0)
    w = int(0.11 * SR)                                          # motor whir
    whir = bandnoise(w, 900, 3) * np.sin(np.linspace(0, np.pi, w)) * 0.35
    place(y, whir, 0.02)
    place(y, (hp(noise(m), 0.9) + bandnoise(m, 2300, 8)) * env(m, 0.0004, 0.005) * 0.8, 0.14)
    return y


def punch_stop_riser():
    d = 1.5; x = t(d); u = x / d
    sweep = noise(len(x))
    out = np.zeros_like(sweep); p = 0.0
    k = 0.02 + 0.6 * u ** 2                                     # low-pass opening up = rising
    for i, v in enumerate(sweep):
        p += k[i] * (v - p); out[i] = p
    tone = np.sin(2 * np.pi * np.cumsum(220 * 2 ** (u * 2)) / SR) * 0.4
    r = (out * 2.5 + tone) * u ** 2
    y = np.concatenate([r, np.zeros(int(0.5 * SR))])
    hit = t(0.45)                                               # stops dead on a punch
    punch = np.sin(2 * np.pi * np.cumsum(110 * np.exp(-hit * 18) + 45) / SR) * np.exp(-hit * 9)
    punch += 0.5 * hp(noise(len(hit)), 0.7) * np.exp(-hit * 60)
    return place(y, punch * 1.4, d)


def cinematic_impact():
    x = t(3.0)
    sub = np.sin(2 * np.pi * np.cumsum(65 * np.exp(-x * 1.6) + 32) / SR) * np.exp(-x * 1.3)
    crack = lp(noise(len(x)), 0.35) * np.exp(-x * 25)
    metal = sum(np.sin(2 * np.pi * f * x) * np.exp(-x * 2.5) for f in (196, 541, 1061)) * 0.12
    s = 1.3 * sub + 0.9 * crack + metal
    return reverb(s, 1.2, 0.35)


SOUNDS = {f.__name__: f for f in (metallic_riser, camera_click, ding, mouse_click, charge_chime, mac_typing,
                                  gear, camera_shutter, punch_stop_riser, cinematic_impact)}


def save(name, y):
    y = y - np.mean(y)
    fade = min(len(y) // 4, int(0.01 * SR))
    y[-fade:] *= np.linspace(1, 0, fade)
    y = y / (np.max(np.abs(y)) + 1e-9) * 10 ** (-3 / 20)
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / f"{name}.wav"
    with wave.open(str(p), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((y * 32767).astype(np.int16).tobytes())
    return p, len(y) / SR


def main():
    global rng
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="*", help=", ".join(SOUNDS))
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--keep-ding", action="store_true", help="don't overwrite an existing ding.wav")
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    for n in a.names or SOUNDS:
        if n == "ding" and a.keep_ding and (OUT / "ding.wav").exists():
            continue
        p, d = save(n, SOUNDS[n]())
        print(f"{p.name:24s} {d:4.2f} s")


if __name__ == "__main__":
    main()
