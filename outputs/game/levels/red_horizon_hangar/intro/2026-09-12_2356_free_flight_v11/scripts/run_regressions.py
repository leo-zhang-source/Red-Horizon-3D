from pathlib import Path
import subprocess
ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').exists())
RUN = Path(__file__).resolve().parents[1]
for name in ['ground','preflight','interruptions','launch','launch_input']:
    code = subprocess.call(['python3', str(ROOT/'tools/project_journal.py'), 'run', '--log', str(RUN/'logs'/('regression_'+name+'_current.log')), '--timeout','180','--','/Applications/Godot.app/Contents/MacOS/Godot','--headless','--fixed-fps','60','--path',str(ROOT/'godot_project'),'--script',str(RUN/'scripts'/('regression_'+name+'.gd')),'--',str(RUN/'data/current'/name)], cwd=ROOT)
    print(name, code, flush=True)
    if code: raise SystemExit(code)
