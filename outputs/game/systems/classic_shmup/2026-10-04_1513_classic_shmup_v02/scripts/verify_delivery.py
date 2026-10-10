from pathlib import Path
import hashlib,json,re,shutil
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file())
RUN=Path(__file__).resolve().parent.parent
manifest=json.loads((RUN/'data/input_manifest.json').read_text())
changed=[]
for item in manifest['protected_files']:
 p=Path(item['path'])
 if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=item['sha256']:changed.append(str(p))
new_files=sorted(p for folder in ['战斗/传统弹幕','场景/传统弹幕测试'] for p in (ROOT/'godot_project'/folder).rglob('*') if p.is_file() and p.suffix in ['.gd','.tscn','.tres'])
source=[]; references=[];copy_mismatches=[]
for p in new_files:
 rel=p.relative_to(ROOT/'godot_project')
 digest=hashlib.sha256(p.read_bytes()).hexdigest()
 source.append({'path':str(p.relative_to(ROOT)),'sha256':digest})
 counterpart=RUN/'temp/godot_copy'/rel
 if not counterpart.is_file() or hashlib.sha256(counterpart.read_bytes()).hexdigest()!=digest:copy_mismatches.append(str(rel))
 for resource in re.findall(r'"(res://[^"\n]+)"',p.read_text()):
  if not (ROOT/'godot_project'/resource.removeprefix('res://')).exists():references.append(resource)
 snapshot=RUN/'backups/delivered_source'/rel
 snapshot.parent.mkdir(parents=True,exist_ok=True)
 if snapshot.exists():assert snapshot.read_bytes()==p.read_bytes(),f'Frozen snapshot differs: {snapshot}'
 else:shutil.copy2(p,snapshot)
checks={
 'all_preexisting_runtime_files_unchanged':not changed,
 'all_runtime_sources_equal_test_copy':not copy_mismatches,
 'all_resource_references_resolve':not references,
 'no_cross_project_runtime_paths':all('/Users/' not in p.read_text() and '一号游戏' not in p.read_text() for p in new_files),
 'main_scene_still_hangar':'run/main_scene="res://场景/机库开场3D/hangar_intro_3d.tscn"' in (ROOT/'godot_project/project.godot').read_text(),
 'no_stretch_settings':'window/stretch/' not in (ROOT/'godot_project/project.godot').read_text(),
}
count=0
for name in ['runtime_checks','integration_checks','storage_checks']:
 data=json.loads((RUN/f'data/{name}.json').read_text())
 checks[name]=data['all_pass']
 count+=len(data['checks'])
for log in ['16_runtime_delivery.log','09_integration_checks.log','17_storage.log']:
 content=(RUN/'logs'/log).read_text()
 checks['clean_'+log]=not any(word in content for word in ['SCRIPT ERROR:','ERROR:','WARNING:','FAIL '])
result={'checks':checks,'all_pass':all(checks.values()),'runtime_check_count':count,'protected_files':len(manifest['protected_files']),'new_source_files':len(new_files),'changed_protected_files':changed,'missing_references':references,'copy_mismatches':copy_mismatches,'graphics_tested':False,'real_fps_tested':False}
(RUN/'data/source_manifest.json').write_text(json.dumps(source,ensure_ascii=False,indent=2)+'\n')
(RUN/'data/delivery_check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(result,ensure_ascii=False,indent=2))
raise SystemExit(0 if result['all_pass'] else 1)
