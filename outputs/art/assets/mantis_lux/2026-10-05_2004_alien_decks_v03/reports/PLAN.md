# Work order V03-INTERIOR-DECKS
Input: backups/source_v02.blend; source SHA256 0d9316127250baae3bf3b2fa9b77243e159d341ff85cf83e471399e93f35041a. Protected scene snapshot data/protected_scene.json (322 actual source objects); 555 runtime hashes in input_manifest.json. Environment unchanged, Blender 5.2.1 LTS; previous executed mechanical sample and GLB chain reused. New hard case: stacked U-stairs with real slab openings.

1. Inspect actual source and lower hull depths (done; north-west corner too shallow for square envelope, chamfered footprint selected).
2. Build architectural module from frozen source: pressure shell/decks/supports, layered rooms, atrium stairs/lift, core gallery, service systems. Keep exterior and existing flight/core objects protected.
3. Independent actual mesh checks: protected fingerprints, floors/heights, sampled ground and 2.1m clearance on all mission routes, stair riser/tread dimensions, slab openings, support endpoints, three levels, remaining original flight paths. Write failure evidence, max three local repairs.
4. Inspect actual renders: exterior unchanged; coherent interior cutaway; each deck; atrium closeup/eye-height; stair and core transitions; engineering space. Correct only interior/presentation.
5. Save internally checked architecture checkpoint; reopen it, export GLB and import it; inspect bounds/materials/IDs/animation parents; register package and user review status.

Dependencies: outer geometry -> actual hull support intersections -> pressure frame; deck openings -> stair modules -> independent route checks; core geometry -> gallery interface -> descending stair. Hard requirements and numeric tolerances in SPEC. No game engine test implied. Review scope remains pending user confirmation.

Attempts: initial build pending. All commands through project_journal with new logs. Restart by reading state/SPEC/PLAN/protected_scene and current candidate; source and prior batches read-only. Final review must distinguish geometry checks, assistant visual inspection and user acceptance.

Completed: four build attempts (initial plus three bounded repairs); R3 geometry passed. Thirteen actual images reviewed, including corrected render-only cutaways. Full checkpoint reopened with sixteen checks; standalone hub with 494 objects reopened; GLB with 1707 meshes passed nine roundtrip checks. Library partial Scene write crashed; normal isolated save-as fixed module delivery without altering the validated full checkpoint. User approval remains pending.
