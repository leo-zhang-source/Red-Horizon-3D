from pathlib import Path
import hashlib, json, subprocess
ROOT = next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists())
RUN = Path(__file__).resolve().parents[1]

def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()

allowed={'AGENTS.md','README.md','docs/PROJECT_BOUNDARIES.md','docs/HANGAR_INTRO_PROGRESS.md','docs/run_registry.json','godot_project/场景/机库开场3D/hangar_intro_3d.gd','godot_project/场景/机库开场3D/launch_assist_3d.gd','godot_project/场景/机库开场3D/README.md'}
inputs=json.loads((RUN/'data/inputs.json').read_text())
unchanged=[]
for name,sha in inputs.items():
    if name not in allowed and name != 'godot_project/场景/机库开场3D/hangar_intro_3d.tscn':
        assert digest(ROOT/name)==sha,name
        unchanged.append(name)
external=json.loads((RUN/'data/concurrent_exterior_inputs.json').read_text())
for name,sha in external.items():
    assert digest(ROOT/name)==sha,name
scene='godot_project/场景/机库开场3D/hangar_intro_3d.tscn'
old=(RUN/'backups'/scene).read_text()
expected=old.replace('load_steps=5','load_steps=6').replace('[node name="HangarIntro3D"','[ext_resource type="PackedScene" path="res://场景/机库外观/hangar_exterior.tscn" id="5_exterior"]\n\n[node name="HangarIntro3D"')+'\n[node name="HangarExterior" parent="." instance=ExtResource("5_exterior")]\n'
assert [s for s in (ROOT/scene).read_text().splitlines()if s.strip()]==[s for s in expected.splitlines()if s.strip()]
assert 'window/stretch/' not in (ROOT/'godot_project/project.godot').read_text()
source_files=[ROOT/'godot_project/场景/机库开场3D'/name for name in ['free_flight_3d.gd','flight_chase_3d.gd','hangar_intro_3d.gd','launch_assist_3d.gd']]
for p in source_files:
    assert '/Users/leozhang/一号游戏' not in p.read_text()
checks={}
for name in ['flight_validation_current.json','current/flight_input.json','current/ground/ground.json','current/preflight/preflight_validation_final.json','current/interruptions/interruptions.json','current/launch/launch_validation.json','current/launch_input/launch_input.json']:
    d=json.loads((RUN/'data'/name).read_text());assert not d['failures'],name;checks[name]=d['checks']
assert sum(checks.values())==865
capture=Path(json.loads((RUN/'data/capture_project.json').read_text())['path'])
matched=[]
for directory in ['场景/机库开场3D','场景/火星地表','场景/机库外观']:
    for path in (ROOT/'godot_project'/directory).rglob('*'):
        if path.is_file() and path.suffix in ['.gd','.tscn','.tres','.gdshader','.json','.scn']:
            relative=path.relative_to(ROOT/'godot_project');assert digest(path)==digest(capture/relative),str(relative);matched.append(str(relative))
video=json.loads(subprocess.check_output(['/opt/homebrew/bin/ffprobe','-v','error','-show_entries','stream=width,height,nb_frames:format=duration','-of','json',str(RUN/'previews/hangar_free_flight_current.mp4')]))
assert float(video['format']['duration'])>20
framing=json.loads((RUN/'data/capture_framing_current.json').read_text())
assert len(framing)>=8
for frame in framing:
    assert all(frame["minimum"][i]>=0 and frame["maximum"][i]<=frame["viewport"][i] for i in [0,1]), frame
assert (ROOT/'current/hangar_intro').resolve()==RUN
result={'unchanged_input_count':len(unchanged),'unchanged_inputs':unchanged,'new_or_modified_runtime_sha256':{str(p.relative_to(ROOT)):digest(p) for p in source_files},'checks':checks,'total_checks':sum(checks.values()),'capture_runtime_files_match':matched,'video':video,'framing_samples':len(framing),'external_scene_change':'Documented HangarExterior instance only; files frozen in concurrent_exterior_inputs.json','stage':'5; no combat, physical controller or real-time performance claim'}
(RUN/'data/delivery_verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(result,ensure_ascii=False,indent=2))
