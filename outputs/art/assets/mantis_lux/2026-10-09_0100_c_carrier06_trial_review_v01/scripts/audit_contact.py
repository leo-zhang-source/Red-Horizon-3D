"""C whole-domain XY and source-contact audit of independently reopened P38 meshes."""
import json
import math
from pathlib import Path

from shapely.geometry import Polygon
from shapely.ops import unary_union

RUN = Path(__file__).resolve().parent.parent
DATA = json.loads((RUN / "data/actual_scene.json").read_text())
TARGET = "B16.core.contact.carrier.06"
BASE = "B14.core.base.06"
BACKING = "B16.core.band_backing.06"


def triangle(g, entry):
    return [g["vertices"][i] for i in entry["vertices"]]


def area2(x):
    return (x[1][0]-x[0][0])*(x[2][1]-x[0][1])-(x[1][1]-x[0][1])*(x[2][0]-x[0][0])


def plane_z(x, xy):
    a,b,c=x
    den=area2(x)
    assert abs(den)>1e-9
    u=((xy[0]-a[0])*(c[1]-a[1])-(xy[1]-a[1])*(c[0]-a[0]))/den
    v=((b[0]-a[0])*(xy[1]-a[1])-(b[1]-a[1])*(xy[0]-a[0]))/den
    return a[2]+u*(b[2]-a[2])+v*(c[2]-a[2])


def pieces(g, predicate):
    out=[]
    for i,t in enumerate(g["triangles"]):
        x=triangle(g,t)
        if not predicate(x):
            continue
        p=Polygon([v[:2] for v in x])
        if p.area>1e-8:
            out.append((i,x,p,p.bounds))
    return out


def areal(g):
    if g.is_empty:return []
    if g.geom_type=="Polygon":return [g]
    if hasattr(g,"geoms"):
        return [p for part in g.geoms for p in areal(part)]
    return []


def boxhit(a,b):
    return a[0]<=b[2]+1e-7 and b[0]<=a[2]+1e-7 and a[1]<=b[3]+1e-7 and b[1]<=a[3]+1e-7


def disk_metrics(rows):
    shapes=[r[2] for r in rows]
    u=unary_union(shapes) if shapes else Polygon()
    return u, {"triangles":len(rows),"area_m2":u.area,"raw_area_m2":sum(p.area for p in shapes),"overlap_area_m2":sum(p.area for p in shapes)-u.area,
               "components":len(areal(u)),"holes":sum(len(p.interiors) for p in areal(u))}


def overlay(target, sources, signed_gap, nominal):
    accepted=[]; gaps=[]; penetrating=[]; pair_count=0; used=set(); source_coverage={}
    for ti,tx,tp,tb in target:
        covered=[]
        for si,sx,sp,sb in sources:
            if not boxhit(tb,sb):continue
            q=tp.intersection(sp)
            for poly in areal(q):
                if poly.area<=1e-9:continue
                pair_count+=1
                values=[signed_gap(tx,sx,p) for p in poly.exterior.coords]
                if min(values)<-1e-4:
                    penetrating.append({"target_triangle":ti,"source_triangle":si,"minimum_gap_m":min(values)})
                if max(abs(v-nominal) for v in values)<=1e-4 and min(values)>=0 and max(values)<=.02:
                    accepted.append(poly);covered.append(poly);gaps.extend(values);used.add(si)
        source_coverage[ti]=tp.difference(unary_union(covered)).area if covered else tp.area
    whole=unary_union([r[2] for r in target]) if target else Polygon()
    accepted_union=unary_union(accepted) if accepted else Polygon()
    return {"target_triangle_count":len(target),"source_triangle_count":len(sources),"overlap_pieces_tested":pair_count,"near_source_ids":sorted(used),
            "near_source_count":len(used),"missing_area_m2":whole.difference(accepted_union).area,
            "largest_one_triangle_missing_area_m2":max(source_coverage.values(),default=0),
            "min_gap_m":min(gaps,default=None),"max_gap_m":max(gaps,default=None),"penetration_examples":penetrating[:8],"penetration_count":len(penetrating)}


