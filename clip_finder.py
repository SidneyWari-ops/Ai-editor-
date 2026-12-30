"""
AI clip finder: a cheap video model watches every window of a long VOD and says
yes/no to "worth clipping?". Yes windows next to each other are joined and cut with ffmpeg.
See Knowledge/ai-clip-finder.md for the idea behind it.

Setup (once):
    py -3.12 -m pip install -U google-genai pydantic
    set GEMINI_API_KEY=...           (PowerShell: $env:GEMINI_API_KEY="...")

Run:
    py -3.12 clip_finder.py "RAW/my_stream.mp4"
    py -3.12 clip_finder.py "RAW/my_stream.mp4" --window 30 --min-conf 0.7
    py -3.12 clip_finder.py "RAW/my_stream.mp4" --estimate      (count calls, no API use)
    py -3.12 clip_finder.py "RAW/my_stream.mp4" --types funny,rage --min-score 8
    py -3.12 clip_finder.py "RAW/my_stream.mp4" --recut            (re-cut from the cache, no API use)

Each window gets a moment type (funny, rage, hype, hot_take, clip_farming, roast, fail, clutch,
drama, wholesome, other) and a 0-10 score. Clips are ranked by score and named
clip_<rank>_<type>_<score>_<time>.mp4. The report lists the hook line and a caption idea for each.

Output: Done/<video name>/clip_XX_<start>.mp4, report.json, verdicts.jsonl (resume cache)
"""
import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEFAULT_RUBRIC = ROOT / "clip_rubric.md"
MOMENT_TYPES = ["funny", "rage", "hype", "hot_take", "clip_farming", "roast", "fail", "clutch",
                "drama", "wholesome", "other"]


def norm_type(v: dict) -> str:
    t = str(v.get("moment_type", "other")).strip().lower().replace(" ", "_").replace("-", "_")
    return t if t in MOMENT_TYPES else "other"


def score_of(v: dict) -> float:
    """Old cache lines have no score: fall back to confidence x 10."""
    s = v.get("score")
    return float(s) if isinstance(s, (int, float)) else round(float(v.get("confidence", 0)) * 10, 1)


def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def duration_of(path: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        check=True, capture_output=True, text=True,
    ).stdout.strip()
    return float(out)


def fmt(t: float) -> str:
    t = int(t)
    return f"{t // 3600:02d}h{t % 3600 // 60:02d}m{t % 60:02d}s"


def windows(total: float, size: int, step: int):
    t = 0.0
    while t < total:
        yield t, min(t + size, total)
        t += step


def build_cache_identity(src: Path, rubric: str, args) -> dict:
    """Identify the inputs that make cached model verdicts reusable."""
    stat = src.stat()
    return {
        "source": str(src.resolve()),
        "source_size": stat.st_size,
        "source_mtime_ns": stat.st_mtime_ns,
        "rubric_sha256": hashlib.sha256(rubric.encode("utf-8")).hexdigest(),
        "engine": args.engine,
        "model": args.decision_model if args.engine == "decisions" else args.model,
        "window": args.window,
        "step": args.step,
        "segment": args.segment,
    }


def load_verdict_cache(path: Path) -> dict:
    """Load JSONL verdicts, rejecting malformed rows instead of silently reusing partial data."""
    cache = {}
    if not path.is_file():
        return cache
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            verdict = json.loads(line)
            if not isinstance(verdict, dict) or "start" not in verdict:
                raise ValueError("missing start")
            cache[float(verdict["start"])] = verdict
        except (TypeError, ValueError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"Invalid verdict cache at {path}:{line_number}: {exc}") from exc
    return cache


def make_proxy(src: Path, start: float, length: float, dst: Path):
    """Low-res, low-fps proxy of one segment. Keeps uploads and tokens small."""
    if dst.exists():
        return
    run(["ffmpeg", "-y", "-ss", str(start), "-t", str(length), "-i", str(src),
         "-vf", "scale=-2:360,fps=2", "-c:v", "libx264", "-preset", "veryfast", "-crf", "32",
         "-c:a", "aac", "-ac", "1", "-b:a", "48k", str(dst)])


