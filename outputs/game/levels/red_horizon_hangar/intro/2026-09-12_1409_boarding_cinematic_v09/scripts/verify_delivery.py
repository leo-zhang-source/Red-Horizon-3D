from pathlib import Path
import hashlib,json,re,subprocess
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists())
B=Path(__file__).resolve().parent.parent
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
inputs=json.loads((B/'data/inputs.json').read_text())
allowed={'AGENTS.md','README.md','docs/PROJECT_BOUNDARIES.md','docs/HANGAR_INTRO_PROGRESS.md','docs/run_registry.json','godot_project/场景/机库开场3D/README.md','godot_project/场景/机库开场3D/hangar_intro_3d.gd','godot_project/场景/机库开场3D/preflight_3d.gd'}
changed=[f for f,h in inputs.items() if sha(ROOT/f)!=h]
assert set(changed)<=allowed,changed
rel='godot_project/场景/机库开场3D/preflight_3d.gd'
def funcs(s):
 return {m.group(1):m.group(0).strip() for m in re.finditer(r'^func ([^(]+)\([^\n]*[\s\S]*?(?=^func |\Z)',s,re.M)}
before=funcs((B/'backups'/rel).read_text());after=funcs((ROOT/rel).read_text())
unchanged=[k for k in before if k not in ['_process','finish_safely']]
assert all(before[k]==after[k] for k in unchanged)
assert (ROOT/'current/hangar_intro').resolve()==B
assert 'window/stretch' not in (ROOT/'godot_project/project.godot').read_text()
checks=0
for f in ['ground_auto.json','preflight_validation_final.json','camera_validation.json','interruptions.json']:
 d=json.loads((B/'data'/f).read_text());assert not d['failures'];checks+=d['checks']
assert checks==125
probe=json.loads(subprocess.check_output(['/opt/homebrew/bin/ffprobe','-v','error','-show_entries','format=duration:stream=width,height,nb_frames','-of','json',str(B/'previews/automatic_boarding.mp4')],text=True))
result={'checks':checks,'unchanged_service_functions':unchanged,'protected_inputs':len(inputs)-len(changed),'changed':changed,'video':probe}
(B/'data/delivery_verification.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
