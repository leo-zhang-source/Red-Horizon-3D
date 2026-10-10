from pathlib import Path
import hashlib,json,re,shutil
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file())
RUN=Path(__file__).resolve().parent.parent
checks=[]
def check(label,ok,detail=None):checks.append({'label':label,'pass':ok,'detail':detail});print(('PASS ' if ok else 'FAIL ')+label)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
inputs=json.loads((RUN/'data/input_sha256.json').read_text())
changed=[];n=0
allowed={str(ROOT/'godot_project/场景/传统弹幕测试/classic_shmup_test.gd')}
for name,digest in inputs.items():
 p=Path(name)
 if str(ROOT/'godot_project') in name and name not in allowed:
  n+=1
  if not p.exists() or sha(p)!=digest:changed.append(name)
check('原机库、巡航、半圆弧和其他既有运行文件未改',not changed,{'count':n,'changed':changed})
old_changed=[name for name,digest in inputs.items() if name.startswith((RUN/'data/source_root.txt').read_text()+'/') and (not Path(name).exists() or sha(Path(name))!=digest)]
check('旧2D工程保持只读',not old_changed,old_changed)
manifest=json.loads((RUN/'data/legacy_manifest.json').read_text())
exports=0;scene_count=0;binary_count=0
for m in manifest:
 src=Path(m['source']);dst=ROOT/'godot_project/战斗/传统弹幕/legacy'/m['relative']
 if src.suffix=='.gd':
  a=re.findall(r'^@export.*$',src.read_text(),re.M);b=re.findall(r'^@export.*$',dst.read_text(),re.M)
  exports+=len(a)
  if a!=b:check('导出参数一致 '+m['relative'],False)
 elif src.suffix in ['.tscn','.tres']:
  a=re.sub(r' uid="uid://[^"]+"','',src.read_text()).replace('res://','res://战斗/传统弹幕/legacy/')
  scene_count+=1
  if a!=dst.read_text():check('场景覆盖/碰撞/节点一致 '+m['relative'],False)
 elif src.suffix not in ['.gdshader','.fnt']:
  binary_count+=1
  if sha(src)!=sha(dst):check('资源原字节一致 '+m['relative'],False)
check('全部旧版导出参数和场景有效配置按原样复制',all(c['pass'] for c in checks),{'export_declarations':exports,'scenes':scene_count,'identical_binary_assets':binary_count})
external=[];missing=[]
for p in (ROOT/'godot_project/战斗/传统弹幕/legacy').rglob('*'):
 if p.is_file() and p.suffix in ['.gd','.tscn','.tres','.gdshader']:
  s=p.read_text()
  if '/Users/' in s or 'res://golden/' in s:external.append(str(p))
  for path in re.findall(r'res://([^"\n]+)',s):
   if not (ROOT/'godot_project'/path).exists():missing.append(path)
check('运行不依赖旧工程或测试金标准目录',not external and not missing,{'external':external,'missing':missing})
for name in ['parity_checks','edge_checks','storage_checks']:
 data=json.loads((RUN/'temp'/f'{name}.json').read_text())
 (RUN/'data'/f'{name}.json').write_text(json.dumps(data,ensure_ascii=False,indent=2))
 check(name,all(c['pass'] for c in data),{'count':len(data)})
replay=json.loads((RUN/'data/replay_comparison.json').read_text())
check('旧版与移植版同种子回放一致',replay['difference_count']==0,replay)
logs=['34_parity_final.log','35_edges_final.log','36_replay_final.log','39_storage.log','41_launch_final.log']
issues=[]
for name in logs:
 p=RUN/'logs'/name
 if not p.exists():issues.append(name+' missing');continue
 for line in p.read_text().splitlines():
  if re.search(r'(SCRIPT ERROR:|ERROR:|WARNING:|^FAIL )',line):issues.append(name+': '+line)
check('最终验证日志无引擎错误/警告/失败',not issues,issues)
for name in ['场景/传统弹幕测试','战斗/传统弹幕']:
 src=ROOT/'godot_project'/name;dst=RUN/'backups/delivered_source'/name
 shutil.copytree(src,dst,dirs_exist_ok=True,ignore=shutil.ignore_patterns('.DS_Store','__pycache__'))
checks_path=RUN/'data/delivery_check.json';checks_path.write_text(json.dumps(checks,ensure_ascii=False,indent=2))
raise SystemExit(0 if all(c['pass'] for c in checks) else 1)
