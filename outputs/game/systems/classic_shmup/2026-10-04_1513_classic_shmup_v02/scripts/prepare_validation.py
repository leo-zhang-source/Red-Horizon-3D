from pathlib import Path
import shutil
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file())
RUN=Path(__file__).resolve().parent.parent
COPY=RUN/'temp/godot_copy'
shutil.copytree(ROOT/'godot_project',COPY,dirs_exist_ok=True,ignore=shutil.ignore_patterns('.godot','.DS_Store'))
p=COPY/'project.godot'
s=p.read_text().replace('config/name="Red Horizon 3D"','config/name="Red Horizon Classic v02 Validation"')
p.write_text(s)
for source in (RUN/'scripts').glob('*.gd'):shutil.copy2(source,COPY/source.name)
print('Prepared isolated project; runtime source copied without engine cache.')
