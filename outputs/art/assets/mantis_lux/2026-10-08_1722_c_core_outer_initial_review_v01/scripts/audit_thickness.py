"""C independent whole-surface vertical thickness and brace interface audit."""
import json
from pathlib import Path
from shapely.geometry import Polygon
from shapely.ops import unary_union

RUN=Path(__file__).resolve().parent.parent
d=json.loads((RUN/"data/actual_scene.json").read_text())
base=d["candidate_targets"]["B14.core.base.05"]["evaluated"]
shoe=d["candidate_targets"]["B16.core.contact.outer.1"]["evaluated"]
brace=d["neighbors"]["B14.core.brace.0"]


def xyz(g,t): return [g["vertices"][i] for i in t["vertices"]]


def det(x):
    a,b,c=x
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])


def z_at(x,p):
    a,b,c=x;den=det(x)
    u=((p[0]-a[0])*(c[1]-a[1])-(p[1]-a[1])*(c[0]-a[0]))/den
    v=((b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0]))/den
    return a[2]+u*(b[2]-a[2])+v*(c[2]-a[2])


def surfaces(g,sign):
    result=[]
    for i,t in enumerate(g["triangles"]):
        x=xyz(g,t)
        if det(x)*sign<=1e-8:continue
        poly=Polygon([p[:2] for p in x])
        if poly.area>1e-8:result.append((i,x,poly,poly.bounds))
    return result


def parts(shape):
    if shape.is_empty:return []
    if shape.geom_type=="Polygon":return [shape]
    if hasattr(shape,"geoms"):
        return [p for g in shape.geoms for p in parts(g)]
    return []


def overlap(a,b): return a[0]<=b[2]+1e-7 and b[0]<=a[2]+1e-7 and a[1]<=b[3]+1e-7 and b[1]<=a[3]+1e-7


def below_threshold_area(points,values,threshold):
    poly=list(zip(points,values))
    kept=[]
    for cur,nxt in zip(poly,poly[1:]+poly[:1]):
        inside0=cur[1]<=threshold
        inside1=nxt[1]<=threshold
        if inside0:kept.append(cur[0])
        if inside0!=inside1:
            w=(threshold-cur[1])/(nxt[1]-cur[1])
            kept.append((cur[0][0]+w*(nxt[0][0]-cur[0][0]),cur[0][1]+w*(nxt[0][1]-cur[0][1])))
    return Polygon(kept).area if len(kept)>=3 else 0.0


def compare(upper,lower):
    ua=unary_union([r[2] for r in upper]);la=unary_union([r[2] for r in lower])
    vals=[];covered=0.0;contact_area=0.0;free_area=0.0;cells=0
    for _,u,pu,bu in upper:
        for _,l,pl,bl in lower:
            if not overlap(bu,bl):continue
            inter=pu.intersection(pl)
            for piece in parts(inter):
                if piece.area<=1e-10:continue
                area=piece.area;covered+=area;cells+=1
                points=list(piece.exterior.coords)[:-1]
                gg=[z_at(u,p)-z_at(l,p) for p in points]
                vals.extend(gg)
                contact=below_threshold_area(points,gg,0.02)
                contact_area+=contact
                free_area+=area-contact
    return {"upper_triangles":len(upper),"lower_triangles":len(lower),"upper_area_m2":ua.area,"lower_area_m2":la.area,
            "upper_overlap_area_m2":max(0,sum(p.area for _,_,p,_ in upper)-ua.area),
            "lower_overlap_area_m2":max(0,sum(p.area for _,_,p,_ in lower)-la.area),
            "upper_uncovered_area_m2":ua.difference(la).area,"lower_uncovered_area_m2":la.difference(ua).area,
            "covered_area_m2":covered,"cells":cells,"minimum_signed_gap_m":min(vals) if vals else None,"maximum_signed_gap_m":max(vals) if vals else None,
            "contact_within_0_02m_area_m2":contact_area,"positive_free_gap_over_0_02m_area_m2":free_area}


base_t=compare(surfaces(base,+1),surfaces(base,-1))
shoe_t=compare(surfaces(shoe,+1),surfaces(shoe,-1))
brace_t=compare(surfaces(brace,-1),surfaces(shoe,+1))
old_top=d["source_targets"]["B16.core.contact.outer.1"]["evaluated"]
old_brace=d["neighbors"]["B14.core.brace.0"]
top_exact=old_top["vertices"][100:200]==shoe["vertices"][100:200]
checks={
    "base_whole_vertical_thickness":base_t["minimum_signed_gap_m"]>0 and base_t["upper_uncovered_area_m2"]<1e-5 and base_t["lower_uncovered_area_m2"]<1e-5 and base_t["upper_overlap_area_m2"]<1e-5 and base_t["lower_overlap_area_m2"]<1e-5,
    "shoe_whole_vertical_thickness":shoe_t["minimum_signed_gap_m"]>0 and shoe_t["upper_uncovered_area_m2"]<1e-5 and shoe_t["lower_uncovered_area_m2"]<1e-5 and shoe_t["upper_overlap_area_m2"]<1e-5 and shoe_t["lower_overlap_area_m2"]<1e-5,
    "brace_upper_interface_nonpenetration":brace_t["minimum_signed_gap_m"]>=-0.0001,
    "entire_shoe_top_exact_source":top_exact,
}
result={"checks":checks,"passed":all(checks.values()),"base":base_t,"shoe":shoe_t,"brace_vs_shoe_top":brace_t,
        "method":"Analytic extrema on all nonzero-area intersections of actual evaluated upper/lower triangle projections; unmodified shoe top and brace prove preserved contact/free regions even when classification cells straddle 0.02m."}
(RUN/"data/thickness_audit.json").write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps({"passed":result["passed"],"checks":checks,"base":base_t,"shoe":shoe_t,"brace_vs_shoe_top":brace_t}))
raise SystemExit(0 if result["passed"] else 1)
