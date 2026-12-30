"""
Meme overlays from a cue list: text pops, image stickers, sound effects, shakes and flashes.
Free and local (ffmpeg only). Claude turns a plain request ("put 'Drake said this' when he
says it, with a boom") into the cue file; this script renders it.

Run:
    py -3.12 meme_fx.py "Done/clip.mp4" cues.json            -> Done/clip_fx.mp4
    py -3.12 meme_fx.py --make-sfx                           (build the starter SFX in assets/sfx)

cues.json is a list. Times in seconds. Every field except "type" and "t" is optional.
  {"type": "text",  "t": 3.2, "dur": 1.6, "text": "DRAKE SAID THIS", "pos": "top|middle|bottom",
                    "size": 0.1, "color": "white", "box": false}
  {"type": "image", "t": 5.0, "dur": 1.5, "file": "assets/memes/x.png", "pos": "center|top|bottom",
                    "width": 0.6}
  {"type": "sfx",   "t": 3.2, "file": "boom", "vol": 0.8}      (a name in assets/sfx or a path)
  {"type": "shake", "t": 3.2, "dur": 0.45, "amp": 0.025}
  {"type": "flash", "t": 3.2, "dur": 0.25, "amount": 0.55}
  {"type": "preset","t": 3.2, "name": "boom|whoosh|pop|ding|bruh|record_scratch"}

Sizes and positions are fractions of the frame, so the same cues work at any resolution.
Keep text inside the safe zone: "top" sits under TikTok's top bar, "bottom" sits above the caption area.
"""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SFX_DIR = ROOT / "assets" / "sfx"
FONT_CANDIDATES = [
    Path("C:/Windows/Fonts/impact.ttf"),
    Path("C:/Windows/Fonts/ariblk.ttf"),
    Path("C:/Windows/Fonts/arialbd.ttf"),
    Path("/System/Library/Fonts/Supplemental/Impact.ttf"),
    Path("/System/Library/Fonts/Supplemental/Arial Black.ttf"),
    Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    Path("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"),
    Path("/usr/share/fonts/truetype/freefont/FreeSansBold.ttf"),
]
FONT = FONT_CANDIDATES[0]


def find_font() -> Path:
    for candidate in FONT_CANDIDATES:
        if candidate.exists():
            return candidate
    raise FileNotFoundError("No supported bold font found for meme_fx text overlays.")

# a preset is a small bundle of cues sharing one start time
PRESETS = {
    "boom": [{"type": "sfx", "file": "boom", "vol": 0.9}, {"type": "shake", "dur": 0.45},
             {"type": "flash", "dur": 0.2, "amount": 0.45}],
    "whoosh": [{"type": "sfx", "file": "whoosh", "vol": 0.7}],
    "pop": [{"type": "sfx", "file": "pop", "vol": 0.8}],
    "ding": [{"type": "sfx", "file": "ding", "vol": 0.7}],
    "bruh": [{"type": "text", "text": "bruh", "dur": 1.2, "pos": "middle", "size": 0.09},
             {"type": "sfx", "file": "boom", "vol": 0.6}],
    "record_scratch": [{"type": "sfx", "file": "scratch", "vol": 0.8}, {"type": "flash", "dur": 0.15}],
}

# starter SFX made from scratch with ffmpeg's generators (ours, so no licence issues)
SFX_RECIPES = {
    "boom": "sine=f=55:d=1.2,volume=2.2,afade=t=out:st=0.05:d=1.1,lowpass=f=180,"
            "aecho=0.6:0.4:60:0.3",
    "whoosh": "anoisesrc=d=0.7:c=pink:a=0.6,bandpass=f=1400:w=1800,"
              "afade=t=in:d=0.35:curve=exp,afade=t=out:st=0.35:d=0.35",
    "pop": "sine=f=900:d=0.08,afade=t=out:d=0.08,volume=1.5",
    "ding": "sine=f=1760:d=0.9,afade=t=out:st=0.02:d=0.85,volume=0.9",
    "scratch": "anoisesrc=d=0.45:c=white:a=0.5,bandpass=f=2500:w=3000,vibrato=f=14:d=0.9,"
               "afade=t=out:st=0.2:d=0.25",
}


