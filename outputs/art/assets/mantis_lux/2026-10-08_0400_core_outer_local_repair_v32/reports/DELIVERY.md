# P13 one bounded outer-cap candidate delivered for C review

B_CORE executed exactly one registered initial model candidate for P13_CORE_OUTER_LOCAL_REPAIR. Automatic geometry corrections0, no second model execution. Candidate `workfiles/outer_local_initial.blend`, SHA256 **0380b3f2496012a190714c2a6daed9c47646acbea4f341836f0aa23b5746674f**. Source B28 contextual checkpoint remains byte-identical to ddfff263…ba3df4; its accepted scope was only carrier05. New candidate remains **unaccepted workfile pending C actual reopen and visual review**, not a checkpoint/current/assembly deliverable.

## Change and exact scope

Only B14.core.base.05 and B16.core.contact.outer.1 geometry changed. Base outer region uses32 coherent boundary-only strip triangles in place of72; all34 boundary vertices/edges retain original coordinates. Removed20 unused vertices belong exclusively to the replaced outer interior; no new boundary or interior vertices. Dynamic minimax strip choice is frozen in parameters, not optimized by changing light/shading. All305 protected original polygons, equivalent to344 evaluated triangles, remain exact. These include97 inner-upper triangles, all61 whole carrier source triangles, underside and remaining walls/perimeter. The registered check name `base_all344_protected_faces_exact` refers to the triangle count; its actual detail records305 polygons. No frozen script was changed to hide that naming distinction.

The shoe retains all200 vertices and362 polygons (396 evaluated triangles). All existing XY values and upper100 vertices/164 upper triangle surfaces/34 upper edges remain exact. Only existing lower100 Z values adapt to the new cap plus0.005m; incident lower sidewall endpoints follow. No new lower topology/refinement was needed; no upper edge split, whole-object movement or free-space filling. Whole top and brace remain exact, including both70.850231m² close-contact area and52.778426m² preexisting free-gap area.

Explicit original→candidate vertex/polygon correspondence and permissible/retained sets are in parameters.json and scene_manifest.json. Base internal surface deviation from the previous warped cap is −0.567215…+1.349860m on complete old/new triangle intersections; its boundaries and macro knee are fixed. P reviewed this as within A0345 local-surface authorization before build. The97 inner/61 carrier source surfaces do not participate in that deviation.

## Actual reopened tests

| Actual result | Evidence |
|---|---|
|1941 other objects exact; both target nonmesh values exact; material/world/light/camera records protected|check_initial.json|
|305 original base polygons/344 triangles,97inner,61source exact; base34boundary unchanged|same + parameter/source correspondence|
|Entire shoe top/upper interface/allXY exact|same +289 full actual top-to-brace overlay cells equal to source|
|Outer internal max9.082968°,0edges>20; inner max0.401337°|same; original outer33.685120°/22edges>20|
|Full123.628656m² foot coverage,248 actual lower/base intersection cells; signed gap0.004695423–0.005013419m|actual_foot_contact.json; no missing domain or penetration|
|Established carrier3640lower+3640top points, zero failures|carrier_lower_samples.json / carrier_top_samples.json|
|Both solids one connected closed oriented component, no degenerate/duplicate faces, positive volume|base190verts/376tri, volume36007.071m³; shoe200verts/396tri, volume484.485m³|
|Complete actual vertical thickness positive|base5.994400–25.998398m; shoe0.794632–5.363388m; world-Z measure, not minimum Euclidean wall thickness|
|Independent triangle-pair enumeration: no self or current/baseline/new neighbor intersections|triangle_pair_audit.json,5,849,526 possible pairs with complete AABB rejection|
|Scene budget|1943objects,99,295 evaluated triangles|

Contact extrema are measured over all piecewise-linear actual triangle-overlap cells, including boundaries/interiors; no1148-point shortcut. Base upper/lower projection unions have no positive-area duplicates; source coverage is complete. Signed penetration tolerance remains only1e−4m for numeric precision, never0.02m allowed penetration. Measured foot gaps are all positive. Full top/brace domain retains actual +0.004989624…+4.628005981m gap and its original partial load-patch relation.

The separate pair audit enumerates actual self pairs70,500base/78,210shoe, respectively3252/4282 AABB candidates; it also compares both changed targets with each other and five complete nearby unchanged meshes (base04,brace,brace inset,carrier05,hull.upper) for candidate/source. Neighbor broad phase covers all scene objects whose bounds intersect either old/new target bounds. No BVH self-overlap shortcut or blanket shared-vertex exemption is used: only actual intersections on a shared topological point/edge are exempt. Coplanar positive area and nonshared contacts are tested. All current and baseline neighbor hits are zero. Limits: evaluated triangle surfaces and declared numeric precision, not structural stress analysis.

## Preserved failed check and material-storage explanation

The original registered check returned **17/18 passing** in log10 and remains unchanged with `passed:false`. The failing check compared exact attribute-name sets. Rebuilding with explicit original per-face material assignment caused Blender's native `material_index` FACE/INT storage to appear in both targets; source meshes represented material0 implicitly. Existing .select_vert/.select_edge/.select_poly/sharp_face protected values, UV names, custom-normal status and mesh custom properties stayed equal. Source has no UV/custom-normal layer to lose. Every original protected polygon's actual material/smooth values already passed its direct comparison.

`audit_material_layer.py`/log11 independently compares source raw per-polygon materials with every candidate explicit value: all are exactly0, expected polygon counts337base/362shoe, added layer only material_index, no removed layer, no other difference. It therefore explains a **storage-schema false failure**, not an altered material, relaxed geometry tolerance or custom-layer waiver. Raw failure and audit coexist for C to verify; do not report an unqualified18/18 original pass. Candidate bytes were never changed to address this finding.

Earlier log02 attempted unavailable Shapely during numeric inventory after environment detection; failure retained, final method uses existing NumPy/pure polygon math and no installation. Log08 check-script AST missing parenthesis is retained with the failed script; log09 fixed static check passed before the real checker was registered. Registration write_scope was corrected to the existing isolated_module enum before any execution. These tooling corrections did not consume a second model attempt or hide geometry failure.

## Actual viewed images and remaining limitations

All five original-light images were actually viewed against v10 concept and B25 before low/side views; see VISUAL_REVIEW.md. Dense needle wedges in the target low view become a few broader diagonal facets. Remaining wide facets are visible and still need C/A evaluation. Carrier silhouette and macro knee/contours appear stable. Neighboring old streaks persist. Top and close foot view are substantially occluded; full seating is supported by geometric evidence, not complete direct visual coverage. Entire context, optics/emission and other ring sectors remain unaccepted.

Actual Blender5.2.1LTS: build0.991s/peak389.84MB RSS; primary actual check1.554s; independent pair check2.150s. Cycles CPU24samples1200×900 original-light renders: top11.12s, low12.22s, side14.22s, full7.74s, foot10.89s, peak2.070GB RSS. These are recorded command/render measurements, not interactive FPS or a general reliability rate. Render slot released to P.

## Handoff boundary

All model operations were registered through project_journal, fixed source hashes preserved. Deliver separate parameter/build/check/render/pair-audit scripts, actual records, logs, before-reference image hashes and viewed images. P maintains shared index/control; B did not modify those. Ask C to independently reopen this exact candidate, verify scope/custom-layer explanation/full contact/self-intersection/protection and compare the actual images. A/P then decide local acceptance; no automatic checkpoint, full-ring propagation, optics fix, export, assembly, Godot or current update. If C finds a failure, the initial1/automatic correction0 release ends and returns to P; historical P01three/v14three/P06zero counts remain.
