"""Independent linear half-space source audit including vertical triangles; numeric only."""
from pathlib import Path
import json,math,hashlib,copy,heapq,time
from shapely.geometry import Polygon,Point,LineString
from shapely.ops import unary_union
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists());B23=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0135_shield_source_probe_v23';B26=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0225_shield_partition_proposal_v26';load=lambda p:json.loads(p.read_text());D=load(R/'data/bridge_proposal_v3.json');P=load(B26/'data/candidate_proposal_v2.json');source=load(B23/'data/source_geometry.json');main=P['plates']['B14.shield.inner.1']['parts'][0];local=Polygon(D['local_boundary']);slot=Polygon(D['slot_polygon']);tstart=time.monotonic()
def area2(v):return sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(v,v[1:]+v[:1]))
def clip3(vs,boundary):
 ori=1 if area2(boundary)>0 else -1;cur=vs
 for a,b in zip(boundary,boundary[1:]+boundary[:1]):
  if not cur:break
  def f(p):return ori*((b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0]))
  new=[];last=cur[-1];fl=f(last)
  for p in cur:
   fp=f(p)
   if (fl>=0)!=(fp>=0):k=fl/(fl-fp);new.append([last[i]+(p[i]-last[i])*k for i in range(3)])
   if fp>=0:new.append(p)
   last,fl=p,fp
  cur=new
 return cur
z=lambda e,q:e[0]*q[0]+e[1]*q[1]+e[2]
clipped=[];vertical=0;total=0
for name,g in source.items():
 for ti,t in enumerate(g['triangles']):
  total+=1;vs=[g['vertices'][j] for j in t['vertex_indices']];pp=clip3(vs,D['local_boundary'][:-1])
  if not pp:continue
  den=area2(vs);isvert=abs(den)<1e-8;vertical+=int(isvert);clipped.append({'object':name,'triangle':ti,'polygon':t['polygon_index'],'original_vertices':vs,'local_clipped_vertices':pp,'vertical_projected':isvert})
minimum=1e99;viol=[];tests=0;closest=None
for ss in D['surfaces']:
 boundary=[q[:2] for q in ss['bottom_vertices']]
 for tr in clipped:
  cv=clip3(tr['local_clipped_vertices'],boundary)
  if not cv:continue
  tests+=1;values=[z(ss['bottom_plane'],v)-v[2] for v in cv];val=min(values);i=values.index(val)
  if val<minimum:minimum=val;closest={'surface':ss['id'],'source':{k:tr[k] for k in ['object','triangle','polygon','vertical_projected']},'vertex':cv[i],'clearance':val}
  if val<0:viol.append({'surface':ss['id'],'source_object':tr['object'],'source_triangle':tr['triangle'],'min_clearance':val})
# Local change against frozen proposed B26 upper/lower outside slot.
def pieces(g):
 if g.is_empty:return []
 if g.geom_type=='Polygon':return [g]
 return [p for c in getattr(g,'geoms',[]) for p in pieces(c)]
delta=[]
for ss in D['surfaces']:
 a=Polygon([v[:2] for v in ss['bottom_vertices']])
 for old in main['source_pieces']:
  b=Polygon(old['polygon']['boundary'],old['polygon']['holes']);inter=a.intersection(b)
  for pp in pieces(inter):
   vv=list(pp.exterior.coords);dd=[z(ss['bottom_plane'],v)-z(old['plane'],v)-.25 for v in vv];delta.append({'new_surface':ss['id'],'old_source':old['source'],'area':pp.area,'bottom_top_delta_range':[min(dd),max(dd)]})
# Explicit two joining portions of same old plate, full region geometry.
b=D['basis'];u=b['u'];v=b['v'];xy=lambda t,w:[u[i]*(b['t0']+t)+v[i]*(b['w0']+w) for i in [0,1]];L=b['length'];W=b['width'];joinsides=[]
for sid,wlo,whi in [('left',0,W/2),('right',W/2,W)]:
 poly=Polygon([xy(0,wlo),xy(L,wlo),xy(L,whi),xy(0,whi)]).difference(slot);joinsides.append({'side':sid,'area':poly.area,'polygons':[{'boundary':list(p.exterior.coords),'holes':[list(h.coords) for h in p.interiors]} for p in pieces(poly)]})
