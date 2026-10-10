# P09 base05 diagnosis and one proposed repair

B_CORE / P09_CORE_CHECKPOINT_BASE_PROBE. This is a completed read-only diagnosis, **not a repair release or whole-core acceptance**. P must first give this fixed packet to C to review the diagnosis/protection boundary, then freeze any local model task. Approved v10 low broad armor-base effect remains the design basis. No new model, Blender save, new design render, export, assembly or current-link change occurred.

## Checkpoint

`models/checkpoints/carrier05_context_technical_checkpoint.blend` is a byte-for-byte copy of B25 t0, SHA256 `ddfff263629ee9fe39ca54d20e36f2cba6ef2679ed7bd4404ea68233d5ba3df4`. C0237 independently reopened the identical source, passed its 12 checks and reviewed six views. Only carrier05 structural/contact and visible no-new-protrusion scope is accepted. Hidden top was occluded; the other1942 objects, base striping, carrier06, optics/emission and overall design remain unaccepted. See CHECKPOINT_SCOPE.md, checkpoint README and full1942-ID protection list. Copying did not reset historical failure counts or turn the surrounding scene into an accepted baseline.

## Actual-scene evidence

Registered read-only `B28_INSPECT_BASE05_CAUSE` reopened R3/a4/t0 in Blender5.2.1LTS; extraction finished in2.239s, peak RSS395,837,440bytes. All source byte hashes and full before/after scene snapshots match. a4 and t0 base05 raw/evaluated records are identical. base04/base07 provide unchanged neighboring references. `data/actual_base_geometry.json` contains actual coordinates, evaluated polygons/triangles, corner normals, materials and adjacencies; `base_summary.json` and `diagnostic_analysis.json` contain reproducible measurements.

| Evidence | R3 base05 | a4/t0 base05 |
|---|---:|---:|
| Outer upper triangles |16|72|
| Max internal outer adjacent-normal angle |14.454°|33.685°|
| Internal outer edges above20° |0|22|
| Max outer triangle aspect indicator |1.484|1127.438|
| Max polygon nonplanarity, whole base |0.382500m|0.0000798m|
| Smooth polygons / custom normals / modifiers |0 / false / none|0 / false / none|

The internal inner upper faces have maximum adjacent angle **0.401°**, zero edges above20°. The earlier summary's43.822° near r178 was the legitimate inner-to-outer cross-section knee, whose edge midpoint fell just below178. It is expressly excluded from the internal-band defect measure. Neighbor04/07 outer maxima are7.796°/7.414° and no edges above20°. Neighbor numbers are comparison evidence, not automatically universal design thresholds.

All used base05 material nodes/values/links are exactly identical R3/a4/t0; only slot0 is used. Raw/evaluated coordinates and corner normals match; no modifier or custom-normal layer explains the change. t0 upper split-to-geometric differences are at most0.411° inner/0.324° outer, far smaller than33.685° between outer faces. No near-zero-area triangle or nonmanifold edge was found; projected upper-face unions contain no positive-area overlap. This overlap result is a height-surface check, not a full solid self-intersection certificate. R3 nonplanar polygons also have averaged polygon-normal differences; R3 was not flawless or an approved final visual baseline.

## Visual correlation and limits

Actually viewed original files: B16 `renders/preview/core_low.png` (R3 wide low view), B25 `local_low_oblique.png` and `side_back_interface.png`. The B25 low view shows repeated pointed light/dark wedges on the purple outward sloping base immediately below the red band/backing. The side view shows the same base faceting while its inner plateau is comparatively quiet. R3's broad coarse facets are less needle-like, but camera/framing differ: this is not a controlled render A/B.

Actually viewed new **actual-data diagrams**, not model/design renders:

- `renders/preview/actual_low_camera_normals_v2.png`: same orthographic low-camera position/orientation/55m width and1200×900 viewport as B25; viewport begins110px below the diagnostic header. Exact projected positions of the long outer triangle boundaries match the repeated wedge region of the original image (e.g. x≈313,347,553,607px). Yellow marks only internal outer edges above20°. Other-object occlusion and lighting are deliberately absent; outer-face right/bottom clipping is the original camera crop, not missing data.
- `renders/preview/actual_upper_source_maps_v2.png`: actual R3/t0 upper faces at identical XY scale. Green t0 faces are the61 carrier support source faces; orange points locate current/historical outer-foot contact samples (also plotted on R3 for positional reference, not a claim the shoe existed in R3).

Together, actual geometric normals and matching wedge positions support **real outer-cap faceting produced by long thin, irregular triangles** as a substantial contributor to the visible striping. Flat shading and the unchanged lit material expose it. Statistics alone do not establish every pixel's cause; no smoothing/material intervention or controlled alternate-topology render was authorized/run, so lighting/shadow contribution and visual success of a repair remain unproven. Merely changing normals would not remove the measured geometric folds.

## One method proposed, not executed

Rebuild only base05's **outer upper cap** as a coherent radial ruled strip between its exact existing inner and outer polygonal boundary contours. Use one shared boundary graph, angular stations at contour breakpoints, bounded cells/triangulation; retain boundary vertices and their world coordinates rather than separately rounding/welding faces. Do not drag the hull-source subdivision fan across this exposed cap. The interior cap may move; original underside, perimeter, r178 knee and all inner upper faces remain exact. Retain flat shading and original materials initially so a new geometric result must stand on its own. This is one method with a necessary contact refit, not a menu of alternatives.

