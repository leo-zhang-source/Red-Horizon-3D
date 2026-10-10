# P10 outer.1 full geometric scope evidence

B_CORE completed the dispatched **read-only evidence task** `P10_OUTER_SHOE_SCOPE_PROBE`. P10 contract SHA `61d86ac781e9f4632d680cdea58874891609531e1e9770d4cee73095f4884cd1`; P registered `B29_INSPECT_OUTER_SHOE_SCOPE` before execution. No new model, model mutation/save, render, current-link update, export or assembly occurred. B28 remains frozen. C and A still review the proposed scope; this packet grants no repair authority.

## Actual input and protection

Actual B25 t0 source SHA `ddfff263629ee9fe39ca54d20e36f2cba6ef2679ed7bd4404ea68233d5ba3df4` was reopened with `/Applications/Blender.app/Contents/MacOS/Blender`, actual version5.2.1LTS. Extraction took0.889s, peak RSS357,122,048bytes. All1943 before/after object records, material/world fingerprints, datablock counts and source/input file hashes remain identical. There was no rendering or hardware-performance test. Frozen before/after snapshots and complete raw/evaluated geometry are included.

Primary actual object: `B16.core.contact.outer.1`. References read only: `B14.core.base.05` and the connected brace object `B14.core.brace.0` (the measured shoe/contact region is its positive-X side). Raw/evaluated shoe vertex coordinates and polygon membership agree. No model repairs or correction attempts were consumed; historical P01 three corrections and P06 zero corrections remain recorded.

## Exact topology and protection sets

| Element | Actual IDs / count | Proposed protection or coupling |
|---|---|---|
| Lower vertices |0–99 /100|Only lower geometry potentially adapted after a separate contract; XY footprint retained|
| Upper vertices |100–199 /100|Freeze local/world coordinates exactly|
| Lower polygons / triangles |0–163 /164|Existing lower contact surface|
| Upper polygons / triangles |164–327 /164|Freeze entire surface, including portions currently outside close brace contact|
| Sidewall polygons |328–361 /34 quads|Lower endpoint changes necessarily change incident sidewall geometry; upper edge stays fixed|
| Sidewall triangles |328–395 /68|All explicitly mapped to lower/upper vertex IDs|
| Lower / upper perimeter |34 edges each|Exact coordinates, incident triangles and roles in interface_map.json|

All396 triangles are classified exactly once; no omitted faces or unclassified sidewall vertices. Top and bottom vertex sets are disjoint. Every lower vertex has exactly one upper vertex at the same XY location; the100 explicit pairs are archived. Thus lower-only Z movement does not inherently require moving a top vertex. It does require accepting a change to the incident sidewalls at the34 lower-perimeter vertices; a future task may not claim that changing only lower faces leaves all sidewalls exact. Actual164 lower triangles and34 lower perimeter edges match B28's frozen a4-derived coordinates **exactly**, preserving the source indexing and historical evidence.

`data/protected_upper_records.json` stores actual local/world coordinates, polygon membership/properties, full upper perimeter and nonmesh object values. `data/interface_map.json` records each wall triangle's exact lower/upper vertices and all perimeter incidence. `data/scene_manifest.json` points to the precise mutable/protected sets but is explicitly **not authorization to move them**. Original transforms, parent, custom properties, modifiers and materials remain frozen. The actual remaining1942 objects are all unchanged in this extraction; any eventual two-object base05/outer.1 candidate would require a separately specified1941-object regression.

## Thickness over the complete actual footprint

World-Z upper-minus-lower thickness is **0.794998169–5.355987549m**. This is evaluated on every vertex of every intersected actual top/bottom triangle pair, where the piecewise-linear difference attains its extrema. Both surfaces cover the same123.628656407m² XY footprint with no positive-area self-overlap; the overlap-cell area agrees with full top area. This closes the nominal point-only thickness gap in B28.

It is specifically **vertical thickness**, not the minimum Euclidean material distance or a solid mechanics result. No proposed changed-bottom mesh was created. A future cap/foot candidate must repeat these checks against its actual changed surface, preserving positive thickness, valid sidewalls and all upper coordinates; this present measurement is not a guarantee that any arbitrary lower edit is safe.

## Full upper interface, including the non-contact portion

The entire123.628656407m² shoe-top projection lies beneath actual brace lower-face projections. Complete triangle overlay union is123.628656407m², no positive-area duplicate overlays, uncovered residue1.56e−13m² (numerical arithmetic). This checks the entire region rather than extrapolating the historical20 points.

Define signed gap = actual brace underside Z minus actual shoe top Z. Across **all** overlay-cell vertices, the range is **+0.004989624 to +4.628005981m**. No negative-gap region was found in this full vertical top-to-underside comparison. This is not a general whole-solid collision certificate.

Only **70.850230899m²**, about57.3% of the top footprint, lies within the existing ±0.02m contact criterion; the other **52.778425508m²** has positive gap above0.02m. The close-contact region intersects131 actual shoe-top triangles and11 brace lower triangles, sometimes only a portion of a triangle. Full clipped XY polygons, both surfaces' XYZ and signed gap values are in `interface_metrics.json/brace_contact_cells`; all overlays and out-of-tolerance regions are retained in `full_interface_analysis.json`. The maximum0.02m value in the contact subset is a clipping boundary, **not a claim that the whole top has maximum gap0.02m**.

Historical20 positive-X brace-patch samples were valid for their declared finite load patches. This full-area evidence neither rewrites those passing samples nor declares the entire upper interface load-bearing. P/A/C must assess whether the present finite support patches match the approved functional design. For the proposed bottom adaptation, protect **all** top faces and the brace object, so neither existing close-contact patches nor existing non-contact spans change silently.

The historical1148 bottom samples still represent passing current contact. B28's117 predicted exceedances are a consequence of the proposed changed base cap, not current lower-foot failures; P10 performed no new cap or shoe adaptation.

## Viewed actual-data diagram and limits

B actually viewed `renders/preview/actual_shoe_scope_v2.png`: left shows the full top XY mesh with only the measured close-contact region in green; margins remain gray. Right shows all actual edges, with no hidden-line removal, upper/lower perimeter distinguished. The first filled oblique diagram is retained as exploratory evidence; overlapping projected faces could suggest a solid appearance, so v2 explicitly uses wireframe. Neither diagram is a new design preview or visual acceptance of the shoe/model. No new Blender render was required by P10.

## Handoff and next boundary

This packet fills the exact face/vertex/topology evidence missing from B28. It demonstrates a separable protected top and a precisely identified lower/sidewall edit region; it does **not** prove the proposed cap tessellation will cure striping or that a changed foot will preserve contact. P should route fixed evidence to C and A for the protection-scope decision. Only afterward may P issue a separate immutable base05 outer-cap plus outer.1 lower/incident-sidewall model contract, with full carrier61-face/inner97-face protections inherited from B28. Preserve whole top, brace-facing interface and34 upper edges, base underside/perimeter and original scene presentation. Any need to change these frozen items returns to P/A before editing. Whole-core optics/emission and other rejected context remain outstanding.
