"""Exactly one bounded four-face XY proposal. No bpy/new model/render."""
from pathlib import Path
import json,math,hashlib
import numpy as np
from shapely.geometry import Polygon,Point,LineString
from shapely.ops import unary_union,nearest_points
from shapely import affinity,set_precision
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists());B=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0135_shield_source_probe_v23';load=lambda p:json.loads(p.read_text());G=load(R/'data/source_partitions.json');D=load(B/'data/source_probe.json');REF=load(B/'data/r3_reference_geometry.json');out={'status':'ONE NUMERIC PROPOSAL; no model; pending P/A/C','candidate_id':'B26_P1','thickness_vertical_m':3.,'source_clearance_m':.25,'foot_gap_vertical_m':.005,'seam_nominal_m':1.5,'outer_retreat_nominal_m':.75,'plates':{},'inputs_checked':[]}
def parts(g):
 if g.is_empty:return []
 if g.geom_type=='Polygon':return [g]
 return [p for gg in getattr(g,'geoms',[]) for p in parts(gg)]
def eq(v):
 a,b,c=np.array(v);n=np.cross(b-a,c-a);return [-n[0]/n[2],-n[1]/n[2],np.dot(n,a)/n[2]]
def z(e,p):return float(e[0]*p[0]+e[1]*p[1]+e[2])
def encode(p):return {'boundary':list(p.exterior.coords),'holes':[list(h.coords) for h in p.interiors]}
def highest(pool,xy):
 hits=[(z(e,xy),t) for t,p,e in pool if p.buffer(1e-9).covers(Point(xy))];return max(hits,key=lambda q:q[0]) if hits else (None,None)
