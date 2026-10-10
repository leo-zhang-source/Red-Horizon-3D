from pathlib import Path
import json
import sys

import bpy


BATCH_DIR = Path(__file__).resolve().parents[1]
OUTPUT_GLB = BATCH_DIR / "godot_project" / "assets" / "Red_Horizon_ARES07_Godot_v01.glb"
MANIFEST = BATCH_DIR / "data" / "export_manifest.json"


def linked_color_ramp(socket, visited=None):
    """Find the first Color Ramp feeding a Principled input."""
    visited = visited or set()
    for link in socket.links:
        node = link.from_node
        if node.as_pointer() in visited:
            continue
        visited.add(node.as_pointer())
        if node.bl_idname == "ShaderNodeValToRGB":
            return node.color_ramp
        for input_socket in node.inputs:
            if input_socket.is_linked:
                ramp = linked_color_ramp(input_socket, visited)
                if ramp is not None:
                    return ramp
    return None


def compatible_material(material):
    old_principled = None
    base_color = tuple(material.diffuse_color)
    metallic = float(material.metallic)
    roughness = float(material.roughness)
    source = "material_defaults"

    if material.use_nodes and material.node_tree:
        old_principled = next(
            (node for node in material.node_tree.nodes if node.bl_idname == "ShaderNodeBsdfPrincipled"),
            None,
        )
        if old_principled:
            base_input = old_principled.inputs.get("Base Color")
            if base_input:
                if base_input.is_linked:
                    ramp = linked_color_ramp(base_input)
                    if ramp:
                        base_color = tuple(ramp.evaluate(0.5))
                        source = "linked_color_ramp_midpoint"
                    else:
                        base_color = tuple(base_input.default_value)
                        source = "principled_fallback"
                else:
                    base_color = tuple(base_input.default_value)
                    source = "principled_default"
            metallic_input = old_principled.inputs.get("Metallic")
            roughness_input = old_principled.inputs.get("Roughness")
            if metallic_input:
                metallic = float(metallic_input.default_value)
            if roughness_input:
                roughness = float(roughness_input.default_value)

    material.use_nodes = True
    nodes = material.node_tree.nodes
    nodes.clear()
    output = nodes.new("ShaderNodeOutputMaterial")
    principled = nodes.new("ShaderNodeBsdfPrincipled")
    principled.inputs["Base Color"].default_value = base_color
    principled.inputs["Metallic"].default_value = max(0.0, min(metallic, 1.0))
    principled.inputs["Roughness"].default_value = max(0.12, min(roughness, 1.0))

    lower_name = material.name.lower()
    is_glass = "glass" in lower_name or "canopy" in lower_name
    if is_glass:
        glass_color = (0.035, 0.12, 0.18, 0.32)
        principled.inputs["Base Color"].default_value = glass_color
        principled.inputs["Metallic"].default_value = 0.0
        principled.inputs["Roughness"].default_value = 0.18
        alpha = principled.inputs.get("Alpha")
        if alpha:
            alpha.default_value = 0.32
        transmission = principled.inputs.get("Transmission Weight")
        if transmission:
            transmission.default_value = 0.15
        base_color = glass_color
        try:
            material.surface_render_method = "DITHERED"
        except (AttributeError, TypeError):
            pass

    material.node_tree.links.new(principled.outputs["BSDF"], output.inputs["Surface"])
    material.diffuse_color = base_color

    return {
        "name": material.name,
        "base_color": [round(float(v), 5) for v in base_color],
        "metallic": round(float(principled.inputs["Metallic"].default_value), 5),
        "roughness": round(float(principled.inputs["Roughness"].default_value), 5),
        "source": source,
        "glass_override": is_glass,
    }


def main():
    OUTPUT_GLB.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)

    converted = [compatible_material(material) for material in bpy.data.materials]
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    lights = [obj for obj in bpy.context.scene.objects if obj.type == "LIGHT"]
    cameras = [obj for obj in bpy.context.scene.objects if obj.type == "CAMERA"]

    result = bpy.ops.export_scene.gltf(
        filepath=str(OUTPUT_GLB),
        export_format="GLB",
        export_cameras=False,
        export_lights=False,
    )
    if "FINISHED" not in result:
        raise RuntimeError(f"glTF export failed: {result}")

    manifest = {
        "source_blend": bpy.data.filepath,
        "output_glb": str(OUTPUT_GLB),
        "mesh_object_count": len(meshes),
        "source_light_count_removed": len(lights),
        "source_camera_count_removed": len(cameras),
        "material_count": len(converted),
        "materials": converted,
    }
    MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print("GODOT_EXPORT_MANIFEST=" + json.dumps(manifest, ensure_ascii=False))


if __name__ == "__main__":
    main()
