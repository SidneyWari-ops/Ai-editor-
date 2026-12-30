"""Premium word-synced captions + hook titles for 1080x1920 vertical clips (clipper-account look).

Renders a TRANSPARENT caption track (ProRes 4444 .mov with alpha, or a PNG sequence) from a words JSON, and burns it
(or any number of overlay tracks) onto a video.

Look (all procedural, Pillow + numpy, supersampled 2x then downscaled for clean edges):
  heavy display font (Segoe UI Black by default), UPPERCASE, tight tracking
  vertical gradient fill (bright top -> slightly warmer/darker bottom) + subtle film grain inside the glyphs
  thin inner highlight on the top edges (bevel feel) + faint inner shade on the bottom edges
  thick near-black outline (11 px at 92 px type, round joins), soft offset drop shadow, faint dark outer glow
  active word: electric yellow #FFE100 + 1.0 -> 1.15 -> 1.0 pop (120 ms, ease-out-back) + faint yellow glow
  emphasis words (--emph): bigger, red #FF3B30, slight alternating tilt
  each page (2-3 words) enters with an 80 ms scale-up from 0.85 + fade

Words JSON: [{"w": "word", "s": sec, "e": sec}, ...]; entries with "lang" != "en" (e.g. {"lang": "zh"}) are skipped.

USAGE
  # captions for a window of the source (word time + offset = track time)
  python premium_captions.py render words_C.json -o caps.mov --offset -160 --dur 6
  # captions for a cut edit: a map of source spans that were concatenated (optional speed per span)
  python premium_captions.py render words_C.json -o caps.mov --map "[[144.31,150.2],[152.0,160.5,1.1]]"
       (--map also accepts a path to a JSON file with the same list)
  options: --y 1180 (caption centre; 960 = the seam of a stacked layout)  --size 92  --max-w 940
           --emph "CRAZY,BACKFLIP,PUSH-UPS,ROBOT"  --accent "#FFE100"  --max-words 3  --gap 0.35
           --hook "ROBOT COPIES|SPEED'S EVERY MOVE" --hook-accent ROBOT --hook-dur 2.6   (adds a hook title to the track)
           --png-dir DIR (PNG sequence instead of .mov)  --keep-zh  --fps 30  --w 1080 --h 1920
  # hook title alone (own transparent track)
  python premium_captions.py hook "ROBOT COPIES|SPEED'S EVERY MOVE" --accent ROBOT --dur 2.6 -o hook.mov
  # burn one or more overlay tracks onto a video (audio copied)
  python premium_captions.py burn video.mp4 caps.mov [hook.mov ...] -o final.mp4
  # print the ffmpeg overlay command for a PNG sequence
  python premium_captions.py burn video.mp4 DIR/%05d.png -o final.mp4 --print

Safe zone (TikTok): nothing below y = H-320, nothing right of x = W-140. Wide pages shift left to stay clear of the
button column rather than overlap it; the hard max width is min(--max-w, safe box width = 890 px).
"""
import argparse, json, math, os, re, subprocess, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT_CANDIDATES = [
    # Windows
    "C:/Windows/Fonts/seguibl.ttf",   # Segoe UI Black: heaviest clean geometric-ish sans on Windows
    "C:/Windows/Fonts/ariblk.ttf",
    "C:/Windows/Fonts/impact.ttf",
    # macOS
    "/System/Library/Fonts/Supplemental/Impact.ttf",
    "/System/Library/Fonts/Supplemental/Arial Black.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    # Linux
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
]
S = 2                                  # supersample factor
W_DEF, H_DEF, FPS_DEF = 1080, 1920, 30
SAFE_BOTTOM, SAFE_RIGHT, SAFE_LEFT, SAFE_TOP = 320, 140, 50, 160

WHITE = ((255, 255, 255), (238, 232, 220))       # top, bottom (warm off-white)
YELLOW = ((255, 240, 92), (255, 196, 0))          # #FFE100 centred
RED = ((255, 104, 92), (214, 30, 22))             # #FF3B30 centred
STROKE = (10, 10, 12)


