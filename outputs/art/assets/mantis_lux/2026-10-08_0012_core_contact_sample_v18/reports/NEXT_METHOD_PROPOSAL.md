# Next-method proposal to P: one carrier, one shared planar subdivision

Status: proposal only, requested by P after a4 method stop. No next-method build script or Blender command has been written or executed. P must issue a separate bounded task before modeling. Historical failures and the previous method's exhausted three corrections remain unchanged.

## Selected method and evidence limits

Use a **single constrained planar triangulation of the actual base upper-face edges plus the one carrier footprint**, then map each resulting lower triangle back to one actual source triangle before forming a closed solid. This replaces the failed independently clipped polygons, tolerance-based neighbor insertion and per-polygon center fans. Do not repeat that algorithm with a larger weld tolerance.

Evidence supports trying this bounded method, not claiming that this carrier already works:

- B18 a4 records persistent internal 2mm splits and inverted carrier top fragments after boundary misses were eliminated. The failure is inside the surface arrangement, not solved by moving the external outline.
- B19 actual reopened a1 shows that constructing a coherent lower sheet before creating only its external side wall fixes the previously nonmanifold contact solid; 360 samples and all16 owned solids passed. That is evidence for the sheet-first/external-boundary order, not proof of this carrier's triangulation.
- B20's actual work shows Blender's CDT runs locally, but its complete original shell has overlapping projected source triangles and height discontinuities, causing separate contact failures. Therefore this proposal must first prove that the much smaller B14.core.base.05 support region is a single continuous height graph. If it is not, stop before creating a model; do not silently average heights or introduce vertical connecting faces.
- Blender documents constrained edges/faces and returned origin-index lists for traceability. It also warns that output vertices may move or merge, so output geometry must be revalidated against the actual source. [Official API](https://docs.blender.org/api/5.0/mathutils.geometry.html#mathutils.geometry.delaunay_2d_cdt). The 5.2 documentation endpoint could not be fetched; local Blender5.2.1 capability is evidenced by the separate B20 execution, not assumed from the 5.0 documentation.

## Exact proposed input and modification boundary

Input: v18 `workfiles/core_contact_a4.blend`, SHA `44cdea121e1513a8f996003796221b91357bc4a8217681fe622a25edf7307dfb`. This is a frozen failed candidate, never an accepted checkpoint. Full fixed packet: `data/a4_fixed_failure.json`, SHA `17a694e0437da928adebc8020855784dec6ff29bafb683a4bf89a11afdbde364`.

Read actual evaluated `B14.core.base.05` upper faces as the sole geometric support. Read `B16.core.band_backing.05` for the upper interface. Read the entire input for exact non-target regression.

**Only writable object: `B16.core.contact.carrier.05`, mesh geometry only.** Preserve that object's ID, parent, world/local transform, material slots, visibility and properties. No new object IDs, source-base edit, second carrier edit, brace/shoe edit, optical edit, material edit, restored RCS or assembly. All1942 other objects remain exact, including the intentionally unresolved carrier.06 and existing a4 visual defects.

Keep the existing nominal support footprint: centerXY(0,-67.5), inner/outer radii152/162, sector angles `2π*(5.025)/24 + 0.01` through `2π*(5.975)/24 - 0.01`, using8 equal angular segments on both polygonal arcs. No expansion. Lower surface is actual base upper surface +0.005m in worldZ; upper surface stays horizontal z239.0 to retain the backing interface. Original material remains B14.titanium. Do not change the red emission interface.

## Proposed operations after a new P dispatch

1. Reopen and hash input. Extract evaluated source vertices, polygon IDs and loop-triangle indices with world coordinates. Save source geometry fingerprint. Verify source triangles covering the footprint form a unique, continuous, nonoverlapping XY height graph. Test coverage and source-plane agreement across every shared edge. Any gap/overlap/height step blocks this proposed method and must be reported with coordinates; do not build around it.
2. Feed the source triangle boundaries and the single exact footprint boundary to one constrained planar triangulation in a local coordinate frame. Use original source-face IDs; preserve returned origin mappings. Proposed construction epsilon is0.000001m, recorded separately from the unchanged0.02m acceptance threshold. Do not round coordinates to millimeters or post-weld an already extruded solid.
3. Retain only planar cells within both the footprint and actual source coverage. For every cell, identify its source triangle by origin mapping and verify all vertices/edges/interior against that source triangle in barycentric coordinates. A cell that spans incompatible source planes is a construction failure. Assign shared vertex Z from its source plane; adjacent source planes must agree, never use an average to hide disagreement.
4. Validate the lower sheet as one connected disk: all interior edges have exactly two opposite uses, boundary edges one; one closed boundary cycle, no holes/duplicate or overlapping triangles, and area coverage matches the intended footprint. Only then create upper vertices at z239 and side walls along that one external boundary. Orient lower faces downward, upper faces upward and walls outward explicitly. No reliance on global normal recalculation to repair invalid topology.
5. Save to a new P-assigned batch candidate, reopen and run a separately authored independent checker. Keep the entire source scene as reference-only context, with only the one carrier object permitted for later append/replace if eventually approved. No promotion based on saving alone.

## Traceability and independent acceptance

Each lower triangle must record the frozen input SHA, source object, evaluated source geometry SHA, source polygon/loop-triangle IDs, the three original world vertices, output triangle indices and vertex barycentric coordinates. Each top triangle and external wall must reference its paired lower triangle or boundary edge. Face-group metadata is an audit aid; the independent check also derives surface role from actual normals and heights so inverted top faces cannot be excluded by labels.

- Every actual lower triangle: vertices, three edge midpoints, centroid and a barycentric interior lattice. Signed worldZ gap against the actual source is required for every sample, zero missing hits, every absolute gap≤0.02m. Retain BVH up/down rays and add independent source-plane interpolation/correspondence. Neither query may silently omit failures or substitute for the other when they disagree.
- Actual upper triangles: worldZ239 within0.0001m, all upward-facing; lower triangles downward-facing; only external side walls may be vertical. No unexpected downward top fragments. The actual top/backing lower surface interface must remain within0.02m at face interiors as well as boundary samples.
- Reopened carrier: every edge exactly two opposite uses, zero degenerate triangles, one connected closed orientable shell with positive signed volume, no duplicated faces and no self-intersections. Closed topology alone does not prove contact.
- Projected lower-sheet coverage: one footprint, no gaps or overlaps; boundary within0.0001m of the declared polygon and relative area error≤0.000001. Verify original source constraints are retained within construction tolerance. Failure stops the candidate; no threshold relaxation.
- Independent actual comparison: all1942 other objects, all original materials/lights/worlds/cameras and input files exact. Carrier transform/material/ID unchanged. Full-scene budget remains≤3600 objects/400000 evaluated triangles. Report exact counts, build/reopen/check/render times and RSS.
- Record scoped success separately from inherited failure: carrier.06 remains its frozen6-edge failure, base side streaks and optical/emission failures stay open. A single-carrier pass cannot become a whole-scene15/15 claim.
- Actual visual evidence: local top/wire-overlay inspection, low oblique carrier-to-base close-up, side/backing interface and the unchanged full-core context. Diagnostic wire/normal overlays are separately identified; original-light images are still needed. C independently checks source correspondence, geometry and images.

## Outputs and stop boundary

In the new P-assigned batch: SPEC/PLAN with the exact one-object scope, candidate `.blend`, source-faces/planar-arrangement/provenance/actual-mesh manifest JSON, build and independent check scripts only after release, raw all-sample results, original-light views and diagnostics, immutable handoff hashes and state. Proposed first save is a single difficult carrier sample, not a rebuild of the core. No full module, whole-ring replication, surface smoothing elsewhere or accepted checkpoint until the applicable independent reviews pass.

If source height-graph prerequisite fails, return evidence before saving a new mesh. If the new sample fails, preserve it and report the actual failure; P sets the next task's correction budget explicitly rather than erasing the prior history.

## Local evidence references

- B18 `data/check_a4.json` and `reports/METHOD_REVIEW.md`, fixed in a4 packet.
- B19 `outputs/art/assets/mantis_lux/2026-10-08_0012_weapon_support_sample_v19/reports/TECHNICAL_HANDOFF.md`, SHA `47b71c11967d4c0252f640d5aef444e388f11473d7c2a67ebc99f0a9dfc19e45`.
- B20 `outputs/art/assets/mantis_lux/2026-10-08_0012_surface_contact_sample_v20/reports/A2_FAILURE_METHOD.md`, SHA `1da724552e9c42260ffb05fc7762b8c6d2a3ca9462f2bd74d3eeca27c4366ee5`; `reports/DELIVERY.md`, SHA `84da71eb0aaa06197ad594ab0eaea25fccd52a14225e869f1119a09b2738f0e7`.
