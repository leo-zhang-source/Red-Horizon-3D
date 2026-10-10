from pathlib import Path
import hashlib,json,subprocess
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists())
B=Path(__file__).resolve().parent.parent
def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for block in iter(lambda:f.read(1048576),b''):h.update(block)
 return h.hexdigest()
inputs=json.loads((B/'data/inputs.json').read_text())
changed=[f for f,h in inputs.items() if sha(ROOT/f)!=h]
assert changed==['godot_project/场景/机库开场3D/preflight_3d.gd'], changed
assert 'window/stretch' not in (ROOT/'godot_project/project.godot').read_text()
assert (ROOT/'current/hangar_intro').resolve()==B
reg=json.loads((ROOT/'docs/run_registry.json').read_text())
for name in ['world','robot_arm','robot_integration']:
 assert reg['current'][name]==json.loads((B/'backups/docs/run_registry.json').read_text())['current'][name]
arm=json.loads((B/'data/arm_sweep_review.json').read_text())
assert all(x['moving']=='EXP_Robot_ServiceBase' and x['fixed']==['Hangar_Foundation','MaintenanceBay_LongEdge.001'] for x in arm['world'])
chocks=json.loads((B/'data/chock_review.json').read_text())
assert all(x['fixed']==['Hangar_Foundation'] for x in chocks['environment'])
assert not arm['aircraft'] and not arm['self'] and not chocks['aircraft']
probe=subprocess.check_output(['/opt/homebrew/bin/ffprobe','-v','error','-show_entries','format=duration:stream=width,height,nb_frames','-of','json',str(B/'previews/stage3_continuous.mp4')],text=True)
result={'changed_game_inputs':changed,'protected_inputs_unchanged':len(inputs)-1,'video':json.loads(probe),'scope':'stage3 repair only; no flight'}
(B/'data/delivery_verification.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
