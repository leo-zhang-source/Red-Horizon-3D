"""Static B44 packet and B27 saved-field audit; does not construct a new target."""
import hashlib
import json
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = next(p for p in HERE.parents if (p / "AGENTS.md").exists())
OUT = HERE.parents[1] / "data/static_binding_audit.json"
B44 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_2015_bridge_target_coherence_proposal_v44"
B27 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_0259_shield_local_bridge_proposal_v27/data/bridge_proposal_v3.json"


def sha(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


packet_file = B44 / "data/fixed_handoff.json"
packet_sha = sha(packet_file)
packet = json.loads(packet_file.read_text())
bad = []
for kind in ("files", "inputs"):
    for ref in packet[kind]:
        path = Path(ref["path"])
        if not path.is_absolute():
            path = ROOT / path
        actual = sha(path) if path.exists() else None
        if actual != ref["sha256"]:
            bad.append({"kind": kind, "path": ref["path"], "expected": ref["sha256"], "actual": actual})

bridge = json.loads(B27.read_text())
seams = {}
all_joins = []
for side, data in bridge["boundary_curves"].items():
    segments = data["segments"]
    joins = []
    for i, (left, right) in enumerate(zip(segments, segments[1:])):
        joins.append({
            "between": [i, i+1],
            "parameter_exact_equal": left["b"] == right["a"],
            "world_xy_exact_equal": left["world_b"] == right["world_a"],
            "height_exact_equal": left["zb"] == right["za"],
            "left_b": left["b"],
            "right_a": right["a"],
            "left_world_b": left["world_b"],
            "right_world_a": right["world_a"],
            "left_zb": left["zb"],
            "right_za": right["za"],
        })
    seams[side] = {"segment_count": len(segments), "joins": joins,
                   "all_ordered_positive": all(seg["b"] > seg["a"] for seg in segments),
                   "first_a": segments[0]["a"], "last_b": segments[-1]["b"],
                   "saved_length": data["length"]}
    all_joins.extend(joins)

def saved_rational(x):
    return Fraction(*float(x).as_integer_ratio())

max_height_jump = max(abs(saved_rational(j["left_zb"]) - saved_rational(j["right_za"])) for j in all_joins)

schema = json.loads((B44 / "data/evidence_schema_supplement_draft.json").read_text())
surfaces = bridge["surfaces"]
result = {
    "handoff_sha256": packet_sha,
    "file_references": len(packet["files"]),
    "input_references": len(packet["inputs"]),
    "hash_mismatches": bad,
    "B27_bridge_sha256": sha(B27),
    "saved_local_boundary_points": len(bridge["local_boundary"]),
    "saved_local_boundary_closed": bridge["local_boundary"][0] == bridge["local_boundary"][-1],
    "old_surface_count": len(surfaces),
    "three_world_and_parameter_vertices_each": all(len(s["bottom_vertices"]) == len(s["local_tw"]) == 3 for s in surfaces),
    "side_segments": seams,
    "side_join_count": len(all_joins),
    "side_parameter_join_equal_count": sum(j["parameter_exact_equal"] for j in all_joins),
    "side_XY_join_equal_count": sum(j["world_xy_exact_equal"] for j in all_joins),
    "side_Z_join_equal_count": sum(j["height_exact_equal"] for j in all_joins),
    "max_saved_Z_join_disagreement_exact_m": str(max_height_jump),
    "max_saved_Z_join_disagreement_m": float(max_height_jump),
    "schema_tables": len(schema["tables"]),
    "schema_definition_only": all(t["status"] == "definition_only" for t in schema["tables"].values()),
    "schema_actual_geometry_records": schema["actual_geometry_records"],
    "scope": "frozen SHA, record counts, literal saved-field equality and order only; no R/P/h/W/Q/K built",
}
OUT.write_text(json.dumps(result, indent=2))
print(json.dumps({k:v for k,v in result.items() if k != "side_segments"}, indent=2))
print("side_junction_mismatches", json.dumps({k:[j for j in v["joins"] if not all(j[x] for x in ("parameter_exact_equal", "world_xy_exact_equal", "height_exact_equal"))] for k,v in seams.items()}, indent=2))
assert packet_sha == "47e9fa177aae99f36a76aadefab00f7b033c34ce330c4b4afb04f250f5ec499c"
assert not bad and len(packet["files"]) == 16 and len(packet["inputs"]) == 10
assert len(surfaces) == 1840 and sum(x["segment_count"] for x in seams.values()) == 18
assert result["schema_definition_only"] and result["schema_actual_geometry_records"] is False
