from pathlib import Path
import json,hashlib,shutil,os
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists())
B=Path(__file__).resolve().parent.parent
G=ROOT/'godot_project';intro=G/'场景/机库开场3D'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
inputs=json.loads((B/'data/inputs.json').read_text());protected=[]
for r in inputs:
 p=Path(r['path'])
 if p in [G/'main.tscn',G/'player/player.gd',G/'player/quality.gd',G/'robot_arm/robot_arm.gd',G/'robot_arm/robot_arm.tscn']:
  assert sha(p)==r['sha256'],p;protected.append(str(p))
result=json.loads((B/'data/validation.json').read_text());assert result['checks']==30 and not result['failures']
for log in ['validation','startup','final_import']:
 text=(B/'logs'/f'{log}.log').read_text();assert 'ERROR' not in text and 'WARNING' not in text,(log,text[-1000:])
assert 'Jolt Physics' not in (G/'project.godot').read_text()
assert 'window/stretch' not in (G/'project.godot').read_text()
shutil.copy2(B/'reports/restore_delivery.md',intro/'README.md')
for p in intro.iterdir():
 if p.suffix in ['.gd','.tscn','.uid']:shutil.copy2(p,B/'scripts'/p.name)
(B/'data/preservation.json').write_text(json.dumps({'protected_source_files_unchanged':protected,'old_2d_project_edited':False},ensure_ascii=False,indent=2))
(B/'data/delivery_manifest.json').write_text(json.dumps({str(p.relative_to(G)):sha(p) for p in intro.rglob('*') if p.is_file()},ensure_ascii=False,indent=2))
p=ROOT/'docs/run_registry.json';reg=json.loads(p.read_text());reg['runs'][B.name]={'title':'恢复原灯光、跳跃、机械臂；登机切换后上方视角','status':'complete_camera_boarding','version':'v06','source_runs':['2026-09-10_2138_project_separation_v04','2026-09-10_2149_regression_audit_v05'],'primary_outputs':['reports/restore_delivery.md','scripts/hangar_intro_3d.tscn','data/validation.json'],'tags':['godot','v11','restoration','lighting','jump','boarding_camera']};reg['current']['hangar_intro']=B.name;p.write_text(json.dumps(reg,ensure_ascii=False,indent=2)+'\n')
link=ROOT/'current/hangar_intro';(B/'data/previous_current_link.json').write_text(json.dumps({'target':os.readlink(link)}));pending=ROOT/'current/hangar_intro_pending';pending.symlink_to(Path('..')/B.relative_to(ROOT));os.replace(pending,link)
print('30 checks passed. Original scene/controller/robot files unchanged. Packaged restore delivery.')
