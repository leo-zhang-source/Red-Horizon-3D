from pathlib import Path
import shutil
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file())
RUN=Path(__file__).resolve().parent.parent
COPY=RUN/'temp/godot_copy'
previous=RUN.parent/'2026-10-06_2315_frontal_bridge_v05/temp/godot_copy'
if not COPY.exists():
 shutil.copytree(previous,COPY,ignore=shutil.ignore_patterns('shader_cache','editor','.DS_Store'))
shutil.copytree(ROOT/'godot_project',COPY,dirs_exist_ok=True,ignore=shutil.ignore_patterns('.godot','.DS_Store','*.import'))
p=COPY/'project.godot'
p.write_text(p.read_text().replace('config/name="Red Horizon 3D"','config/name="Red Horizon Classic v06 Validation"'))
for p in (RUN/'scripts').glob('*.gd'):shutil.copy2(p,COPY/p.name)
print('Prepared isolated validation copy')
