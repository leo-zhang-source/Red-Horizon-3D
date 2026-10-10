#!/usr/bin/env python3
"""Read-only, independent integrity and schema audit of B46's fixed definitions."""

import hashlib
import json
from pathlib import Path


def project_root() -> Path:
    for parent in Path(__file__).resolve().parents:
        if (parent / "AGENTS.md").is_file():
            return parent
    raise RuntimeError("project AGENTS.md not found")


ROOT = project_root()
BATCH = Path(__file__).resolve().parent.parent
B46 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_2048_bridge_rule_precision_v46"
HANDOFF = B46 / "data/fixed_handoff.json"
SCHEMA = B46 / "data/evidence_schema.json"


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


handoff = json.loads(HANDOFF.read_text())
schema = json.loads(SCHEMA.read_text())
checks = []
for kind in ("files", "inputs"):
    for item in handoff[kind]:
        path = ROOT / item["path"]
        actual_sha = digest(path) if path.is_file() else None
        actual_bytes = path.stat().st_size if path.is_file() else None
        checks.append({
            "kind": kind,
            "path": item["path"],
            "sha256_match": actual_sha == item["sha256"],
            "bytes_match": actual_bytes == item["bytes"],
        })

role_names = [item["surface_role"] for item in schema["role_definitions"]]
table_names = list(schema["tables"])
for name, table in schema["tables"].items():
    assert table["records"] is None, name
    assert len(table["required"]) == len(set(table["required"])), name
    assert table["invariants"], name

expected_roles = {
    "original_bridge_lower", "original_bridge_upper",
    "completion_bridge_lower", "completion_bridge_upper",
    "side_lower_curve", "side_upper_curve", "bridge_vertical_band",
    "original_plate_lower", "original_plate_upper", "plate_exterior_vertical",
    "internal_bridge_plate", "foot_sole", "foot_upper_attachment",
    "foot_wall", "plate_foot_attachment",
}
required_tables = {
    "parameter_chart", "structural_node", "h_triangle",
    "side_chain", "world_chart", "completion_target", "role_mapping",
    "edge_classification_v2", "geometry_error", "storage_error",
    "thickness_pair", "volume_side_occupancy", "physical_checks",
}
frozen = schema["frozen_selection"]
alignment = schema["side_chain_alignment"]
limits = schema["error_limits_m"]
audit = {
    "mode": "read_only_definition_audit",
    "handoff_path": str(HANDOFF.relative_to(ROOT)),
    "handoff_sha256": digest(HANDOFF),
    "file_count": len(handoff["files"]),
    "input_count": len(handoff["inputs"]),
    "all_sha256_match": all(c["sha256_match"] for c in checks),
    "all_bytes_match": all(c["bytes_match"] for c in checks),
    "mismatches": [c for c in checks if not (c["sha256_match"] and c["bytes_match"])],
    "schema_mode": schema["mode"],
    "schema_role_count": len(role_names),
    "role_names_unique": len(role_names) == len(set(role_names)),
    "all_expected_roles": set(role_names) == expected_roles,
    "schema_tables": table_names,
    "all_required_tables": required_tables <= set(table_names),
    "all_records_null": all(t["records"] is None for t in schema["tables"].values()),
    "frozen_diagonal": frozen["diagonal"],
    "frozen_ear_key": frozen["ear_key"],
    "frozen_hole_bridge_key": frozen["hole_bridge_key"],
    "frozen_fallbacks": frozen["fallbacks"],
    "side_join_requirements": alignment["required_equal"],
    "side_z_equality_required": alignment["Z_equality_required"],
    "side_z_policy": alignment["Z_policy"],
    "candidate_scope": schema["candidate_scope"],
    "edge_classes": schema["edge_classes"],
    "error_limits_m": limits,
    "current_budget": schema["current_budget"],
    "current_executions": {
        key: handoff[key] for key in
        ("numeric_executions", "model_executions", "blender_executions", "render_executions")
    },
}
(BATCH / "data/static_definition_audit.json").write_text(
    json.dumps(audit, ensure_ascii=False, indent=2) + "\n"
)
print(json.dumps({k: v for k, v in audit.items() if k != "schema_tables"}, ensure_ascii=False))
assert audit["all_sha256_match"] and audit["all_bytes_match"]
assert audit["file_count"] == 17 and audit["input_count"] == 33
assert audit["schema_mode"] == "definition_only"
assert audit["role_names_unique"] and audit["all_expected_roles"]
assert audit["all_required_tables"] and audit["all_records_null"]
assert all(v == 0 for v in audit["current_budget"].values())
assert all(v == 0 for v in audit["current_executions"].values())
