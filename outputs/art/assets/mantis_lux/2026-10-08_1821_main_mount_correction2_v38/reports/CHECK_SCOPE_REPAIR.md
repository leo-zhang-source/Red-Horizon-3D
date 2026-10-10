# B38 read-only extraction scope repair, dispatched by P

P explicitly returned one check-only preparation after log08 failed. No model modification or budget reset. The original registered script, registration, log08, all first extraction outputs and candidate are frozen. Repair uses extract_check_r2.py and *_r2.json outputs, with independent registration before execution.

Cause: the first script selected every v06 object absent from B24, yielding1025 historical objects rather than22 restoration references. Many old prototype bodies were intentionally replaced in later scene versions; absence alone is not restoration authorization. The first60 checks report58pass/2fail, and the wrong external mesh inventory is2674/186945. This is an extraction selection defect, not collision evidence or a passing external check.

Repair: read already contract-bound B31 full_actual_geometry.json SHA701acfb9aca85d98f97c46b30d1bf1853be7e849df6d4220de02133d6b81cf68, enumerate its exact22 restored stable IDs (20ext.rcs plus ext.repair_skin.upper/lower), locate each in real original v06, compare type/parent/full matrix/materials/evaluated vertices/triangles exactly. No numerical ROI and no fallback to counts: all1913 current non-target objects remain in extraction and protection comparison. Missing identity is a failure; counts only supplementary.

Every mesh extraction now explicitly uses evaluated object's matrix_world; original object's matrix_world and evaluated matrix are recorded and compared for candidate/source/all v06 meshes. At all117poses all25owned evaluated world matrices and original matrices are recorded and compared. This answers P's coordinate-chain concern; no matrix equality is assumed. Full continuous proof is still not executed by this extraction.

Original build succeeded with candidate SHA fdd7299bd0f6db63ad80cac0d4c8c87657a7bac2b3738cc4145fdc84b9eac41a; original registered input and failed outputs must remain hash-identical. Correction2 used2/reserved1 remains; correction3 not authorized. Subsequent numeric checks and seven original-light views still await successful real extraction and their own registration.
