# V05-EXTERIOR task
Input: ../2026-10-06_1734_exterior_detail_v04/models/checkpoints/mantis_lux_exterior_v04.blend, SHA256 0c7a471e9355a4b4fa7dbbd458343d601c41237be32515a1f42b0cfc4a0ed8c5.
1. Actual scene inspection and exact source object/material/light/world snapshot completed (data/source_snapshot.json). Front mounts world X +/-633,Y-285; aft mounts X +/-210,Y322.5. Removal list data/removal_targets.json is exact authorization boundary.
2. Candidate removes only listed objects; add next.* propulsion components using actual lower-hull ray hits. New presentation cameras permitted; existing cameras protected. Build from readonly v04 every attempt.
3. Independent non-target evaluated geometry/transforms/parents/materials/properties/visibility comparison. Original materials/lights/world preserved. Contact attachment, route, envelope, IDs and resource budget checks. Inspect new meshes for degenerate faces and invalid topology where solid parts are intended.
4. Render hero/top/rear/belly/stern/portal/laser and inspect actual images; up to three bounded repairs.
5. Save and reopen full checkpoint and isolated propulsion module using ordinary save-as. Export/read GLB; register and journal; user visual review pending.
Initial snapshot World color accessor was incompatible with material helper; fixed type-specific color fallback, no model edit. Failure logs retained.
Current: source inspection passed, build next. Runtime files protected by data/runtime_hashes.json.

Completion: one bounded geometry repair. 17 reopened-scene checks, 8 observed views, exact 136-object standalone comparison and 12 GLB checks passed. Final preview folder renders/preview/r1. Restore from v05 checkpoint; R0 is evidence only. User appearance review pending.
