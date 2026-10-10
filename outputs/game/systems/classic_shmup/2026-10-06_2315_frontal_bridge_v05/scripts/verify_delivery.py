from pathlib import Path
import hashlib,json,re,shutil
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file())
RUN=Path(__file__).resolve().parent.parent
PREV=RUN.parent/'2026-10-04_1628_legacy_parity_v04'
G=ROOT/'godot_project'
checks=[]
def check(label,ok,detail=None):
 checks.append({'label':label,'pass':bool(ok),'detail':detail});print(('PASS ' if ok else 'FAIL ')+label)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
inputs=json.loads((RUN/'data/input_hashes.json').read_text())
allowed={'场景/传统弹幕测试/classic_shmup_test.gd','战斗/传统弹幕/classic_legacy_session.gd','战斗/传统弹幕/classic_legacy_view.gd','战斗/传统弹幕/legacy/玩家/player.gd','战斗/传统弹幕/legacy/玩家/player bullet.gd','战斗/传统弹幕/legacy/敌人/dust skimmer/enemy_bullet.gd','战斗/传统弹幕/legacy/Mantis-Lux母舰/mantis_lux_bullet.gd','战斗/传统弹幕/legacy/Mantis-Lux母舰/mantis_lux.gd','战斗/传统弹幕/legacy/敌人/side reaper/side_reaper.gd','战斗/传统弹幕/legacy/界面/victory.gd'}
changed=[];protected=[]
for name,digest in inputs.items():
 p=ROOT/name
 if not p.exists() or sha(p)!=digest:
  changed.append(name)
  if str(Path(name).relative_to('godot_project')) not in allowed:protected.append(name)
check('F5/机库/巡航/第一测试场/模型与其他既有文件未改变',not protected,{'protected_count':len(inputs)-len(allowed),'unexpected_changes':protected})
# Freeze source inputs from the prior independent engine copy only after matching this run's input hash.
backup=[]
for name in changed:
 rel=Path(name).relative_to('godot_project');dst=RUN/'backups'/rel
 if not dst.exists():
  src=PREV/'temp/godot_copy'/rel
  if src.exists() and sha(src)==inputs[name]:dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst)
 if not dst.exists() or sha(dst)!=inputs[name]:backup.append(name)
check('修改前源码已冻结且匹配开工哈希',not backup,backup)
params=0;bad_params=[];resources=0;bad_resources=[]
for p in (G/'战斗/传统弹幕/legacy').rglob('*'):
 if not p.is_file() or p.name=='.DS_Store':continue
 rel=p.relative_to(G);name='godot_project/'+str(rel)
 if name not in inputs:continue
 if p.suffix=='.gd':
  src=RUN/'backups'/rel
  old=src.read_text() if src.exists() else p.read_text()
  a=re.findall(r'^@export.*$',old,re.M);b=re.findall(r'^@export.*$',p.read_text(),re.M)
  params+=len(a)
  if a!=b:bad_params.append(str(rel))
 elif p.suffix not in ['.uid','.import']:
  resources+=1
  if sha(p)!=inputs[name]:bad_resources.append(str(rel))
check('旧敌人玩家全部导出参数保持原样',not bad_params,{'export_count':params,'differences':bad_params})
check('旧场景/碰撞资源/纹理/音频保持原字节',not bad_resources,{'resource_count':resources,'differences':bad_resources})
missing=[];external=[]
for p in [G/'场景/传统弹幕测试/classic_shmup_test.gd',*(G/'战斗/传统弹幕').rglob('*.gd')]:
 s=p.read_text()
 if '/Users/' in s or 'res://golden/' in s:external.append(str(p.relative_to(G)))
 for path in re.findall(r'res://([^"\n]+)',s):
  if not (G/path).exists():missing.append(path)
check('没有跨工程绝对路径和缺失资源',not external and not missing,{'external':external,'missing':missing})
count=0
for name in ['arc_checks','arc_edge_checks','storage_checks','live_fire_checks']:
 path=RUN/'temp'/f'{name}.json'
 data=json.loads(path.read_text()) if path.exists() else []
 (RUN/'data'/f'{name}.json').write_text(json.dumps(data,ensure_ascii=False,indent=2))
 check(name,bool(data) and all(c['pass'] for c in data),{'count':len(data)})
 count+=len(data)
issues=[]
for name in ['12_arc_final.log','16_edges_final.log','14_storage.log','20_live_fire_final.log']:
 p=RUN/'logs'/name
 if not p.exists():issues.append(name+' missing');continue
 for line in p.read_text().splitlines():
  if re.search(r'(SCRIPT ERROR:|ERROR:|WARNING:|^FAIL )',line):issues.append(name+': '+line)
check('最终检查日志无引擎错误和警告',not issues,issues)
print('RUNTIME CHECKS',count)
files={}
for rel in sorted(allowed|{'战斗/传统弹幕/classic_arc_bridge.gd','战斗/传统弹幕/classic_arc_view.gd'}):
 src=G/rel;dst=RUN/'backups/delivered_source'/rel
 dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst);files[rel]=sha(src)
(RUN/'data/delivered_hashes.json').write_text(json.dumps(files,ensure_ascii=False,indent=2))
(RUN/'data/delivery_checks.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2))
raise SystemExit(0 if all(c['pass'] for c in checks) else 1)
