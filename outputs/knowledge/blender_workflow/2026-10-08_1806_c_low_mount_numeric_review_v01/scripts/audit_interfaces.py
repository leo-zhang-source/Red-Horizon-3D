"""C independent Shapely contact-area computation from frozen analytic interfaces."""
import json,math
from pathlib import Path
from shapely.geometry import Polygon,box
from shapely.ops import unary_union

RUN=Path(__file__).resolve().parent.parent
ROOT=next(p for p in RUN.parents if (p/"AGENTS.md").is_file())
B=ROOT/"outputs/art/assets/mantis_lux/2026-10-08_1727_low_main_mount_proposal_v34/data"
P=json.loads((B/"proposed_parameters.json").read_text())
E=json.loads((B/"seat_exact_domains.json").read_text())
I=json.loads((B/"interface_preflight.json").read_text())
N=int(P["interfaces"]["radius_segments"])
center=(P["roots"]["yaw"][0],P["roots"]["yaw"][1])


def radial(r):return [(center[0]+r*math.cos(2*math.pi*i/N),center[1]+r*math.sin(2*math.pi*i/N)) for i in range(N)]
def annulus(outer,inner):return Polygon(radial(outer),holes=[radial(inner)])
def ellipse(yaw):
    a,b=P["yaw_frame"]["ellipse"];t=math.radians(yaw);ct,st=math.cos(t),math.sin(t)
    return Polygon([(center[0]+(a*math.cos(q))*ct-(b*math.sin(q))*st,center[1]+(a*math.cos(q))*st+(b*math.sin(q))*ct) for q in [2*math.pi*i/N for i in range(N)]])
foundation=annulus(P["foundation"]["radii"][1],P["foundation"]["radii"][0])
bearing=annulus(35,14)
titanium=annulus(33,14)
bronze=annulus(35,33)
plateau=unary_union([Polygon(c["polygon"]) for c in E["cells"] if c["top_label"]=="plateau"])
contact=foundation.intersection(plateau).area
foot=Polygon(P["fixed_seat"]["footprint"])
under_seat=foundation.intersection(foot).area
stack_max=-math.inf
connected_stack_max=-math.inf
for cell in E["cells"]:
    overlap=Polygon(cell["polygon"]).intersection(foundation)
    for piece in ([overlap] if overlap.geom_type=="Polygon" else list(getattr(overlap,"geoms",[]))):
        if piece.geom_type!="Polygon" or piece.area<1e-9:continue
        for x,y in list(piece.exterior.coords)[:-1]:
            bottom=cell["bottom_plane"][0]*x+cell["bottom_plane"][1]*y+cell["bottom_plane"][2]
            stack_max=max(stack_max,P["foundation"]["z"][1]-bottom)
            if cell["top_label"]=="plateau":
                connected_stack_max=max(connected_stack_max,P["foundation"]["z"][1]-bottom)
rows=[]
for expected in I["actual_frame_contact_by_yaw"]:
    yaw=expected["yaw"]
    frame=ellipse(yaw)
    ti=frame.intersection(titanium).area
    br=frame.intersection(bronze).area
    total=frame.intersection(bearing).area
    rows.append({"yaw":yaw,"computed_titanium":ti,"computed_bronze":br,"computed_total":total,"reported_total":expected["total_frame_area"],"reported_titanium":expected["titanium_frame_area"],"reported_bronze":expected["bronze_frame_area"],"difference":total-expected["total_frame_area"]})
checks={
    "foundation_real_annulus_area":abs(foundation.area-3450.203339600533)<1e-5,
    "foundation_front_plateau_only_contact":abs(contact-2056.8401343515634)<1e-5 and abs(contact/foundation.area-0.5961504096711313)<1e-8 and contact<foundation.area,
    "foundation_rear_sector_true_cantilever":under_seat<foundation.area and foundation.area-contact>1300,
    "B34_connected_fixed_stack_separate_from_plinth_limit":abs(connected_stack_max-23.62379276045118)<1e-5 and connected_stack_max>22.142,
    "unconnected_column_includes_air_gap":stack_max>connected_stack_max+10,
    "gross_vs_actual_frame_contact_separate":abs(bearing.area-3227.5083967717715)<1e-5 and all(row["computed_total"]<bearing.area-100 for row in rows),
    "all_13_yaw_actual_intersections":len(rows)==13 and all(abs(r["difference"])<1e-5 and abs(r["computed_titanium"]-r["reported_titanium"])<1e-5 and abs(r["computed_bronze"]-r["reported_bronze"])<1e-5 and abs(r["computed_titanium"]+r["computed_bronze"]-r["computed_total"])<1e-5 for r in rows),
    "copper_titanium_complementary_region":abs(bronze.area-426.57059471424776)<1e-5 and abs(titanium.area-2800.9378020575236)<1e-5 and titanium.intersection(bronze).area<1e-8,
}
out={"checks":checks,"passed":all(checks.values()),"foundation":{"whole_annulus_area_m2":foundation.area,"plateau_contact_area_m2":contact,"plateau_contact_fraction":contact/foundation.area,"annulus_under_seat_footprint_m2":under_seat,"area_not_in_plateau_contact_m2":foundation.area-contact,"connected_fixed_stack_vertical_max_m":connected_stack_max,"projected_column_including_air_gap_m":stack_max},"bearing":{"gross_annulus_area_m2":bearing.area,"gross_titanium_m2":titanium.area,"gross_bronze_m2":bronze.area},"actual_frame_contacts":rows,"internal_joint_limit":"Only axis/finite region hypotheses are frozen; full 3D joint contact and containment were not calculated by this 2D area audit."}
(RUN/"data/interface_audit.json").write_text(json.dumps(out,indent=2)+"\n")
print(json.dumps({"passed":out["passed"],"checks":checks,"contact":contact,"frame_total_range":[min(r["computed_total"] for r in rows),max(r["computed_total"] for r in rows)]}))
raise SystemExit(0 if out["passed"] else 1)
