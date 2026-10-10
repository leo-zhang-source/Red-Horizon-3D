# P06 single-carrier trial specification

B_CORE thread01a11a48-c47c-7eb3-8021-e089b2447a10; assignment P06_SINGLE_CARRIER_TRIAL, contract SHA019697cd09a364b9bf62abc01394e1ca5ad1d2452fa38a407143b5aff0900a6d. Outer stage remains blockout. Source/approval/design/P03/C evidence hashes in data/inputs.json. C's source audit was fixed-data only, not a Blender reopen; any later carrier checkpoint requires C actual reopen.

Only B16.core.contact.carrier.05 mesh geometry may change. All1942 other objects and target ID/parent/world/local transform/material slots and meaning/visibility/props/collection stay exact. No new object, source edit, new shader, carrier.06 repair, assembly or export. Use failed a4 as frozen candidate source; no accepted checkpoint is implied. v06 remains recovery baseline.

Meters, +Z up. Correct the old failed footprint to the explicitly authorized nominal18-vertex annular polygon, parameters in data/parameters.json. Source base.05 actual upper geometry+.005m worldZ is the lower surface; horizontal topZ239 meets backing.05. Actual source coverage first; inconsistent source assumptions stop before new mesh creation.

Chosen implementation: one constrained planar triangulation containing actual source-face constraints and nominal footprint, with shared vertices/edges and origin-face provenance. Construct lower sheet once, prove connected coverage, then reverse lower faces/add top and only true external side walls. No per-polygon centroid fan, post-extrusion weld, averaged discontinuous heights or smoothing concealment.

Acceptance: every actual lower triangle must lie within one actual source triangle/plane, with explicit provenance; all boundary/interior samples agree across source algebra, short actual up/down rays and shared full-area constraints. Absolute gap≤.02m with zero missing/contradictions. Top239 within.0001m, positive thickness, backing interface≤.02m. One closed orientable connected shell, each edge two opposite uses, zero degenerate/duplicate/self-intersecting faces, positive volume. Boundary≤.0001m, relative area error≤1e-6, no holes/overlap. Whole budget≤3600objects/400000evaluated triangles. Reopen, preserve all non-targets and original materials/world/lights/cameras.

Actual original-light local top/low-oblique/side/back interface/full-core views plus separate wire/normal diagnostics are required and must be viewed. Existing base streaks, carrier.06, optics and emission failures remain open. Author checks never constitute whole-core visual or C acceptance.

New method budget: one initial candidate plus at most2 target-only corrections. Prior v14visual3 and P01initial+3corrections are retained. P registers immutable scripts before execution; no further local task or checkpoint without appropriate P/C release.