def hexrgb(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def ramp_for(hexcol):
    """gradient top/bottom around a base colour: lighter, slightly warmer on top; deeper at the bottom"""
    r, g, b = hexrgb(hexcol)
    top = tuple(min(255, int(c + (255 - c) * 0.35)) for c in (r, g, b))
    bot = (int(r * 0.92), int(g * 0.80), int(b * 0.70))
    return top, bot


def find_font(path=None):
    for f in ([path] if path else []) + FONT_CANDIDATES:
        if f and os.path.exists(f):
            return f
    sys.exit("premium_captions: no heavy font found; pass --font")


# ----------------------------------------------------------------------------------------------- sprite rendering
def _blur(a, r):
    if r <= 0:
        return a
    im = Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(r))
    return np.asarray(im, np.float32) / 255.0


def _shift(a, dx, dy):
    out = np.zeros_like(a)
    h, w = a.shape
    xs, xd = (slice(0, w - dx), slice(dx, w)) if dx >= 0 else (slice(-dx, w), slice(0, w + dx))
    ys, yd = (slice(0, h - dy), slice(dy, h)) if dy >= 0 else (slice(-dy, h), slice(0, h + dy))
    out[yd, xd] = a[ys, xs]
    return out


def _over(dst_rgb, dst_a, src_rgb, src_a):
    """straight-alpha 'over'; src_rgb (h,w,3) or colour tuple, src_a (h,w)"""
    src_rgb = np.broadcast_to(np.asarray(src_rgb, np.float32), dst_rgb.shape)
    sa = src_a[..., None]
    da = dst_a[..., None]
    out_a = sa + da * (1 - sa)
    num = src_rgb * sa + dst_rgb * da * (1 - sa)
    out_rgb = np.where(out_a > 1e-6, num / np.maximum(out_a, 1e-6), 0)
    return out_rgb, out_a[..., 0]


class Sprite:
    """a word rendered at 2x, premultiplied (RGBa), centred on the cap-height centre of the word"""
    def __init__(self, im2, adv1):
        self.im2 = im2                   # PIL 'RGBa' at 2x
        self.adv = adv1                  # advance width at 1x (layout width, no padding)
        self._cache = {}

    def at(self, k):
        """PIL RGBA at scale k (1x units)"""
        key = round(k, 3)
        if key not in self._cache:
            w, h = self.im2.size
            nw, nh = max(1, round(w * k / S)), max(1, round(h * k / S))
            self._cache[key] = self.im2.resize((nw, nh), Image.LANCZOS).convert("RGBA")
            if len(self._cache) > 40:
                self._cache.pop(next(iter(self._cache)))
        return self._cache[key]


