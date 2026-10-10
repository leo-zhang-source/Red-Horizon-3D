from pathlib import Path
import hashlib,json
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file())
RUN=Path(__file__).resolve().parent.parent
before=json.loads((RUN/'data/input_manifest.json').read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
changed=[name for name,value in before.items() if not (ROOT/name).exists() or sha(ROOT/name)!=value]
allowed=('godot_project/战斗/','godot_project/场景/正面弹幕测试/')
new_files=[str(p.relative_to(ROOT)) for p in (ROOT/'godot_project').rglob('*') if p.is_file() and '.godot' not in p.parts and p.suffix != '.import' and p.name != '.DS_Store' and str(p.relative_to(ROOT)) not in before]
unexpected=[name for name in changed+new_files if not name.startswith(allowed)]
copy_mismatch=[]
for folder in allowed:
 for file in (ROOT/folder).rglob('*'):
  if file.is_file() and file.suffix in ('.gd','.tscn','.gdshader'):
   clone=RUN/'temp/godot_copy'/file.relative_to(ROOT/'godot_project')
   if not clone.is_file() or sha(file)!=sha(clone):copy_mismatch.append(str(file.relative_to(ROOT)))
arc=json.loads((RUN/'data/arc_checks_r1.json').read_text())
m5=json.loads((RUN/'data/m5_checks.json').read_text())
checks={'protected_files_unchanged':not unexpected,'tested_copy_matches_delivery':not copy_mismatch,
'arc_checks':not arc['failures'],'m5_checks':not m5['failures'],
'current_link':(ROOT/'current/frontal_combat').resolve()==RUN,
'f5_scene_preserved':'run/main_scene="res://场景/机库开场3D/hangar_intro_3d.tscn"' in (ROOT/'godot_project/project.godot').read_text()}
result={'checks':checks,'changed_game_files':changed,'new_game_files':new_files,'unexpected_changes':unexpected,'copy_mismatch':copy_mismatch,
'arc_check_count':len(arc['checks']),'m5_check_count':m5['checks'],'human_feel_verified':False,'real_fps_verified':False,
'delivered_hashes':{name:sha(ROOT/name) for name in changed+new_files}}
(RUN/'data/delivery_check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(result,ensure_ascii=False,indent=2))
raise SystemExit(0 if all(checks.values()) else 1)
