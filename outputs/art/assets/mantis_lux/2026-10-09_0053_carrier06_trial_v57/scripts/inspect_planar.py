"""Read-only planar feasibility summary from the frozen B36 extraction."""
import json
from pathlib import Path
from shapely.geometry import Polygon
from shapely.ops import unary_union

here = Path(__file__).resolve().parent.parent
root = next(p for p in here.parents if (p / "AGENTS.md").exists())
source = root / "outputs/art/assets/mantis_lux/2026-10-08_1741_core_checkpoint_sector06_probe_v36/data"
actual = json.loads((source / "actual_sector06.json").read_text())
stats = json.loads((source / "completed_scope_stats.json").read_text())
carrier = actual["B16.core.contact.carrier.06"]["evaluated"]
base = actual["B14.core.base.06"]["evaluated"]
top = unary_union([Polygon(t["xy"]) for t in carrier["triangles"] if t["role"] == "upper" and max(abs(p[2] - 239) for p in t["xyz"]) < 1e-5])
sources = [base["triangles"][i] for i in stats["carrier_local_support_source_face_ids"]]
cells = [top.intersection(Polygon(t["xy"])) for t in sources]
covered = unary_union(cells)
out = {"top_type": top.geom_type, "top_valid": top.is_valid, "top_area": top.area, "top_holes": len(top.interiors) if top.geom_type == "Polygon" else None, "top_boundary_vertices": len(top.exterior.coords) if top.geom_type == "Polygon" else None, "source_count": len(sources), "nonempty_cells": sum(c.area > 1e-10 for c in cells), "cell_area_sum": sum(c.area for c in cells), "covered_area": covered.area, "uncovered_area": top.difference(covered).area, "overlap_area": sum(c.area for c in cells) - covered.area, "cell_types": sorted(set(c.geom_type for c in cells)), "cell_holes": sum(len(c.interiors) for c in cells if c.geom_type == "Polygon")}
(here / "data/planar_feasibility.json").write_text(json.dumps(out, indent=2) + "\n")
print(json.dumps(out))