def make_sfx():
    SFX_DIR.mkdir(parents=True, exist_ok=True)
    for name, chain in SFX_RECIPES.items():
        dst = SFX_DIR / f"{name}.wav"
        raw = dst.with_suffix(".raw.wav")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", chain,
                        "-ar", "48000", "-ac", "2", str(raw)], check=True)
        # level every sound to a -3 dB peak so the vol values in cues mean the same thing
        info = subprocess.run(["ffmpeg", "-i", str(raw), "-af", "volumedetect", "-f", "null", "-"],
                              capture_output=True, text=True).stderr
        peak = float(info.split("max_volume:")[1].split("dB")[0])
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-af", f"volume={-3 - peak:.1f}dB",
                        str(dst)], check=True)
        raw.unlink()
        print("made", dst.relative_to(ROOT))


def probe(path: Path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                          "stream=codec_type,width,height:format=duration", "-of", "json", str(path)],
                         check=True, capture_output=True, text=True).stdout
    d = json.loads(out)
    v = next(s for s in d["streams"] if s["codec_type"] == "video")
    has_audio = any(s["codec_type"] == "audio" for s in d["streams"])
    return v["width"], v["height"], float(d["format"]["duration"]), has_audio


def expand(cues):
    out = []
    for c in cues:
        if c.get("type") == "preset":
            name = c.get("name", "")
            if name not in PRESETS:
                sys.exit(f"unknown preset {name!r}; have: {', '.join(PRESETS)}")
            out += [{**p, "t": c["t"]} for p in PRESETS[name]]
        else:
            out.append(c)
    for c in out:
        if "type" not in c or "t" not in c:
            sys.exit(f"every cue needs type and t: {c}")
    return sorted(out, key=lambda c: c["t"])


def sfx_path(name: str) -> Path:
    p = Path(name)
    if p.suffix and p.exists():
        return p.resolve()
    for ext in (".wav", ".mp3", ".ogg", ".m4a"):
        q = SFX_DIR / f"{name}{ext}"
        if q.exists():
            return q
    sys.exit(f"sound {name!r} not found (run --make-sfx, or give a file path)")


