"""C independent exact area audit from B42 actual world triangles and P19 targets."""
import json
from fractions import Fraction
from pathlib import Path

from rational_geom import area, bounds, boxes_touch, intersection, orient, pt, rat

HERE = Path(__file__).resolve()
ROOT = next(p for p in HERE.parents if (p / "AGENTS.md").exists())
OUT = HERE.parents[1] / "data/interface_audit.json"
B42 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_1935_main_pose_validation_v42"
P19 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_1727_low_main_mount_proposal_v34/data/interface_preflight.json"
B43 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_2011_main_physical_checks_v43/data/interfaces.json"


def facets(obj, z, up):
    want = rat(z)
    verts = [pt(x) for x in obj["world_vertices"]]
    result = []
    for tri in obj["triangles"]:
        xyz = [verts[i] for i in tri]
        xy = [v[:2] for v in xyz]
        signed = area(xy)
        if all(v[2] == want for v in xyz) and ((signed > 0) if up else (signed < 0)):
            result.append(orient(xy))
    return result


def overlap_area(one, two):
    total = Fraction(0)
    for a in one:
        aa = bounds(a)
        for b in two:
            if boxes_touch(aa, bounds(b)):
                total += area(intersection(a, b))
    return total


reference = json.loads(P19.read_text())
targets = {row["yaw"]: row for row in reference["actual_frame_contact_by_yaw"]}
pose_index = json.loads((B42 / "data/pose_index.json").read_text())
author = json.loads(B43.read_text())
author_map = {(x["pose"], x["interface"]): x for x in author["checks"]}
rows = []
failures = []
selected = [row for row in pose_index if row["pitch"] == 0]
assert len(selected) == 13 and len(targets) == 13


def check(label, got, expected, yaw, component_counts):
    desired = Fraction(str(expected))
    error = abs(got - desired) / desired
    r = {
        "interface": label,
        "yaw": yaw,
        "area_exact": str(got),
        "area_m2": float(got),
        "reference_m2": float(desired),
        "relative_error": float(error),
        "facet_counts": component_counts,
        "below_1_percent": error <= Fraction(1, 100),
        "author_exact_equal": str(got) == author_map[(yaw, label)]["area_exact"],
    }
    rows.append(r)
    if not r["below_1_percent"] or not r["author_exact_equal"]:
        failures.append(r)


for pose_row in selected:
    yaw = pose_row["yaw"]
    objects = json.loads((ROOT / pose_row["path"]).read_text())["objects"]
    def get(name, z, up):
        return facets(objects[name], z, up)

    if yaw == 0:
        seat_top = get("B14.laser.fitted_plinth", 80.5, True)
        foundation_bottom = get("B14.laser.foundation", 80.5, False)
        direct = overlap_area(seat_top, foundation_bottom)
        bottom = sum(map(area, foundation_bottom))
        check("foundation lower complete area", bottom, reference["foundation_whole_annulus_area"], yaw, [len(foundation_bottom)])
        check("seat-foundation direct support", direct, reference["seat_foundation_contact_area"], yaw, [len(seat_top), len(foundation_bottom)])
        check("foundation direct contact fraction", direct / bottom, 0.5961504, yaw, [len(seat_top), len(foundation_bottom)])
        check("foundation real cantilever fraction", 1 - direct / bottom, 0.4038496, yaw, [len(seat_top), len(foundation_bottom)])
        ftop, bearing_low = get("B14.laser.foundation", 83, True), get("B14.laser.bearing", 83, False)
        check("foundation-bearing", overlap_area(ftop, bearing_low), 3227.50839677, yaw, [len(ftop), len(bearing_low)])
        bearing_slot, copper_low = get("B14.laser.bearing", 84, True), get("B14.laser.bearing_inlay", 84, False)
        check("slot bottom", overlap_area(bearing_slot, copper_low), 426.5705947, yaw, [len(bearing_slot), len(copper_low)])

    frame = get("B21.laser.support.yaw_bridge", 84.5, False)
    ti_top = get("B14.laser.bearing", 84.5, True)
    cu_top = get("B14.laser.bearing_inlay", 84.5, True)
    ti, cu = overlap_area(ti_top, frame), overlap_area(cu_top, frame)
    benchmark = targets[yaw]
    check("bearing-frame total", ti + cu, benchmark["total_frame_area"], yaw, [len(ti_top), len(cu_top), len(frame)])
    check("titanium-frame", ti, benchmark["titanium_frame_area"], yaw, [len(ti_top), len(frame)])
    check("bronze-frame", cu, benchmark["bronze_frame_area"], yaw, [len(cu_top), len(frame)])
    if yaw == 0:
        check("neutral titanium", ti, benchmark["titanium_frame_area"], yaw, [len(ti_top), len(frame)])
        check("neutral bronze", cu, benchmark["bronze_frame_area"], yaw, [len(cu_top), len(frame)])
    frame_top = get("B21.laser.support.yaw_bridge", 87.5, True)
    for side in (-1, 1):
        name = f"B14.laser.yoke.{side}"
        yoke_bottom = get(name, 87.5, False)
        a = overlap_area(frame_top, yoke_bottom)
        check(f"yoke foot {side}", a, 240.0, yaw, [len(frame_top), len(yoke_bottom)])

result = {
    "pose_count": len(selected),
    "checks": rows,
    "failures": failures,
    "max_relative_error": max(r["relative_error"] for r in rows),
    "author_exact_matches": sum(r["author_exact_equal"] for r in rows),
    "source": "B42 actual pose world_vertices; P19 frozen interface_preflight and P19 contract benchmarks",
    "scope": "horizontal area components only; finite joint masks, interior contact, and solid containment unverified",
}
OUT.write_text(json.dumps(result, indent=2))
print(json.dumps({k: v for k, v in result.items() if k != "checks"}, indent=2))
assert len(rows) == 73 and not failures