for name,g in G.items():
 label=name.split('.')[-2];orig=Polygon(g['original_polygon']);domains=load(B/('data/visible_domains_v4_'+label+'.json'));pool=[(t,Polygon([v[:2] for v in t['vertices']]),eq(t['vertices'])) for t in D[name]['source_pool']];pp=[]
 for index,region in enumerate(g['regions'][:1 if label=='root' else 3]):
  base=unary_union([set_precision(Polygon(p['boundary'],p['holes']),1e-5) for p in region['polygons']]);eroded=base.buffer(-.75,join_style=2);available=parts(eroded);poly=max(available,key=lambda p:p.area).simplify(.01,preserve_topology=True);extra=sum(p.area for p in available)-max(p.area for p in available);poly=Polygon(poly.exterior.coords,[list(h.coords) for h in poly.interiors]);pid='B26.'+label+'.'+str(index+1);sourcepieces=[];zs=[];normalmin=1e6
  for i in region['domain_indices']:
   d=domains[i];domain=Polygon(d['polygon_xy'],d['holes_xy']);clip=poly.intersection(domain)
   for p in parts(clip):
    if p.area<1e-8:continue
    vertices=list(p.exterior.coords);zz=[z(d['plane_coefficients'],v) for v in vertices];zs.extend(zz);normalmin=min(normalmin,3/math.sqrt(1+d['plane_coefficients'][0]**2+d['plane_coefficients'][1]**2));sourcepieces.append({'domain_index':i,'source':d['source'],'plane':d['plane_coefficients'],'polygon':encode(p),'area':p.area})
  # Rectangular broad feet fully within original actual triangle AND future part, not rounded source domains.
  options=[]
  for d in sourcepieces:
   if d['area']<300:continue
   ds=Polygon(d['polygon']['boundary'],d['polygon']['holes']);minx,miny,maxx,maxy=ds.bounds
   for length,width in [(60,24),(36,18),(24,12)]:
    rect0=affinity.rotate(Polygon([(-length/2,-width/2),(length/2,-width/2),(length/2,width/2),(-length/2,width/2)]),-25,origin=(0,0))
    for x in np.arange(minx+width/2,maxx-width/2,6):
     for y in np.arange(miny+width/2,maxy-width/2,6):
      rect=affinity.translate(rect0,x,y)
      if not ds.covers(rect.buffer(.1)):continue
      # Full affine intersection maxima vs all raw source triangles, no highest shortcuts.
      violations=[];intersections=0
      for t,tp,e in pool:
       cut=rect.intersection(tp)
       if cut.is_empty:continue
       vv=[v for p in parts(cut) for v in p.exterior.coords]
       if not vv:continue
       intersections+=1;md=max(z(e,v)-z(d['plane'],v) for v in vv)
       if md>1e-6:violations.append(md)
      if violations:continue
      coords=list(rect.exterior.coords)[:-1];options.append({'center':[float(x),float(y)],'length':length,'width':width,'polygon_xy':coords,'area':rect.area,'source':d['source'],'plane':d['plane'],'raw_triangle_intersections_tested':intersections,'source_above_violations':0,'foot_lower_vertices':[[v[0],v[1],z(d['plane'],v)+.005] for v in coords],'upper_interface_vertices':[[v[0],v[1],z(d['plane'],v)+.25] for v in coords],'height_m':.245,'source_margin_m':rect.distance(Polygon(next(t['vertices'] for t,tp,e in pool if t['source_object']==d['source']['source_object'] and t['triangle_index']==d['source']['triangle_index'])[:,:2]).boundary) if False else rect.distance(ds.boundary)})
    if len(options)>120:break
  chosen=[]
  if options:
   a=max(options,key=lambda c:c['area']);chosen=[a]
   eligible=[c for c in options if Polygon(c['polygon_xy']).distance(Polygon(a['polygon_xy']))>=2]
   if eligible:chosen.append(max(eligible,key=lambda c:math.dist(c['center'],a['center'])))
  if index==0:
   while len(chosen)<4:
    eligible=[c for c in options if all(Polygon(c['polygon_xy']).distance(Polygon(k['polygon_xy']))>=2 for k in chosen)]
    if not eligible:break
    chosen.append(max(eligible,key=lambda c:min(math.dist(c['center'],k['center']) for k in chosen)))
  for j,c in enumerate(chosen):c['id']=pid+'.foot.'+str(j+1)
  vertices=list(poly.exterior.coords);maxspan=None;critical=None
  if len(chosen)>=2:
   spans=[(max(Polygon(c['polygon_xy']).distance(Point(v)) for c in chosen[:2]),v) for v in vertices];maxspan,critical=max(spans,key=lambda q:q[0])
  # Source shape is convex polygon path or concave part: record direct path containment independently.
  paths=[]
  for v in vertices:
   for c in chosen:
    line=LineString([v,c['center']]);paths.append({'from':v,'to':c['id'],'length_m':line.length,'inside_part':poly.buffer(1e-6).covers(line)})
  # Actual neighbor projected overlaps and surface-in-proposed-volume risks.
  risks=[]
  for nn,rg in REF.items():
   if nn in G:continue
   projections=[];penetrating=[]
   for ti,tr in enumerate(rg['triangles']):
    v=[rg['vertices'][j] for j in tr['vertex_indices']];tp=Polygon([q[:2] for q in v])
    if tp.area<1e-8:continue
    cut=poly.intersection(tp)
    if cut.area<1e-8:continue
    projections.append(cut);e=eq(v)
    for s in sourcepieces:
     domain=Polygon(s['polygon']['boundary'],s['polygon']['holes']);c=cut.intersection(domain);vv=[q for p in parts(c) for q in p.exterior.coords]
     if not vv:continue
     deltas=[z(e,q)-z(s['plane'],q) for q in vv]
     if max(deltas)>=.25 and min(deltas)<=3.25:penetrating.append({'neighbor_triangle':ti,'source':s['source'],'intersection_area':c.area,'height_above_source_range':[min(deltas),max(deltas)]})
   risks.append({'neighbor':nn,'projected_overlap_area':unary_union(projections).area if projections else 0,'surface_volume_crossing_risks':penetrating,'note':'Conservative triangle height-interval screen; positive overlap alone is not a 3D collision. Full future model collision still required.'})
  pp.append({'id':pid,'geometry':encode(poly),'area':poly.area,'fraction_of_original':poly.area/orig.area,'measured_region':region['id'],'discarded_eroded_island_area':extra,'source_pieces':sourcepieces,'source_z_range':[min(zs),max(zs)],'bottom_range':[min(zs)+.25,max(zs)+.25],'top_range':[min(zs)+3.25,max(zs)+3.25],'minimum_normal_thickness_m':normalmin,'feet':chosen,'foot_candidate_count':len(options),'full_domain_max_second_interface_distance_m':maxspan,'worst_span_vertex':critical,'span_bound_method':'Distance to each fixed convex rectangle is convex, maximum on polygon attained among polygon vertices. Bound includes both distinct proposed upper interfaces; does not certify actual new connections.','direct_paths':paths,'paths_outside_count':sum(not q['inside_part'] for q in paths),'neighbor_risks':risks,'missing_area_from_source_piece_union':poly.difference(unary_union([Polygon(s['polygon']['boundary'],s['polygon']['holes']) for s in sourcepieces])).area})
 union=unary_union([Polygon(p['geometry']['boundary'],p['geometry']['holes']) for p in pp]);boundarysamples=[]
 for a,b in zip(list(orig.exterior.coords),list(orig.exterior.coords)[1:]):
  for k in range(1001):
   v=[a[c]+(b[c]-a[c])*k/1000 for c in [0,1]];boundarysamples.append({'xy':v,'distance_to_new_union':union.distance(Point(v))})
 worst=max(boundarysamples,key=lambda q:q['distance_to_new_union']);radius=max(math.dist(a,b)/2000 for a,b in zip(list(orig.exterior.coords),list(orig.exterior.coords)[1:]));seams=[]
 for i,p in enumerate(pp):
  for q in pp[i+1:]:
   a=Polygon(p['geometry']['boundary'],p['geometry']['holes']);b=Polygon(q['geometry']['boundary'],q['geometry']['holes']);v,w=nearest_points(a,b);seams.append({'a':p['id'],'b':q['id'],'minimum_gap':a.distance(b),'nearest_xy':[list(v.coords)[0],list(w.coords)[0]]})
 out['plates'][name]={'original_polygon':g['original_polygon'],'original_area':orig.area,'parts':pp,'new_union_area':union.area,'area_removed':orig.difference(union).area,'retained_percent':100*union.area/orig.area,'outside_original_area':union.difference(orig).area,'overlap_area':sum(p['area'] for p in pp)-union.area,'outer_retreat_worst_sample':worst,'outer_retreat_upper_bound':worst['distance_to_new_union']+radius,'outer_retreat_certificate':'1001 samples per original edge plus half spacing using distance Lipschitz1; no claim sample alone exact max','seams':seams,'proposed_gaps':[encode(p) for p in parts(orig.difference(union))]}
for r in load(R/'data/inputs.json'):
 h=hashlib.sha256((ROOT/r['path']).read_bytes()).hexdigest();assert h==r['sha256'];out['inputs_checked'].append(r['path'])
(R/'data/candidate_proposal.json').write_text(json.dumps(out,indent=2));print(json.dumps({n:{'retained_percent':p['retained_percent'],'retreat_max':p['outer_retreat_worst_sample'],'retreat_bound':p['outer_retreat_upper_bound'],'seams':p['seams'],'parts':[{'id':v['id'],'area':v['area'],'normal_min_thickness':v['minimum_normal_thickness_m'],'feet':len(v['feet']),'span':v['full_domain_max_second_interface_distance_m'],'paths_outside':v['paths_outside_count'],'source_missing':v['missing_area_from_source_piece_union'],'neighbor_risks':sum(len(r['surface_volume_crossing_risks']) for r in v['neighbor_risks'])} for v in p['parts']]} for n,p in out['plates'].items()},indent=2))
