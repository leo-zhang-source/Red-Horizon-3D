from pathlib import Path
import sys,json
sys.dont_write_bytecode=True
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0201_main_seat_repair_v24/scripts'))
import deck_math as d
rows=[]
for y in [-860,-850,-840,-835,-830,-825,-820,-810,-800,-790,-780,-770,-760,-750,-740,-730,-720,-700]:
 r={'y':y,'points':[]}
 for x in [0,20,40,60,80]:
  try:z,src=d.height(x,y)
  except AssertionError:z=None;src=None
  r['points'].append({'x':x,'z':z,'source':src})
 rows.append(r)
(RUN/'data/source_limits.json').write_text(json.dumps(rows,indent=2))
for r in rows:print(r['y'],[(p['x'],round(p['z'],3) if p['z'] is not None else None) for p in r['points']])