def render_word(text, font_path, size, ramp, outline=None, glow=None, rotate=0.0, grain=0.035, seed=0,
                track=-0.02, shadow=True):
    """returns Sprite. size/outline in 1x px. ramp = (top_rgb, bottom_rgb). glow = rgb tuple for a colour glow"""
    fs = int(size * S)
    font = ImageFont.truetype(font_path, fs)
    sw = int(round((outline if outline is not None else size * 0.12) * S))
    trk = track * fs
    # glyph x positions (kerned advance + tracking)
    xs = [font.getlength(text[:i]) + i * trk for i in range(len(text))]
    width = (font.getlength(text) + (len(text) - 1) * trk) if text else 0
    cap_top = font.getbbox("H", anchor="ls")[1]          # negative: cap height above baseline
    cap = -cap_top
    asc, desc = font.getmetrics()
    pad = sw + int(26 * S) + (int(size * 0.35 * S) if glow else 0)
    W2 = int(width + 2 * pad)
    H2 = int(asc + desc + 2 * pad)
    H2 += H2 % 2; W2 += W2 % 2
    base_y = H2 / 2 + cap / 2
    x0 = (W2 - width) / 2

    def mask(stroke):
        im = Image.new("L", (W2, H2), 0)
        d = ImageDraw.Draw(im)
        for ch, x in zip(text, xs):
            d.text((x0 + x, base_y), ch, font=font, fill=255, anchor="ls",
                   stroke_width=stroke, stroke_fill=255)
        return np.asarray(im, np.float32) / 255.0

    fill_m = mask(0)
    stroke_m = mask(sw) if sw > 0 else fill_m

    # fill: vertical gradient across the cap height (+ a little past the baseline)
    top_y, bot_y = base_y - cap * 1.02, base_y + cap * 0.05
    yy = np.clip((np.arange(H2, dtype=np.float32) - top_y) / max(1, bot_y - top_y), 0, 1)
    yy = yy ** 1.25                                           # keep the top bright longer
    t_rgb, b_rgb = np.asarray(ramp[0], np.float32), np.asarray(ramp[1], np.float32)
    grad = (t_rgb[None, :] * (1 - yy[:, None]) + b_rgb[None, :] * yy[:, None]) / 255.0
    fill_rgb = np.broadcast_to(grad[:, None, :], (H2, W2, 3)).copy()
    # film grain (monochrome, ~1.5 px at 1x)
    rng = np.random.default_rng(seed)
    n = rng.standard_normal((H2 // 2 + 1, W2 // 2 + 1)).astype(np.float32)
    n = np.asarray(Image.fromarray(n, "F").resize((W2, H2), Image.BILINEAR), np.float32)
    fill_rgb *= (1 + grain * n)[..., None]
    # bevel: thin bright line on top edges, soft shade on bottom edges (inside the glyph only)
    e = max(2, int(size * 0.035 * S))
    hl = np.clip(fill_m - _shift(fill_m, 0, e), 0, 1)
    hl = _blur(hl, 0.6 * S) * fill_m
    sh = np.clip(fill_m - _shift(fill_m, 0, -e * 2), 0, 1)
    sh = _blur(sh, 1.2 * S) * fill_m
    fill_rgb = fill_rgb * (1 - 0.20 * sh[..., None]) + 0.75 * hl[..., None] * (1 - fill_rgb)
    fill_rgb = np.clip(fill_rgb, 0, 1)

    rgb = np.zeros((H2, W2, 3), np.float32)
    a = np.zeros((H2, W2), np.float32)
    # faint dark outer glow (ambient separation from busy footage)
    rgb, a = _over(rgb, a, (0, 0, 0), _blur(stroke_m, 9 * S) * 0.40)
    if glow is not None:
        rgb, a = _over(rgb, a, np.asarray(glow, np.float32) / 255, _blur(stroke_m, size * 0.16 * S) * 0.45)
    if shadow:
        sdx, sdy = int(round(size * 0.035 * S)), int(round(size * 0.075 * S))
        rgb, a = _over(rgb, a, (0, 0, 0), _blur(_shift(stroke_m, sdx, sdy), 3.5 * S) * 0.70)
    rgb, a = _over(rgb, a, np.asarray(STROKE, np.float32) / 255, stroke_m)
    rgb, a = _over(rgb, a, fill_rgb, fill_m)

    arr = np.dstack([np.clip(rgb, 0, 1) * 255, np.clip(a, 0, 1) * 255]).astype(np.uint8)
    im = Image.fromarray(arr, "RGBA")
    if rotate:
        im = im.convert("RGBa").rotate(rotate, resample=Image.BICUBIC, expand=True)
    else:
        im = im.convert("RGBa")
    return Sprite(im, width / S)


# ----------------------------------------------------------------------------------------------- words -> pages
EMPH_DEFAULT = []


def norm(w):
    return re.sub(r"[^A-Z0-9']", "", w.upper())


def clean_display(w):
    w = w.strip().upper()
    w = re.sub(r"[.,;:\"]+$", "", w)          # keep ! and ? (they carry the energy)
    w = re.sub(r"^[\"'(]+", "", w)
    return w


def load_words(path, keep_zh=False):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    out = []
    for d in data:
        if d.get("lang", "en") != "en" and not keep_zh:
            continue
        if "w" not in d or not str(d["w"]).strip():
            continue
        out.append({"w": str(d["w"]), "s": float(d["s"]), "e": float(d["e"])})
    out.sort(key=lambda d: d["s"])
    return out


def apply_map(words, offset=0.0, spans=None):
    """source time -> track time. spans = [[src_s, src_e(, speed)], ...] concatenated in order"""
    if not spans:
        return [dict(d, s=d["s"] + offset, e=d["e"] + offset) for d in words]
    out, acc = [], 0.0
    for sp in spans:
        s0, s1 = float(sp[0]), float(sp[1]); spd = float(sp[2]) if len(sp) > 2 else 1.0
        for d in words:
            mid = (d["s"] + d["e"]) / 2
            if s0 <= d["s"] < s1 or (s0 <= mid < s1 and d["s"] < s0):
                ns = acc + (max(d["s"], s0) - s0) / spd
                ne = acc + (min(d["e"], s1) - s0) / spd
                out.append(dict(d, s=ns + offset, e=max(ne, ns + 0.08) + offset))
        acc += (s1 - s0) / spd
    return out


def paginate(words, max_words=3, gap=0.35, max_chars=17, emph=()):
    pages, cur = [], []
    for i, d in enumerate(words):
        if cur:
            prev = cur[-1]
            chars = sum(len(x["w"]) for x in cur) + len(d["w"]) + len(cur)
            brk = (d["s"] - prev["e"] > gap or len(cur) >= max_words or chars > max_chars
                   or re.search(r"[.!?]$", prev["w"].strip()) is not None
                   or norm(prev["w"]) in emph                         # a hype word closes its page
                   )
            if brk:
                pages.append(cur); cur = []
        cur.append(d)
    if cur:
        pages.append(cur)
    return pages


# ----------------------------------------------------------------------------------------------- easing
def ease_out_cubic(u):
    u = min(max(u, 0.0), 1.0); return 1 - (1 - u) ** 3


def ease_out_back(u, c=1.9):
    u = min(max(u, 0.0), 1.0); c3 = c + 1
    return 1 + c3 * (u - 1) ** 3 + c * (u - 1) ** 2


def pop_scale(u, amp=0.15):
    """1.0 -> 1+amp -> 1.0 over u in [0,1] (ease-out up, ease-out-back settle with a hair of undershoot)"""
    if u >= 1:
        return 1.0
    if u < 0.35:
        return 1 + amp * ease_out_cubic(u / 0.35)
    return 1 + amp - amp * ease_out_back((u - 0.35) / 0.65, 1.4)


# ----------------------------------------------------------------------------------------------- caption track
class CaptionTrack:
    def __init__(self, words, font, W=W_DEF, H=H_DEF, fps=FPS_DEF, y=1180, size=92, max_w=940, accent="#FFE100",
                 emph=(), emph_color="#FF3B30", max_words=3, gap=0.35, hold=0.45, outline=None):
        self.W, self.H, self.fps, self.font = W, H, fps, font
        self.size, self.y = size, y
        self.emph = {norm(e) for e in emph}
        self.acc_ramp = ramp_for(accent) if accent.upper() != "#FFE100" else YELLOW
        self.acc_rgb = hexrgb(accent)
        self.emph_ramp = ramp_for(emph_color) if emph_color.upper() != "#FF3B30" else RED
        self.emph_rgb = hexrgb(emph_color)
        self.outline = outline
        safe_w = (W - SAFE_RIGHT) - SAFE_LEFT
        self.max_w = min(max_w, safe_w)
        for d in words:
            d["disp"] = clean_display(d["w"])
        words = [d for d in words if d["disp"]]
        self.pages = paginate(words, max_words, gap, emph=self.emph)
        self.sprites = {}
        self._emph_n = 0
        # page timing (frames)
        self.timing = []
        for i, p in enumerate(self.pages):
            sf = round(p[0]["s"] * fps)
            nxt = round(self.pages[i + 1][0]["s"] * fps) if i + 1 < len(self.pages) else None
            ef = round((p[-1]["e"] + hold) * fps)
            ef = min(ef, nxt) if nxt is not None else ef
            ef = max(ef, sf + int(0.30 * fps)) if nxt is None or nxt - sf >= int(0.30 * fps) else nxt
            wf = [round(d["s"] * fps) for d in p]
            self.timing.append((sf, ef, wf))

    def sprite(self, d, state):
        key = (d["disp"], state, id(d) if state.startswith("emph") else None)
        if key in self.sprites:
            return self.sprites[key]
        is_emph = norm(d["disp"]) in self.emph
        size = self.size * (1.22 if is_emph else 1.0)
        outline = (self.outline or self.size * 0.12) * (1.1 if is_emph else 1.0)
        if is_emph:
            if "rot" not in d:
                d["rot"] = 4.0 if self._emph_n % 2 == 0 else -4.0
                self._emph_n += 1
            sp = render_word(d["disp"], self.font, size, self.emph_ramp, outline,
                             glow=self.emph_rgb if state == "active" else None, rotate=d["rot"],
                             seed=hash(d["disp"]) & 0xFFFF)
        elif state == "active":
            sp = render_word(d["disp"], self.font, size, self.acc_ramp, outline, glow=self.acc_rgb,
                             seed=hash(d["disp"]) & 0xFFFF)
        else:
            sp = render_word(d["disp"], self.font, size, WHITE, outline, seed=hash(d["disp"]) & 0xFFFF)
        self.sprites[key] = sp
        return sp

    def layout(self, page):
        """x centres (1x) and a fit scale for the page"""
        idle = [self.sprite(d, "idle") for d in page]
        space = self.size * 0.26
        total = sum(s.adv for s in idle) + space * (len(idle) - 1)
        fit = min(1.0, self.max_w / total) if total else 1.0
        total *= fit
        cx = self.W / 2
        right_lim, left_lim = self.W - SAFE_RIGHT, SAFE_LEFT
        if cx + total / 2 > right_lim:
            cx = right_lim - total / 2
        if cx - total / 2 < left_lim:
            cx = left_lim + total / 2
        x = cx - total / 2
        cs = []
        for s in idle:
            w = s.adv * fit
            cs.append(x + w / 2)
            x += w + space * fit
        y = min(self.y, self.H - SAFE_BOTTOM - self.size * 0.9)
        return cs, y, fit

    def state_at(self, f):
        for pi, (sf, ef, wf) in enumerate(self.timing):
            if sf <= f < ef:
                active = max([i for i, w in enumerate(wf) if w <= f] or [0])
                return pi, active
        return None

    def draw(self, canvas, f):
        """composite the captions for frame f onto canvas (PIL RGBA full frame). returns a cache key"""
        st = self.state_at(f)
        if st is None:
            return None
        pi, active = st
        page = self.pages[pi]
        sf, ef, wf = self.timing[pi]
        cs, y, fit = self.layout(page)
        ent_n = 0.08 * self.fps
        eu = min(1.0, (f - sf + 1) / ent_n)
        page_k = 0.85 + 0.15 * ease_out_cubic(eu)
        page_a = eu
        pu = (f - wf[active] + 1) / (0.12 * self.fps)
        pop = pop_scale(pu, 0.15)
        cx_page = sum(cs) / len(cs)
        # the popping word grows: push its neighbours apart so they never overlap it
        grow = self.sprite(page[active], "active").adv * fit * (pop - 1) / 2
        cs = [c - grow if i < active else c + grow if i > active else c for i, c in enumerate(cs)]
        key = (pi, active, round(page_k, 3), round(pop, 3), round(page_a, 3))
        for i, d in enumerate(page):
            sp = self.sprite(d, "active" if i == active else "idle")
            k = fit * page_k * (pop if i == active else 1.0)
            im = sp.at(k)
            if page_a < 1:
                a = im.getchannel("A").point(lambda v: int(v * page_a))
                im = im.copy(); im.putalpha(a)
            # positions scale about the page centre during the entry
            px = cx_page + (cs[i] - cx_page) * page_k
            x0, y0 = round(px - im.width / 2), round(y - im.height / 2)
            canvas.alpha_composite(im, (max(0, x0), max(0, y0)),
                                   (max(0, -x0), max(0, -y0)))
        return key


# ----------------------------------------------------------------------------------------------- hook title
class HookTitle:
    """big 2-line title in the top area. lines separated by '|'. slides down with a 6-frame overshoot; the accent
    word starts white and flips to the accent colour with a pop a few frames after landing"""
    def __init__(self, text, font, W=W_DEF, H=H_DEF, fps=FPS_DEF, accent_word=None, accent="#FFE100",
                 start=0.0, dur=2.6, size=128, y_top=260, y_bot=520, flip_frame=9):
        self.W, self.H, self.fps, self.font = W, H, fps, font
        self.lines = [ln.strip().upper() for ln in text.split("|") if ln.strip()][:3]
        self.acc = {norm(a) for a in (accent_word.split(",") if accent_word else [])}
        self.acc_ramp = ramp_for(accent) if accent.upper() != "#FFE100" else YELLOW
        self.acc_rgb = hexrgb(accent)
        self.sf, self.ef = round(start * fps), round((start + dur) * fps)
        self.flip = flip_frame
        self.size = size
        max_w = (W - SAFE_RIGHT) - SAFE_LEFT
        space = size * 0.24
        self.rows = []
        for li, ln in enumerate(self.lines):
            ws = ln.split()
            idle = [render_word(w, font, size, WHITE, size * 0.11, seed=li * 31 + j) for j, w in enumerate(ws)]
            hot = [render_word(w, font, size, self.acc_ramp, size * 0.11, glow=self.acc_rgb, seed=li * 31 + j)
                   if norm(w) in self.acc else None for j, w in enumerate(ws)]
            total = sum(s.adv for s in idle) + space * (len(idle) - 1)
            fit = min(1.0, max_w / total)
            self.rows.append((idle, hot, total * fit, fit))
        n = len(self.rows)
        self.line_h = size * 1.12
        mid = (y_top + y_bot) / 2
        self.ys = [mid + (i - (n - 1) / 2) * self.line_h * min(r[3] for r in self.rows) for i in range(n)]

    def draw(self, canvas, f):
        if not (self.sf <= f < self.ef):
            return None
        age = f - self.sf
        u = min(1.0, (age + 1) / 6.0)                       # 6-frame slide with overshoot
        dy = -140 * (1 - ease_out_back(u, 2.2))
        alpha = min(1.0, (age + 1) / 3.0)
        out_n = int(0.2 * self.fps)
        left = self.ef - f
        if left <= out_n:                                   # quick fade + lift on exit
            alpha *= left / (out_n + 1); dy -= (out_n - left) * 6
        flip_age = age - self.flip
        pop = pop_scale((flip_age + 1) / (0.14 * self.fps), 0.16) if flip_age >= 0 else 1.0
        space = self.size * 0.24
        cx0 = self.W / 2
        for (idle, hot, total, fit), y in zip(self.rows, self.ys):
            cx = min(cx0, (self.W - SAFE_RIGHT) - total / 2)
            x = cx - total / 2
            for j, sp in enumerate(idle):
                use = hot[j] if (hot[j] is not None and flip_age >= 0) else sp
                k = fit * (pop if (hot[j] is not None and flip_age >= 0) else 1.0)
                im = use.at(k)
                if alpha < 1:
                    im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
                w = sp.adv * fit
                x0, y0 = round(x + w / 2 - im.width / 2), round(y + dy - im.height / 2)
                canvas.alpha_composite(im, (max(0, x0), max(0, y0)), (max(0, -x0), max(0, -y0)))
                x += w + space * fit
        return (age if age < 30 or left <= out_n else -1, round(dy, 1), round(alpha, 3), round(pop, 3))


# ----------------------------------------------------------------------------------------------- output
def write_track(layers, n_frames, out, W=W_DEF, H=H_DEF, fps=FPS_DEF, png_dir=None):
    """layers: objects with .draw(canvas, f) -> cache key or None"""
    proc = None
    if png_dir:
        Path(png_dir).mkdir(parents=True, exist_ok=True)
    else:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        proc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba",
                                 "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-c:v", "prores_ks",
                                 "-profile:v", "4444", "-pix_fmt", "yuva444p10le", "-alpha_bits", "16",
                                 "-vendor", "apl0", str(out)], stdin=subprocess.PIPE)
    last_key, last_bytes, last_im = object(), None, None
    blank = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for f in range(n_frames):
        canvas = blank.copy()
        keys = tuple(l.draw(canvas, f) for l in layers)
        if keys == last_key and last_im is not None:
            canvas = last_im
        last_key, last_im = keys, canvas
        if png_dir:
            canvas.save(Path(png_dir) / f"{f:05d}.png", compress_level=1)
        else:
            proc.stdin.write(canvas.tobytes())
    if proc:
        proc.stdin.close(); proc.wait()
        if proc.returncode:
            sys.exit("ffmpeg failed writing the track")
    return out or png_dir


