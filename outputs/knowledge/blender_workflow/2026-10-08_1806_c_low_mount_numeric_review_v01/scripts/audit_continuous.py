"""C audits sweep-bound coverage/math and actual source-envelope clip without B replay."""
import json,math
from collections import Counter,defaultdict
from pathlib import Path
from shapely.geometry import Polygon
from shapely.ops import unary_union

RUN=Path(__file__).resolve().parent.parent
ROOT=next(p for p in RUN.parents if (p/"AGENTS.md").is_file())
B=ROOT/"outputs/art/assets/mantis_lux/2026-10-08_1727_low_main_mount_proposal_v34/data"
F=json.loads((ROOT/"outputs/art/assets/mantis_lux/2026-10-08_0357_main_mount_numeric_proposal_v31/data/full_actual_geometry.json").read_text())
P=json.loads((B/"proposed_parameters.json").read_text())
O=json.loads((B/"proposed_optical_coordinates.json").read_text())
E=json.loads((B/"continuous_envelope.json").read_text())
X=json.loads((B/"source_exclusion.json").read_text())
FE=json.loads((B/"frame_source_envelope.json").read_text())
H=json.loads((B/"baseline_facet_check.json").read_text())
manifest=json.loads((ROOT/"outputs/art/assets/mantis_lux/2026-10-08_0201_main_seat_repair_v24/data/scene_manifest_correction1.json").read_text())
owned=set(manifest["objects"])
external={n:d for n,d in F["current"].items() if n not in owned and d["type"]=="MESH"}
external.update({n:d for n,d in F["restored"].items() if d["type"]=="MESH"})
external_triangles=sum(len(d["triangles"]) for d in external.values())
checks={"complete_actual_external_context":len(F["current"])==1938 and len(F["restored"])==22 and len(external)==1857 and external_triangles==96573 and any(n.startswith("ext.entry") for n in external)}

yaw_grid={(a,a+5) for a in range(-25,25,5)}
pitch_grid={(i*2.5,(i+1)*2.5) for i in range(8)}
rows=E["interval_records"]
part_counts=Counter(r["part"] for r in rows)
groups=defaultdict(set)
duplicate=0
for r in rows:
    pair=(tuple(r["yaw"]),tuple(r["pitch"]))
    if pair in groups[r["part"]]:duplicate+=1
    groups[r["part"]].add(pair)
body_expected={(y,p) for y in yaw_grid for p in pitch_grid}
support_expected={(y,(0,0)) for y in yaw_grid}
checks["all_810_exact_yaw_pitch_cells"] = len(rows)==810 and duplicate==0 and set(groups)==set(P["body_ids"])|({n for n in groups if n not in P["body_ids"]}) and len(groups)==18 and all(groups[n]==body_expected for n in P["body_ids"]) and all(groups[n]==support_expected for n in groups if n not in P["body_ids"])
checks["recorded_surface_certificates_have_no_unresolved"] = not E["unresolved"] and all(r["uncertified_pairs"]==0 for r in rows) and sum(r["broad_pairs"] for r in rows)==58809 and abs(max(r["error_bound_m"] for r in rows)-0.19037044875522185)<1e-10

pitch_root=P["roots"]["pitch"]
yaw_root=P["roots"]["yaw"]
body_error=[]
for n in P["body_ids"]:
    rp=max(math.dist(v,pitch_root) for v in O[n]["vertices"])
    ry=rp+abs(pitch_root[1]-yaw_root[1])
    expected=ry*math.radians(5)**2/8+rp*math.radians(2.5)**2/8
    for row in rows:
        if row["part"]==n:body_error.append((n,expected,row["error_bound_m"]))
frame_error=P["yaw_frame"]["ellipse"][0]*math.radians(5)**2/8
checks["body_and_frame_R_angle_squared_over_8"] = all(abs(a-b)<1e-10 for _,a,b in body_error) and all(abs(r["error_bound_m"]-frame_error)<1e-10 for r in rows if r["part"]==P["yaw_frame"]["id"])

def height(x,xy):
    a,b,c=x;den=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    u=((xy[0]-a[0])*(c[1]-a[1])-(xy[1]-a[1])*(c[0]-a[0]))/den
    v=((b[0]-a[0])*(xy[1]-a[1])-(b[1]-a[1])*(xy[0]-a[0]))/den
    return a[2]+u*(b[2]-a[2])+v*(c[2]-a[2])
def parts(g):
    if g.is_empty:return []
    if g.geom_type=="Polygon":return [g]
    if hasattr(g,"geoms"):return [p for x in g.geoms for p in parts(x)]
    return []
envelope=Polygon(FE["envelope"]["domain"])
clips=[];max_z=-math.inf;highest=None
for n,obj in F["source_deck"].items():
    v=obj["vertices"]
    for i,ids in enumerate(obj["triangles"]):
        xyz=[v[j] for j in ids]
        poly=Polygon([q[:2] for q in xyz])
        if poly.area<=1e-8 or not poly.intersects(envelope):continue
        clip=poly.intersection(envelope)
        for piece in parts(clip):
            if piece.area<1e-9:continue
            clips.append(piece)
            for xy in list(piece.exterior.coords)[:-1]:
                z=height(xyz,xy)
                if z>max_z:max_z=z;highest=(n,i,xy)
coverage=unary_union(clips)
missing=envelope.difference(coverage).area
checks["frame_source_gap_actual_clipped_domain"] = abs(max_z-80.90130781043149)<1e-5 and abs(84.5-max_z-3.59869218956851)<1e-5 and abs(missing-316.84531158913427)<1e-4
checks["source_exclusion_flags_not_hidden"] = len(X["unresolved"])==20 and {r["part"] for r in X["unresolved"]}=={P["yaw_frame"]["id"]} and FE["whole_interval_frame_source_gap_lower_bound"]>0
checks["open_hull_not_claimed_closed"] = H["hull_upper_exact_coordinate_topology"]["non_two_incidence_edges_after_exact_identity"]==533 and H["hull_upper_exact_coordinate_topology"]["closure"] is False
out={"checks":checks,"passed":all(checks.values()),"external":{"mesh_count":len(external),"triangle_count":external_triangles,"restored_count":len(F["restored"])},"intervals":{"rows":len(rows),"part_counts":dict(part_counts),"candidate_pairs":sum(r["broad_pairs"] for r in rows),"max_error_m":max(r["error_bound_m"] for r in rows),"body_error_mismatches":[x for x in body_error if abs(x[1]-x[2])>=1e-10],"frame_expected_error_m":frame_error},"source_envelope":{"area_m2":envelope.area,"missing_original_source_projection_m2":missing,"highest_actual_source_z_m":max_z,"highest_source":highest,"frame_lower_z_m":84.5,"actual_domain_gap_m":84.5-max_z},"limit":"This verifies the mathematical sufficiency pattern and frozen coverage/error records but does not independently recompute all 58,809 SAT pair witnesses, future float32 mesh, or internal joints."}
(RUN/"data/continuous_audit.json").write_text(json.dumps(out,indent=2)+"\n")
print(json.dumps({"passed":out["passed"],"checks":checks,"highest_source_z":max_z,"missing_source_area":missing,"external_meshes":len(external)}))
raise SystemExit(0 if out["passed"] else 1)
