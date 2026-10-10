"""P08 numeric-only local continuous armor-body proposal; no bpy or model artifacts."""
from pathlib import Path
import json,math,hashlib,time
import numpy as np
from shapely.geometry import Polygon,Point,LineString
from shapely.ops import unary_union
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists());B26=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0225_shield_partition_proposal_v26';B23=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0135_shield_source_probe_v23';load=lambda p:json.loads(p.read_text());T=time.monotonic();P=load(B26/'data/candidate_proposal_v2.json');raw=load(B23/'data/source_probe.json')['B14.shield.inner.1'];main=P['plates']['B14.shield.inner.1']['parts'][0];outer=Polygon(main['geometry']['boundary']);slot=Polygon(main['geometry']['holes'][0]);rect=list(slot.minimum_rotated_rectangle.exterior.coords);a,b=max(zip(rect,rect[1:]),key=lambda e:math.dist(*e));u=np.array(b)-a;u=u/np.linalg.norm(u);u=u if u[0]>0 else -u;v=np.array([-u[1],u[0]]);tv=[float(np.dot(q,u)) for q in slot.exterior.coords];wv=[float(np.dot(q,v)) for q in slot.exterior.coords];t0,t1=min(tv)-1,max(tv)+1;w0,w1=min(wv)-1,max(wv)+1;L=t1-t0;W=w1-w0
xy=lambda t,w:(u*(t+t0)+v*(w+w0)).tolist();local=Polygon([xy(0,0),xy(L,0),xy(L,W),xy(0,W)]);assert outer.covers(local)
def pieces(g):
 if g.is_empty:return []
 if g.geom_type=='Polygon':return [g]
 return [p for c in getattr(g,'geoms',[]) for p in pieces(c)]
def coords(g):
 if g.is_empty:return []
 if g.geom_type in ['Point','LineString','LinearRing']:return list(g.coords)
 return [p for c in getattr(g,'geoms',[]) for p in coords(c)]
def plane(verts):
 aa,bb,cc=np.array(verts);n=np.cross(bb-aa,cc-aa);return [-n[0]/n[2],-n[1]/n[2],float(np.dot(n,aa)/n[2])]
def z(e,q):return float(e[0]*q[0]+e[1]*q[1]+e[2])
pool=[]
for tr in raw['source_pool']:
 pp=Polygon([q[:2] for q in tr['vertices']]);cut=pp.intersection(local)
 if cut.is_empty or cut.area<1e-12:continue
 pool.append({'source':tr,'poly':pp,'clip':cut,'plane':plane(tr['vertices'])})
old=[{'source':s['source'],'poly':Polygon(s['polygon']['boundary'],s['polygon']['holes']),'plane':s['plane']} for s in main['source_pieces']]
curve_issues=[]
def curve(start,end):
 line=LineString([start,end]);vec=np.array(end)-start;length=np.linalg.norm(vec);dir=vec/length;knots=[0.,length]
 for s in old:
  inter=s['poly'].intersection(line)
  knots.extend(float(np.dot(np.array(q)-start,dir)) for q in coords(inter))
 knots=sorted(set(round(max(0,min(length,k)),9) for k in knots));segments=[]
 for aa,bb in zip(knots,knots[1:]):
  if bb-aa<1e-9:continue
  mid=(np.array(start)+dir*((aa+bb)/2)).tolist();hits=[s for s in old if s['poly'].covers(Point(mid))]
  if not hits:
   hits=[s for s in old if s['poly'].distance(Point(mid))<=1e-7];curve_issues.append({'kind':'boundary_precision_fallback' if hits else 'missing_old_boundary','xy':mid,'interval_length':bb-aa})
  if not hits:raise ValueError('Cannot match frozen old boundary')
  s=max(hits,key=lambda s:z(s['plane'],mid));pa=(np.array(start)+dir*aa).tolist();pb=(np.array(start)+dir*bb).tolist();segments.append({'a':aa,'b':bb,'za':z(s['plane'],pa)+.25,'zb':z(s['plane'],pb)+.25,'source':s['source'],'world_a':pa,'world_b':pb})
 return {'length':length,'segments':segments}
