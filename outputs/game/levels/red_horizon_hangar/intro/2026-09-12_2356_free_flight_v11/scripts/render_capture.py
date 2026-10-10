from pathlib import Path
import json, subprocess
ROOT = next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists())
RUN = Path(__file__).resolve().parents[1]
project = json.loads((RUN/'data/capture_project.json').read_text())['path']
command = ['python3',str(ROOT/'tools/project_journal.py'),'run','--log',str(RUN/'logs/capture_current.log'),'--timeout','300','--','/Applications/Godot.app/Contents/MacOS/Godot','--path',project,'--windowed','--resolution','1280x720','--fixed-fps','30','--write-movie',str(RUN/'previews/hangar_free_flight_current.avi'),'--script',str(RUN/'scripts/capture_flight.gd'),'--',str(RUN/'data')]
raise SystemExit(subprocess.call(command,cwd=ROOT))
