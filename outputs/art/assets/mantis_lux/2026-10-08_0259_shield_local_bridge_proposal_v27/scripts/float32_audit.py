from pathlib import Path
import json,math
import numpy as np
from collections import Counter
from shapely.geometry import Polygon
from shapely.ops import unary_union
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists());D=json.loads((R/'data/bridge_proposal_v3.json').read_text());B=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0135_shield_source_probe_v23';SOURCE=json.loads((B/'data/source_geometry.json').read_text());raw=json.loads((B/'data/source_probe.json').read_text())['B14.shield.inner.1']['source_pool'];L=D['basis']['length'];W=D['basis']['width']
def plane(v):
 a,b,c=np.array(v,dtype=float);n=np.cross(b-a,c-a);return [-n[0]/n[2],-n[1]/n[2],float(np.dot(n,a)/n[2])]
def a2(v):return sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(v,v[1:]+v[:1]))
def clip3(vs,boundary):
 ori=1 if a2(boundary)>0 else -1;cur=vs
 for a,b in zip(boundary,boundary[1:]+boundary[:1]):
  if not cur:break
  f=lambda p:ori*((b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0]));ret=[];last=cur[-1];fl=f(last)
  for p in cur:
   fp=f(p)
   if (fl>=0)!=(fp>=0):k=fl/(fl-fp);ret.append([last[i]+(p[i]-last[i])*k for i in range(3)])
   if fp>=0:ret.append(p)
   last,fl=p,fp
  cur=ret
 return cur
z=lambda e,q:e[0]*q[0]+e[1]*q[1]+e[2]
S=[];edges=Counter();minedge=1e99;minarea=1e99;bad=[];allverts=[]
for s in D['surfaces']:
 f=np.array(s['bottom_vertices'],dtype=np.float32);area=float(np.linalg.norm(np.cross(f[1]-f[0],f[2]-f[0]))*.5);minarea=min(area,minarea)
 if area<1e-8:bad.append(s['id'])
 vs=f.astype(float).tolist();allverts.extend(vs)
 for a,b in zip(vs,vs[1:]+vs[:1]):minedge=min(minedge,math.dist(a,b));edges[tuple(sorted((tuple(a),tuple(b))))]+=1
 S.append({'id':s['id'],'v':vs,'plane':plane(vs),'tw':s['local_tw']})
assert not bad
xs=[p[0] for p in allverts];ys=[p[1] for p in allverts];box=[[min(xs),min(ys)],[max(xs),min(ys)],[max(xs),max(ys)],[min(xs),max(ys)]];tr=[]
for name,g in SOURCE.items():
 for ti,t in enumerate(g['triangles']):
  vs=[g['vertices'][i] for i in t['vertex_indices']];c=clip3(vs,box)
  if c:tr.append((name,ti,t['polygon_index'],c))
minimum=1e99;closest=None;viol=[];checks=0
for s in S:
 bd=[p[:2] for p in s['v']]
 for name,ti,pi,vertices in tr:
  pp=clip3(vertices,bd)
  if not pp:continue
  checks+=1;values=[z(s['plane'],p)-p[2] for p in pp];m=min(values)
  if m<minimum:minimum=m;closest={'triangle':s['id'],'source_object':name,'source_triangle':ti,'source_polygon':pi,'world':pp[values.index(m)]}
  if m<0:viol.append({'proposed':s['id'],'source':name,'triangle':ti,'clearance':m})
# All original boundary piece intervals checked against f32 perimeter edges, not samples.
sourceplanes={(t['source_object'],t['triangle_index']):plane(t['vertices']) for t in raw};joins=[];maxdisp=0
for side,c in D['boundary_curves'].items():
 n=0;error=0;xyerr=0;xyzerr=0;covered=[]
 for s in S:
  pts=[]
  for (t,w),xyz in zip(s['tw'],s['v']):
   if (side=='left' and abs(w)<1e-9) or (side=='right' and abs(w-W)<1e-9):pts.append((t,xyz))
   if (side=='start' and abs(t)<1e-9) or (side=='end' and abs(t-L)<1e-9):pts.append((w,xyz))
  if len(pts)<2:continue
  pts.sort(key=lambda q:q[0]);lo,p0=pts[0];hi,p1=pts[-1]
  if hi-lo<1e-10:continue
  covered.append((lo,hi))
  for seg in c['segments']:
   aa=max(lo,seg['a']);bb=min(hi,seg['b'])
   if bb<aa:continue
   ee=sourceplanes[(seg['source']['source_object'],seg['source']['triangle_index'])]
   for par in [aa,bb]:
    frac=(par-lo)/(hi-lo);pos=[p0[i]+frac*(p1[i]-p0[i]) for i in range(3)];f=(par-seg['a'])/(seg['b']-seg['a']);oldxy=[seg['world_a'][i]+f*(seg['world_b'][i]-seg['world_a'][i]) for i in range(2)];oldz=seg['za']+f*(seg['zb']-seg['za']);xyerr=max(xyerr,math.dist(pos[:2],oldxy));xyzerr=max(xyzerr,math.dist(pos,oldxy+[oldz]));error=max(error,abs(pos[2]-z(ee,pos)-.25));n+=1
 end=0.;missing=0.
 for aa,bb in sorted(covered):missing+=max(0,aa-end);end=max(end,bb)
 missing+=max(0,c['length']-end);joins.append({'side':side,'full_interval_checks':n,'uncovered_parameter_length':missing,'max_z_difference_to_original_at_same_actual_xy':error,'max_xy_rounding_displacement':xyerr,'max_xyz_displacement_from_original_parametric_edge':xyzerr});maxdisp=max(maxdisp,xyerr)
polys=[Polygon([v[:2] for v in s['v']]) for s in S];uni=unary_union(polys);local=Polygon(D['local_boundary']);out={'status':'float32 numeric coordinates audited; NOT a Blender model','triangle_count':len(S),'native_float32_degenerate_faces':bad,'min_edge_m':minedge,'native_float32_min_triangle_area_m2':minarea,'shared_edge_incidence_gt2':sum(c>2 for c in edges.values()),'boundary_edge_count':sum(c==1 for c in edges.values()),'boundary_reference_count':sum(1 for pair,n in edges.items() if n==1),'raw_source_tests':checks,'minimum_source_clearance':minimum,'source_penetrations':viol,'closest':closest,'four_boundary_interval_checks':joins,'float32_projected_overlap_residue':sum(p.area for p in polys)-uni.area,'float32_vs_declared_double_boundary':{'max_xy_displacement':maxdisp,'outside_area':uni.difference(local).area,'inside_missing_area':local.difference(uni).area,'meaning':'Arithmetic coordinate quantization, explicitly not exact double-boundary equality. Future body must share boundary vertices; outer approved plate/feet/source identities remain frozen. P/C must retain this evidence when setting numeric implementation tolerances.'}}
assert not viol;assert all(j['full_interval_checks']>0 and j['uncovered_parameter_length']<1e-8 for j in joins)
(R/'data/float32_audit.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
