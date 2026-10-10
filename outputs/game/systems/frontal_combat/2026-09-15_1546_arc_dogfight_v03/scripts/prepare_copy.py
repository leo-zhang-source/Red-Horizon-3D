from pathlib import Path
import shutil

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "AGENTS.md").is_file())
RUN = Path(__file__).resolve().parent.parent
COPY = RUN / "temp/godot_copy"
shutil.copytree(ROOT / "godot_project", COPY, dirs_exist_ok=True,
                ignore=shutil.ignore_patterns("editor", "shader_cache", ".DS_Store"))
project = COPY / "project.godot"
lines = project.read_text().splitlines()
project.write_text("\n".join('config/name="Red Horizon 3D arc validation v03"' if x.startswith("config/name=") else x for x in lines) + "\n")
print(f"Prepared {COPY.relative_to(ROOT)}")