The proposed cap set is the72 actual outer-upper triangle IDs recorded in `diagnostic_analysis.json/proposed_outer_ids`. Freeze all97 inner-upper faces, a stronger boundary than the61 whole source triangles needed by accepted carrier05. The61 extend r150.981591–178.000165m; never select protection just by a rounded radius or carrier nominal r152–162 footprint. Preserve source triangle ID/vertex membership, coordinates and orientation using explicit source-ID mapping; their fingerprint is `9ac192b79cfceb9811d1ffd2b89bd36b2a7c8ab86d3cbc63405d16df0dde3626`. Mesh-wide data-array byte equality is not promised after another region is rebuilt; protected face records/world geometry must be exact. All carrier05/backing05 object geometry and nonmesh properties remain exact. Other base05 faces/edges must retain original geometry; any needed topology split beyond this scope must return to P before execution.

### Outer shoe is an actual scope conflict

The prior a4 check has1148 lower-face samples for `B16.core.contact.outer.1`, all hitting base05, gap0.003815–0.005966m and **zero existing failures** against0.02m. C's t0 protection confirms this non-carrier object was unchanged. Do not describe the old overall failed check or carrier06 as an outer.1 contact failure.

Using those actual foot coordinates and the current actual cap boundaries, a continuous radial ruled-height calculation yields1148 valid queries. At these points the cap change is −0.022463m to +0.000000863m. Leaving the shoe unchanged would give gap0.004065–0.027704m; **117/1148 exceed0.02m**. These are numerical preflight samples, not a newly generated mesh or a global bound over unsampled points. Frozen contact input path/hash and all per-point results are in diagnostic_analysis.json. The current historical ray tolerances are preserved; this is not a relaxation.

Consequently the next contract must, if this method is accepted, explicitly include **outer.1 lower-contact surface adaptation to the new actual cap**, while retaining its plan footprint, top surface and brace-facing interface, original material/transforms and other non-target content. Sampled movement needed is about22.5mm maximum; full footprint/side-wall feasibility, minimum shoe thickness, manifold closure and upper brace contact must be measured on the actual candidate before any acceptance. The accepted carrier support can remain exactly intact; the outer-foot contact cannot be guaranteed intact with only a base05 authorization. No silent scope expansion is permissible.

## Finite follow-up checks for P/C to freeze

One initial bounded base05+outer.1 trial is proposed; any correction allowance must be explicitly set by P, with prior attempts retained. Before building, register immutable construction/check/render scripts and inputs and freeze allowed face IDs plus foot lower-contact boundaries. If interface preflight cannot preserve protected inner faces/underside/foot upper contact exactly, stop and return quantified conflict.

On an actual saved/reopened candidate: independently compare all protected face records and1941 non-target objects if exactly these two objects are allowed; also compare target nonmesh properties, original materials/world/lights/cameras. Require closed oriented solids, no degeneracy/self-intersection/duplicate upper surfaces, exact specified boundaries, positive shoe thickness, no new silhouette/volume outlier. Compare internal outer normal variation against this fixed failed baseline and R3; a numeric reduction cannot alone certify the approved low broad armor effect. Do not flatten the legitimate r178 knee.

Recheck full actual carrier05 lower/top support using the established3640+3640 sampling plus unchanged0.02m contact/0.0001m source-boundary requirements; verify all61 whole source faces and source correspondence exactly. Recheck the outer shoe's full triangulated footprint, boundaries and interior samples against actual new base and its existing brace-side contact, rather than reusing only1148 historical points. Preserve all original failure evidence. Render original-material/light low, side/back, top/interface and whole-core views with matched cameras; B actually observes and records results, then C independently reopens/checks geometry and images. Neither a scientific diagram nor a lowered angle is final visual acceptance. A/P handle any design change; whole-core optics/emission and other rejected modules remain outstanding.

## Foot boundary addendum for C→P→A review

`data/outer_shoe_scope.json` binds the exact ID `B16.core.contact.outer.1`, all164 actual downward triangle IDs0–163 and their world vertices recovered losslessly from a4's first three samples per triangle. Their lower-face XYZ bounds are X1.399999976–12.5, Y114–125.282997131, Z219.182998657–230.498001099m; actual radii span181.505399–192.800224m. The full lower perimeter is listed explicitly, not approximated as a rectangle. Proposed adaptation permits these contact faces and only incident sidewall lower-boundary changes needed to keep the shoe closed, with XY footprint fixed. Top faces, top/brace contact and upper sidewall boundary must remain exact; do not simply translate the whole shoe.

Twenty existing positive-X outer brace-patch samples are also preserved as actual interface evidence. The present P09 extractor did **not** extract the shoe's complete top/sidewall topology or exact upper vertex IDs. Therefore this packet is sufficient to disclose a quantified scope conflict, **not sufficient as a construction contract**: a separately registered read-only shoe extraction must identify and freeze the complete upper face/vertex set and sidewall mapping before any model task. No nominal face-count guess may fill that gap. P's latest handoff requires C diagnostic review followed by A's review of this protection-scope change; only after that basis may P issue a new model contract.
