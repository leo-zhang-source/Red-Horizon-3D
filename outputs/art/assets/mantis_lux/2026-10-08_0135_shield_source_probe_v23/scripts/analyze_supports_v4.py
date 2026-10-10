"""Numeric-only P04 source domains/support proposal. Does not import bpy or create model/image."""
from pathlib import Path
import json,math,time,hashlib
import numpy as np
from shapely.geometry import Polygon,Point,LineString
from shapely.ops import unary_union,nearest_points
from shapely import affinity, set_precision
PRECISION=1e-7 # metre XY overlay grid; diagnostic numerical precision, not model tolerance
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent;T=time.monotonic();data=json.loads((RUN/'data/source_probe.json').read_text());neighbors=json.loads((RUN/'data/neighbor_thickness.json').read_text());reference=json.loads((RUN/'data/r3_reference_geometry.json').read_text())

def parts(g):
 if g.is_empty:return []
 if g.geom_type=='Polygon':return [g]
 return [p for x in getattr(g,'geoms',[]) for p in parts(x)]
def eq_from(t):
 a,b,c=np.array(t['vertices']);n=np.cross(b-a,c-a);return np.array([-n[0]/n[2],-n[1]/n[2],np.dot(n,a)/n[2]])
def val(e,p):return float(e[0]*p[0]+e[1]*p[1]+e[2])
def halfpoly(g,e,threshold=0):
 # Clip convex intersections to the half-plane e.x*x+e.y*y+e.c>threshold.
 out=[]
 for pp in parts(g):
  pts=list(pp.exterior.coords)[:-1];ret=[]
  if not pts:continue
  last=pts[-1];fl=val(e,last)-threshold
  for cur in pts:
   fc=val(e,cur)-threshold
   if (fl>=0)!=(fc>=0):
    t=fl/(fl-fc);ret.append((last[0]+(cur[0]-last[0])*t,last[1]+(cur[1]-last[1])*t))
   if fc>=0:ret.append(cur)
   last,fl=cur,fc
  if len(ret)>=3:
   p=set_precision(Polygon(ret),PRECISION)
   assert p.is_valid, 'Convex half-plane clip invalid'
   if not p.is_empty and p.area>1e-10:out.append(p)
 return unary_union(out)
def top_at(pool,p):
 hits=[]
 for t in pool:
  if t['poly'].covers(Point(p)):hits.append((val(t['eq'],p),t))
 return max(hits,key=lambda h:h[0]) if hits else (None,None)
slopes=[];neighbor_quality={}
for n,d in neighbors.items():
 ss=[];good=[]
 for r in d['samples']:
  z=r['normal_up'][2];th=r['normal_thickness']
  if th is not None and 2.5<=th<=2.8 and z>.2:ss.append(math.sqrt(max(0,1-z*z))/z);good.append(r)
 slopes.extend(ss);neighbor_quality[n]={'topology_pass':d['eligible_as_valid_neighbor'],'paired_count':d['thickness_success'],'missing_count':d['thickness_failed'],'stable_nominal_sample_count':len(good),'outlier_count':d['thickness_success']-len(good),'usage':'Only stable measured sample regions support local thickness reference; whole neighbor not certified'}
