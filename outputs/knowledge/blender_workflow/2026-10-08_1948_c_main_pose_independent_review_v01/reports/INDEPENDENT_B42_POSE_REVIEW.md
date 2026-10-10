# C independent B42 pose-method review

## Scope and fixed inputs

P23 assigned a read-only independent review of the B42 temporary local-Euler pose method on the unchanged B38 neutral candidate. B42 `data/fixed_handoff.json` SHA-256 is `fbefda77e05e6c5eb3ca8d13dedcc5f19411355b9bc02044679bca51109537fa`. I rehashed all 150 local files and 190 listed input references (340/340 match; 331 distinct paths). The candidate before and after the C supplement remains SHA-256 `fdd7299bd0f6db63ad80cac0d4c8c87657a7bac2b3738cc4145fdc84b9eac41a`.

The independent numerical script is `scripts/recompute_pose.py`, with full results in `data/independent_pose_results.json` and `logs/02_independent_numeric.log`. It composes its own binary64 4×4 rotations about the frozen yaw `(0,-789,84.5)` and pitch `(0,-752,116)` pivots, using B38 R3 neutral vertices. It does not import B42's ideal-reference function or use the actual posed matrix to make the ideal position. B42's pose files provide the actual evaluated matrices and actual Blender world vertices.

## Independently reproduced sampled motion

The complete 13 yaw × 9 pitch grid contains 117 unique poses. All 25 owned objects appear at each pose: 13 pitch meshes, 5 yaw meshes, 4 fixed meshes and 3 roots. All 2,574 mesh comparisons and 351 root origins were checked. Each mesh retained its B38 neutral parent, local evaluated vertices and triangles. B42's recorded root Euler angles match the requested yaw and negative pitch, with unchanged location, scale, parent and parent inverse.

| Comparison against independent ideal motion | Maximum absolute coordinate difference | Maximum 3D distance | Over original 0.0001 m coordinate bound |
|---|---:|---:|---:|
| **Actual Blender world vertex** | **0.00008767430676925869 m** | 0.00008769222805817833 m | 0/2,574 |
| Saved evaluated pose matrix × local vertex | 0.000054696431448064686 m | 0.000054823163297068345 m | 0/2,574 |
| Pose-matrix-chain component | 0.00005431273791600688 m | 0.000054380647089187705 m | 0/2,574 |
| Neutral-world-extraction component | 0.00000762939453125 m | 0.000007629394612214659 m | 0/2,574 |
| Actual world extraction minus binary64 matrix/local product | 0.00003376898314400023 m | 0.000034071394969734 m | 0/2,574 |
| Original B38 world-matrix method, same independent reference | 0.00015934330008349207 m | 0.0001619337254710196 m | **100/2,574** |

The actual-world maximum is on `B14.laser.focus_outer` at yaw −25°, pitch 5°, vertex 2 Y. The largest root-origin coordinate difference is 0.000027458750082587358 m at the pitch root; the other two roots have zero. The old B38 maximum is again `B14.laser.trunnion.1` at yaw +25°, pitch 20°. The slight last-digit differences between C and B42's 3D-distance reports arise from the independent binary64 operation order and do not change any coordinate-bound decision. The original B38 failure remains preserved.

The first C numeric command (`logs/01_independent_numeric.log`) stopped because its neutral-schema assertion expected a mesh-only `evaluated_matrix` field on an empty root. I corrected that assertion to use the frozen ordinary root matrix; the failed log remains intact. The second command completed all comparisons. No model or B42 file was changed.

## Independently captured protection and restoration

B42's fixed pose files contained only the 25 owned objects and author-calculated empty protected-difference lists. For independent protected-object evidence, P registered one C-only Blender inspection as `C_P23_B42_PROTECTION_SUPPLEMENT`, binding the frozen script and absolute outer/inner argv. `logs/04_registered_supervised_supplement.log` records the guarded, supervised run with B42's `--background --factory-startup` environment. It was one execution: Blender exit 0, 13.7275 s supervised, sampled process-group RSS peak 391,299,072 bytes, no resource stop or retry. No `.blend` save occurred.

The C script reopened the same candidate and replayed the **same** 117 temporary local-Euler poses. For each pose it independently evaluated the matrices of all 1,913 protected IDs, computed a canonical SHA-256 over sorted ID plus all 16 binary64 matrix entries, and compared each matrix to the actual neutral matrix. All 117 pose digests equal the neutral digest `b97426750161bab08417c88356e15640dbc21ebf1f0456b627c2f82e2dd80f97`; there are zero changed protected IDs. The script also re-extracted all 25 owned objects each pose: every evaluated matrix, local/world vertex list and triangle list matches B42's fixed pose file exactly. Raw C evidence is `data/neutral_protected_matrices.json`, `data/protected_pose_digests.json` and `data/supplement_result.json`; `scripts/verify_supplement.py` independently rehashed and audited these files in `logs/05_postrun_file_audit.log`.

The complete 1,938-object neutral snapshot equals B38's frozen R3 snapshot. After restoring both root Euler channels, the full scene snapshot equals the neutral one, including objects, geometry hashes, materials, worlds and presentation. Both C snapshot JSON files have SHA-256 `07a389e2fbe4dbb73653d7d834cb9798983644965fb45ad3cdb6e26bcd2250a1`; candidate SHA is unchanged. The raw snapshots and independent diff are retained in `data/neutral_full_snapshot.json`, `data/restored_full_snapshot.json` and `data/independent_restoration.json`.

## C disposition

**B42's local-Euler temporary pose method and its frozen actual pose records pass this 117-pose C review under the unchanged 0.0001 m coordinate bound.** The protected-scene and restoration gap in B42's original packet is closed by the separately registered C read-only capture. These pose records can serve as the actual sampled-motion input for P's later physical geometry checks, subject to their own registration and independent acceptance.

This review does not prove continuous motion between samples, finite joint contact, source/entry clearance, collision absence, whole-model design appearance or any of the later eight geometry stages. B38 remains an unaccepted model candidate; no checkpoint, `current`, assembly, export or Godot promotion follows from this result.
