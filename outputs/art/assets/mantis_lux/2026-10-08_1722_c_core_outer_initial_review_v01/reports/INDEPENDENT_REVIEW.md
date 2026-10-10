# C independent review — P13 / B32 initial candidate

## Decision

**Independent technical checks pass for this bounded local candidate.** The intended needle-like low-base facet cluster is visibly reduced in the supplied original-light views. Some broader diagonal facets remain, so **A's design-effect decision is pending**. This report does not promote the candidate to a checkpoint or claim whole-core completion.

## Bound inputs and method

- P13 contract: `outputs/knowledge/blender_workflow/2026-10-08_0400_core_outer_repair_plan_v13/reports/TASK_CONTRACT.md`, SHA-256 `04f48580fad6c2755bb141ce61b59a180d42450bf03e87326271cdcb6914c256`.
- Source B28 checkpoint: `outputs/art/assets/mantis_lux/2026-10-08_0305_carrier_checkpoint_base_probe_v28/models/checkpoints/carrier05_context_technical_checkpoint.blend`, SHA-256 `ddfff263629ee9fe39ca54d20e36f2cba6ef2679ed7bd4404ea68233d5ba3df4`.
- B32 initial candidate: `outputs/art/assets/mantis_lux/2026-10-08_0400_core_outer_local_repair_v32/workfiles/outer_local_initial.blend`, SHA-256 `0380b3f2496012a190714c2a6daed9c47646acbea4f341836f0aa23b5746674f`.
- B32 fixed handoff: `outputs/art/assets/mantis_lux/2026-10-08_0400_core_outer_local_repair_v32/data/fixed_handoff.json`, SHA-256 `19485bca3f661f91708d46653ad6bce4cbc255e9e71d63be1a6e3e005ac517b0`; all 55 listed files checked in `data/packet_check.json`.
- C registered `C32_INSPECT_CORE_OUTER_INITIAL` with P, then independently reopened both saved `.blend` files in Blender 5.2.1 LTS and extracted actual raw/evaluated meshes, transforms, protected properties, all actual mesh-object bounds, and carrier rays. The extraction did not save either scene; before/after SHA-256 values match. Details: `logs/10_extract_actual.log`, `data/actual_scene.json`.
- Independent C audit scripts and machine-readable outcomes: `scripts/audit_structure.py` / `data/structure_audit.json`; `scripts/audit_contact.py` / `data/contact_audit.json`; `scripts/audit_thickness.py` / `data/thickness_audit.json`; `scripts/audit_pairs.py` / `data/pair_audit.json`. This is separate code and extraction from B's build and checks.

## Scope and structure

| Check | C result |
|---|---|
| Scene protection | 1,943 objects in source and candidate; all 1,941 non-target objects and target nonmesh/presentation properties exact; 99,295 candidate evaluated triangles against 400,000 limit. |
| Base05 protected region | All 305 protected original polygons matched by exact coordinates, winding, material and smooth flag. Inner 97, including the accepted carrier source 61, are preserved. Only the planned 20 old unused vertices were removed. |
| Outer cap | Old 72 triangles replaced by 32 using the same 34-edge boundary and existing boundary points. No added interior points, T-junction, or duplicate face. Maximum adjacent triangle normal angle changed from 33.69° (22 edges over 20°) to 9.08° (none over 20°). |
| Shoe outer.1 | All 200 XY coordinates, all 100 upper vertices, 164 upper faces, full topology and material use stay exact. Only 99 of the allowed 100 lower Z coordinates actually differ. |
| Solids | Both evaluated target meshes are one closed, consistently oriented, positive-volume solid, with no degenerate or duplicate triangles. Full vertical thickness is positive: base 5.9944–25.9984 m; shoe 0.7946–5.3634 m. |

The original strict B check's 17/18 result remains part of the B record. C independently examined the extra explicit native `material_index` FACE/INT layer: every value is 0, matching the source's implicit material 0 and unchanged polygon material use. Other selection/sharp flags, UV/color layers, and custom normals agree semantically. This storage-only distinction does not change the P13 material/presentation constraint; it is not presented as a byte-identical mesh-array claim.

## Bearings and intersections

- Entire shoe lower projection: **123.6286564065 m²**, 164/164 lower triangles covered by the actual new base upper surface. No uncovered area or projection overlap. Analytic gap extrema over every triangle-overlap polygon vertex are **0.0046954–0.0050134 m**. The complete linear surfaces and boundaries are covered by these extrema; no negative gap or penetration.
- Accepted carrier05 remains unchanged. C checked **3,640 lower + 3,640 top** actual ray samples, source triangle identity, reconstruction precision, source height, signed gap and normal direction. All pass. Lower gap range **0.0049753–0.0050345 m**. Maximum sampling reconstruction roundoff **3.15e-5 m**, under the explicitly separate 5e-5 m bookkeeping bound.
- The full shoe top is exact from source. Against the unchanged brace underside, its **70.8502309 m² within 0.02 m** contact region and **52.7784255 m² positive free-gap** region are preserved. The full signed gap range is **0.0049896–4.6280060 m**; the free gap is not treated as a missing bearing. No top penetration.
- Exhaustive evaluated-triangle AABB broad phase, followed by coplanar polygon-area or segment/triangle tests, found **zero self intersections** for both targets and **zero base/shoe intersections**. Candidate tests covered all five dynamically enumerated actual AABB neighbors plus the required backing; no new intersection was detected. Relevant AABB candidate counts include base self 3,252, shoe self 4,282, base/shoe 1,404, base/carrier 3,372. Shared-boundary exemptions in self checks require an actual common point or edge, rather than a shared-vertex blanket pass.

## Visual finding and remaining decision

See `reports/VISUAL_REVIEW.md` for viewed images and observations. The needle cluster is substantially reduced; broader diagonal facets remain. A should decide whether this is sufficient for the intended local effect. The candidate is not yet user-approved, assembled as a new final scene, exported for Godot, or tested in the game. This technical review does not assert those outcomes.

## Audit correction

The first C structure script run (`logs/13_structure_audit.log`) falsely marked the 20-vertex comparison failed because a Python `Counter` retained zero-count keys after subtraction. `logs/14_vertex_difference.log` and `logs/15_vertex_counter_check.log` exposed the exact 20 planned removals and zero nonzero differences. C corrected only the Counter normalization and reran the same geometric requirements; `logs/16_structure_audit_fixed.log` passes. The failed log and automatic error entry are retained.
