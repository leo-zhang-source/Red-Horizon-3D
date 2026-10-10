# Reproduction and recovery

All commands must be wrapped by tools/project_journal.py run --log <new-log> -- <command>. Use the established /Applications/Blender.app/Contents/MacOS/Blender executable; do not upgrade the environment.

1. build_interior.py loads backups/source_v02.blend and deterministically creates workfiles/mantis_v03_candidate.blend. It never loads or writes a runtime game project.
2. Open candidate in Blender background and run check_interior.py -- <new-suffix>. Require passed=true in the corresponding data/check_<suffix>.json; Blender exit code alone is insufficient.
3. render_interior.py -- <new-folder> architecture atrium core_access exterior lower main upper section stairs_eye engineering. Then render_structure.py creates the three architectural inspection views. Inspect images; render-only cutaways are never saved.
4. Once geometry and actual visual review pass, save_delivery.py saves models/checkpoints/mantis_lux_v03_review.blend. Run check_interior.py on that actual saved file. save_hub.py on the full file writes models/vertical_hub_v03.blend; check_hub.py on the standalone file verifies its scene and interfaces.
5. export_asset.py on the full checkpoint creates exports/mantis_lux_blockout.glb. check_export.py imports that GLB into a fresh scene and compares it to export_expected.json.
6. verify_package.py checks reports, images, links, source hashes and output hashes. Register the batch, rebuild index, sync and record lessons.

Source is frozen; failed candidate files remain in workfiles. The previous library-write module method is archived in backups/save_delivery_library_failure.py and must not be used without resolving its documented Blender scene-copy crash. Use ordinary save-as in an isolated process instead.
