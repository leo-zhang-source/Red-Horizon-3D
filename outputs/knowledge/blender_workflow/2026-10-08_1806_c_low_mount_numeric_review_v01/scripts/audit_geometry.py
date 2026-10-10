"""C independent actual-source and same-basis geometry audit of fixed B34 numbers."""
import json,math
from pathlib import Path
from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapely.strtree import STRtree

RUN=Path(__file__).resolve().parent.parent
ROOT=next(p for p in RUN.parents if (p/"AGENTS.md").is_file())
B=ROOT/"outputs/art/assets/mantis_lux/2026-10-08_1727_low_main_mount_proposal_v34/data"
F=json.loads((ROOT/"outputs/art/assets/mantis_lux/2026-10-08_0357_main_mount_numeric_proposal_v31/data/full_actual_geometry.json").read_text())
P=json.loads((B/"proposed_parameters.json").read_text())
E=json.loads((B/"seat_exact_domains.json").read_text())
O=json.loads((B/"proposed_optical_coordinates.json").read_text())
OLD=json.loads((B/"baseline_facet_check.json").read_text())


def xy_area(x):return (x[1][0]-x[0][0])*(x[2][1]-x[0][1])-(x[1][1]-x[0][1])*(x[2][0]-x[0][0])
def height(x,xy):
    a,b,c=x;den=xy_area(x)
    u=((xy[0]-a[0])*(c[1]-a[1])-(xy[1]-a[1])*(c[0]-a[0]))/den
    v=((b[0]-a[0])*(xy[1]-a[1])-(b[1]-a[1])*(xy[0]-a[0]))/den
    return a[2]+u*(b[2]-a[2])+v*(c[2]-a[2])
def zplane(plane,xy):return plane[0]*xy[0]+plane[1]*xy[1]+plane[2]
def pieces(g):
    if g.is_empty:return []
    if g.geom_type=="Polygon":return [g]
    if hasattr(g,"geoms"):return [p for x in g.geoms for p in pieces(x)]
    return []
def coords(g):
    for p in pieces(g):
        for xy in list(p.exterior.coords)[:-1]:yield xy
        for h in p.interiors:
            for xy in list(h.coords)[:-1]:yield xy
def triangles(obj):
    v=obj["vertices"]
    for i,t in enumerate(obj["triangles"]):
        x=[v[j] for j in t]
        if abs(xy_area(x))>1e-8:
            p=Polygon([q[:2] for q in x])
            if p.area>1e-8:yield i,x,p

checks={}
checks["frozen_scene_counts"] = len(F["current"])==1938 and len(F["restored"])==22 and len(P["body_ids"])==9 and P["expected_object_count"]==1938 and P["non_target_count"]==1913 and not P["new_ids"] and not P["removed_existing_ids"]
body_results={}
for n in P["body_ids"]:
    old=F["current"][n]
    new=O[n]
    delta=[tuple(b-a for a,b in zip(u,v)) for u,v in zip(old["vertices"],new["vertices"])]
    body_results[n]={"vertices":len(old["vertices"]),"triangles":len(old["triangles"]),"max_z_old":max(v[2] for v in old["vertices"]),"max_z_new":max(v[2] for v in new["vertices"]),"distinct_delta":sorted(set(delta)),"triangles_exact":old["triangles"]==new["triangles"]}
checks["nine_original_body_meshes_one_rigid_shift"] = len(body_results)==9 and all(r["distinct_delta"]==[(0.0,-8.0,0.0)] and r["triangles_exact"] for r in body_results.values())
checks["same_neutral_body_height"] = max(r["max_z_old"] for r in body_results.values())==max(r["max_z_new"] for r in body_results.values())==182.5
mounts={n:F["current"][n]["matrix"] for n in ("laser.mount","weapon.0.mount","weapon.1.mount")}
checks["three_mount_identity_stated_and_source_frozen"] = len(mounts)==3 and all(F["current"][n]["type"]=="EMPTY" for n in mounts)

# Actual B24 plinth: independent full upper/lower facet overlay, not a vertex-only proxy.
plinth=F["current"]["B14.laser.fitted_plinth"]
tris=list(triangles(plinth))
up=[q for q in tris if xy_area(q[1])>0]
down=[q for q in tris if xy_area(q[1])<0]
tree=STRtree([q[2] for q in down])
old_pairs=0;old_area=0.0;old_min=math.inf;old_max=-math.inf
for _,ux,upoly in up:
    for j in tree.query(upoly):
        _,dx,dpoly=down[int(j)]
        overlap=upoly.intersection(dpoly)
        for piece in pieces(overlap):
            if piece.area<1e-9:continue
            old_pairs+=1;old_area+=piece.area
            for xy in coords(piece):
                gap=height(ux,xy)-height(dx,xy)
                old_min=min(old_min,gap);old_max=max(old_max,gap)