C={'left':curve(xy(0,0),xy(L,0)),'right':curve(xy(0,W),xy(L,W)),'start':curve(xy(0,0),xy(0,W)),'end':curve(xy(L,0),xy(L,W))}
def cv(c,s):
 matches=[k for k in c['segments'] if k['a']-1e-8<=s<=k['b']+1e-8]
 if not matches:raise ValueError('Curve parameter gap')
 return max(k['za']+(k['zb']-k['za'])*(s-k['a'])/(k['b']-k['a']) for k in matches)
c00=cv(C['left'],0);c10=cv(C['left'],L);c01=cv(C['right'],0);c11=cv(C['right'],L)
def coons(t,w):
 x=t/L;y=w/W;return (1-y)*cv(C['left'],t)+y*cv(C['right'],t)+(1-x)*cv(C['start'],w)+x*cv(C['end'],w)-((1-x)*(1-y)*c00+x*(1-y)*c10+(1-x)*y*c01+x*y*c11)
def axis_knots(length,curves,spacing):
 vals=list(np.linspace(0,length,int(math.ceil(length/spacing))+1))
 vals.extend(q[x] for c in curves for q in c['segments'] for x in ['a','b'])
 vals=[round(max(0,min(length,float(t))),6) for t in vals]
 vals=[0. if abs(t)<1e-6 else length if abs(t-length)<1e-6 else t for t in vals]
 vals=sorted(set(vals+[0.,length]));merged=[0.]
 for t in vals:
  if t<=0:continue
  if length-t<.001:continue
  if t-merged[-1]>=.001:merged.append(t)
 if length-merged[-1]<.001:merged.pop()
 return merged+[length]
TT=axis_knots(L,[C['left'],C['right']],2);WW=axis_knots(W,[C['start'],C['end']],.5);surfaces=[];skipped=0
for ta,tb in zip(TT,TT[1:]):
 for wa,wb in zip(WW,WW[1:]):
  if tb-ta<1e-7 or wb-wa<1e-7:skipped+=(tb-ta)*(wb-wa);continue
  points=[(ta,wa),(tb,wa),(tb,wb),(ta,wb)]
  for inds in [(0,1,2),(0,2,3)]:
   tw=[points[i] for i in inds];verts=[xy(t,w)+[coons(t,w)] for t,w in tw];e=plane(verts);pol=Polygon([q[:2] for q in verts]);surfaces.append({'id':len(surfaces),'local_tw':tw,'bottom_vertices':verts,'bottom_plane':e,'projected_area':pol.area,'normal_thickness':3/math.sqrt(1+e[0]**2+e[1]**2),'poly':pol})
# Exact full raw source intersection extrema against each proposed affine patch, unsnapped source geometry.
intersections=[];min_gap=1e99;max_gap_any=-1e99;witness=None;surface_covered=[]
for s in surfaces:
 covers=[]
 for t in pool:
  clip=s['poly'].intersection(t['poly'])
  for pp in pieces(clip):
   if pp.area<1e-13:continue
   covers.append(pp);vv=list(pp.exterior.coords);gg=[z(s['bottom_plane'],q)-z(t['plane'],q) for q in vv];i=min(range(len(gg)),key=lambda i:gg[i]);min_gap=min(min_gap,min(gg));max_gap_any=max(max_gap_any,max(gg));intersections.append({'surface':s['id'],'source_object':t['source']['source_object'],'triangle_index':t['source']['triangle_index'],'polygon_index':t['source']['polygon_index'],'intersection_xy':vv,'projected_area':pp.area,'gap_range':[min(gg),max(gg)]})
   if witness is None or gg[i]<witness['gap']:witness={'gap':gg[i],'xy':vv[i],'source':t['source'],'surface':s['id']}
 surface_covered.append({'surface':s['id'],'missing_area':s['poly'].difference(unary_union(covers)).area})