old=DATA["source_targets"][TARGET]["evaluated"]
new=DATA["candidate_targets"][TARGET]["evaluated"]
base=DATA["neighbors"][BASE]
backing=DATA["neighbors"][BACKING]
top_rule=lambda x:abs(area2(x))>1e-8 and all(abs(v[2]-239.0)<=1e-4 for v in x)
low_rule=lambda x:abs(area2(x))>1e-8 and max(v[2] for v in x)<238.9999
old_top,old_low=pieces(old,top_rule),pieces(old,low_rule)
top,low=pieces(new,top_rule),pieces(new,low_rule)
base_upper=pieces(base,lambda x:area2(x)>1e-8)
backing_lower=pieces(backing,lambda x:area2(x)<-1e-8)
old_u,old_m=disk_metrics(old_top)
top_u,top_m=disk_metrics(top)
low_u,low_m=disk_metrics(low)
bottom=overlay(low,base_upper,lambda a,b,p:plane_z(a,p)-plane_z(b,p),.005)
upper=overlay(top,backing_lower,lambda a,b,p:plane_z(b,p)-plane_z(a,p),.005004883)
unknown=[]
known={i for i,_,_,_ in top+low}
for i,t in enumerate(new["triangles"]):
    if i in known:continue
    x=triangle(new,t)
    if abs(area2(x))>1e-8:unknown.append(i)
checks={
 "top_bottom_present":bool(top) and bool(low),
 "top_bottom_one_piece_no_holes":top_m["components"]==low_m["components"]==1 and top_m["holes"]==low_m["holes"]==0,
 "top_bottom_no_projected_overlap":max(top_m["overlap_area_m2"],low_m["overlap_area_m2"])<=1e-6,
 "same_top_bottom_domain":top_u.symmetric_difference(low_u).area<=1e-5 and top_u.boundary.hausdorff_distance(low_u.boundary)<=1e-4,
 "original_footprint_preserved":top_u.symmetric_difference(old_u).area<=1e-5 and top_u.boundary.hausdorff_distance(old_u.boundary)<=1e-4,
 "top_z239_flat":len(top)>0 and all(abs(v[2]-239.0)<=1e-4 for _,x,_,_ in top for v in x),
 "positive_vertical_thickness":len(low)>0 and all(v[2]<238.9999 for _,x,_,_ in low for v in x),
 "bottom_full_source_contact":bottom["missing_area_m2"]<=1e-5 and bottom["largest_one_triangle_missing_area_m2"]<=1e-6 and bottom["min_gap_m"] is not None and bottom["min_gap_m"]>=.0049 and bottom["max_gap_m"]<=.0051 and bottom["penetration_count"]==0,
 "top_full_backing_contact":upper["missing_area_m2"]<=1e-5 and upper["largest_one_triangle_missing_area_m2"]<=1e-6 and upper["min_gap_m"] is not None and upper["min_gap_m"]>=.004904883 and upper["max_gap_m"]<=.005104883 and upper["penetration_count"]==0,
}
result={"checks":checks,"passed":all(checks.values()),"old_top":old_m,"candidate_top":top_m,"candidate_bottom":low_m,
        "top_bottom_symmetric_difference_m2":top_u.symmetric_difference(low_u).area,"source_footprint_symmetric_difference_m2":top_u.symmetric_difference(old_u).area,
        "source_footprint_boundary_hausdorff_m":top_u.boundary.hausdorff_distance(old_u.boundary),
        "top_bottom_boundary_hausdorff_m":top_u.boundary.hausdorff_distance(low_u.boundary),
        "unclassified_sloped_triangles":unknown[:20],"bottom_to_base":bottom,"top_to_backing":upper,
        "method":"Independent XY triangle union and full area overlay; source and candidate records come from C Blender reopen. Each accepted clipped polygon has affine gap checked at every vertex, proving its full polygon gap bound. Far source layers are not counted as contact; any positive-area source above target is reported as penetration."}
(RUN/"data/contact_audit.json").write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps({"checks":checks,"top":top_m,"bottom":low_m,"bottom_contact":bottom,"top_contact":upper}))
raise SystemExit(0 if result["passed"] else 1)
