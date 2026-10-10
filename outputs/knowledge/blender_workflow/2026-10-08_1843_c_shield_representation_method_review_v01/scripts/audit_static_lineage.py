"""C static saved-object equality check; no geometry operation or replay."""
import json
from fractions import Fraction
from pathlib import Path

RUN = Path(__file__).resolve().parent.parent
ROOT = next(p for p in RUN.parents if (p / "AGENTS.md").is_file())
ASSET = ROOT / "outputs/art/assets/mantis_lux"
B39 = ASSET / "2026-10-08_1830_shield_representation_proposal_v39"
extract = json.loads((B39 / "data/lineage_saved_extract.json").read_text())


def read(rel):
    return json.loads((ASSET / rel).read_text())


def root_part(doc):
    return next(p for plate in doc["plates"].values() for p in plate["parts"] if p["id"] == "B26.root.1")


versions = {
    "B26_working_alias": root_part(read("2026-10-08_0225_shield_partition_proposal_v26/data/candidate_proposal.json")),
    "B26_v2": root_part(read("2026-10-08_0225_shield_partition_proposal_v26/data/candidate_proposal_v2.json")),
    "B27_v3": root_part(read("2026-10-08_0259_shield_local_bridge_proposal_v27/data/updated_proposal_v3.json")),
    "B27_final": root_part(read("2026-10-08_0259_shield_local_bridge_proposal_v27/data/updated_proposal_final_v3.json")),
}
raw = read("2026-10-08_0135_shield_source_probe_v23/data/source_geometry.json")
tri = raw["hull.upper"]["triangles"][131]
vertices = [raw["hull.upper"]["vertices"][j] for j in tri["vertex_indices"]]
graph = read("2026-10-08_1755_shield_full_domain_numeric_v37/data/graph_B26.root.1.json")
g4 = next(c for c in graph["constraints"] if c["id"] == "B26.root.1.source.0004")
piece = versions["B27_final"]["source_pieces"][4]
boundary = piece["polygon"]["boundary"]
if boundary[0] == boundary[-1]:
    boundary = boundary[:-1]
converted = [[[str(Fraction.from_float(float(v))) for v in point] for point in boundary]]
checks = {
    "all_four_root_source_piece_arrays_equal": all(v["source_pieces"] == versions["B27_final"]["source_pieces"] for v in versions.values()),
    "all_four_approved_root_outlines_equal": all(v["geometry"] == versions["B27_final"]["geometry"] for v in versions.values()),
    "source0004_saved_extract_matches_final": extract["source0004"] == piece and extract["frozen_outline"] == versions["B27_final"]["geometry"],
    "raw131_saved_extract_matches_source": extract["original_triangle"]["vertices"] == vertices and extract["original_triangle"]["vertex_indices"] == tri["vertex_indices"] and extract["original_triangle"]["polygon_index"] == tri["polygon_index"],
    "B37_source0004_constraint_matches_final_float_bits": g4["rings"] == converted and extract["graph_source0004"] == g4,
}
out = {"checks": checks, "passed": all(checks.values()), "scope": "Static JSON/float-bit equality only; no geometric area, height, nearest-source, or causal replay was performed.", "version_names": list(versions)}
(RUN / "data/static_lineage_audit.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
print(json.dumps({"passed": out["passed"], "checks": checks}, ensure_ascii=False))
raise SystemExit(0 if out["passed"] else 1)