L=max(.3,math.ceil(float(np.percentile(slopes,90))/.05)*.05);proposal={'proposed_minimum_interfoot_separation_m':2.0,'overlay_precision_m':PRECISION,'status':'numeric proposal only; P/C not frozen; no future geometry pass','nominal_vertical_thickness_m':3.0,'proposed_base_clearance_m':.25,'proposed_max_short_rib_height_m':6.0,'slope_limit':L,'slope_basis':'90th percentile of actual neighbor paired2.5..2.8m normal-thickness samples, rounded up0.05; excludes failed/outlier samples; proposal not approved bound','neighbor_quality':neighbor_quality,'plates':{}}
for name,d in data.items():
 print('Starting '+name,flush=True)
 foot=set_precision(Polygon(d['polygon_xy']),PRECISION);pool=[]
 for t in d['source_pool']:
  pp=set_precision(Polygon([v[:2] for v in t['vertices']]),PRECISION).intersection(foot)
  if pp.is_empty or pp.area<1e-9:continue
  pool.append({'id':len(pool),'ref':{k:t[k] for k in ['source_object','triangle_index','polygon_index','normal']},'poly':pp,'eq':eq_from(t)})
 visible=[]
 for t in pool:
  cur=t['poly']
  for other in pool:
   if other['id']==t['id'] or not cur.intersects(other['poly']):continue
   inter=t['poly'].intersection(other['poly'])
   assert inter.is_valid, 'Original projected triangle intersection invalid'
   if inter.area<1e-9:continue
   de=other['eq']-t['eq'];vtx=[p for gg in parts(inter) for p in gg.exterior.coords];values=[val(de,p) for p in vtx]
   if max(abs(v) for v in values)<.00001:
    if other['id']<t['id']:cur=set_precision(cur.difference(inter),PRECISION)
   elif max(values)>0:cur=set_precision(cur.difference(halfpoly(inter,de)),PRECISION)
   if cur.is_empty:break
  assert cur.is_valid, 'Visible source domain invalid'
  for pp in parts(cur):
   if pp.area>1e-8:visible.append({'ref':t['ref'],'poly':pp,'eq':t['eq'],'id':t['id']})
 union=unary_union([t['poly'] for t in visible]);missing=foot.difference(union);overlap=sum(t['poly'].area for t in visible)-union.area
 # Source-domain edges provide an exact continuous slope-limited majorant:
 # B(x)=max over all source q [z(q)-L*|x-q|]+0.25, restricted source domains to original footprint.
 # For each affine source polygon the supremum occurs at x inside or on a boundary edge.
 ev=[]
 for t in pool:
  for pp in parts(t['poly']):
   cc=list(pp.exterior.coords)
   for a,b in zip(cc,cc[1:]):
    length=math.dist(a,b)
    if length>1e-8:ev.append((a,b,val(t['eq'],a),val(t['eq'],b),length))
 A=np.array([e[0] for e in ev]);B=np.array([e[1] for e in ev]);ZA=np.array([e[2] for e in ev]);ZB=np.array([e[3] for e in ev]);ELL=np.array([e[4] for e in ev]);U=(B-A)/ELL[:,None];M=(ZB-ZA)/ELL
 def field(points,zlocal=None):
  points=np.array(points,dtype=float);answer=[]
  for k in range(0,len(points),128):
   P=points[k:k+128];Q=P[:,None,:]-A[None,:,:];along=np.sum(Q*U[None,:,:],axis=2);perp=np.sqrt(np.maximum(0,np.sum(Q*Q,axis=2)-along*along));den=np.sqrt(np.maximum(1e-12,L*L-M*M));opt=along+M[None,:]*perp/den[None,:];opt=np.where(M[None,:]>=L,ELL[None,:],np.where(M[None,:]<=-L,0,opt));opt=np.maximum(0,np.minimum(ELL[None,:],opt));dist=np.sqrt((opt-along)**2+perp**2);zz=ZA[None,:]+M[None,:]*opt-L*dist;v=zz.max(axis=1)
   if zlocal is not None:v=np.maximum(v,np.array(zlocal[k:k+len(P)]))
   else:v=np.maximum(v,np.array([top_at(pool,p)[0] for p in P]))
   answer.extend((v+.25).tolist())
  return answer
 # Full visible-domain world vertices, signed normals and source provenance retained.
 domain=[];allz=[]
 for t in visible:
  polyxy=list(t['poly'].exterior.coords)[:-1];zs=[val(t['eq'],p) for p in polyxy];allz.extend(zs);domain.append({'source':t['ref'],'polygon_xy':polyxy,'holes_xy':[list(i.coords) for i in t['poly'].interiors],'world_vertices':[[p[0],p[1],z] for p,z in zip(polyxy,zs)],'plane_coefficients':t['eq'].tolist(),'projected_area':t['poly'].area,'surface_area':t['poly'].area*math.sqrt(1+float(t['eq'][0]**2+t['eq'][1]**2))})
 (RUN/'data'/('visible_domains_v4_'+name.split('.')[-2]+'.json')).write_text(json.dumps(domain,indent=2))
 # Preserve observed heights on every old query, including small jumps; proposed field computed separately.
 queries=[r for r in d['samples'] if r['all_hits']];Q=[r['xy'] for r in queries];Z=[r['all_hits'][0]['z'] for r in queries];F=field(Q,Z);gaps=[h-z for h,z in zip(F,Z)];boundary_gaps=[g for g,r in zip(gaps,queries) if r['kind']=='boundary'];worst=sorted(range(len(gaps)),key=lambda i:gaps[i],reverse=True)[:20]
 fieldrows=[{'xy':p,'observed_highest_z':z,'proposed_bottom_z':h,'proposed_top_z':h+3,'bottom_clearance':h-z,'kind':r['kind']} for p,z,h,r in zip(Q,Z,F,queries)];(RUN/'data'/('field_samples_v4_'+name.split('.')[-2]+'.json')).write_text(json.dumps(fieldrows,indent=2))
 print('Domains and field done '+name,flush=True)
 # Rectangle support candidates must fit fully inside a single affine visible domain (positive-area proof).
 # This is conservative; no unproven merge across source switches is used.
 lo=foot.bounds[:2];hi=foot.bounds[2:];cx,cy=foot.centroid.coords[0];candidates=[]
 for t in visible:
  pp=t['poly']
  if pp.area<500:continue
  for length,width in [(60,24),(48,20),(36,18),(30,16)]:
   for x in np.arange(lo[0]+10,hi[0]-9,10):
    for y in np.arange(lo[1]+10,hi[1]-9,10):
     if not pp.contains(Point(x,y)):continue
     rect=affinity.rotate(Polygon([(-length/2,-width/2),(length/2,-width/2),(length/2,width/2),(-length/2,width/2)]),-25,origin=(0,0));rect=affinity.translate(rect,x,y)
     if not pp.covers(rect.buffer(.05)):continue
     xy=list(rect.exterior.coords)[:-1];zs=[val(t['eq'],p) for p in xy];pts=[]
     for iu in range(9):
      for iv in range(9):
       pts.append((xy[0][0]+(xy[1][0]-xy[0][0])*iu/8+(xy[3][0]-xy[0][0])*iv/8,xy[0][1]+(xy[1][1]-xy[0][1])*iu/8+(xy[3][1]-xy[0][1])*iv/8))
     # Guaranteed source patch is in one actual upper visible domain; bottom planar foot at+0.005m.
     zfoot=[val(t['eq'],p)+.005 for p in pts];tops=field(pts,[z-.005 for z in zfoot]);heights=[a-b for a,b in zip(tops,zfoot)];radius=math.hypot(length/16,width/16);cert=max(heights)+(L+math.hypot(*t['eq'][:2]))*radius
     if cert>6:continue
     region=('front' if y>=cy else 'rear')+'_'+('inner' if x<=cx else 'outer');candidates.append({'region':region,'center':[float(x),float(y)],'source':t['ref'],'footprint_xy':xy,'projected_area':rect.area,'surface_area':rect.area*math.sqrt(1+float(t['eq'][0]**2+t['eq'][1]**2)),'length':length,'width':width,'source_plane':t['eq'].tolist(),'lower_world_vertices':[[p[0],p[1],z+.005] for p,z in zip(xy,zs)],'upper_world_vertices':[[p[0],p[1],h] for p,h in zip(xy,field(xy,zs))],'measured_proposal_height_range':[min(heights),max(heights)],'certified_height_upper_bound':cert,'source_domain_covers_buffer_m':.05,'height_certificate':'9x9 samples plus (roof Lipschitz L +source plane gradient)*half-cell diagonal','upper_interface_samples':[{'xy':p,'lower_z':z,'upper_z':h,'rib_height':h-z} for p,z,h in zip(pts,zfoot,tops)],'proposed_cross_section':{'width_m':width,'length_m':length,'lower_contact_gap_m':.005,'max_height_m':cert,'top_interface':'numerically defined shield bottom field','role':'broad low wedge joining actual source foot to continuous shield underside; solid proof pending build'}})
   if len(candidates)>250:break
 chosen=[]
 for region in ['front_inner','front_outer','rear_inner','rear_outer']:
  cc=[c for c in candidates if c['region']==region]
  cc=[c for c in cc if all(Polygon(c['footprint_xy']).distance(Polygon(j['footprint_xy']))>=2.0 for j in chosen)]
  cc.sort(key=lambda c:(-c['projected_area'],c['certified_height_upper_bound']))
  if cc:
   c=cc[0];c['support_id']='B23.proposed.'+name.split('.')[-2]+'.'+region;chosen.append(c)
 # Existing R3 evaluated projected coverage is evidence, not a substitute for nominal footprint.
 rg=reference[name];rp=[]
 for tr in rg['triangles']:
  xy=[rg['vertices'][i][:2] for i in tr['vertex_indices']];p=Polygon(xy)
  if p.is_valid and p.area>1e-9:rp.append(p)
 ru=unary_union(rp)
 proposal['plates'][name]={'nominal_polygon':d['polygon_xy'],'nominal_area':foot.area,'complete_source_domain':{'covered_area':union.area,'missing_area':missing.area,'overlap_area_numerical':overlap,'visible_piece_count':len(visible),'missing_wkt':missing.wkt},'R3_actual_evaluated_projection':{'area':ru.area,'nominal_uncovered_area':foot.difference(ru).area,'outside_nominal_area':ru.difference(foot).area,'note':'Includes bevel/thickness, and original defective piece; nominal AST boundary remains authoritative'},'source_z_bounds_full_domain':[min(allz),max(allz)],'proposed_field':{'definition':'bottom(x)=sup(source q within original footprint)[source_z(q)-L*euclidean_xy_distance(x,q)]+0.25; top(x)=bottom(x)+3','status':'numeric proposal only; no model or tessellation','lower_global_z_bound':min(allz)+.25,'upper_global_z_bound':max(allz)+.25,'top_upper_z_bound':max(allz)+3.25,'vertical_nominal_thickness':3,'conservative_minimum_normal_thickness':3/math.sqrt(1+L*L),'sampled_bottom_z_range':[min(F),max(F)],'sampled_top_z_range':[min(F)+3,max(F)+3],'sampled_clearance_max':max(gaps),'sampled_boundary_clearance_max':max(boundary_gaps),'worst_clearance_samples':[fieldrows[i] for i in worst],'warning':'Large boundary/cavity clearance is a real appearance conflict; do not uniformly lift or call it approved'},'candidate_support_count':len(candidates),'chosen_supports':chosen,'missing_distribution_regions':[r for r in ['front_inner','front_outer','rear_inner','rear_outer'] if r not in [c['region'] for c in chosen]],'free_span_proposal':{'endpoint_supports':[c['support_id'] for c in chosen],'upper_connection':'continuous3m nominal shield body over all selected support upper interfaces','status':'exact span partition and maximum unsupported distances to be frozen by P after feasibility review; not built or certified'}}
proposal['performance_seconds']=time.monotonic()-T;(RUN/'data/numeric_support_proposal_v4.json').write_text(json.dumps(proposal,indent=2));print(json.dumps({'L':L,'plates':{n:{'domain':p['complete_source_domain'],'R3_projection':p['R3_actual_evaluated_projection'],'field_ranges':{k:v for k,v in p['proposed_field'].items() if k not in ['definition','worst_clearance_samples','warning','status']},'support_count':len(p['chosen_supports']),'missing_regions':p['missing_distribution_regions'],'supports':[{k:v for k,v in c.items() if k in ['region','center','projected_area','certified_height_upper_bound','source']} for c in p['chosen_supports']]} for n,p in proposal['plates'].items()},'seconds':proposal['performance_seconds']},indent=2))
