"""C's independent, read-only v11 blockout check. DO NOT run before A handoff.

Blender invocation after A registers the exact C inspection command:
  blender --background <fixed-candidate.blend> --disable-autoexec \
    --python check_scene_readonly.py -- --candidate <fixed-candidate.blend> \
    --candidate-sha256 <A-supplied-SHA-256>

Prints JSON only. It never saves, renders, exports, or edits a .blend on disk.
It loads the fixed candidate first, then reopens the immutable v06 source for an
independent protected-content comparison. Visual review remains a separate task.
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
ROOT = next(p for p in Path(__file__).resolve().parents if (p / "AGENTS.md").is_file())
V11 = ROOT / "outputs/art/assets/mantis_lux/2026-10-07_2202_approved_blockout_v11"
CONTRACT = json.loads((V11 / "data/task_contract.json").read_text(encoding="utf-8"))
MEASUREMENT_NOTES = V11 / "reports/MEASUREMENT_NOTES.md"
MEASUREMENT_NOTES_SHA256 = "77a8423dac32fe503acd1be70b96599dd0ab498fdd8ff158fae315a8a2ecacca"
ANCHOR_TOLERANCE_M = 0.00001
GEOMETRY_TOLERANCE_M = 0.01


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rounded(value):
    if isinstance(value, (bool, str, type(None))):
        return value
    if isinstance(value, (int, float)):
        return round(float(value), 5)
    if hasattr(value, "to_list"):
        value = value.to_list()
    if isinstance(value, (tuple, list)):
        return [rounded(v) for v in value]
    if hasattr(value, "items"):
        return {str(k): rounded(v) for k, v in sorted(value.items())}
    try:
        return [rounded(v) for v in value]
    except TypeError:
        return str(value)


def mesh_hash(obj, depsgraph):
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    try:
        data = {
            "vertices": [rounded(vertex.co) for vertex in mesh.vertices],
            "faces": [[*polygon.vertices] for polygon in mesh.polygons],
            "material_indices": [polygon.material_index for polygon in mesh.polygons],
        }
        triangles = sum(max(0, len(polygon.vertices) - 2) for polygon in mesh.polygons)
        encoded = json.dumps(data, separators=(",", ":"), sort_keys=True).encode()
        return hashlib.sha256(encoded).hexdigest(), triangles
    finally:
        evaluated.to_mesh_clear()


def object_record(obj, depsgraph):
    record = {
        "type": obj.type,
        "parent": obj.parent.name if obj.parent else None,
        "matrix_world": rounded(obj.matrix_world),
        "matrix_local": rounded(obj.matrix_local),
        "matrix_parent_inverse": rounded(obj.matrix_parent_inverse),
        "hide_render": obj.hide_render,
        "hide_viewport": obj.hide_viewport,
        "collections": sorted(collection.name for collection in obj.users_collection),
        "properties": {key: rounded(obj[key]) for key in sorted(obj.keys()) if key != "_RNA_UI"},
        "materials": [material.name if material else None for material in obj.data.materials]
        if hasattr(obj.data, "materials") else [],
    }
    if obj.type == "MESH":
        record["mesh_sha256"], _ = mesh_hash(obj, depsgraph)
    elif obj.type == "FONT":
        curve = obj.data
        record["font"] = {
            "body": curve.body,
            "size": rounded(curve.size),
            "extrude": rounded(curve.extrude),
            "bevel_depth": rounded(curve.bevel_depth),
            "bevel_resolution": curve.bevel_resolution,
            "align_x": curve.align_x,
            "align_y": curve.align_y,
            "font_path": curve.font.filepath if curve.font else None,
        }
    elif obj.type == "CAMERA":
        camera = obj.data
        record["camera"] = [camera.type, rounded(camera.lens), rounded(camera.ortho_scale),
                            rounded(camera.clip_start), rounded(camera.clip_end)]
    elif obj.type == "LIGHT":
        light = obj.data
        record["light"] = [light.type, rounded(light.energy), rounded(light.color),
                           rounded(light.angle) if hasattr(light, "angle") else None]
    return record


def material_record(material):
    result = {"diffuse_color": rounded(material.diffuse_color), "use_nodes": material.use_nodes}
    if material.use_nodes:
        result["nodes"] = sorted((node.name, node.bl_idname,
                                  sorted(((socket.name, rounded(socket.default_value))
                                          for socket in node.inputs if hasattr(socket, "default_value")),
                                         key=repr))
                                 for node in material.node_tree.nodes)
        result["links"] = sorted((link.from_node.name, link.from_socket.name,
                                  link.to_node.name, link.to_socket.name)
                                 for link in material.node_tree.links)
    return result


def world_record(world):
    if world is None:
        return None
    result = {"name": world.name, "color": rounded(world.color), "use_nodes": world.use_nodes}
    if world.use_nodes:
        result["nodes"] = sorted((node.name, node.bl_idname,
                                  sorted(((socket.name, rounded(socket.default_value))
                                          for socket in node.inputs if hasattr(socket, "default_value")),
                                         key=repr))
                                 for node in world.node_tree.nodes)
        result["links"] = sorted((link.from_node.name, link.from_socket.name,
                                  link.to_node.name, link.to_socket.name)
                                 for link in world.node_tree.links)
    return result


def evaluated_points(obj, depsgraph):
    """World-space evaluated mesh vertices, independent of object-origin position."""
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    try:
        return [evaluated.matrix_world @ vertex.co for vertex in mesh.vertices]
    finally:
        evaluated.to_mesh_clear()


def bounds_of_points(points):
    if not points:
        raise ValueError("mesh has no evaluated vertices")
    return [[min(point[i] for point in points), max(point[i] for point in points)] for i in range(3)]


def max_coordinate_delta(a, b):
    return max(abs(float(x) - float(y)) for x, y in zip(a, b))


def args_after_dash():
    arguments = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if len(arguments) != 4 or arguments[0] != "--candidate" or arguments[2] != "--candidate-sha256":
        raise ValueError("expected --candidate ABSOLUTE_PATH --candidate-sha256 HEX")
    return Path(arguments[1]).resolve(), arguments[3]


def main():
    candidate, expected_sha = args_after_dash()
    source = (ROOT / CONTRACT["input"]["path"]).resolve()
    if sha(MEASUREMENT_NOTES) != MEASUREMENT_NOTES_SHA256:
        raise ValueError("v11 measurement notes changed; review tolerances before C inspection")
    if not candidate.is_file() or not source.is_file():
        raise FileNotFoundError("candidate or source .blend is missing")
    if sha(candidate) != expected_sha:
        raise ValueError("fixed candidate hash mismatch")
    if sha(source) != CONTRACT["input"]["sha256"]:
        raise ValueError("v06 source hash mismatch")
    if Path(bpy.data.filepath).resolve() != candidate:
        raise ValueError("Blender did not open the fixed candidate")

    bpy.context.view_layer.update()
    objects = bpy.data.objects
    depsgraph = bpy.context.evaluated_depsgraph_get()
    removed = set(CONTRACT["removed_source_objects"])
    protected = set(CONTRACT["protected_source_objects"])
    original_names = removed | protected
    current_names = set(objects.keys())
    introduced = current_names - original_names
    hard_failures = []
    diagnostics = []
    if removed & current_names:
        hard_failures.append({"removed_objects_still_present": sorted(removed & current_names)[:30],
                              "total": len(removed & current_names)})
    if protected - current_names:
        hard_failures.append({"protected_objects_missing": sorted(protected - current_names)[:30],
                              "total": len(protected - current_names)})
    unexpected = sorted(name for name in introduced
                        if not (name.startswith(CONTRACT["new_prefix"]) or
                                name.startswith(CONTRACT["presentation_prefix"])))
    if unexpected:
        hard_failures.append({"unexpected_new_objects": unexpected[:30], "total": len(unexpected)})
    if len(introduced) > CONTRACT["hard_requirements"]["max_new_objects"]:
        hard_failures.append({"new_object_budget": len(introduced)})
    new_ids = [objects[name].get("asset_id") for name in introduced if name.startswith("bo.")]
    if any(asset_id is None for asset_id in new_ids) or len(set(new_ids)) != len(new_ids):
        hard_failures.append("new bo.* objects need unique asset_id values")

    triangle_count = 0
    for obj in objects:
        if obj.type == "MESH":
            _, count = mesh_hash(obj, depsgraph)
            triangle_count += count
    if triangle_count > CONTRACT["hard_requirements"]["max_evaluated_scene_triangles"]:
        hard_failures.append({"evaluated_triangle_budget": triangle_count})

    requirement = CONTRACT["hard_requirements"]
    exact_names = {
        "two_turrets": [f"bo.turret.{i}.root" for i in range(2)],
        "four_barrels": [f"bo.turret.{i}.barrel.{side}" for i in range(2) for side in (-1, 1)],
        "two_thrusters": [f"bo.drive.{side}.root" for side in (-1, 1)],
        "one_laser": ["bo.laser.root", "bo.laser.yaw", "bo.laser.pitch"],
        "core_layers": ["bo.core.root", "bo.core.armored_seat", "bo.core.emitter_band",
                        "bo.core.containment", "bo.core.energy_dome"],
    }
    for label, names in exact_names.items():
        absent = [name for name in names if name not in objects]
        if absent:
            hard_failures.append({label: absent})
    counted_roots = {
        "turrets": sum(name.startswith("bo.turret.") and name.endswith(".root") for name in introduced),
        "thrusters": sum(name.startswith("bo.drive.") and name.endswith(".root") for name in introduced),
        "barrels": sum(name.startswith("bo.turret.") and ".barrel." in name for name in introduced),
    }
    if counted_roots != {"turrets": requirement["turrets"],
                         "thrusters": requirement["thrusters"],
                         "barrels": requirement["turrets"] * requirement["barrels_per_turret"]}:
        hard_failures.append({"weapon_propulsion_counts": counted_roots})
    fins = sorted(name for name in introduced if name.startswith("bo.fin.") and objects[name].type == "MESH")
    if len(fins) != requirement["fins"]:
        hard_failures.append({"fin_count": len(fins)})
    if all(name in objects for names in exact_names.values() for name in names):
        for i in range(2):
            root, yaw, pitch = (objects[f"bo.turret.{i}.{part}"] for part in ("root", "yaw", "pitch"))
            if max_coordinate_delta(root.matrix_world.translation, requirement["turret_anchors"][i]) > ANCHOR_TOLERANCE_M:
                hard_failures.append({"turret_anchor": i})
            if yaw.parent != root or pitch.parent != yaw:
                hard_failures.append({"turret_pivot_chain": i})
            for side in (-1, 1):
                if objects[f"bo.turret.{i}.barrel.{side}"].parent != pitch:
                    hard_failures.append({"barrel_parent": [i, side]})
        laser = objects["bo.laser.root"]
        if max_coordinate_delta(laser.matrix_world.translation, requirement["laser_anchor"]) > ANCHOR_TOLERANCE_M:
            hard_failures.append("laser anchor moved")
        if objects["bo.laser.yaw"].parent != laser or objects["bo.laser.pitch"].parent != objects["bo.laser.yaw"]:
            hard_failures.append("laser pivot chain")
        core = objects["bo.core.root"]
        if max_coordinate_delta(core.matrix_world.translation[:2], requirement["core_center_xy"]) > ANCHOR_TOLERANCE_M:
            hard_failures.append("core center moved")
        dome_top = bounds_of_points(evaluated_points(objects["bo.core.energy_dome"], depsgraph))[2][1]
        diagnostics.append({"core_dome_top_z": dome_top, "contract_value": requirement["core_top_z"],
                            "tolerance_m": GEOMETRY_TOLERANCE_M})
        if abs(dome_top - requirement["core_top_z"]) > GEOMETRY_TOLERANCE_M:
            hard_failures.append({"core_dome_top_z_out_of_tolerance": dome_top})
        seat_vertices = evaluated_points(objects["bo.core.armored_seat"], depsgraph)
        radius = max(math.hypot(vertex.x, vertex.y - requirement["core_center_xy"][1]) for vertex in seat_vertices)
        diagnostics.append({"core_seat_outer_radius": radius, "contract_value": requirement["core_outer_radius"],
                            "tolerance_m": GEOMETRY_TOLERANCE_M})
        if abs(radius - requirement["core_outer_radius"]) > GEOMETRY_TOLERANCE_M:
            hard_failures.append({"core_seat_radius_out_of_tolerance": radius})
        seat_lowest_z = min(vertex.z for vertex in seat_vertices)
        diagnostics.append({"core_nominal_bottom_z": requirement["core_bottom_z"],
                            "core_seated_lowest_z": seat_lowest_z,
                            "core_actual_height_from_seated_lowest_z": dome_top - seat_lowest_z,
                            "status": "nominal 211 m is not an actual minimum; seated minimum is disclosed, not forced flat"})
        for side in (-1, 1):
            root = objects[f"bo.drive.{side}.root"]
            lip_name, throat_name = (f"bo.drive.{side}.{part}" for part in ("lip", "throat"))
            if lip_name not in objects or throat_name not in objects:
                hard_failures.append({"drive_opening_parts_missing": side})
                continue
            lip, throat = objects[lip_name], objects[throat_name]
            lip_bounds = bounds_of_points(evaluated_points(lip, depsgraph))
            throat_bounds = bounds_of_points(evaluated_points(throat, depsgraph))
            width = lip_bounds[0][1] - lip_bounds[0][0]
            diagnostics.append({"drive_side": side, "measured_lip_width": width,
                                "contract_width": requirement["thruster_outlet_width"],
                                "width_tolerance_m": GEOMETRY_TOLERANCE_M,
                                "lip_world_y_range": lip_bounds[1],
                                "throat_world_y_range": throat_bounds[1],
                                "status": "measured from evaluated world-space geometry"})
            if abs(width - requirement["thruster_outlet_width"]) > GEOMETRY_TOLERANCE_M:
                hard_failures.append({"drive_lip_width_out_of_tolerance": [side, width]})
            if throat_bounds[1][0] <= lip_bounds[1][1]:
                hard_failures.append({"drive_throat_not_inboard_of_minus_Y_outlet": side})
            if tuple(root.get("exhaust_axis_world", ())) != tuple(requirement["nozzle_axis"]):
                hard_failures.append({"drive_declared_exhaust_axis": side})

    # Independent comparison: hold candidate fingerprints, then reopen v06 from disk.
    candidate_objects = {name: object_record(objects[name], depsgraph) for name in protected & current_names}
    candidate_materials = {material.name: material_record(material) for material in bpy.data.materials}
    candidate_world = world_record(bpy.context.scene.world)
    candidate_images = [(image.name, image.filepath) for image in bpy.data.images if image.source == "FILE"]
    bpy.ops.wm.open_mainfile(filepath=str(source))  # Reads source; no save operation anywhere in this script.
    bpy.context.view_layer.update()
    source_depsgraph = bpy.context.evaluated_depsgraph_get()
    changed = []
    for name, candidate_record in candidate_objects.items():
        source_obj = bpy.data.objects.get(name)
        if source_obj is None or candidate_record != object_record(source_obj, source_depsgraph):
            changed.append(name)
    if changed:
        hard_failures.append({"protected_content_changed": changed[:30], "total": len(changed)})
    source_materials = {material.name: material_record(material) for material in bpy.data.materials}
    changed_materials = sorted(name for name, data in source_materials.items() if candidate_materials.get(name) != data)
    if changed_materials:
        hard_failures.append({"original_materials_changed": changed_materials})
    if candidate_world != world_record(bpy.context.scene.world):
        hard_failures.append("original world/environment changed")
    if candidate_images:
        diagnostics.append({"external_image_references": candidate_images,
                            "status": "verify availability and packing before acceptance"})
    if sha(candidate) != expected_sha or sha(source) != CONTRACT["input"]["sha256"]:
        hard_failures.append("candidate or v06 source changed during inspection")

    result = {
        "candidate": str(candidate), "candidate_sha256": expected_sha,
        "source": str(source), "source_sha256": CONTRACT["input"]["sha256"],
        "measurement_notes_sha256": MEASUREMENT_NOTES_SHA256,
        "blender_version": bpy.app.version_string,
        "source_objects": len(original_names), "protected_checked": len(candidate_objects),
        "new_objects": len(introduced), "evaluated_triangles": triangle_count,
        "hard_failures": hard_failures, "diagnostics": diagnostics,
        "structural_result": "failed" if hard_failures else "passed_with_visual_pending",
        "visual_result": "not_run", "dynamic_motion_clearance": "not_run",
        "entry_route_clearance": "not_run", "godot_result": "not_run",
        "user_blockout_acceptance": "pending",
    }
    print(json.dumps(result, ensure_ascii=False, indent=2, default=str))
    return 1 if hard_failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
