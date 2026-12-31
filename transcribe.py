"""Generate premium_captions-compatible word-timed JSON using local faster-whisper."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def build_word_cues(segments, language: str = "en") -> list[dict]:
    """Convert faster-whisper segments into the editor's [{w,s,e,lang}, ...] schema."""
    cues = []
    for segment in segments:
        for word in getattr(segment, "words", None) or []:
            text = str(getattr(word, "word", "") or "").strip()
            start, end = getattr(word, "start", None), getattr(word, "end", None)
            if not text or start is None or end is None:
                continue
            start, end = float(start), float(end)
            if start < 0 or end <= start:
                continue
            cues.append({"w": text, "s": round(start, 3), "e": round(end, 3), "lang": language})
    cues.sort(key=lambda cue: (cue["s"], cue["e"]))
    return cues


def load_whisper_model(model_size: str = "base", device: str = "cpu",
                       compute_type: str = "int8"):
    """Load one faster-whisper model so callers can reuse it across several clips."""
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise RuntimeError(
            "Local transcription requires faster-whisper. Install it with: "
            "py -3.12 -m pip install -r requirements-transcription.txt"
        ) from exc
    return WhisperModel(model_size, device=device, compute_type=compute_type)


def transcribe_file(video: Path, output: Path, model_size: str = "base",
                    language: str = "en", device: str = "cpu",
                    compute_type: str = "int8", vad_filter: bool = True,
                    whisper_model=None) -> dict:
    if not video.is_file():
        raise FileNotFoundError(f"Input video not found: {video}")
    model = whisper_model or load_whisper_model(model_size, device, compute_type)
    segments, info = model.transcribe(
        str(video),
        language=None if language.lower() == "auto" else language,
        word_timestamps=True,
        vad_filter=vad_filter,
        beam_size=5,
    )
    cues = build_word_cues(segments, getattr(info, "language", language))
    if not cues:
        raise RuntimeError("Transcription returned no usable word timestamps.")
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix(output.suffix + ".tmp")
    temporary.write_text(json.dumps(cues, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(output)
    return {"output": str(output), "language": getattr(info, "language", language),
            "word_count": len(cues), "model": model_size}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--model", default="base", help="faster-whisper model size (tiny, base, small, medium, large-v3)")
    parser.add_argument("--language", default="en", help="language code, or auto")
    parser.add_argument("--device", choices=["cpu", "cuda"], default="cpu")
    parser.add_argument("--compute-type", default="int8")
    parser.add_argument("--no-vad", action="store_true", help="disable voice activity filtering")
    args = parser.parse_args()
    try:
        report = transcribe_file(args.video, args.out, args.model, args.language,
                                 args.device, args.compute_type, not args.no_vad)
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"TRANSCRIPTION FAILED: {exc}", file=sys.stderr)
        return 1
    print(f"Transcribed {report['word_count']} words ({report['language']}) -> {report['output']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
