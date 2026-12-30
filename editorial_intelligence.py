"""Multimodal editorial review: evaluates footage and transcript, then proposes timecoded edits.

Requires GEMINI_API_KEY and google-genai. Suggestions are advisory; never auto-cut the source.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path


def load_transcript(path: Path | None) -> str:
    if path is None:
        return ""
    raw = json.loads(path.read_text(encoding="utf-8")) if path.suffix.lower() == ".json" else path.read_text(encoding="utf-8")
    if isinstance(raw, list):
        words = []
        for item in raw:
            if not isinstance(item, dict) or not str(item.get("w", "")).strip():
                continue
            try:
                start, end = float(item["s"]), float(item["e"])
            except (KeyError, TypeError, ValueError):
                continue
            if start >= 0 and end > start:
                words.append((start, end, str(item["w"]).strip()))
        words.sort(key=lambda x: (x[0], x[1]))
        return " ".join(f"[{start:.2f}-{end:.2f}] {word}" for start, end, word in words)
    if isinstance(raw, str):
        return raw
    raise ValueError("Transcript must be plain text or a word-cue JSON list.")


def validate_report(report: dict, duration: float) -> dict:
    if not isinstance(report, dict):
        raise ValueError("Model response must be a JSON object.")
    edits = report.get("edit_recommendations", [])
    if not isinstance(edits, list):
        raise ValueError("edit_recommendations must be a list.")
    cleaned = []
    for index, edit in enumerate(edits):
        if not isinstance(edit, dict):
            continue
        try:
            start, end = float(edit["start_seconds"]), float(edit["end_seconds"])
        except (KeyError, TypeError, ValueError):
            continue
        if start < 0 or end <= start or end > duration + 0.1:
            continue
        edit["start_seconds"] = round(start, 3)
        edit["end_seconds"] = round(min(end, duration), 3)
        edit.setdefault("action", "review")
        edit.setdefault("reason", "")
        edit.setdefault("priority", "medium")
        cleaned.append(edit)
    report["edit_recommendations"] = sorted(cleaned, key=lambda x: x["start_seconds"])
    report["validation"] = {
        "duration_seconds": round(duration, 3),
        "valid_timecoded_recommendations": len(cleaned),
        "discarded_invalid_recommendations": len(edits) - len(cleaned),
        "requires_human_approval": True,
    }
    report["status"] = "model_review_complete_human_approval_required"
    return report


def probe_duration(video: Path) -> float:
    import subprocess
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(video)],
        check=True, capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    duration = float(result.stdout.strip())
    if duration <= 0:
        raise ValueError("Video duration must be positive.")
    return duration


def review(video: Path, transcript: str, model: str, rubric: str, duration: float) -> dict:
    try:
        from google import genai
        from google.genai import types
        from pydantic import BaseModel, Field
    except ImportError as exc:
        raise RuntimeError("Install google-genai and pydantic from requirements.txt first.") from exc

    class EditRecommendation(BaseModel):
        start_seconds: float
        end_seconds: float
        action: str
        reason: str
        priority: str

    class EditorialReview(BaseModel):
        overall_score: int = Field(ge=1, le=10)
        hook_score: int = Field(ge=1, le=10)
        context_score: int = Field(ge=1, le=10)
        pacing_score: int = Field(ge=1, le=10)
        payoff_score: int = Field(ge=1, le=10)
        caption_accuracy_score: int = Field(ge=1, le=10)
        strengths: list[str]
        biggest_problems: list[str]
        opening_hook: str
        recommended_title: str
        caption_rewrite_suggestions: list[str]
        edit_recommendations: list[EditRecommendation]
        confidence_notes: list[str]

    client = genai.Client()
    uploaded = client.files.upload(file=str(video))
    try:
        upload_deadline = time.monotonic() + 300
        while uploaded.state and uploaded.state.name == "PROCESSING":
            if time.monotonic() >= upload_deadline:
                raise RuntimeError("Gemini video upload processing timed out after 300 seconds.")
            time.sleep(3)
            uploaded = client.files.get(name=uploaded.name)
        if uploaded.state and uploaded.state.name == "FAILED":
            raise RuntimeError("Gemini video upload processing failed.")
        prompt = f"""
You are a senior short-form video editor. Review the supplied video as a whole, using the transcript and rubric below.
Do not invent dialogue, actions, names, game outcomes, or events. If uncertain, say so in confidence_notes.
Score hook, context, pacing, payoff, and caption accuracy from 1-10. Be strict and explain the biggest problems.
Give specific timecoded edit recommendations: trim dead air, tighten a setup, move a reaction, preserve a payoff,
add a punch-in, or leave a strong moment alone. Each time range must be within 0..{duration:.3f} seconds.
Do not recommend cuts that destroy cause-and-effect or remove context. Prefer a few high-impact edits over many generic ones.
For caption rewrites, preserve the meaning and do not fabricate quotes. Recommend a concise opening hook and title.
Every edit recommendation needs start_seconds, end_seconds, action, reason, and priority (high/medium/low).
This is advisory analysis, not permission to modify the source file.

EDITORIAL RUBRIC:
{rubric}

WORD-TIMED TRANSCRIPT:
{transcript[:50000] if transcript else "[No transcript supplied; judge audible speech cautiously and do not invent quotes.]"}
"""
        response = client.models.generate_content(
            model=model,
            contents=[types.Part.from_uri(file_uri=uploaded.uri, mime_type=uploaded.mime_type), prompt],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=EditorialReview,
                temperature=0.1,
            ),
        )
        if not response.text:
            raise RuntimeError("Editorial model returned an empty response.")
        return validate_report(json.loads(response.text), duration)
    finally:
        try:
            client.files.delete(name=uploaded.name)
        except Exception:
            pass


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("--transcript", type=Path, help="word-timed JSON from transcribe.py or plain text")
    parser.add_argument("--rubric", type=Path, default=Path(__file__).with_name("clip_rubric.md"))
    parser.add_argument("--model", default="gemini-2.5-flash")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        if not args.video.is_file():
            raise FileNotFoundError(args.video)
        transcript = load_transcript(args.transcript)
        rubric = args.rubric.read_text(encoding="utf-8")
        duration = probe_duration(args.video)
        report = review(args.video, transcript, args.model, rubric, duration)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        temporary = args.out.with_suffix(args.out.suffix + ".tmp")
        temporary.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        temporary.replace(args.out)
    except (OSError, ValueError, RuntimeError, json.JSONDecodeError) as exc:
        print(f"EDITORIAL INTELLIGENCE FAILED: {exc}", file=sys.stderr)
        return 1
    print(f"Editorial review -> {args.out}")
    print(f"Score: {report.get('overall_score', '?')}/10; {report['validation']['valid_timecoded_recommendations']} timecoded recommendations")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
