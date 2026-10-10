# C independent diagnosis of B38 motion comparison failure

## Frozen scope and method

- P task: `outputs/knowledge/blender_workflow/2026-10-08_1821_main_mount_correction2_plan_v19/reports/C_MOTION_DIAGNOSIS_TASK.md`, SHA-256 `d80d42733efd4d5f93599f2efdbf82587c85dca7bbb5d70dab72436b4abab81d`.
- B38 handoff: `outputs/art/assets/mantis_lux/2026-10-08_1821_main_mount_correction2_v38/data/fixed_handoff.json`, SHA-256 `8f7b40be1cd40993c8d85e40c61522b8ba1afa172dc36f8c79375b6967f5a44d`. Independently rehashed 132 local files and 113 referenced inputs: 245/245 match. Frozen candidate `.blend` SHA-256 `fdd7299bd0f6db63ad80cac0d4c8c87657a7bac2b3738cc4145fdc84b9eac41a`.
- Valid actual extraction: B38 `data/actual_geometry_r3.json` and `data/actual_pose_matrices_r3.json`; the earlier extraction's scope error makes it unsuitable. Independent script and complete results: this batch's `scripts/diagnose_motion.py`, `data/independent_motion_decomposition.json`, `logs/09_precision.log`. The script only reads frozen inputs and writes to this C batch. It does not import B's adapter or call Blender.
- **Pose provenance:** B38 `scripts/extract_check_r3.py:23–28` assigns yaw/pitch `matrix_world` values temporarily, records evaluated matrices, then restores the roots. Its next action opens another `.blend`; there is no save call in that extractor. The only `save_as_mainfile` in the B38 scripts is in `build_candidate.py` before this extraction. Thus these 117 poses are measurements of the extractor's temporary motion-setting method on the frozen neutral candidate, not poses saved into the candidate `.blend`.

For each of 117 poses and 22 meshes, I built 4×4 yaw/pitch transforms from frozen pivots using binary64 trigonometry. For a pitch child `T = Y·Q`; for yaw-only `T = Y`; for fixed `T = I`. The coordinate residual is exactly decomposed as:

`E_total = (M_pose·v_local − T·M_neutral·v_local) + T·(M_neutral·v_local − W_neutral_exported)`.

The first term isolates the evaluated pose-matrix chain; the second isolates the neutral exported-world-vertex chain. Reported maxima use absolute *coordinate* difference, matching the failed B gate, rather than Euclidean distance. The 22 mesh parents are 13 pitch, 5 yaw and 4 fixed; three other owned objects are roots/empties. Thus 2,574 object/pose comparisons were made.

## Observations

| Measurement | Independent result |
|---|---:|
| Total comparisons over 0.0001 m | 100, all pitch children, in 12 of 117 poses |
| Largest total coordinate residual | 0.00015934330008349207 m, `B14.laser.trunnion.1`, yaw +25°, pitch +20°, vertex 83 Y |
| Largest pose-matrix-chain residual | 0.00015898548360837594 m, `B14.laser.trunnion.-1`, yaw −25°, pitch +20° |
| Largest neutral-world-extraction residual | 0.00000762939453125 m, no threshold exceedance |
| Largest pitch-root translation matrix residual vs ideal `Y·Q·M0` | 0.00012396019985772 m (yaw −25°, pitch +10°; the +25°/+20° pose has the same maximum magnitude) |
| Largest yaw-root translation matrix residual | 0 m |
| Largest child residual after propagating the *actual* parent root matrix | 0.000060558319091796875 m |

At the worst vertex, the total Y residual is −0.00015934330008349207 m. The pose-matrix-chain term at that vertex is −0.0001587404132123993 m; its neutral counterpart is therefore about −0.000000603 m. The original B maximum and count reproduce exactly, while the independent matrix composition shows that neutral world extraction is not the source of the 0.1 mm exceedance. All serialized local vertices, neutral world vertices and pose-matrix entries round-trip exactly through IEEE binary32. This is consistent with precision loss during Blender's parent/pose matrix evaluation. The specific internal rounding sequence has **not** been proved from these saved records alone. The saved parent matrices and child residuals, however, prove the displacement already exists in the evaluated transform data; it is not merely an error in B's `transform()` reference function.

The failure is concentrated in the pitch hierarchy. For example, yaw 0°/pitch 0° has zero pitch-root matrix difference, yaw 0°/pitch 20° has at most 0.0000076294 m pitch-root translation difference, while yaw +25°/pitch +20° reaches 0.0001239602 m at that root. Those pose-specific changes further support a composed-transform precision issue in this temporary evaluation. They do not identify a defective saved mesh, hierarchy or physical collision.

## Contract and disposition

P19 `TASK_CONTRACT.md` states `1e-4` m is a numerical representation bound reported separately from shape budgets, and explicitly forbids treating it as penetration allowance. B's two-chain test is a valid diagnostic of sampled evaluated kinematic positions against ideal rigid motion. It does not, by itself, check actual solids, interfaces, source clearance or continuous motion. The records prove the sampled evaluated positions exceed the stated numeric bound if that bound governs posed positions. The contract does not explicitly designate this two-chain test as the sole definition of representation precision, so the semantics of accepting posed evaluation must be kept separate from geometry acceptance. No threshold increase, error reclassification as harmless, or pass is supported.

**C disposition: B38 validation remains failed and its candidate frozen; a saved-model defect is not established.** The actionable problem is in the extractor's temporary pose assignment/evaluated matrix path, with the exact Blender-internal rounding mechanism unconfirmed. The present evidence does **not** justify consuming a model correction3 attempt. P can register a bounded read-only validation of a different pose-setting method on the unchanged candidate, owned by B, which preserves the same physical pivots and motion and independently compares the resulting actual evaluated vertices to the ideal coordinates under the original `1e-4` bound. The first failed extraction and log must remain intact. If that method passes, the full actual geometry, interface and sweep checks still have to run on the resulting actual poses before acceptance; if it fails or shows a saved hierarchy fault, P/A can decide whether a model correction is warranted. If P/A clarify that `1e-4` applies only to neutral model representation, they must still assess actual posed geometry against all protected sources, intended contacts, finite joints and continuous clearance; the present failure cannot be erased by using a common reference chain for both sides.

No collision, free-span, interface, protected-source sweep or later eight B38 stages is accepted by this diagnosis. No model, check threshold, B output or handoff file was changed.
