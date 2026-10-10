"""Static cross-table review aid for B40's proposed field dictionary."""
import json
from pathlib import Path

RUN = Path(__file__).resolve().parent.parent
ROOT = next(p for p in RUN.parents if (p / "AGENTS.md").is_file())
B = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_1852_shield_contract_completion_v40"
schema = json.loads((B / "data/evidence_schema_draft.json").read_text())
t = schema["tables"]
facts = json.loads((B / "data/saved_contract_facts.json").read_text())
checks = {
    "22_planned_tables_no_actual_records": len(t) == 22 and schema["contains_actual_geometry_records"] is False,
    "zero_current_budgets": schema["current_execution_budgets"] == {"numeric": 0, "model": 0},
    "four_parts_12_feet_1840_bridge_18_segments": len(facts["parts"]) == 4 and sum(len(p["foot_ids"]) for p in facts["parts"]) == 12 and facts["bridge_surface_count"] == 1840 and sum(facts["bridge_boundary_segments"].values()) == 18,
    "physical_and_reference_partitions_distinct": "internal_attachment" in t["partitions"]["fields"]["kind"] and "reference_domain" in t["partitions"]["fields"]["kind"] and "face_uv" in t["partitions"]["fields"]["kind"],
    "atlas_has_internal_attachment_but_finite_faces_do_not": "internal_attachment" in t["atlas_cells"]["fields"]["surface_role"] and "internal_attachment" not in t["finite_faces"]["fields"]["role"] and t["mappings"]["fields"]["face_id"] == "ID",
    "simulated_Eeval_nullable_storage_total_nonnullable": t["error_bounds"]["fields"]["Eeval_upper"] == "Q|null" and t["error_bounds"]["fields"]["storage_upper"] == "Q" and t["error_bounds"]["fields"]["total_upper"] == "Q",
    "plate_reference_kind_does_not_distinguish_upper_lower": "plate_declared" in t["references"]["fields"]["kind"] and "plate_upper" not in t["references"]["fields"]["kind"] and "plate_lower" not in t["references"]["fields"]["kind"],
    "topology_has_expected_M_hash_but_no_M_table": "expected_M_hash" in t["topology"]["fields"] and "expected_M" not in t,
    "all_pair_certificate_tables_present": all(x in t for x in ("pair_coverage", "pair_leaves", "containment", "topology", "edge_maps", "proof_triangles", "mappings")),
}
out = {"checks": checks, "passed": all(checks.values()), "meaning": "True means each stated static schema observation is confirmed; it does not label the proposal valid or invalid. The C report interprets the semantic gaps."}
(RUN / "data/schema_link_audit.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
print(json.dumps({"passed": out["passed"], "checks": checks}, ensure_ascii=False))
raise SystemExit(0 if out["passed"] else 1)