def build(video: Path, cues, out: Path):
    W, H, dur, has_audio = probe(video)
    work = Path(tempfile.mkdtemp(prefix="memefx_"))
    shutil.copy(find_font(), work / "font.ttf")  # relative names keep Windows paths out of the filter
    inputs = ["-i", str(video.resolve())]
    vchain, achain, amix = [], [], []
    v = "[0:v]"

    shakes = [c for c in cues if c["type"] == "shake"]
    if shakes:  # scale up a little only while shaking, then crop back with a decaying jitter
        on = "+".join(f"between(t,{c['t']},{c['t'] + c.get('dur', 0.45)})" for c in shakes)
        amp = "+".join(f"between(t,{c['t']},{c['t'] + c.get('dur', 0.45)})*{c.get('amp', 0.025)}"
                       f"*(1-(t-{c['t']})/{c.get('dur', 0.45)})" for c in shakes)
        vchain.append(f"{v}scale=w='2*trunc({W}*(1+0.08*min(1,{on}))/2)':h='2*trunc({H}*(1+0.08*min(1,{on}))/2)'"
                      f":eval=frame,crop={W}:{H}:x='(iw-{W})/2+({amp})*{W}*sin(t*83)':"
                      f"y='(ih-{H})/2+({amp})*{H}*cos(t*71)',setsar=1[vs]")
        v = "[vs]"

    flashes = [c for c in cues if c["type"] == "flash"]
    if flashes:
        b = "+".join(f"between(t,{c['t']},{c['t'] + c.get('dur', 0.25)})*{c.get('amount', 0.55)}"
                     f"*(1-(t-{c['t']})/{c.get('dur', 0.25)})" for c in flashes)
        vchain.append(f"{v}eq=brightness='{b}':eval=frame[vf]")
        v = "[vf]"

    n_in = 1
    for i, c in enumerate(cues):
        t0, d = c["t"], c.get("dur", 1.5)
        if c["type"] == "image":
            f = Path(c["file"])
            if not f.exists():
                sys.exit(f"image not found: {f}")
            inputs += ["-loop", "1", "-t", str(dur), "-i", str(f.resolve())]
            wpx = int(W * c.get("width", 0.6)) // 2 * 2
            y = {"top": f"{H}*0.12", "bottom": f"{H}*0.62-h"}.get(c.get("pos", "center"), "(H-h)/2")
            vchain.append(f"[{n_in}:v]scale={wpx}:-2,format=rgba,"
                          f"fade=t=in:st={t0}:d=0.12:alpha=1,fade=t=out:st={t0 + d - 0.15}:d=0.15:alpha=1[im{i}]")
            vchain.append(f"{v}[im{i}]overlay=x=(W-w)/2:y={y}:enable='between(t,{t0},{t0 + d})'[vi{i}]")
            v = f"[vi{i}]"
            n_in += 1
        elif c["type"] == "text":
            (work / f"t{i}.txt").write_text(c.get("text", ""), encoding="utf-8")
            size = c.get("size", 0.1) * H * 0.56  # size is a fraction of frame height for 9:16
            y = {"top": f"{H}*0.14", "bottom": f"{H}*0.68-th"}.get(c.get("pos", "top"), "(h-th)/2")
            # pop in: 70% -> 112% -> 100% over the first 0.18 s, fade out over the last 0.15 s
            k = f"(t-{t0})"
            scale = f"if(lt({k},0.12),0.7+0.42*{k}/0.12,if(lt({k},0.18),1.12-0.12*({k}-0.12)/0.06,1))"
            box = ":box=1:boxcolor=black@0.55:boxborderw=18" if c.get("box") else ""
            vchain.append(
                f"{v}drawtext=fontfile=font.ttf:textfile=t{i}.txt:fontcolor={c.get('color', 'white')}"
                f":fontsize='{size:.1f}*({scale})':borderw={max(2, int(size / 12))}:bordercolor=black"
                f"{box}:x=(w-tw)/2:y={y}:enable='between(t,{t0},{t0 + d})'"
                f":alpha='if(gt(t,{t0 + d - 0.15}),({t0 + d}-t)/0.15,1)'[vt{i}]")
            v = f"[vt{i}]"
        elif c["type"] == "sfx":
            inputs += ["-i", str(sfx_path(c["file"]))]
            ms = int(t0 * 1000)
            achain.append(f"[{n_in}:a]aformat=sample_rates=48000:channel_layouts=stereo,"
                          f"volume={c.get('vol', 0.8)},adelay={ms}|{ms}[a{i}]")
            amix.append(f"[a{i}]")
            n_in += 1
        elif c["type"] not in ("shake", "flash"):
            sys.exit(f"unknown cue type {c['type']!r}")

    graph = list(vchain)
    vout = v
    if not graph:
        graph.append("[0:v]null[vn]")
        vout = "[vn]"
    if amix:
        base = "[0:a]aformat=sample_rates=48000:channel_layouts=stereo[a0];" if has_audio else ""
        src = ["[a0]"] if has_audio else []
        graph += achain
        graph.append(base + "".join(src + amix) +
                     f"amix=inputs={len(src) + len(amix)}:normalize=0:duration=first,alimiter=limit=0.95[aout]")
        amap = ["-map", "[aout]", "-c:a", "aac", "-b:a", "192k"]
    else:
        amap = ["-map", "0:a?", "-c:a", "copy"]
    (work / "graph.txt").write_text(";".join(graph), encoding="utf-8")
    cmd = (["ffmpeg", "-y", "-loglevel", "error", "-stats"] + inputs +
           ["-/filter_complex", "graph.txt",
            "-map", vout] + amap +
           ["-t", f"{dur:.3f}", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
            "-pix_fmt", "yuv420p", str(out.resolve())])
    try:
        subprocess.run(cmd, check=True, cwd=work)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    print(f"{len(cues)} cue(s) -> {out}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", type=Path, nargs="?")
    ap.add_argument("cues", type=Path, nargs="?")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--make-sfx", action="store_true")
    args = ap.parse_args()
    if args.make_sfx:
        make_sfx()
        if not args.video:
            return
    if not (args.video and args.cues):
        ap.error("give a video and a cues.json")
    cues = expand(json.loads(args.cues.read_text(encoding="utf-8")))
    out = args.out or args.video.with_name(args.video.stem + "_fx.mp4")
    build(args.video, cues, out)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as e:
        sys.exit(f"ffmpeg failed ({e.returncode}); check the cue times and file paths")
