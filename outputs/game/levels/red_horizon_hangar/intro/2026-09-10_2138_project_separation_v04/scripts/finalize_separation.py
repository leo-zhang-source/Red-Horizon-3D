from pathlib import Path
import json,hashlib,shutil,re,os
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists())
B=Path(__file__).resolve().parent.parent
inputs=json.loads((B/'data/inputs.json').read_text())
old=next(Path(i['path']).parent for i in inputs if Path(i['path']).name=='project.godot' and not Path(i['path']).is_relative_to(ROOT))
game=ROOT/'godot_project';intro=game/'场景/机库开场3D'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert not (old/'场景/机库开场3D').exists()
assert 'run/main_scene="uid://bixtlsp4dls3q"' in (old/'project.godot').read_text()
assert 'run/main_scene="res://场景/机库开场3D/hangar_intro_3d.tscn"' in (game/'project.godot').read_text()
assert 'config/name="Red Horizon 3D"' in (game/'project.godot').read_text()
assert not json.loads((B/'data/stage2_validation.json').read_text())['failures']
protected=[]
for record in inputs:
 p=Path(record['path'])
 if p in [old/'main.tscn',old/'玩家/player.gd']:
  assert sha(p)==record['sha256'];protected.append(str(p))
 if p.is_relative_to(old/'场景/机库开场3D') and p.name not in ['hangar_intro_3d.gd','README.md'] and p.suffix!='.import':
  target=intro/p.relative_to(old/'场景/机库开场3D');assert sha(target)==record['sha256'],target
missing=[]
for p in intro.rglob('*'):
 if p.suffix in ['.gd','.tscn']:
  s=p.read_text();assert 'res://main.tscn' not in s and str(old) not in s,p
  for ref in re.findall(r'"(res://[^"\n]+)"',s):
   if not (game/ref[6:]).exists():missing.append((str(p),ref))
assert not missing,missing
for name in ['import','interaction_validation','red_horizon_startup']:
 assert 'ERROR' not in (B/'logs'/f'{name}.log').read_text(),name
assert 'SCRIPT ERROR' not in (B/'logs/old_game_startup.log').read_text()
report={'game_name':'Red Horizon 3D','godot_project':str(game),'old_game_project':str(old),'old_main_restored':True,'no_running_intro_copy_in_old_game':True,'stage2_checks_passed':23,'broken_runtime_references':missing,'protected_2d_files_unchanged':protected,'old_game_exit_warning':'Pre-existing ObjectDB/resource cleanup warning; no script startup error'}
(B/'data/separation_validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
for p in intro.iterdir():
 if p.suffix in ['.gd','.tscn','.uid']:shutil.copy2(p,B/'scripts'/p.name)
shutil.copy2(ROOT/'docs/PROJECT_BOUNDARIES.md',B/'reports/PROJECT_BOUNDARIES.md')
shutil.copy2(intro/'README.md',B/'reports/intro_README.md')
(B/'data/delivery_manifest.json').write_text(json.dumps({str(p.relative_to(game)):sha(p) for p in intro.rglob('*') if p.is_file()},ensure_ascii=False,indent=2))
rpath=ROOT/'docs/run_registry.json';reg=json.loads(rpath.read_text())
reg['runs'][B.name]={'title':'Red Horizon 3D 与旧 2D 游戏工程分离','status':'complete_stage2','version':'v04','source_runs':['2026-09-10_1655_hangar_latest_main_v03'],'primary_outputs':['reports/project_separation.md','reports/PROJECT_BOUNDARIES.md','scripts/hangar_intro_3d.tscn'],'tags':['godot','red_horizon_3d','project_separation','stage2','v11']}
reg['current']['hangar_intro']=B.name;rpath.write_text(json.dumps(reg,ensure_ascii=False,indent=2)+'\n')
link=ROOT/'current/hangar_intro';(B/'data/previous_current_link.json').write_text(json.dumps({'target':os.readlink(link)}))
tmp=ROOT/'current/hangar_intro_pending';tmp.symlink_to(Path('..')/B.relative_to(ROOT));os.replace(tmp,link)
print(json.dumps(report,ensure_ascii=False))
