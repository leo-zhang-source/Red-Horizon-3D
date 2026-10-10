# Viewport recording diagnosis

Read-only review of user recording (14.49 seconds), seven sampled frames and a detail frame. No model or game edits.

Large floating black rectangles/pyramids are editor helpers for cameras and lights. The delivered Layout viewport has overlays and extras enabled. Hull patches vary between viewpoints in solid shading; the saved viewport uses Clip Start 0.01 and Clip End 15000 on a hull 1800m long. This strongly suggests depth precision artifacts (z-fighting). No controlled GUI before/after test or full coplanar mesh audit was performed, so geometry overlap is not ruled out and no fix is claimed. Recommend an exterior-view Clip Start around 1m and hiding Extras; closer interior views need a smaller near plane. Helpers do not render as solid geometry. Prior Cycles render/file reopen validation did not cover this interactive solid viewport behavior.

Evidence: renders/preview/contact.png, renders/preview/detail.png, data/inspection.json, logs/03_inspect.log. Input model hash is in inspection.json. Source model was opened read-only and not saved.

Reference: https://docs.staging.blender.org/manual/en/latest/troubleshooting/3d_view.html
