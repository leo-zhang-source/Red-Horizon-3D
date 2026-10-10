from pathlib import Path
import hashlib,json
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists())
RUN=Path(__file__).resolve().parents[1]
script='godot_project/场景/机库开场3D/free_flight_3d.gd'
old=(RUN/'backups'/script).read_text()
expected=old.replace('@export var altitude_limit := 140.0','@export var altitude_limit := 140.0\n@export var distance_boundary_enabled := false').replace('boundary_weight = smoothstep(boundary_soft, boundary_limit - 70, relative.length())','boundary_weight = smoothstep(boundary_soft, boundary_limit - 70, relative.length()) if distance_boundary_enabled else 0.0').replace('if radial.length() > boundary_limit or destination.y > altitude_limit:','if (distance_boundary_enabled and radial.length() > boundary_limit) or destination.y > altitude_limit:')
assert (ROOT/script).read_text()==expected
inputs=json.loads((RUN/'data/inputs.json').read_text())
protected=['godot_project/project.godot','godot_project/main.tscn','godot_project/场景/机库开场3D/launch_assist_3d.gd','godot_project/场景/机库开场3D/flight_chase_3d.gd']
for p in protected:assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==inputs[p],p
result=json.loads((RUN/'data/runtime.json').read_text());assert result['checks']==8 and not result['failures']
(RUN/'data/change_verification.json').write_text(json.dumps({'runtime':result,'exact_change_verified':True,'protected_unchanged':protected},ensure_ascii=False,indent=2))
print('PASS: exact distance-only change and 8 runtime checks')
