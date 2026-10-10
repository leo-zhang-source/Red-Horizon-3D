# C independent review — P16/B35 shield trace

## Decision

The frozen B35 trace **now proves the local failed-event field assignment path** that B30/C0808 could only suspect: `root.cell.0020` used source 48 from a representative only 9.91 µm outside its approved domain, then propagated that plane to the shared failed node 2.223803683 m outside that domain. `root.cell.0021` used source 49; the two fields disagree by 0.075739942376 m against the unchanged 0.0001 m threshold. This is a **numeric failure diagnosis**, not a model repair. The precise upstream ancestor of every final network edge is still unproved.

C finds the proposed source-domain-labelled shared graph method responsive to this failure and broad enough to warrant **one separately authorized, bounded, no-model full-domain numeric validation**. The method has not been implemented, timed, or shown feasible within the 0.0001 m float32/position rule. It grants no model attempt. Both trace executions are spent and the model budget remains zero; P brings any new finite budget to A.

## Bound packet and execution

- P16 contract: `outputs/knowledge/blender_workflow/2026-10-08_1733_trace_evidence_repair_plan_v16/reports/TASK_CONTRACT.md`; B35 fixed handoff SHA-256 `ab018c83ea36e203c15c2ddd83666dfeb2405fcd48e6c513cb8c5b5d2498825e`.
- C independently matched **39 B35 packet files plus 36 frozen input references**, including B30/B33 handoffs, scripts, markers, logs and design/source inputs. `data/packet_audit.json`, `logs/09_packet_audit_fixed.log`.
- C regenerated the complete B33→B35 unified code diff byte for byte: **four bounded hunks**. They add truthful `None`/empty/unsupported evidence representation, skip spatial comparison only for unrepresented metadata, record the limitation, and correct stdout wording. The cell/field selection, line network, grid, tolerance, expected assertion and stop path remain in the unchanged code. Old B33 `NoneType` failure/marker is preserved; B35's distinct marker and `logs/03_trace_evidence_repair.log` show one expected failed-assertion capture and no production mesh. `data/instrumentation_audit.json`, `logs/17_instrumentation_audit_fixed.log`.
- C did **not** rerun either trace or invoke Blender/the compiler. This is read-only recomputation from `data/incident_trace.json` and static code inspection.

## Independently recomputed incident geometry

| Item | C result |
|---|---:|
| Failed node XY | `(572.4270629882812, -155.94488525390625)` |
| Source48 vs source49 bottom at node | `141.391236223069` vs `141.315496280693` m; spread `0.075739942376` m |
| Cell0020 source choice | nearest source48; no `covers` hit; representative 9.911 µm outside approved source48 |
| Cell0020 failed-node distance from source48 | `2.223803683` m; raw1093 also does not cover node |
| Cell0020 area outside chosen source48 | `0.0005870430970 / 0.0006654709578 m²` = **88.2147%** |
| Cell0021 source choice | nearest source49; no `covers` hit; representative 13.675 µm outside approved source49 |
| Cell0021 failed-node distance from approved source49 | `50.280 µm`; raw1096 covers node |
| Cell0021 area outside chosen source49 | `0.0007759644641 / 0.0011583659798 m²` = **66.9878%** |
| Common short cell edge | `0.00008631674575` m |

C reconstructed the saved cell polygons, source domains and raw triangles with Shapely, recomputed their areas, containment and distances, evaluated the recorded affine fields, and matched the saved integer-grid rings to world XY. The failed node is outside both approved and snapped root domains. Raw triangles1093/1096 share the exact 3D edge and their bottom fields agree at its endpoints to `2.84e-14 m`; the 75.74 mm disagreement comes from applying source48 far outside its valid domain, not from a real gap on the original common edge. The B27 bridge is 270.45 m away. Core checks in `data/trace_audit.json` and `logs/10_trace_audit.log` all match.

