"""Burn a hook title into the first seconds of a clip (the scroll-stopper text at the top, like Opus Clip / SupoClip).

Run it AFTER auto_reframe.py (the title is placed for the final frame; a later crop would cut it):
  clip_finder.py -> auto_reframe.py -> hook_title.py -> captions

  python hook_title.py clip.mp4 --text "He quit his job for this"
  python hook_title.py Done/clip_01_*_vertical.mp4 --report Done/report.json      title = the judge's caption_idea
  ... --dur 3.5        seconds on screen (default 3)
  ... --accent quit    this word gets a yellow highlight (default: none; "auto" = the longest word)
  ... --style outline  white text with a black outline instead of the white pill
  ... -o out.mp4       (default <clip>_hook.mp4; with several inputs, always the default)

Placement keeps the short-form safe zone (top 8 %, right 16 %, bottom 25 % clear): top area, shifted left of the
right-hand button column. Pops in (slide + fade 0.18 s), fades out over the last 0.3 s. Audio is copied untouched.
Uses Pillow + Windows fonts (Segoe UI Black, falls back to Arial Black / Arial Bold).
"""
import argparse, json, subprocess, sys, tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONTS = [
    "C:/Windows/Fonts/seguibl.ttf",
    "C:/Windows/Fonts/ariblk.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "/System/Library/Fonts/Supplemental/Impact.ttf",
    "/System/Library/Fonts/Supplemental/Arial Black.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
]
SAFE_TOP, SAFE_RIGHT, SAFE_LEFT = 0.08, 0.16, 0.05


def probe(path: Path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height:format=duration", "-of", "json", str(path)],
                         capture_output=True, text=True, check=True).stdout
    d = json.loads(out)
    return int(d["streams"][0]["width"]), int(d["streams"][0]["height"]), float(d["format"]["duration"])


def font(size):
    for f in FONTS:
        if Path(f).exists():
            return ImageFont.truetype(f, size)
    return ImageFont.load_default(size)


def wrap(words, fnt, max_w, draw):
    lines, cur = [], []
    for w in words:
        test = " ".join(cur + [w])
        if cur and draw.textlength(test, font=fnt) > max_w:
            lines.append(cur); cur = [w]
        else:
            cur.append(w)
    if cur:
        lines.append(cur)
    return lines


def render_title(text, W, H, style, accent):
    """transparent PNG the size of the frame, plus the title box top y (for the slide-in)"""
    words = text.strip().split()
    if accent == "auto":
        accent = max(words, key=lambda w: len(w.strip(".,!?\"'")))
    acc = (accent or "").strip(".,!?\"'").lower()
    usable_l, usable_r = W * SAFE_LEFT, W * (1 - SAFE_RIGHT)
    max_box = usable_r - usable_l
    size = int(W * 0.074)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pad_x, pad_y = int(size * 0.55), int(size * 0.35)
    while True:                                   # shrink until it fits in 3 lines
        fnt = font(size)
        lines = wrap(words, fnt, max_box - 2 * pad_x, d)
        if len(lines) <= 3 or size < W * 0.035:
            break
        size = int(size * 0.92); pad_x, pad_y = int(size * 0.55), int(size * 0.35)
    space = d.textlength(" ", font=fnt)
    asc, desc = fnt.getmetrics()
    line_h = int((asc + desc) * 1.05)
    widths = [sum(d.textlength(w, font=fnt) for w in ln) + space * (len(ln) - 1) for ln in lines]
    box_w = max(widths) + 2 * pad_x
    box_h = line_h * len(lines) + 2 * pad_y
    cx = (usable_l + usable_r) / 2
    x0 = int(cx - box_w / 2); y0 = int(H * (SAFE_TOP + 0.04))
    if style == "pill":
        d.rounded_rectangle([x0, y0, x0 + box_w, y0 + box_h], radius=int(size * 0.45), fill=(255, 255, 255, 245))
    for li, (ln, lw) in enumerate(zip(lines, widths)):
        x = cx - lw / 2
        y = y0 + pad_y + li * line_h
        for w in ln:
            ww = d.textlength(w, font=fnt)
            is_acc = acc and w.strip(".,!?\"'").lower() == acc
            if is_acc:
                hp = int(size * 0.12)
                d.rounded_rectangle([x - hp, y + int(desc * 0.2), x + ww + hp, y + asc + desc * 0.6],
                                    radius=int(size * 0.18), fill=(255, 214, 10, 255))
            if style == "pill":
                d.text((x, y), w, font=fnt, fill=(15, 15, 15, 255))
            else:
                d.text((x, y), w, font=fnt, fill=(15, 15, 15, 255) if is_acc else (255, 255, 255, 255),
                       stroke_width=0 if is_acc else max(3, size // 12), stroke_fill=(0, 0, 0, 255))
            x += ww + space
    return img, y0


def title_from_report(report: Path, clip: Path):
    data = json.loads(report.read_text(encoding="utf-8"))
    stem = clip.stem
    for c in data.get("clips", []):
        f = Path(c.get("file", "")).stem
        if f and stem.startswith(f):              # clip_01_... matches clip_01_..._vertical
            return c.get("caption_idea") or c.get("hook_line") or ""
    return ""


def burn(clip: Path, out: Path, text: str, dur: float, style: str, accent: str | None):
    W, H, total = probe(clip)
    dur = min(dur, total)
    img, _ = render_title(text, W, H, style, accent)
    with tempfile.TemporaryDirectory() as td:
        png = Path(td) / "title.png"
        img.save(png)
        slide = int(H * 0.012)
        fo = max(0.0, dur - 0.3)
        fc = (f"[1:v]format=rgba,fade=in:st=0:d=0.18:alpha=1,fade=out:st={fo:.2f}:d=0.3:alpha=1[t];"
              f"[0:v][t]overlay=x=0:y='-{slide}*max(0\\,1-t/0.18)':enable='lt(t\\,{dur:.2f})':eof_action=pass[v]")
        cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(clip), "-loop", "1", "-t", f"{dur:.2f}", "-i", str(png),
               "-filter_complex", fc, "-map", "[v]", "-map", "0:a?", "-c:v", "libx264", "-preset", "medium",
               "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", str(out)]
        subprocess.run(cmd, check=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("clips", type=Path, nargs="+")
    ap.add_argument("--text", help="the title (else taken from --report)")
    ap.add_argument("--report", type=Path, help="clip_finder report.json: uses each clip's caption_idea")
    ap.add_argument("--dur", type=float, default=3.0)
    ap.add_argument("--style", choices=["pill", "outline"], default="pill")
    ap.add_argument("--accent", help='word to highlight, or "auto"')
    ap.add_argument("-o", "--out", type=Path)
    a = ap.parse_args()
    if not a.text and not a.report:
        sys.exit("Give --text, or --report <clip_finder report.json>.")
    for clip in a.clips:
        text = a.text or title_from_report(a.report, clip)
        if not text:
            print(f"skip {clip.name}: no title in the report (the decisions engine writes none; use --text)")
            continue
        out = a.out if (a.out and len(a.clips) == 1) else clip.with_name(clip.stem + "_hook.mp4")
        burn(clip, out, text, a.dur, a.style, a.accent)
        print(f"{clip.name}: \"{text}\" -> {out.name}")


if __name__ == "__main__":
    sys.exit(main())