class Judge:
    def __init__(self, model: str, rubric: str):
        from google import genai
        from google.genai import types
        from pydantic import BaseModel

        class Verdict(BaseModel):
            clip: bool
            confidence: float
            moment_type: str
            score: float
            hook_line: str
            caption_idea: str
            reason: str

        self.genai, self.types, self.Verdict = genai, types, Verdict
        self.client = genai.Client()
        self.model = model
        self.rubric = rubric

    def cleanup(self, file):
        try:
            self.client.files.delete(name=file.name)
        except Exception:
            pass

    def upload(self, path: Path):
        f = self.client.files.upload(file=str(path))
        while f.state and f.state.name == "PROCESSING":
            time.sleep(3)
            f = self.client.files.get(name=f.name)
        if f.state and f.state.name == "FAILED":
            raise RuntimeError(f"Upload processing failed for {path}")
        return f

    def ask(self, file, start: float, end: float) -> dict:
        t = self.types
        video = t.Part(
            file_data=t.FileData(file_uri=file.uri, mime_type=file.mime_type),
            video_metadata=t.VideoMetadata(start_offset=f"{start:.0f}s", end_offset=f"{end:.0f}s", fps=1),
        )
        prompt = (self.rubric + "\n\nIs this window worth clipping? Reply with clip (true/false), "
                  "confidence (0-1), moment_type (one of: " + ", ".join(MOMENT_TYPES) + "), "
                  "score (0-10, how hard it stops the scroll; 9+ is rare), hook_line (the exact words "
                  "said that would open the clip, or empty), caption_idea (max 8 words, on-screen hook) "
                  "and a one-sentence reason.")
        for attempt in range(5):
            try:
                resp = self.client.models.generate_content(
                    model=self.model,
                    contents=t.Content(parts=[video, t.Part(text=prompt)]),
                    config=t.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=self.Verdict,
                        media_resolution=t.MediaResolution.MEDIA_RESOLUTION_LOW,
                        temperature=0,
                    ),
                )
                return json.loads(resp.text)
            except Exception as e:  # rate limits / transient errors
                wait = 5 * 2 ** attempt
                print(f"    retry in {wait}s ({e.__class__.__name__}: {str(e)[:120]})")
                time.sleep(wait)
        return {"clip": False, "confidence": 0.0, "moment_type": "other", "score": 0.0,
                "hook_line": "", "caption_idea": "", "reason": "ERROR: gave up after retries"}


class DecisionsJudge:
    """Gemini Decisions API judge (opt-in: --engine decisions). Asks three questions per window in one call:
    a yes/no with a real probability, the moment type (choice) and a 0-10 score. Each window is cut from the segment
    proxy and sent inline (low res), so nothing stays in the Files API. No text fields: hook_line / caption_idea
    come back empty. Docs: https://aistudio.google.com/docs/decisions-api (checked 2026-12-17)."""
    def __init__(self, model: str, rubric: str):
        from google import genai
        self.client = genai.Client(http_options={"api_version": "v1beta"})
        self.model, self.rubric = model, rubric
        self.questions = {
            "clip": {"type": "noul", "instructions": rubric + "\n\nIs this window worth clipping by the rules above?"},
            "moment_type": {"type": "choice", "instructions": "Which kind of moment is this window?",
                            "criteria": {m: m.replace("_", " ") for m in MOMENT_TYPES}},
            "score": {"type": "score", "instructions": "How hard would this moment stop a viewer scrolling? 9+ is rare.",
                      "criteria": [f"{i}/10" for i in range(11)]},
        }

    def upload(self, path: Path):
        return path  # windows are sent inline, see ask()

    def cleanup(self, file):
        pass

    def ask(self, file, start: float, end: float) -> dict:
        import base64
        clip = file.with_name(f"{file.stem}_w{int(start):05d}.mp4")
        if not clip.exists():
            run(["ffmpeg", "-y", "-ss", str(start), "-t", str(end - start), "-i", str(file),
                 "-c:v", "libx264", "-preset", "veryfast", "-crf", "32", "-c:a", "aac", "-ac", "1", "-b:a", "48k", str(clip)])
        block = {"type": "video", "data": base64.b64encode(clip.read_bytes()).decode(), "mime_type": "video/mp4", "resolution": "low"}
        get = lambda a, k: a.get(k) if isinstance(a, dict) else getattr(a, k, None)
        for attempt in range(5):
            try:
                r = self.client.decisions.create(model=self.model, input=[block], questions=self.questions)
                ans = get(r, "answers")
                a_clip, a_type, a_score = (ans[k] if isinstance(ans, dict) else getattr(ans, k) for k in ("clip", "moment_type", "score"))
                p = float(get(a_clip, "noul"))
                return {"clip": p >= 0.5, "confidence": p, "moment_type": str(get(a_type, "choice") or "other"),
                        "score": float(get(a_score, "score") or 0), "hook_line": "", "caption_idea": "",
                        "reason": f"decisions: p(clip)={p:.2f}"}
            except Exception as e:
                wait = 5 * 2 ** attempt
                print(f"    retry in {wait}s ({e.__class__.__name__}: {str(e)[:120]})")
                time.sleep(wait)
        return {"clip": False, "confidence": 0.0, "moment_type": "other", "score": 0.0,
                "hook_line": "", "caption_idea": "", "reason": "ERROR: gave up after retries"}


