# Task V04-EXTERIOR

Input: backups/source_v03.blend; SHA256 525919bea994529babbf0fc84db4b0798f993985eb7ab19f33b1019dc6ff8b2d. Verify against source on disk; registry currently omits v02/v03 entries, so use actual v03 state/file/hash rather than old v01 registry entry. Do not modify historical files.

Allowed: replace armor.* objects; add ext.* modules/materials; update viewport setup and add presentation cameras. Original hull, rooms, stairs, lift, flight components, original laser/turret geometry and pivots, core, materials, lights/world protected by actual data snapshots. Existing armor beyond armor.* (spine/dorsal/fin) retained. Actual source snapshot determines counts.

Dependencies: actual hull raycaster -> fitted sample panel and mechanical details -> independent clearance checks -> full exterior assembly -> multi-view render review -> local corrections -> checkpoint -> independent reopen/GLB readback. Use already verified Blender 5.2.1 environment and normal save-as; do not use crashing partial Scene library write.

1. Inspect source data and fingerprint protected objects; reproduce solid-shading clipping issue in isolated process.
2. Build a fitted panel/mechanical representative and complete the scoped exterior detail assembly. Preserve interior.
3. Independent protection, evaluated geometry/size, attachment, portal, hierarchy and budget checks. First failure permits up to three repairs; keep evidence.
4. Render and inspect overall, top, rear/underside, dense mechanisms, laser/portal, and solid views. Record actual findings, not only generated images.
5. Save/reopen full checkpoint and isolated ordinary-save module; GLB export/import, dependency/geometry/material checks. Record build/render performance, no unmeasured FPS claims. Register outputs and hand off for visual review.

Current: exterior refinement first pass validated and delivered; user appearance review pending. Recovery: use models/checkpoints/mantis_lux_exterior_v04.blend and its delivery_check.json hash. Keep failed R0–R3 files as evidence only.

Sampled-grid armor method stopped after R3 visual failure. New method: narrow single-sector planar patches with full-footprint rejection at folds; all other exterior detail reuses reviewed R1 construction. Full source is still frozen v03. No relaxation of protected-object, clearance or visual criteria.

Completion: new narrow planar method passed on its first attempt. Full checkpoint and standalone turret saved/reopened; GLB export/import verified. See data/state.json and reports/delivery.md for evidence and limitations. Final image set: renders/preview/planar. No game runtime changes. At delivery, registry v02/v03 entries are present; preserve them and the separate room-design batch.