def burn(video, overlays, out, crf=17, print_only=False):
    """overlay transparent tracks (mov with alpha, or PNG sequence patterns) on a video; audio copied"""
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(video)]
    for o in overlays:
        if "%" in str(o):
            cmd += ["-framerate", str(FPS_DEF), "-i", str(o)]
        else:
            cmd += ["-i", str(o)]
    chain, prev = [], "[0:v]"
    for i in range(len(overlays)):
        nxt = f"[v{i}]"
        chain.append(f"{prev}[{i + 1}:v]overlay=0:0:eof_action=pass:format=auto{nxt}")
        prev = nxt
    cmd += ["-filter_complex", ";".join(chain), "-map", prev, "-map", "0:a?", "-c:v", "libx264", "-preset", "slow",
            "-crf", str(crf), "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", str(out)]
    if print_only:
        print(subprocess.list2cmdline(cmd)); return
    subprocess.run(cmd, check=True)
    return out


def _parse_map(m):
    if not m:
        return None
    p = Path(m)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else json.loads(m)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("render", help="caption track from a words JSON")
    r.add_argument("words")
    r.add_argument("-o", "--out", default="captions.mov")
    r.add_argument("--png-dir")
    r.add_argument("--offset", type=float, default=0.0, help="track time = word time + offset")
    r.add_argument("--map", help="JSON list (or file) of [src_s, src_e(, speed)] spans concatenated in the edit")
    r.add_argument("--dur", type=float, help="track length in s (default: last word + 0.6 s)")
    r.add_argument("--y", type=float, default=1180)
    r.add_argument("--size", type=float, default=92)
    r.add_argument("--outline", type=float, default=None, help="outline px at 1x (default 12%% of size = 11 px)")
    r.add_argument("--max-w", type=float, default=940)
    r.add_argument("--accent", default="#FFE100")
    r.add_argument("--emph", default="", help="comma list of hype words: bigger, red, tilted")
    r.add_argument("--emph-color", default="#FF3B30")
    r.add_argument("--max-words", type=int, default=3)
    r.add_argument("--gap", type=float, default=0.35)
    r.add_argument("--keep-zh", action="store_true")
    r.add_argument("--hook"); r.add_argument("--hook-accent"); r.add_argument("--hook-dur", type=float, default=2.6)
    r.add_argument("--hook-y", type=float, nargs=2, default=(260, 520), metavar=("TOP", "BOTTOM"))
    r.add_argument("--font"); r.add_argument("--fps", type=int, default=FPS_DEF)
    r.add_argument("--w", type=int, default=W_DEF); r.add_argument("--h", type=int, default=H_DEF)

    h = sub.add_parser("hook", help="hook title track")
    h.add_argument("text", help="lines separated by |")
    h.add_argument("-o", "--out", default="hook.mov"); h.add_argument("--png-dir")
    h.add_argument("--accent-word"); h.add_argument("--accent", default="#FFE100", dest="accent")
    h.add_argument("--dur", type=float, default=2.6); h.add_argument("--start", type=float, default=0.0)
    h.add_argument("--size", type=float, default=128)
    h.add_argument("--y", type=float, nargs=2, default=(260, 520), metavar=("TOP", "BOTTOM"))
    h.add_argument("--font"); h.add_argument("--fps", type=int, default=FPS_DEF)
    h.add_argument("--w", type=int, default=W_DEF); h.add_argument("--h", type=int, default=H_DEF)

    b = sub.add_parser("burn", help="overlay tracks onto a video")
    b.add_argument("video"); b.add_argument("overlays", nargs="+")
    b.add_argument("-o", "--out", required=True); b.add_argument("--crf", type=int, default=17)
    b.add_argument("--print", action="store_true", dest="print_only")

    a = ap.parse_args()
    if a.cmd == "burn":
        burn(a.video, a.overlays, a.out, a.crf, a.print_only)
        return
    font = find_font(a.font)
    if a.cmd == "hook":
        layer = HookTitle(a.text, font, a.w, a.h, a.fps, a.accent_word, a.accent, a.start, a.dur, a.size, *a.y)
        n = round((a.start + a.dur) * a.fps)
        print(write_track([layer], n, None if a.png_dir else a.out, a.w, a.h, a.fps, a.png_dir))
        return
    words = apply_map(load_words(a.words, a.keep_zh), a.offset, _parse_map(a.map))
    words = [d for d in words if d["e"] > 0]
    if not words:
        sys.exit("no words fall inside the track")
    emph = [e.strip() for e in a.emph.split(",") if e.strip()]
    track = CaptionTrack(words, font, a.w, a.h, a.fps, a.y, a.size, a.max_w, a.accent, emph, a.emph_color,
                         a.max_words, a.gap, outline=a.outline)
    layers = [track]
    if a.hook:
        layers.insert(0, HookTitle(a.hook, font, a.w, a.h, a.fps, a.hook_accent, a.accent, 0.0, a.hook_dur,
                                   y_top=a.hook_y[0], y_bot=a.hook_y[1]))
    dur = a.dur if a.dur else max(d["e"] for d in words) + 0.6
    n = round(dur * a.fps)
    print(f"{len(track.pages)} pages, {n} frames")
    for p, (sf, ef, _) in zip(track.pages, track.timing):
        if sf < n:
            print(f"  {sf / a.fps:6.2f}-{ef / a.fps:6.2f}  " + " ".join(d["disp"] for d in p))
    print(write_track(layers, n, None if a.png_dir else a.out, a.w, a.h, a.fps, a.png_dir))


if __name__ == "__main__":
    main()
