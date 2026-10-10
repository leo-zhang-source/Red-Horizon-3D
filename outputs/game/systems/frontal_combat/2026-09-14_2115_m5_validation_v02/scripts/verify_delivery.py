from pathlib import Path
import hashlib
import json

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "AGENTS.md").is_file())
RUN = Path(__file__).resolve().parent.parent
manifest = json.loads((RUN / "data/input_manifest.json").read_text())
allowed = {"AGENTS.md", "docs/STAGE6_COMBAT_PLAN.md",
           "godot_project/场景/正面弹幕测试/frontal_combat_test.gd"}
changed = []
unchanged = []
for item in manifest["inputs"]:
    actual = hashlib.sha256((ROOT / item["path"]).read_bytes()).hexdigest()
    (changed if actual != item["sha256"] else unchanged).append(item["path"])
assert set(changed) == allowed, changed
source = ROOT / "godot_project/场景/正面弹幕测试/frontal_combat_test.gd"
copy = RUN / "temp/godot_copy/场景/正面弹幕测试/frontal_combat_test.gd"
assert source.read_bytes() == copy.read_bytes(), "tested copy differs from delivered script"
for name in ("reproduce_after", "m5_checks", "match", "logic", "bot"):
    data = json.loads((RUN / f"data/{name}.json").read_text())
    assert not data["failures"], name
summary = json.loads((RUN / "data/synthetic_summary.json").read_text())
assert len(summary["records"]) == 2 and summary["candidate_records"] == 0
assert (ROOT / "current/frontal_combat").resolve() == RUN
result = {"changed": changed, "unchanged_inputs": unchanged,
          "unchanged_game_inputs_count": sum(p.startswith("godot_project/") for p in unchanged),
          "tested_script_matches_delivery": True, "synthetic_records_excluded": True,
          "runtime_graphical_test_this_run": False,
          "user_experience_and_fullscreen_fps": "pending"}
(RUN / "data/delivery_check.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
print(json.dumps(result, ensure_ascii=False))
