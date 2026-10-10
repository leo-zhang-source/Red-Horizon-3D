from pathlib import Path
import json,hashlib,shutil
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file())
RUN=Path(__file__).resolve().parent.parent
allowed={'godot_project/战斗/传统弹幕/'+n for n in ['classic_config.gd','classic_model.gd','classic_view.gd','classic_hud.gd']}
allowed.add('godot_project/场景/传统弹幕测试/classic_shmup_test.gd')
manifest=json.loads((RUN/'data/input_manifest.json').read_text()); changed=[]
for item in manifest['files']:
 p=ROOT/item['path']
 if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=item['sha256']:changed.append(item['path'])
unexpected=sorted(set(changed)-allowed)
copy_differences=[];source=[]
for rel in sorted(allowed):
 p=ROOT/rel;copy=RUN/'temp/godot_copy'/p.relative_to(ROOT/'godot_project')
 if copy.read_bytes()!=p.read_bytes():copy_differences.append(rel)
 dest=RUN/'backups/delivered_source'/p.relative_to(ROOT/'godot_project');dest.parent.mkdir(parents=True,exist_ok=True)
 shutil.copy2(p,dest)
 source.append({'path':rel,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
checks={'only_allowed_gameplay_files_changed':not unexpected,'tested_source_matches_delivery':not copy_differences}
count=0
for name in ['depth_checks','runtime_checks']:
 d=json.loads((RUN/f'data/{name}.json').read_text());checks[name]=d['all_pass'];count+=len(d['checks'])
for name in ['06_depth_final.log','07_gameplay_regression.log']:
 s=(RUN/'logs'/name).read_text();checks[name]=not any(x in s for x in ['ERROR:','WARNING:','FAIL '])
result={'all_pass':all(checks.values()),'checks':checks,'runtime_checks':count,'changed_files':changed,'unexpected_changes':unexpected,'source_files':source,'visual_accepted':False}
(RUN/'data/delivery_check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(result,ensure_ascii=False,indent=2))
raise SystemExit(0 if result['all_pass'] else 1)
