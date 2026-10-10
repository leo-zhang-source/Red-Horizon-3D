"""Read-only artifact checks; these do not test future agent behavior."""
from pathlib import Path
import hashlib
import json

BATCH = Path(__file__).resolve().parent.parent
ROOT = next(p for p in Path(__file__).resolve().parents if (p / "AGENTS.md").is_file())
SKILL = Path.home() / ".codex/skills/blender-modular-workflow"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inventory():
    result = {}
    for base in [ROOT / "godot_project", ROOT / "outputs/art/assets/mantis_lux"]:
        for path in sorted(base.rglob("*")):
            if (path.is_file() and not any(p in path.parts for p in [".godot", "__pycache__"])
                    and path.name != ".DS_Store" and path.suffix != ".pyc"):
                result[str(path.relative_to(ROOT))] = digest(path)
    return result


checks = {}
sources = json.loads((BATCH / "data/source_files.json").read_text())["files"]
checks["all_source_backups_match_recorded_hashes"] = all(
    digest(BATCH / entry["backup"]) == entry["sha256"] for entry in sources.values()
)
protected = json.loads((BATCH / "data/protected_files.json").read_text())
current = inventory()
checks["protected_file_inventory_and_content_unchanged"] = current == protected
checks["installed_skill_equals_archived_delivery"] = all(
    digest(SKILL / rel) == digest(BATCH / "exports/blender-modular-workflow" / rel)
    for rel in ["SKILL.md", "references/multi-chat-production.md", "references/project-records.md"]
)
checks["plan_snapshot_current"] = digest(ROOT / "docs/BLENDER_MODELING_PLAN.md") == digest(BATCH / "reports/MODELING_PLAN_snapshot.md")
old = (BATCH / "backups/project/AGENTS.md").read_text()
new = (ROOT / "AGENTS.md").read_text()
start = "### 多聊天设计、部件制作与独立检查"
end = "### 工具职责与环境验证"
checks["AGENTS_changes_limited_to_multichat_section"] = (
    old.split(start)[0] == new.split(start)[0]
    and old.split(end, 1)[1] == new.split(end, 1)[1]
)
v07 = ROOT / "outputs/art/assets/mantis_lux/2026-10-06_2127_motion_design_v07"
coord = json.loads((v07 / "data/coordination.json").read_text())
state = json.loads((v07 / "data/state.json").read_text())
replay = json.loads((BATCH / "data/v07_process_replay.json").read_text())
checks["v07_replay_matches_source_roles_and_approval"] = (
    replay["A"] == coord["A"] and replay["B"] == coord["B"] and replay["C"] == coord["C"]
    and replay["user_design_review"] == state["validation"]["user_design_review"]
    and replay["independent_component_review"] == state["validation"]["independent_component_review"]
    and replay["checkpoint"] == state["accepted_checkpoint"]
)
checks["v07_recorded_model_hash_matches_file"] = digest(ROOT / state["accepted_checkpoint"]["path"]) == state["accepted_checkpoint"]["sha256"]
result = {
    "checks": checks,
    "all_passed": all(checks.values()),
    "protected_file_count": len(protected),
    "changed_or_missing_protected_files": [p for p, h in protected.items() if current.get(p) != h],
    "new_protected_scope_files": sorted(set(current) - set(protected)),
    "scope": "format/package/protected-file verification only; no independent review or agent-behavior test",
}
(BATCH / "data/package_check.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
print(json.dumps(result, ensure_ascii=False, indent=2))
raise SystemExit(0 if result["all_passed"] else 1)
