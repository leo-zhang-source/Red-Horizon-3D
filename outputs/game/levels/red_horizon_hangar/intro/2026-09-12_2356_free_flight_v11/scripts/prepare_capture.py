from pathlib import Path
import json, shutil, tempfile, hashlib
ROOT = next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists())
RUN = Path(__file__).resolve().parents[1]
previous = RUN.parent/'2026-09-12_2330_launch_assist_v10/data/capture_project.json'
seed = Path(json.loads(previous.read_text())['path'])
out = Path(tempfile.mkdtemp(prefix='rh3d-flight-'))/'project'
shutil.copytree(seed,out)
for name in ['场景/机库开场3D','场景/火星地表']:
    shutil.copytree(ROOT/'godot_project'/name,out/name,dirs_exist_ok=True)
config = (ROOT/'godot_project/project.godot').read_text().replace('config/name="Red Horizon 3D"','config/name="RH3D Free Flight Verification"')
(out/'project.godot').write_text(config)
(RUN/'data/capture_project.json').write_text(json.dumps({'path':str(out),'source':'godot_project','only_config_difference':'isolated app_userdata name'},indent=2))
print(out)