# Entire source arrangement visible upper domains in local rectangle. Uses1e-8m diagnostic overlay only.
from shapely import set_precision
PREC=1e-8
def hp(poly,e):
 outs=[]
 for pp in pieces(poly):
  vs=list(pp.exterior.coords)[:-1];last=vs[-1];fl=z(e,last);ret=[]
  for q in vs:
   fq=z(e,q)
   if (fl>=0)!=(fq>=0):r=fl/(fl-fq);ret.append((last[0]+(q[0]-last[0])*r,last[1]+(q[1]-last[1])*r))
   if fq>=0:ret.append(q)
   last,fl=q,fq
  if len(ret)>2:
   gg=set_precision(Polygon(ret),PREC)
   if not gg.is_empty:outs.append(gg)
 return unary_union(outs)
visible=[]
for i,t in enumerate(pool):
 base=set_precision(t['clip'],PREC);cur=base
 for j,q in enumerate(pool):
  if i==j:continue
  inter=base.intersection(set_precision(q['clip'],PREC))
  if inter.area<1e-13:continue
  de=np.array(q['plane'])-t['plane'];vs=[v for pp in pieces(inter) for v in pp.exterior.coords];val=[z(de,v) for v in vs]
  if max(abs(v) for v in val)<1e-6:
   if j<i:cur=cur.difference(inter)
  elif max(val)>0:cur=cur.difference(hp(inter,de))
  if cur.is_empty:break
 for pp in pieces(cur):
  if pp.area>1e-12:visible.append({'source':t['source'],'plane':t['plane'],'poly':pp,'area':pp.area})
free=[]
for s in surfaces:
 for t in visible:
  pp=s['poly'].intersection(t['poly'])
  for p in pieces(pp):
   if p.area<1e-13:continue
   vs=list(p.exterior.coords);gg=[z(s['bottom_plane'],q)-z(t['plane'],q) for q in vs];ind=max(range(len(gg)),key=lambda i:gg[i]);free.append({'surface':s['id'],'source_object':t['source']['source_object'],'triangle_index':t['source']['triangle_index'],'polygon_index':t['source']['polygon_index'],'area':p.area,'gap_min':min(gg),'gap_max':max(gg),'worst_xy':vs[ind]})
# Boundary join exact affine original-profile comparison over line intervals.
joins=[]
for side,c in C.items():
 error=0.;count=0;covered=[]
 for ss in surfaces:
  on=[]
  for t,w in ss['local_tw']:
   if (side=='left' and abs(w)<1e-9) or (side=='right' and abs(w-W)<1e-9):on.append(t)
   if (side=='start' and abs(t)<1e-9) or (side=='end' and abs(t-L)<1e-9):on.append(w)
  if len(on)<2:continue
  lo,hi=min(on),max(on)
  if hi-lo<1e-10:continue
  covered.append((lo,hi))
  for seg in c['segments']:
   aa=max(lo,seg['a']);bb=min(hi,seg['b'])
   if bb<aa:continue
   for par in [aa,bb]:
    zz=seg['za']+(seg['zb']-seg['za'])*(par-seg['a'])/(seg['b']-seg['a'])
    q=xy(par,0) if side=='left' else xy(par,W) if side=='right' else xy(0,par) if side=='start' else xy(L,par)
    error=max(error,abs(z(ss['bottom_plane'],q)-zz));count+=1
 covered.sort();end=0.;missing=0.
 for aa,bb in covered:
  missing+=max(0,aa-end);end=max(end,bb)
 missing+=max(0,c['length']-end)
 joins.append({'side':side,'length':c['length'],'comparisons':count,'maximum_bottom_top_join_error_m':error,'uncovered_boundary_length_m':missing})
