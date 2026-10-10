from pathlib import Path
import re,json,hashlib,shutil,difflib
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file())
RUN=Path(__file__).resolve().parent.parent
SOURCE=Path((RUN/'data/source_root.txt').read_text())
DEST=ROOT/'godot_project/战斗/传统弹幕/legacy'
PREFIX='res://战斗/传统弹幕/legacy/'
queue=['main.tscn']; seen=set(); manifest=[]; diffs=[]
while queue:
 rel=queue.pop()
 if rel in seen:continue
 seen.add(rel);src=SOURCE/rel
 raw=src.read_bytes();dst=DEST/rel;dst.parent.mkdir(parents=True,exist_ok=True)
 if src.suffix in ['.gd','.tscn','.tres','.gdshader','.fnt']:
  old=raw.decode('utf-8');s=old
  queue+=re.findall(r'res://([^"\n]+)',s)
  if src.suffix=='.fnt':
   queue += [str(Path(rel).parent/p) for p in re.findall(r'file="([^"]+)"',s)]
  s=s.replace('res://',PREFIX)
  s=re.sub(r' uid="uid://[^"]+"','',s)
  if src.suffix=='.gd':
   s=s.replace('get_tree()', 'get_session()').replace('Engine.time_scale','get_session().time_scale').replace('create_tween()', 'get_session().scoped_tween(self)')
   s=s.replace('user://records.cfg','user://classic_shmup/records.cfg').replace('user://settings.cfg','user://classic_shmup/audio.cfg')
   s=re.sub(r'var (\w+) := (get_session\(\).scoped_tween\(self\))', r'var \1: Tween = \2', s)
   s=re.sub(r'await (\w+)\.finished', lambda m: 'var wait_'+m[1]+' = get_session().wait_tween('+m[1]+')\n\t'+m[1]+' = null\n\tawait wait_'+m[1]+'.timeout', s)
   # Local slowdown; authoritative formulas and all exports remain unchanged.
   s=re.sub(r'(func _(?:physics_)?process\(([_a-z]+)(?:[^)]*)\)(?:[^:]*):\n)',lambda m:m[1]+'\t'+m[2]+' *= get_session().time_scale\n',s)
   if rel=='玩家/player.gd':
    s=s.replace('velocity = direction * speed','velocity = direction * speed * get_session().time_scale')
    s=s.replace('func _take_damage(from_dir := Vector2.UP):','func _take_damage(from_dir := Vector2.UP):\n\tif get_session().practice_invincible:\n\t\treturn')
    s=s.replace('hud.set_infinite_hearts(on)', 'hud.set_infinite_hearts(on or get_session().practice_invincible)')
    s=s.replace('_god_mode = on','_god_mode = on\n\tif on: get_session().diagnostic = true')
   if rel=='系统/wave_spawner.gd':
    s=s.replace('_gen += 1','get_session().diagnostic = true\n\t_gen += 1')
   if rel=='界面/pause.gd':
    s=s.replace('AudioServer.get_bus_index(bus)','AudioServer.get_bus_index(get_session().audio_bus(bus))')
    s=s.replace('func _save_volume(key: String, v: float) -> void:','func _save_volume(key: String, v: float) -> void:\n\tif not get_session().save_records: return')
   if rel=='界面/victory.gd':
    s=s.replace('var perfect: bool = player != null','var perfect: bool = not get_session().diagnostic and player != null')
    s=s.replace('var record_broken := _update_record(final_score)','var record_broken := _update_record(final_score)\n\tget_session().complete("victory", {"kill_score": kill_score, "time_points": time_points, "score": final_score, "elapsed_seconds": seconds, "rank": _rank_of(final_score), "perfect": perfect})')
    s=s.replace('if record_broken:\n', 'if get_session().diagnostic:\n\t\thigh.text = "测试局 · 不记最高分"\n\telif record_broken:\n')
    s=s.replace('func _update_record(score: int) -> bool:', 'func _update_record(score: int) -> bool:\n\tif get_session().diagnostic or not get_session().save_records: return false')
   if rel=='界面/game_over.gd':
    s=s.replace('visible = true\n\t_anim_t', 'visible = true\n\tget_session().complete("defeat", {"score": hud.get_score() if hud else 0, "elapsed_seconds": hud.get_time() if hud else 0.0})\n\t_anim_t')
   s+='\n# Port boundary: groups, pause, timers, audio and restart belong to this encounter.\nfunc get_session():\n\tvar n: Node = self\n\twhile n != null:\n\t\tif n.has_meta("classic_session"): return n.get_meta("classic_session")\n\t\tn = n.get_parent()\n\treturn null\n'
  dst.write_text(s)
  if old!=s:diffs.extend(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile=rel,tofile='ported/'+rel))
 else:dst.write_bytes(raw)
 # Preserve authored importer parameters (especially looped BGM), without old UID/cache paths.
 ip=src.with_name(src.name+'.import')
 if ip.exists():
  text=ip.read_text(); params=text.split('[params]',1)[1] if '[params]' in text else ''
  importer=re.search(r'importer="([^"]+)"',text)
  if importer:
   dst.with_name(dst.name+'.import').write_text('[remap]\nimporter="'+importer[1]+'"\n\n[deps]\nsource_file="'+PREFIX+rel+'"\n\n[params]'+params)
 manifest.append({'source':str(src),'relative':rel,'sha256_source':hashlib.sha256(raw).hexdigest(),'sha256_ported':hashlib.sha256(dst.read_bytes()).hexdigest()})
(RUN/'data/legacy_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
(RUN/'reports/port_boundary.diff').write_text(''.join(diffs))
print('Copied',len(manifest),'runtime resources;',sum((DEST/m['relative']).stat().st_size for m in manifest),'bytes')
