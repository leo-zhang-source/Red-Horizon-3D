"""C read-only recomputation from B35 frozen incident trace, without replaying compiler."""
import hashlib
import json
import math
from pathlib import Path

from shapely.geometry import LineString, Point, Polygon, shape

RUN=Path(__file__).resolve().parent.parent
ROOT=next(p for p in RUN.parents if (p/"AGENTS.md").is_file())
trace=json.loads((ROOT/"outputs/art/assets/mantis_lux/2026-10-08_1733_trace_evidence_repair_v35/data/incident_trace.json").read_text())


def geom(record):
    return shape(record["geometry"]) if record and record.get("representation_status")=="represented" else None


def close(a,b,tol=1e-9):
    return math.isclose(a,b,abs_tol=tol,rel_tol=tol)


def plane_z(coef,xy):
    return coef[0]*xy[0]+coef[1]*xy[1]+coef[2]


checks={}
node=Point(trace["world_xy"])
grid=trace["grid_m"]
checks["same_frozen_failed_node"] = trace["status"]=="expected_failed_assertion_reproduced_and_stopped" and trace["part_id"]=="B26.root.1" and trace["world_xy"]==[572.4270629882812,-155.94488525390625] and all(close(i*grid,w,1e-10) for i,w in zip(trace["integer_xy"],trace["world_xy"]))
heights={int(k):v for k,v in trace["incident_heights"].items()}
checks["same_failed_field_spread"] = set(heights)=={48,49} and close(max(heights.values())-min(heights.values()),trace["spread_m"],1e-12) and close(trace["spread_m"],0.07573994237563397,1e-12) and trace["unchanged_threshold_m"]==0.0001
checks["stop_and_budget_trace_flags"] = trace["model_created"] is False and trace["compiler_advanced_past_assertion"] is False and trace["alternative_algorithm_executed"] is False and not trace["input_hash_mismatches_after"]
approved_root=geom(trace["root_domain"])
snapped_root=geom(trace["snapped_root_domain"])
root_membership=trace["failed_node_root_membership"]
checks["root_boundary_membership"] = (not approved_root.covers(node) and not snapped_root.covers(node) and close(approved_root.distance(node),root_membership["original_distance"],1e-9) and close(snapped_root.distance(node),root_membership["snapped_distance"],1e-9))

expected={"root.cell.0020":48,"root.cell.0021":49}
cells={c["cell_id"]:c for c in trace["incident_cells"]}
checks["two_actual_incident_cells"] = set(cells)==set(expected) and trace["incident_source_indices_with_duplicates"]==[48,49] and trace["incident_source_indices_unique"]==[48,49]
cell_results={}
all_edges=[]
edge_candidate_rechecks=0
edge_candidate_mismatches=[]
for name,index in expected.items():
    c=cells[name]
    poly=geom(c["polygon"])
    rep=Point(c["representative_xy"])
    selected=next(r for r in c["source_memberships"] if r["index"]==index)
    domain=geom(selected["approved_domain"])
    raw=Polygon([v[:2] for v in selected["raw_triangle_vertices"]])
    outside=poly.difference(domain).area
    outside_root=poly.difference(approved_root).area
    outside_snap=poly.difference(snapped_root).area
    selected_rep=selected["representative"]
    selected_node=selected["failed_node"]
    field_node=plane_z(selected["bottom_plane"],trace["world_xy"])
    field_rep=plane_z(selected["bottom_plane"],c["representative_xy"])
    raw_rep=raw.covers(rep)
    raw_node=raw.covers(node)
    checks[name+" geometry"] = (poly.is_valid and close(poly.area,c["polygon"]["area"],1e-8) and poly.covers(rep) and poly.covers(node) and c["representative_inside_cell"] and len(c["raw_integer_ring"])==len(c["dense_integer_ring"]) and all(all(close(a*grid,b,1e-10) for a,b in zip(pair,world)) for pair,world in zip(c["dense_integer_ring"],c["dense_world_ring"])))
    checks[name+" selected_by_nearest"] = c["selection_branch"]=="nearest" and c["selected_source_index"]==index and c["cover_indices"]==[] and c["tree_hits"]==[index] and c["foot_code"]==0
    checks[name+" domain_and_height"] = (not domain.covers(rep) and not domain.covers(node) and close(domain.distance(rep),selected_rep["distance_m"],1e-9) and close(domain.distance(node),selected_node["distance_m"],1e-9) and close(field_rep,selected_rep["plane_bottom_z"],1e-9) and close(field_node,selected_node["plane_bottom_z"],1e-9) and close(field_node,heights[index],1e-9) and raw_rep==selected["raw_domain_representative"]["covers"] and raw_node==selected["raw_domain_node"]["covers"])
    checks[name+" area_outside"] = (close(outside,c["cell_area_outside_chosen_approved_domain"],1e-8) and close(outside_root,c["cell_area_outside_approved_root"],1e-8) and close(outside_snap,c["cell_area_outside_snapped_root"],1e-8))
    cell_results[name]={"selected_source":index,"area_m2":poly.area,"representative_distance_from_approved_domain_m":domain.distance(rep),"node_distance_from_approved_domain_m":domain.distance(node),"cell_area_outside_chosen_domain_m2":outside,"fraction_outside_chosen_domain":outside/poly.area,"cell_area_outside_approved_root_m2":outside_root,"cell_area_outside_snapped_root_m2":outside_snap,"raw_triangle_representative_covers":raw_rep,"raw_triangle_node_covers":raw_node,"field_at_node_m":field_node}
    for edge in c["incident_edges"]:
        line=LineString(edge["world_endpoints"])
        all_edges.append((name,line))
        if not close(line.length,edge["length_m"],1e-9):
            edge_candidate_mismatches.append([name,"edge length",edge["length_m"],line.length])
        for p in edge["provenance_candidates"]:
            if p["pre_union"]["representation_status"]!="represented":
                if not (p["exact_overlap_length"] is None and p["min_distance"] is None and p["provenance_status"]=="unmatched_missing_empty_or_unsupported_metadata"):
                    edge_candidate_mismatches.append([name,"missing metadata claimed spatial value",p.get("line_index")])
                continue
            src=geom(p["pre_union"])
            if src is None:continue
            edge_candidate_rechecks+=1
            exact=line.intersection(src).length
            residual=line.difference(src.buffer(grid*1.5)).length
            dist=line.distance(src)
            for key,calculated in (("exact_overlap_length",exact),("edge_length_not_within_1_5_grid_buffer",residual),("min_distance",dist)):
                if not close(calculated,p[key],1e-7):edge_candidate_mismatches.append([name,p.get("line_index"),key,p[key],calculated])