def merge(hits, gap: float, pad_before: float, pad_after: float, total: float, max_len: float):
    """Join yes windows that touch or sit within `gap` seconds of each other."""
    spans = []
    for h in sorted(hits, key=lambda h: h["start"]):
        if spans and h["start"] - spans[-1]["end"] <= gap and h["end"] - spans[-1]["start"] <= max_len:
            spans[-1]["end"] = max(spans[-1]["end"], h["end"])
            spans[-1]["reasons"].append(h["reason"])
            spans[-1]["confidence"] = max(spans[-1]["confidence"], h["confidence"])
            if score_of(h) > spans[-1]["score"]:  # the best window names the clip
                spans[-1].update(score=score_of(h), moment_type=norm_type(h),
                                 hook_line=h.get("hook_line", ""), caption_idea=h.get("caption_idea", ""))
        else:
            spans.append({"start": h["start"], "end": h["end"], "confidence": h["confidence"],
                          "score": score_of(h), "moment_type": norm_type(h),
                          "hook_line": h.get("hook_line", ""), "caption_idea": h.get("caption_idea", ""),
                          "reasons": [h["reason"]]})
    for s in spans:
        s["start"] = max(0.0, s["start"] - pad_before)
        s["end"] = min(total, s["end"] + pad_after)
    return spans


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", type=Path)
    ap.add_argument("--model", default="gemini-2.5-flash-lite", help="cheap video model used as the yes/no judge")
    ap.add_argument("--rubric", type=Path, default=DEFAULT_RUBRIC)
    ap.add_argument("--engine", choices=["flash", "decisions"], default="flash",
                    help="judge: flash = generate_content with --model (default); decisions = Gemini Decisions API (probabilities)")
    ap.add_argument("--decision-model", default="gemini-decision-2", help="model for --engine decisions")
    ap.add_argument("--window", type=int, default=30, help="seconds per judged window")
    ap.add_argument("--step", type=int, default=20, help="seconds between window starts (overlap = window-step)")
    ap.add_argument("--segment", type=int, default=2400, help="seconds per uploaded proxy file")
    ap.add_argument("--min-conf", type=float, default=0.7)
    ap.add_argument("--pad-before", type=float, default=5)
    ap.add_argument("--pad-after", type=float, default=3)
    ap.add_argument("--max-clip", type=float, default=90, help="max seconds of a merged clip")
    ap.add_argument("--out", type=Path, default=ROOT / "Done")
    ap.add_argument("--estimate", action="store_true", help="only print how many model calls it would take")
    ap.add_argument("--types", default="", help="only keep these moment types, comma-separated (e.g. funny,rage)")
    ap.add_argument("--min-score", type=float, default=0, help="only keep clips scoring at least this (0-10)")
    ap.add_argument("--top", type=int, default=0, help="only cut the N best clips (0 = all)")
    ap.add_argument("--recut", action="store_true", help="skip the model, re-cut from verdicts.jsonl")
    args = ap.parse_args()

    src = args.video.resolve()
    total = duration_of(src)
    wins = list(windows(total, args.window, args.step))
    print(f"{src.name}: {fmt(total)} -> {len(wins)} windows of {args.window}s (step {args.step}s)")
    if args.estimate:
        print(f"~{len(wins)} model calls, ~{int(total * 70):,} video tokens at low res / 1 fps (rough)")
        return

    out = args.out / src.stem
    work = out / "_proxy"
    work.mkdir(parents=True, exist_ok=True)
    cache_path = out / "verdicts.jsonl"
    cache_meta_path = out / "cache_meta.json"
    rubric = args.rubric.read_text(encoding="utf-8")
    cache_identity = build_cache_identity(src, rubric, args)
    previous_identity = None
    if cache_meta_path.is_file():
        try:
            previous_identity = json.loads(cache_meta_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            previous_identity = None
    cache_matches = previous_identity == cache_identity
    if args.recut and not cache_matches:
        sys.exit("--recut cache is missing or stale. Re-run clip discovery with the same source, rubric, model, and window settings.")
    if not cache_matches:
        cache_path.write_text("", encoding="utf-8")
        for stale_proxy in work.glob("seg_*.mp4"):
            stale_proxy.unlink()
        for stale_window in work.glob("*_w*.mp4"):
            stale_window.unlink()
        cache_meta_path.write_text(json.dumps(cache_identity, indent=2), encoding="utf-8")

    cache = load_verdict_cache(cache_path)

    judge = None if args.recut else (DecisionsJudge(args.decision_model, rubric) if args.engine == "decisions" else Judge(args.model, rubric))
    if args.recut and not cache:
        sys.exit(f"--recut needs an earlier run: no {cache_path}")
    with cache_path.open("a", encoding="utf-8") as log:
        seg_start = 0.0
        while seg_start < total:
            seg_len = min(args.segment, total - seg_start)
            seg_wins = [] if args.recut else [w for w in wins if seg_start <= w[0] < seg_start + seg_len and w[0] not in cache]
            if seg_wins:
                proxy = work / f"seg_{int(seg_start):06d}.mp4"
                print(f"segment {fmt(seg_start)}: making proxy + uploading")
                # the proxy covers the windows that start here, plus the tail of the last one
                make_proxy(src, seg_start, seg_len + args.window, proxy)
                file = judge.upload(proxy)
                for ws, we in seg_wins:
                    v = judge.ask(file, ws - seg_start, we - seg_start)
                    v.update(start=ws, end=we)
                    cache[ws] = v
                    log.write(json.dumps(v) + "\n")
                    log.flush()
                    mark = "YES" if v["clip"] else " . "
                    print(f"  {mark} {fmt(ws)} {v['confidence']:.2f} {norm_type(v):<12} {score_of(v):4.1f} {v['reason'][:80]}")
                judge.cleanup(file)
            seg_start += args.segment

    hits = [v for v in cache.values() if v["clip"] and v["confidence"] >= args.min_conf]
    spans = merge(hits, gap=args.step, pad_before=args.pad_before, pad_after=args.pad_after,
                  total=total, max_len=args.max_clip)
    want = {t.strip().lower() for t in args.types.split(",") if t.strip()}
    if want:
        spans = [s for s in spans if s["moment_type"] in want]
    spans = [s for s in spans if s["score"] >= args.min_score]
    spans.sort(key=lambda s: (-s["score"], s["start"]))
    if args.top:
        spans = spans[:args.top]
    print(f"\n{len(hits)} yes windows -> {len(spans)} clips (ranked by score)")
    for s in out.glob("clip_*.mp4"):  # a re-cut replaces the old set
        s.unlink()
    for i, s in enumerate(spans, 1):
        dst = out / f"clip_{i:02d}_{s['moment_type']}_{s['score']:.0f}_{fmt(s['start'])}.mp4"
        s["file"] = dst.name
        print(f"  cutting {dst.name} ({s['end'] - s['start']:.0f}s)  hook: {s['caption_idea'][:50]}")
        run(["ffmpeg", "-y", "-ss", str(s["start"]), "-to", str(s["end"]), "-i", str(src),
             "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-c:a", "aac", "-b:a", "192k", str(dst)])

    (out / "report.json").write_text(json.dumps({
        "source": str(src), "model": args.model, "duration": total,
        "windows": len(wins), "yes_windows": len(hits), "clips": spans,
    }, indent=2), encoding="utf-8")
    print(f"\nDone -> {out}")
    print("Next: auto_reframe.py (vertical), then hook_title.py <clip> --report "
          f"{out / 'report.json'} to burn each clip's caption_idea in as a hook title.")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as e:
        sys.exit(f"ffmpeg failed: {e.stderr.decode(errors='ignore')[-500:]}")
