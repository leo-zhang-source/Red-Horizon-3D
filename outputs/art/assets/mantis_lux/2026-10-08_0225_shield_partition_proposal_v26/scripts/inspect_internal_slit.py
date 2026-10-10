from pathlib import Path
import json,math
import numpy as np
from shapely.geometry import Polygon,Point
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists());B=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0135_shield_source_probe_v23';raw=json.loads((B/'data/source_probe.json').read_text());g=json.loads((R/'data/source_partitions.json').read_text());p=json.loads((R/'data/candidate_proposal_v2.json').read_text());out={}
def eq(v):
 a,b,c=np.array(v);n=np.cross(b-a,c-a);return [-n[0]/n[2],-n[1]/n[2],np.dot(n,a)/n[2]]
for name in g:
 out[name]={'small_regions':[r for r in g[name]['regions'] if r['area']<500],'internal_holes':[]};pool=[(t,Polygon([v[:2] for v in t['vertices']]),eq(t['vertices'])) for t in raw[name]['source_pool']]
 for part in p['plates'][name]['parts']:
  for hh in part['geometry']['holes']:
   hp=Polygon(hh);c=hp.representative_point();qs=[]
   for dx,dy in [(0,0),(.02,0),(-.02,0),(0,.02),(0,-.02)]:
    xy=(c.x+dx,c.y+dy);hits=sorted([(e[0]*xy[0]+e[1]*xy[1]+e[2],t['source_object'],t['triangle_index'],t['vertices']) for t,poly,e in pool if poly.covers(Point(xy))],reverse=True);qs.append({'xy':xy,'hits':hits})
   out[name]['internal_holes'].append({'part':part['id'],'proposed_hole_area':hp.area,'boundary':hh,'queries':qs})
(R/'data/internal_slit_diagnosis.json').write_text(json.dumps(out,indent=2));print(json.dumps({n:{'small_regions':[(r['id'],r['area'],r['source_ids']) for r in d['small_regions']],'holes':[{'area':h['proposed_hole_area'],'samples':[(q['xy'],q['hits'][0][:3] if q['hits'] else None) for q in h['queries']]} for h in d['internal_holes']]} for n,d in out.items()},indent=2))