# Updated two-dimensional identity: only old internal hole filled, profiles overridden only inside declared rectangle.
updated=copy.deepcopy(P);plate=updated['plates']['B14.shield.inner.1'];mm=plate['parts'][0];mm['geometry']['holes']=[];mm['area']=D['area_update']['new_main'];mm['fraction_of_original']=mm['area']/plate['original_area'];mm['local_profile_override']={'region':D['local_boundary'],'definition':'B27 same-body patch; baseline source_pieces used ONLY outside this region','data':'bridge_proposal_v3.json','surface_ids':[s['id'] for s in D['surfaces']]};plate['new_union_area']=D['area_update']['new_inner_union'];plate['area_removed']=plate['original_area']-plate['new_union_area'];plate['retained_percent']=D['area_update']['new_inner_retained_percent'];updated['candidate_id']='B27_LOCAL_BRIDGE';updated['status']='local numeric bridge proposal; not new model'
# Keep inherited B26 analysis fields marked stale where hole completion changes paths/coverage.
mm['inherited_analysis_status']='B26 foot data protected; old paths/span/source_missing refer pre-bridge plate; B27 audit supersedes local profile, area and holes.'
canonical=lambda o:hashlib.sha256(json.dumps(o,sort_keys=True,separators=(',',':')).encode()).hexdigest();protections=[]
for pn,p0 in P['plates'].items():
 p1=updated['plates'][pn]
 for i,old in enumerate(p0['parts']):
  new=p1['parts'][i]
  if old['id']!='B26.inner.1':protections.append({'item':old['id'],'unchanged':canonical(old)==canonical(new),'sha256':canonical(old)})
  protections.append({'item':old['id']+'.outer_boundary','unchanged':old['geometry']['boundary']==new['geometry']['boundary']})
  protections.append({'item':old['id']+'.feet','unchanged':canonical(old['feet'])==canonical(new['feet']),'sha256':canonical(old['feet'])})
protections.append({'item':'inner partition seams','unchanged':canonical(P['plates']['B14.shield.inner.1']['seams'])==canonical(plate['seams'])})
assert all(c['unchanged'] for c in protections)
# Routes from both long-side joining interfaces through the same now-solid main face to two preserved foot interfaces.
outer=Polygon(mm['geometry']['boundary']);nodes=[tuple(q) for q in outer.exterior.coords[:-1]];start_indices=[]
for side,w in [('left',0),('right',W)]:start_indices.append((side,len(nodes)));nodes.append(tuple(xy(L/2,w)))
feet=mm['feet'];footbase=len(nodes);nodes.extend(tuple(f['center']) for f in feet);adj=[[] for q in nodes]
for i in range(len(nodes)):
 for j in range(i+1,len(nodes)):
  line=LineString([nodes[i],nodes[j]])
  if outer.buffer(1e-7).covers(line):adj[i].append((line.length,j));adj[j].append((line.length,i))
routes=[]
for side,start in start_indices:
 ds=[float('inf')]*len(nodes);prev=[None]*len(nodes);ds[start]=0;queue=[(0.,start)]
 while queue:
  cost,i=heapq.heappop(queue)
  if cost>ds[i]:continue
  for d,j in adj[i]:
   if cost+d<ds[j]:ds[j]=cost+d;prev[j]=i;heapq.heappush(queue,(ds[j],j))
 for fi in sorted(range(len(feet)),key=lambda i:ds[footbase+i])[:2]:
  j=footbase+fi;path=[]
  while j is not None:path.append(nodes[j]);j=prev[j]
  routes.append({'side':side,'existing_foot':feet[fi]['id'],'length_m':ds[footbase+fi],'xy':path[::-1],'connected':math.isfinite(ds[footbase+fi])})
# Gap area by actual upper layer; interval1m is a diagnostic split, no geometry exemption.
deep=[g for g in D['highest_gap_cells'] if g['gap_max']>1.0];layer_area={}
for g in D['highest_source_domains']:
 key=g['source']['source_object']+':'+str(g['source']['triangle_index']);layer_area[key]=layer_area.get(key,0)+g['area']
result={'scope':'independent raw3D half-space clipping; existing source extracted B23, no Blender reopened','original_triangle_count':total,'local_source_triangle_count_including_vertical':len(clipped),'local_vertical_triangle_count':vertical,'source_triangles':clipped,'source_patch_intersections':tests,'minimum_all_source_clearance_m':minimum,'violations':viol,'closest':closest,'joining_regions':joinsides,'local_profile_delta_vs_B26':[min(q['bottom_top_delta_range'][0] for q in delta),max(q['bottom_top_delta_range'][1] for q in delta)],'profile_delta_cells':delta,'protected_comparisons':protections,'local_boundary_foot_overlap':D['local_foot_overlaps'],'routes_to_existing_feet':routes,'free_span_cross_width_m':W,'long_side_connected_length_each':L,'main_hole_count_after':len(mm['geometry']['holes']),'highest_layer_areas':layer_area,'deep_gap_cell_area_sum':sum(g['area'] for g in deep),'deep_gap_cells':deep,'highest_layer_residue_retained':D['highest_overlay_missing_area'],'all_source_geometry_input':'B23/data/source_geometry.json (full vertices, including projected verticals)','seconds':time.monotonic()-tstart}
(R/'data/bridge_check_v3.json').write_text(json.dumps(result,indent=2));(R/'data/updated_proposal_v3.json').write_text(json.dumps(updated,indent=2));print(json.dumps({k:result[k] for k in ['original_triangle_count','local_source_triangle_count_including_vertical','local_vertical_triangle_count','source_patch_intersections','minimum_all_source_clearance_m','violations','local_profile_delta_vs_B26','free_span_cross_width_m','long_side_connected_length_each','main_hole_count_after','deep_gap_cell_area_sum','seconds']},indent=2))
