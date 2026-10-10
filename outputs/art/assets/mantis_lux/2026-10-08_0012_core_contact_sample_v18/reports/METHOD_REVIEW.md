# B_CORE local contact method: stopped after final correction

Task P01_CORE_CONTACT_SAMPLE, P01 contract SHA 2adfc9f9c8705bc17e54344c4a91e10c7e65a5cedda4d47fa1834c8eff92e385. B author 01a11a48-c47c-7eb3-8021-e089b2447a10. Scope: two existing sectors and one brace, six new support/backing objects. No model checkpoint accepted and no propagation, assembly or export.

## Final actual result

a4 candidate `workfiles/core_contact_a4.blend`, SHA 44cdea121e1513a8f996003796221b91357bc4a8217681fe622a25edf7307dfb. Actual saved and reopened with Blender 5.2.1 LTS. 1943 objects, 99675 evaluated triangles; build 0.664s, peak RSS 437420032 bytes. Actual source comparison preserves all 1927 non-target objects and original material/world data. Budget, roots, original brace footprint, shoe footprint, base r193, red emitter geometry and protected optics pass.

13 of 15 author checks pass. Two carrier supports still have 14 and 6 nonmanifold edges. All other target objects are manifold, and all target objects have zero evaluated degenerate triangles. The all-downward-face test has 8498 samples with zero missing rays, but 28 samples exceed the unchanged 0.02m tolerance. All bad samples belong to the two carriers; maximum signed gap is 0.97161865234375m. This is a failed mesh result, not an approved gap exception.

The sampled high-error faces are at carrier top z239 (e.g. x27.4360008/y86.3190002), oriented downward because the constructed mesh is defective. Bad edges also persist inside the surface arrangement, e.g. vertices x26.6100006 and26.6119995 at y82.137001/z238.823. Therefore moving external clipping boundaries was insufficient. No faces, failures, thresholds or point counts were removed from the checker.

Three actual brace load patches (120 points) pass with signed gaps 0.0049896..0.0050201m, including the new sloped outer seat. Backing interfaces (120 points) pass at 0.0050049m. Brace/structural crossings remain zero. Local emission diagnostic still has 36/150 blocked rays; emission functionality is explicitly unaccepted.

## Attempts and evidence

| Candidate | Method change | Actual remaining failure |
|---|---|---|
| a1, initial | Actual full-shell clipping, three brace seats, dark C backing | Topology, underside gaps/misses, original unused materials lost on save, brace intersections; C visual rejection |
| a2, correction 1 | Shared edge subdivisions, brace radius-safe seats, exact inset, preserve unused materials on allowed slot | Materials/intersections fixed; fine topology defects and lower-face test still fail |
| a3, correction 2 | 1mm canonical vertices, global edge splits, wide tapered outer shoe | Base/shoe topology fixed; carriers16/6 bad edges,44 missed rays, max1.13385m; outer foot still elevated |
| a4, correction 3 | Inset carrier boundaries, r192.8 shoe trim, lower sloped outer seat | Missed rays reduced to0 and sloped seat passes; carriers14/6 bad edges, max0.97162m, therefore fail |

One earlier a1 API runtime repair is separately recorded. Historical v14 visual repairs remain3; this method has4 saved candidates and3 corrections. Stop rule is reached. All old candidates, immutable scripts, fixed packets, execution logs and failed reports are retained. The source R3 itself remains unaccepted; v06 remains the recovery baseline.

## Evidence-based next-method proposal for P

Do not increase welding distance or keep repeating the same independent clipped-polygon fan scheme. It cannot reliably preserve a valid planar arrangement through repeated carrier-on-base clipping. The observed 2mm edge splits and inverted top fragments persist after moving boundary coincidence.

A different bounded method should first construct and validate one shared XY planar subdivision with explicit crossing constraints, then transfer source triangle heights, classify top/bottom once and extrude only the actual external boundary. Before any full-module rebuild, use only one carrier as the difficult representative sample and prove topology, all-face contact, save/reopen and visual smoothness. Alternatively, exploit the known simple base construction to make a conforming carrier directly from the actual base faces, avoiding a second independent clipping tessellation. These are proposals only: no new model command or a5 was authored/executed.

Reuse of a4 base/shoe/brace geometry is conditional on P/C review; it must not be labeled an accepted checkpoint. Side/base facet streaks remain a separate visual defect even where topology tests pass. Optics, other sectors, full-ring firing clearance and whole-core appearance remain open under their own later tasks.
