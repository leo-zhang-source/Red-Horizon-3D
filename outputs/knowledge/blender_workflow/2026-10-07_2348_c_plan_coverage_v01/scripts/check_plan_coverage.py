"""Read-only consistency summary for the P01-r1 planning handoff."""

import hashlib
import json
from pathlib import Path


ROOT = next(p for p in Path(__file__).resolve().parents if (p / "AGENTS.md").is_file())
PLAN = ROOT / "outputs/knowledge/blender_workflow/2026-10-07_2341_p_module_plan_v01"
release = json.loads((PLAN / "data/plan_release.json").read_text())
checks = []
for entry in release["files"]:
    path = ROOT / entry["path"]
    actual = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
    checks.append({"path": entry["path"], "exists": path.is_file(), "sha_matches": actual == entry["sha256"]})

ownership = json.loads((PLAN / "data/module_ownership.json").read_text())
inputs = json.loads((PLAN / "data/inputs.json").read_text())
interfaces = json.loads((PLAN / "data/interfaces.json").read_text())
candidate_groups = ownership.get("candidate_objects", {})
names_by_group = {key: {item["name"] for item in value} for key, value in candidate_groups.items()}
intersections = {
    f"{a}/{b}": sorted(names_by_group[a] & names_by_group[b])
    for a in names_by_group
    for b in names_by_group
    if a < b and names_by_group[a] & names_by_group[b]
}
protected = {name for name in ownership.get("protected_ids", []) if isinstance(name, str)}
replacement_groups = ownership.get("authorized_legacy_replacement_candidates", {})
removed = {name for group in replacement_groups.values() for name in group if isinstance(name, str)}
summary = {
    "release_status": release.get("status"),
    "release_file_checks": checks,
    "ownership_top_level_keys": sorted(ownership),
    "ownership_group_counts": {key: len(value) for key, value in candidate_groups.items()},
    "ownership_group_overlaps": intersections,
    "ownership_protected_count": len(protected),
    "ownership_legacy_removal_count": len(removed),
    "ownership_partition_total": len(protected | removed),
    "protected_removed_overlap": sorted(protected & removed),
    "ext_rcs_protected_names": sorted(name for name in protected if name.startswith("ext.rcs.")),
    "ext_rcs_removed_names": sorted(name for name in removed if name.startswith("ext.rcs.")),
    "repair_skin_protected_names": sorted(name for name in protected if name.startswith("ext.repair_skin.")),
    "repair_skin_removed_names": sorted(name for name in removed if name.startswith("ext.repair_skin.")),
    "inputs_top_level_keys": sorted(inputs),
    "interfaces_top_level_keys": sorted(interfaces),
}
print(json.dumps(summary, ensure_ascii=False, indent=2))