The four `pre_union=None` metadata entries are recorded at line indices **6, 31, 37, 46** with source metadata and no invented spatial comparison. They may matter to complete upstream provenance, but this trace does not establish that any caused the failed event. B35 reports each incident edge as fully overlapping the final network; C can recompute actual cell edges and lengths from the serialized polygons, while the complete final network geometry is **not** serialized, so C cannot independently verify the reported whole-network overlap or assign a unique upstream ancestor. The short edge has only near line60, the cell0020 long edge only near line47/source48, and the cell0021 long edge has no represented candidate. Proximity is not unique ancestry.

### One auxiliary metric not exactly reproducible

For the cell0020 17.488 m long edge and represented `pre_union` line47, C reconstructed the exact stored WKB SHA-256, used the same Shapely 2.0.7 / GEOS 3.11.4 and grid, and matched zero exact overlap and zero minimum distance. The recorded length outside a 1.5-grid buffer is **3.990874338941 m**; C recomputes **3.990816424154 m**, a difference of **0.000057914787 m**. The failed C log and targeted rechecks are retained (`logs/10_trace_audit.log`, `logs/13_line47_recompute.log`, `logs/15_buffer_resolution_probe.log`). This prevents a claim that every auxiliary provenance metric is independently reproduced. Both values leave about 3.99 m of the edge outside that narrow buffer; neither makes line47 an exact or unique ancestor. The cell/source/height failure chain above does not rely on this buffer metric. No input or threshold was altered to force agreement.

## Diagrams actually viewed

C opened B35's four `previews/final/` images: `root_context.png`, `node_local.png`, `node_rounding.png`, and `sliver_detail.png`. They are legible and distinguish the approved/snap contours, 6 m local source-domain view, 240 µm contour view, and full elongated slivers. `sliver_detail` explicitly uses metres along the edge and micrometres across it with unequal axis scales; its shape should not be read as a to-scale model. These are trace diagrams, not Blender renders or visual model acceptance.

## Method review and required next gate

B35's **one** proposed method assigns each positive-area intersection piece an original source-domain identity before constructing a single shared boundary graph. It retains typed polygon/line/point/collection constraints, maps original to float32-represented nodes and faces without reassigning whole cells by one representative, and stops on lost lineage, collapsed/crossed topology or a >0.0001 m position/field defect. This directly targets the observed cell0020 propagation. It treats the four `None` entries as evidence to classify, not as a proven cause to remove.

The proposed numeric validation covers all four B26 parts rather than only the two failed cells; all 87 source pieces and 3,863 original source triangles, full domain unions/holes and highest-source relations; actual shared edges and float32 mapping; B27 bridge1840 surface/four sides; all twelve full-foot domains and unchanged 0.02 m bearing/nonpenetration and 0.0001 m representation requirements. It preserves the fixed design and calls for actual mesh, protected-scene, visual and independent C checks only after a separate later model authorization. These are appropriate **planned checks**, not results.

Feasibility remains untested: the 86 µm observed shared edge is close to the 61 µm grid scale, and a common graph may reveal incompatible source overlaps, `None` boundaries, or topology changes. The method correctly says to stop and report such conflicts rather than relax requirements, choose a nearby plane, delete a small cell, or change the shape. C recommends P present to A the stated finite sequence: one no-model full-domain numeric proof; only if that proof passes and A authorizes it, one isolated model candidate followed by the complete actual-model/C review. No automatic retry or model promotion follows from this report.

## Audit-tool corrections

C's first packet checker misread “75 references” as 75 B35 files; the packet contains 39 B35 files + 36 frozen inputs. `logs/07_packet_audit.log` retains that false count failure; `logs/08_packet_count.log` and corrected `logs/09_packet_audit_fixed.log` prove all 75 hashes match. C's first static checker had a case-sensitive stdout substring error; `logs/16_instrumentation_audit.log` is retained and the corrected same-scope check passed in `logs/17_instrumentation_audit_fixed.log`. These C checker fixes did not alter any B35 evidence or model.