checks["cell0020_long_extrapolation"] = cell_results["root.cell.0020"]["node_distance_from_approved_domain_m"]>2.22 and cell_results["root.cell.0020"]["representative_distance_from_approved_domain_m"]<1e-5 and cell_results["root.cell.0020"]["fraction_outside_chosen_domain"]>0.88
checks["cell0021_approaches_approved_edge"] = cell_results["root.cell.0021"]["node_distance_from_approved_domain_m"]<0.0001 and cell_results["root.cell.0021"]["representative_distance_from_approved_domain_m"]<2e-5 and cell_results["root.cell.0021"]["fraction_outside_chosen_domain"]>0.66
shared=geom(cells["root.cell.0020"]["polygon"]).boundary.intersection(geom(cells["root.cell.0021"]["polygon"]).boundary)
checks["actual_short_shared_edge"] = close(shared.length,0.0000863167457503,1e-9)
checks["represented_edge_metrics_recomputed"] = edge_candidate_rechecks>0 and not edge_candidate_mismatches

unrep=trace["unrepresented_line_metadata"]
checks["four_none_provenance_preserved"] = [x["line_index"] for x in unrep]==[6,31,37,46] and all(x["pre_union"]["representation_status"]=="missing_none" and x["pre_union"]["geometry"] is None and x.get("original") for x in unrep)
checks["B27_bridge_distant"] = trace["B27_bridge_distance_m"]>270 and trace["B27_bridge_distance_m"]<271

result={"checks":checks,"passed":all(checks.values()),"cell_recomputation":cell_results,
        "shared_edge_m":shared.length,"edge_candidate_rechecks":edge_candidate_rechecks,"edge_candidate_mismatches":edge_candidate_mismatches,
        "unrepresented_line_indices":[x["line_index"] for x in unrep],
        "limits":"Final network geometry is not serialized in the trace, so C independently recomputes cell boundaries and recorded represented pre_union candidate metrics, not the reported whole-network overlap or unique ancestor chain. Only this failed event is captured; no replacement method or model was run."}
(RUN/"data/trace_audit.json").write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps({"passed":result["passed"],"checks":checks,"cells":cell_results,"edge_candidate_rechecks":edge_candidate_rechecks,"edge_candidate_mismatches":edge_candidate_mismatches}))
raise SystemExit(0 if result["passed"] else 1)
