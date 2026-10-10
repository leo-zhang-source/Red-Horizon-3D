"""Read saved combat records without launching Godot or treating scripted runs as playtests."""
from pathlib import Path
import argparse
import json

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "AGENTS.md").is_file())


def summarize(directory: Path) -> dict:
    rows = []
    for path in sorted(directory.glob("perf_*.json")) if directory.is_dir() else []:
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
            match = record.get("match", {})
            frames = record.get("frames", {})
            reasons = []
            if record.get("schema_version") != 2:
                reasons.append("legacy_or_unknown_schema")
            if record.get("display_backend") in (None, "headless"):
                reasons.append("no_rendered_run")
            if match.get("scripted", True):
                reasons.append("script_driven")
            if match.get("diagnostic_used", True) or match.get("invincible_diag", False):
                reasons.append("diagnostic_used")
            if frames.get("count", 0) < 1:
                reasons.append("no_fight_samples")
            if record.get("reason") != "match_end":
                reasons.append("partial_attempt")
            if record.get("frame_samples_dropped", 0) > 0:
                reasons.append("truncated_fight_window")
            rows.append({
                "file": str(path.resolve()), "session": record.get("session_id"),
                "attempt": record.get("attempt"), "reason": record.get("reason"),
                "candidate_for_human_review": not reasons, "limitations": reasons,
                "window": record.get("window"), "window_mode": record.get("window_mode"),
                "gpu": record.get("gpu"), "vsync": record.get("vsync"),
                "fight_frames": frames, "result_frames": record.get("result_frames", {}),
                "match": match,
            })
        except (OSError, ValueError, AttributeError, TypeError) as error:
            rows.append({"file": str(path.resolve()), "candidate_for_human_review": False,
                         "limitations": ["unreadable_record"], "detail": str(error)})
    return {
        "source_exists": directory.is_dir(), "records": rows,
        "candidate_records": sum(row["candidate_for_human_review"] for row in rows),
        "acceptance": "pending_user_playtest_review",
        "note": "Candidate means standard rendered attempt, not proof of good controls, readability, fullscreen or stable FPS. Do not combine different attempts or hardware.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("output already exists; choose a new report path")
    result = summarize(args.input.expanduser())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(json.dumps({"records": len(result["records"]), "candidate_records": result["candidate_records"],
                      "acceptance": result["acceptance"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