foot_overlaps=[]
for plate in P['plates'].values():
 for p in plate['parts']:
  for f in p['feet']:foot_overlaps.append({'id':f['id'],'local_overlap_area':local.intersection(Polygon(f['polygon_xy'])).area})
checks=[]
for ref in load(R/'data/inputs.json'):
 h=hashlib.sha256((ROOT/ref['path']).read_bytes()).hexdigest();assert h==ref['sha256'];checks.append(ref['path'])
for s in surfaces:s.pop('poly')
visdata=[{'source':t['source'],'plane':t['plane'],'boundary':list(t['poly'].exterior.coords),'holes':[list(h.coords) for h in t['poly'].interiors],'area':t['area']} for t in visible]
vu=unary_union([t['poly'] for t in visible]);fullcover=unary_union([t['clip'] for t in pool]);oldarea=main['area'];newarea=outer.area
out={'task':'P08','status':'numeric_local_proposal_not_model','basis':{'u':u.tolist(),'v':v.tolist(),'t0':t0,'w0':w0,'length':L,'width':W},'slot_polygon':list(slot.exterior.coords),'slot_area':slot.area,'local_boundary':list(local.exterior.coords),'local_area':local.area,'joining_region_area':local.difference(slot).area,'joining_boundary':'1m beyond rotated slot bounds on each side/end; within frozen outer boundary','local_outside_main_area':local.difference(outer).area,'local_foot_overlaps':foot_overlaps,'definition':'Coons interpolation of exact frozen B26 perimeter bottom curves, piecewise affine numeric approximation with <=2m along and <=0.5m across grid plus boundary breakpoints; top=bottom+3m. Same plate body, no source fill/cover strip.','curve_issues':curve_issues,'boundary_curves':C,'grid_rounding_m':1e-6,'grid_minimum_breakpoint_spacing_m':.001,'grid_skipped_area':skipped,'surfaces':surfaces,'normal_thickness_range':[min(s['normal_thickness'] for s in surfaces),max(s['normal_thickness'] for s in surfaces)],'bottom_z_range':[min(q[2] for s in surfaces for q in s['bottom_vertices']),max(q[2] for s in surfaces for q in s['bottom_vertices'])],'joins':joins,'raw_source_intersections':intersections,'raw_source_count':len(pool),'raw_source_union_missing_area':local.difference(fullcover).area,'per_surface_source_missing':surface_covered,'minimum_clearance_all_raw_layers':min_gap,'minimum_clearance_witness':witness,'highest_source_domains':visdata,'highest_overlay_precision_m':PREC,'highest_overlay_missing_area':local.difference(vu).area,'highest_overlay_overlap_residue':sum(t['area'] for t in visible)-vu.area,'highest_gap_extrema':{'min':min(q['gap_min'] for q in free),'max':max(q['gap_max'] for q in free),'worst':max(free,key=lambda q:q['gap_max'])},'highest_gap_cells':free,'area_update':{'old_main':oldarea,'new_main':newarea,'added':newarea-oldarea,'new_main_internal_holes':0,'new_inner_union':P['plates']['B14.shield.inner.1']['new_union_area']+slot.area,'new_inner_retained_percent':100*(P['plates']['B14.shield.inner.1']['new_union_area']+slot.area)/P['plates']['B14.shield.inner.1']['original_area']},'input_hashes_unchanged':checks,'seconds':time.monotonic()-T}
(R/'data/bridge_proposal_v3.json').write_text(json.dumps(out,indent=2));print(json.dumps({k:out[k] for k in ['local_area','joining_region_area','local_outside_main_area','curve_issues','grid_skipped_area','normal_thickness_range','bottom_z_range','joins','raw_source_count','raw_source_union_missing_area','minimum_clearance_all_raw_layers','highest_overlay_missing_area','highest_overlay_overlap_residue','highest_gap_extrema','area_update','seconds']},indent=2))
