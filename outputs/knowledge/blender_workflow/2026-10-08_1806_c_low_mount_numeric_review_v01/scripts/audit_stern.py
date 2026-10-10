"""C exact finite-vertex trigonometric stern extent and actual source projection audit."""
import json,math
from pathlib import Path
from shapely.geometry import Polygon,Point,box
from shapely.ops import unary_union

RUN=Path(__file__).resolve().parent.parent
ROOT=next(p for p in RUN.parents if (p/"AGENTS.md").is_file())
B=ROOT/"outputs/art/assets/mantis_lux/2026-10-08_1727_low_main_mount_proposal_v34/data"
P=json.loads((B/"proposed_parameters.json").read_text())
D=json.loads((B/"continuous_stern_boundary_proof.json").read_text())
F=json.loads((ROOT/"outputs/art/assets/mantis_lux/2026-10-08_0357_main_mount_numeric_proposal_v31/data/full_actual_geometry.json").read_text())
N=P["interfaces"]["radius_segments"]
ax,by=P["yaw_frame"]["ellipse"]
cy=P["roots"]["yaw"][1]
lo,hi=map(math.radians,P["world_yaw"])
extrema=[]
for i in range(N):
    phi=2*math.pi*i/N
    x,y=ax*math.cos(phi),by*math.sin(phi)
    candidates=[lo,hi]
    s=math.atan2(x,y)
    candidates += [s+k*math.pi for k in range(-2,3) if lo<s+k*math.pi<hi]
    for t in candidates:
        X=x*math.cos(t)-y*math.sin(t)
        Y=cy+x*math.sin(t)+y*math.cos(t)
        extrema.append((Y,X,i,math.degrees(t)))
minimum=min(extrema)
maximum=max(extrema)
xabs=max(abs(v[1]) for v in extrema)

def z_at(tri,p):
    a,b,c=tri
    den=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    u=((p[0]-a[0])*(c[1]-a[1])-(p[1]-a[1])*(c[0]-a[0]))/den
    v=((b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0]))/den
    return a[2]+u*(b[2]-a[2])+v*(c[2]-a[2])

required=box(-64,-825,64,maximum[0])
below=box(-64,minimum[0],64,-825)
source_polys=[]
all_tri=[]
for n,obj in F["source_deck"].items():
    v=obj["vertices"]
    for idx,ids in enumerate(obj["triangles"]):
        xyz=[v[j] for j in ids]
        poly=Polygon([q[:2] for q in xyz])
        if poly.area<=1e-8:continue
        all_tri.append((n,idx,xyz,poly))
        if poly.intersects(required) or poly.intersects(below):source_polys.append(poly)
union=unary_union(source_polys)
missing=required.difference(union).area
below_overlap=below.intersection(union).area
critical=[]
for row in D["critical_cases"]:
    p=(row["xy"][0],-825)
    heights=[(z_at(x,p),n,i) for n,i,x,poly in all_tri if poly.buffer(1e-7).covers(Point(p))]
    critical.append({"reported":row,"source_heights_at_boundary":sorted(heights,reverse=True)[:8]})
checks={
    "64_vertex_complete_trig_interval":len(extrema)>=2*N and abs(minimum[0]-(-828.6329235045129))<1e-8 and abs(maximum[0]-(-749.3670764954871))<1e-8 and xabs<=64+1e-8,
    "actual_source_rectangle_covered":abs(required.area-9681.014208577642)<1e-5 and missing<1e-5,
    "no_real_source_below_minus825":below_overlap<1e-7,
    "3_632923505m_upper_frame_overhang":abs((-825-minimum[0])-D["continuous_maximum_Y_overhang_m"])<1e-8 and abs(-825-minimum[0]-3.63292350451286)<1e-8,
    "critical_cases_source_boundary":len(critical)==2 and all(abs(c["source_heights_at_boundary"][0][0]-46.292030334472656)<1e-4 and abs(84.5-c["source_heights_at_boundary"][0][0]-38.207969665527344)<1e-4 for c in critical),
}
result={"checks":checks,"passed":all(checks.values()),"minimum_y":{"Y":minimum[0],"X":minimum[1],"vertex":minimum[2],"yaw_deg":minimum[3]},"maximum_y":{"Y":maximum[0],"X":maximum[1],"vertex":maximum[2],"yaw_deg":maximum[3]},"max_abs_x_m":xabs,"actual_source_rectangle":{"area_m2":required.area,"missing_m2":missing,"below_minus825_overlap_m2":below_overlap},"critical":critical,"scope":"Analytic actual 64-vertex polygon extrema and B31 frozen source-triangle XY union; upper frame projection only, not an automatic A design waiver or whole-model feasibility proof."}
(RUN/"data/stern_audit.json").write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps({"passed":result["passed"],"checks":checks,"minimum":minimum,"maximum":maximum,"missing":missing,"below_overlap":below_overlap}))
raise SystemExit(0 if result["passed"] else 1)
