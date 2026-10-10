from pathlib import Path
import json,hashlib,shutil,os
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists())
B=Path(__file__).resolve().parent.parent
records=json.loads((B/'data/inputs.json').read_text())
project=next(Path(r['path']).parent for r in records if Path(r['path']).name=='project.godot')
intro=project/'场景/机库开场3D'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
allowed={'project.godot','hangar_intro_3d.gd','hangar_intro_3d.tscn','README.md'}
protected=[]
for r in records:
 p=Path(r['path'])
 if p.name not in allowed:
  assert sha(p)==r['sha256'],p
  protected.append(r)
for name in ['stage2_validation','latest_validation']:
 d=json.loads((B/'data'/f'{name}.json').read_text());assert not d['failures']
for name in ['import','main_startup','collision_bake','interaction_validation']:
 s=(B/'logs'/f'{name}.log').read_text();assert 'ERROR' not in s,(name,s[-1000:])
config=(project/'project.godot').read_text();assert 'window/stretch' not in config
oldconfig=(B/'backups/project.godot').read_text()
assert config==oldconfig.replace('run/main_scene="uid://bixtlsp4dls3q"','run/main_scene="res://场景/机库开场3D/hangar_intro_3d.tscn"')
shutil.copy2(B/'reports/latest_main_delivery.md',intro/'README.md')
for p in intro.glob('*'):
 if p.suffix in ['.gd','.tscn','.uid']:shutil.copy2(p,B/'scripts'/p.name)
shutil.copy2(intro/'data/stage2_layout_v11.json',B/'data/stage2_layout_v11.json')
shutil.copytree(intro/'data/collisions_v11',B/'data/collisions_v11',dirs_exist_ok=True)
(B/'data/preservation_validation.json').write_text(json.dumps({'protected_inputs_unchanged':protected,'only_project_setting_changed':'application/run/main_scene'},ensure_ascii=False,indent=2))
(B/'data/delivery_manifest.json').write_text(json.dumps({str(p.relative_to(project)):sha(p) for p in intro.rglob('*') if p.is_file()},ensure_ascii=False,indent=2))
regpath=ROOT/'docs/run_registry.json';reg=json.loads(regpath.read_text())
reg['runs'][B.name]={'title':'v11 机库模型同步到一号游戏主入口','status':'complete_stage2','version':'v03','source_runs':['2026-09-09_1539_texture_tiling_fix_v11','2026-09-10_1553_hangar_intro_stage2_v02'],'primary_outputs':['reports/latest_main_delivery.md','exports/Red_Horizon_ARES07_v11_gameplay.glb','scripts/hangar_intro_3d.tscn'],'tags':['godot','v11','hangar_intro','main_entry','stage2','boarding']}
reg['current']['hangar_intro']=B.name;regpath.write_text(json.dumps(reg,ensure_ascii=False,indent=2)+'\n')
link=ROOT/'current/hangar_intro'; old_target=os.readlink(link)
(B/'data/previous_current_link.json').write_text(json.dumps({'target':old_target}))
# Replace a shortcut only; its old target and all files remain intact.
tmp=ROOT/'current/hangar_intro_pending';tmp.symlink_to(Path('..')/B.relative_to(ROOT));os.replace(tmp,link)
readme=ROOT/'README.md';s=readme.read_text();s=s.replace('新流程：[v06 独立 3D 机库开场第二阶段](current/hangar_intro/reports/stage2_delivery.md)，运行工程为“一号游戏”；已完成第一人称上楼和登机交互，起飞准备等后续阶段等待用户确认。','新流程：[v11 机库主游戏入口](current/hangar_intro/reports/latest_main_delivery.md)，运行工程为“一号游戏”；F5 进入最新机库，支持第一人称上楼、登机交互和切换原 2D 游戏。起飞准备等后续阶段等待用户确认。');readme.write_text(s)
print('Latest v11 main entry packaged; model and interaction checks passed; protected files unchanged.')
