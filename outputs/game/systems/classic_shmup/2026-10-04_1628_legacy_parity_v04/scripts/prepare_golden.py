from pathlib import Path
import json,re
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file())
RUN=Path(__file__).resolve().parent.parent
COPY=RUN/'temp/godot_copy'
for m in json.loads((RUN/'data/legacy_manifest.json').read_text()):
 src=Path(m['source'])
 if src.suffix not in ['.gd','.tscn','.tres']:continue
 s=src.read_text()
 s=re.sub(r'res://([^"\n]+)',lambda match:'res://'+('golden/' if Path(match[1]).suffix in ['.gd','.tscn','.tres'] else '战斗/传统弹幕/legacy/')+match[1],s)
 s=re.sub(r' uid="uid://[^"]+"','',s)
 s=s.replace('user://records.cfg','user://golden_records.cfg').replace('user://settings.cfg','user://golden_settings.cfg')
 dst=COPY/'golden'/m['relative'];dst.parent.mkdir(parents=True,exist_ok=True);dst.write_text(s)
print('Prepared original gameplay scripts/scenes in isolated validation project; runtime never references golden.')
