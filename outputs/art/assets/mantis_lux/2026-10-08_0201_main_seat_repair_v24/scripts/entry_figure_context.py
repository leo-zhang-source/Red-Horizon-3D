from pathlib import Path
import json
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent
D=json.loads((RUN/'data/actual_geometry.json').read_text());E={n:d['bounds'] for n,d in D['context'].items() if n.startswith('ext.entry.')};print(json.dumps(E,indent=2));(RUN/'data/entry_figure_context.json').write_text(json.dumps({'entry_bounds_actual':E,'status':'actual evaluated source l0 bounds only; unchanged entry; not projected physical contours'},indent=2))
