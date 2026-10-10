from pathlib import Path
import json,math
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent
c=json.loads((RUN/'data/contact_a4.json').read_text());out={}
for n,d in c.items():
 groups={}
 for row in d['samples']:groups.setdefault(row['triangle'],[]).append(row)
 bands={'upward_bearing_candidate':[],'near_vertical_connection':[],'oblique_connection':[]};badtri=[]
 for fi,rows in groups.items():
  a,b,c=[rows[i]['point'] for i in [0,8,44]];u=[b[j]-a[j] for j in range(3)];v=[c[j]-a[j] for j in range(3)];nn=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]];length=math.sqrt(sum(x*x for x in nn));ratio=abs(nn[2])/length if length else 0;band='upward_bearing_candidate' if ratio>.1 else ('near_vertical_connection' if ratio<.00001 else 'oblique_connection');bands[band].extend(rows)
  worst=max(rows,key=lambda r:r['distance'] or 0)
  if worst['distance']>.02:badtri.append({'triangle':fi,'unit_normal_z_abs':ratio,'classification_for_diagnosis_only':band,'max_source_distance':worst['distance'],'worst_sample':worst})
 out[n]={'orientation_bands':{},'unsupported_triangles':badtri,'note':'Orientation partition is diagnostic only; does not reclassify prescribed bearing surfaces or turn failed connections into approved free webs.'}
 for name,rows in bands.items():
  ag=[r['algebraic_top_gap'] for r in rows if r['algebraic_top_gap'] is not None];dist=[r['distance'] for r in rows if r['distance'] is not None];out[n]['orientation_bands'][name]={'samples':len(rows),'source_distance_max':max(dist) if dist else None,'over002':sum(x>.02 for x in dist),'algebraic_range':[min(ag),max(ag)] if ag else None}
(RUN/'data/a4_failure_triangles.json').write_text(json.dumps(out,indent=2));print(json.dumps({n:x['orientation_bands'] for n,x in out.items()},indent=2))