checks["actual_B24_full_facet_same_basis"] = len(up)==len(down)==2026 and old_pairs==2026 and abs(old_area-6210.366371)<1e-4 and abs(old_max-22.141567230224837)<1e-5
foundation_old=F["current"]["B14.laser.foundation"]
foundation_top=max(v[2] for v in foundation_old["vertices"])
stack_pairs=0;stack_max=-math.inf
for _,fx,fp in triangles(foundation_old):
    if not all(abs(v[2]-foundation_top)<1e-6 for v in fx):continue
    for j in tree.query(fp):
        _,dx,dp=down[int(j)]
        intersection=fp.intersection(dp)
        for piece in pieces(intersection):
            if piece.area<1e-9:continue
            stack_pairs+=1
            for xy in coords(piece):stack_max=max(stack_max,foundation_top-height(dx,xy))
checks["B24_fixed_stack_separately_disclosed"] = stack_pairs>0 and abs(stack_max-24.141567230224666)<1e-5

# B34 analytical cells against source triangles extracted earlier from actual saved B24 scene.
source=[]
by_id={}
for n,obj in F["source_deck"].items():
    for i,x,p in triangles(obj):
        source.append((n,i,x,p))
        by_id[(n,i)]=(x,p)
source_tree=STRtree([x[3] for x in source])
foot=Polygon(P["fixed_seat"]["footprint"])
cells=[Polygon(q["polygon"]) for q in E["cells"]]
union=unary_union(cells)
sum_area=sum(p.area for p in cells)
cell_off_source=[];wrong_plane=[];higher_source=[];gap_values=[];thickness_values=[]
for record,poly in zip(E["cells"],cells):
    key=tuple(record["source_triangle"])
    sx,sp=by_id[key]
    off=poly.difference(sp).area
    if off>1e-5:cell_off_source.append([key,off])
    for xy in record["polygon"]:
        source_z=height(sx,xy)
        wrong=abs(zplane(record["bottom_plane"],xy)-(source_z+0.008))
        if wrong>1e-4:wrong_plane.append([key,list(xy),wrong])
        thickness_values.append(zplane(record["top_plane"],xy)-zplane(record["bottom_plane"],xy))
    for j in source_tree.query(poly):
        other=source[int(j)]
        shared=poly.intersection(other[3])
        for piece in pieces(shared):
            if piece.area<1e-8:continue
            for xy in coords(piece):
                real_z=height(other[2],xy)
                selected_z=zplane(record["bottom_plane"],xy)-0.008
                if real_z-selected_z>1e-4 and len(higher_source)<12:higher_source.append([key,[other[0],other[1]],list(xy),real_z-selected_z])
                gap_values.append(zplane(record["bottom_plane"],xy)-real_z)
checks["47_cells_exact_9216_footprint"] = len(cells)==47 and abs(foot.area-9216)<1e-7 and foot.difference(union).area<1e-5 and union.difference(foot).area<1e-5 and sum_area-union.area<1e-5
checks["each_cell_real_source_and_bottom_8mm"] = not cell_off_source and not wrong_plane and not higher_source and min(gap_values)>0.0078
checks["same_plinth_vertical_definition_below_limit"] = min(thickness_values)>0 and abs(max(thickness_values)-21.12379276045118)<1e-6 and max(thickness_values)<22.142 and old_max<22.142

# Full proposed foundation disk must be covered by actual source projections.
disk=Polygon(E["full_foundation_domain"]["domain"])
clip=[q[3].intersection(disk) for q in source if q[3].intersects(disk)]
covered=unary_union([p for p in clip if not p.is_empty])
foundation_missing=disk.difference(covered).area
checks["full_foundation_actual_source_footprint"] = abs(disk.area-4064.9668437475248)<1e-5 and foundation_missing<1e-5

result={"checks":checks,"passed":all(checks.values()),"body":body_results,"mount_matrices":mounts,
        "B24_actual_facet_overlay":{"upper_triangles":len(up),"lower_triangles":len(down),"overlap_pairs":old_pairs,"common_area_m2":old_area,"thickness_range_m":[old_min,old_max],"foundation_top_vs_plinth_bottom_pairs":stack_pairs,"B34_reported_stack_pairs":669,"combined_stack_max_m":stack_max,"pair_count_limit":"C polygon-area>1e-9 intersection enumeration gives a different count from B custom clipping; the required whole-stack maximum independently matches."},
        "B34_seat":{"cells":len(cells),"footprint_area_m2":foot.area,"union_area_m2":union.area,"sum_cell_area_m2":sum_area,"missing_area_m2":foot.difference(union).area,"outside_area_m2":union.difference(foot).area,"off_selected_source":cell_off_source[:12],"wrong_bottom_planes":wrong_plane[:12],"higher_source_examples":higher_source,"actual_gap_range_m":[min(gap_values),max(gap_values)],"thickness_range_m":[min(thickness_values),max(thickness_values)]},
        "foundation_source_footprint":{"area_m2":disk.area,"missing_area_m2":foundation_missing}}
(RUN/"data/geometry_audit.json").write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps({"passed":result["passed"],"checks":checks,"B24_max":old_max,"B34_max":max(thickness_values),"seat_gap_min":min(gap_values),"foundation_missing":foundation_missing}))
raise SystemExit(0 if result["passed"] else 1)
