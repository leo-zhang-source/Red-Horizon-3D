"""Independent tests of actual evaluated mesh exported by the registered reopen reader."""
from pathlib import Path
import json,math,time
from collections import defaultdict,Counter,deque
import numpy as np
from shapely.geometry import Polygon,Point,LineString
from shapely.ops import unary_union
from shapely.strtree import STRtree
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists());load=lambda p:json.loads(p.read_text());P=load(R/'data/parameters.json');D=load(ROOT/P['proposal']);B=load(ROOT/P['bridge']);ACT=load(R/'data/actual_candidate_geometry.json');SRC=load(ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0135_shield_source_probe_v23/data/source_geometry.json');T=time.monotonic();EPS=1e-8

def plane(v):
 a,b,c=np.asarray(v);n=np.cross(b-a,c-a);return np.array([-n[0]/n[2],-n[1]/n[2],np.dot(n,a)/n[2]])
def height(e,p):return e[0]*p[0]+e[1]*p[1]+e[2]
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
def components(faces):
 byv=defaultdict(list)
 for i,f in enumerate(faces):
  for v in f:byv[v].append(i)
 left=set(range(len(faces)));out=[]
 while left:
  seed=left.pop();q=[seed];found=[seed]
  while q:
   i=q.pop()
   for v in faces[i]:
    for j in byv[v]:
     if j in left:left.remove(j);found.append(j);q.append(j)
  out.append(found)
 return out
def geompoints(g):
 if g.is_empty:return []
 if g.geom_type=='Polygon':return list(g.exterior.coords)
 if g.geom_type in ['Point','LineString','LinearRing']:return list(g.coords)
 return [p for c in getattr(g,'geoms',[]) for p in geompoints(c)]
def cut(tri,n,d):
 vals=np.asarray(tri)@n+d;pts=[]
 for i,p in enumerate(tri):
  j=(i+1)%3;q=tri[j];a,b=vals[i],vals[j]
  if abs(a)<=EPS:pts.append(p)
  if (a>EPS and b<-EPS) or (a<-EPS and b>EPS):pts.append(p+(q-p)*(a/(a-b)))
 return pts
def intersections(a,b):
 a=np.asarray(a);b=np.asarray(b);na=np.cross(a[1]-a[0],a[2]-a[0]);nb=np.cross(b[1]-b[0],b[2]-b[0]);na/=np.linalg.norm(na);nb/=np.linalg.norm(nb);da=-np.dot(na,a[0]);db=-np.dot(nb,b[0]);qa=b@na+da;qb=a@nb+db
 if min(qa)>EPS or max(qa)<-EPS or min(qb)>EPS or max(qb)<-EPS:return []
 direction=np.cross(na,nb);dn=np.linalg.norm(direction)
 if dn<1e-10:
  if max(abs(qa))>EPS:return []
  k=int(np.argmax(abs(na)));ix=[j for j in range(3) if j!=k];inter=Polygon(a[:,ix]).intersection(Polygon(b[:,ix]));out=[]
  for xy in geompoints(inter):
   p=np.zeros(3);p[ix]=xy;p[k]=-(da+sum(na[j]*p[j] for j in ix))/na[k];out.append(p)
  return out
 aa=cut(a,nb,db);bb=cut(b,na,da)
 if not aa or not bb:return []
 direction/=dn;origin=aa[0];ta=[np.dot(p-origin,direction) for p in aa];tb=[np.dot(p-origin,direction) for p in bb];lo=max(min(ta),min(tb));hi=min(max(ta),max(tb))
 if lo>hi+EPS:return []
 return [origin+direction*lo,origin+direction*hi]
def distance_shared(p,shared):
 if len(shared)==0:return math.inf
 if len(shared)==1:return np.linalg.norm(p-shared[0])
 if len(shared)==2:
  a,b=shared;u=b-a;t=np.clip(np.dot(p-a,u)/np.dot(u,u),0,1);return np.linalg.norm(p-(a+t*u))
 return math.inf # Duplicate triangles are not exempt.
raw=[]
for name,g in SRC.items():
 for i,t in enumerate(g['triangles']):raw.append({'name':name,'triangle':i,'polygon':t['polygon_index'],'v':[g['vertices'][j] for j in t['vertex_indices']]})
raw_polys=[Polygon([v[:2] for v in q['v']]) for q in raw];raw_tree=STRtree(raw_polys);source_array=[np.asarray(q['v']) for q in raw];results={};failures=[]
for name,M in ACT.items():
 vv=np.asarray(M['vertices']);faces=M['triangles'];attrs=M['face_attributes'];tris=[vv[f] for f in faces];polys=[Polygon(t[:,:2]) for t in tris];tree=STRtree(polys);comps=components(faces);expected=1 if name.endswith('root.1') else 3
 compinfo=[{'triangles':len(c),'part_codes':sorted(set(attrs[i][0] for i in c)),'volume':sum(np.dot(tris[i][0],np.cross(tris[i][1],tris[i][2]))/6 for i in c)} for c in comps]
 if len(comps)!=expected or any(len(c['part_codes'])!=1 or c['volume']<=0 for c in compinfo):failures.append([name,'components',compinfo])
 selftests=0;selfhits=[]
 for i,t in enumerate(tris):
  for j in tree.query(polys[i]):
   j=int(j)
   if j<=i:continue
   u=tris[j]
   if np.any(np.max(t,axis=0)<np.min(u,axis=0)-EPS) or np.any(np.max(u,axis=0)<np.min(t,axis=0)-EPS):continue
   selftests+=1;inter=intersections(t,u)
   if not inter:continue
   shared=[vv[k] for k in set(faces[i])&set(faces[j])]
   if any(distance_shared(p,shared)>1e-7 for p in inter):selfhits.append({'a':i,'b':j,'shared_vertex_count':len(shared),'intersection':[p.tolist() for p in inter]})
 if selfhits:failures.append([name,'self_intersections',len(selfhits)])
 source_tests=0;sourcehits=[];minclear=math.inf;thickness_range=[math.inf,-math.inf];thickness_checks=0;footstats=defaultdict(lambda:{'faces':0,'min_gap':math.inf,'max_gap':-math.inf,'missing_area':0.,'wrong_highest':[]});plate_results=[]
 for i,t in enumerate(tris):
  pc,fc,role,br=attrs[i];poly=polys[i]
  if role in [1,3]:
   e=plane(t);cover=[];gaps=[];source_ids=[]
   for topj in tree.query(poly):
    topj=int(topj)
    if attrs[topj][0]!=pc or attrs[topj][2]!=0:continue
    inter=poly.intersection(polys[topj])
    if inter.is_empty:continue
    te=plane(tris[topj]);expected_thickness=3.245 if role==3 else 3.0
    for pt in geompoints(inter):
     thick=height(te,pt)-height(e,pt);thickness_checks+=1;thickness_range=[min(thickness_range[0],thick),max(thickness_range[1],thick)]
     if abs(thick-expected_thickness)>P['position_tolerance_m']:failures.append([name,'vertical_thickness',i,topj,thick,expected_thickness])
   for j in raw_tree.query(poly):
    j=int(j);inter=clip3(raw[j]['v'],t[:,:2].tolist())
    if not inter:continue
    source_tests+=1;values=[height(e,p)-p[2] for p in inter];m=min(values);minclear=min(minclear,m)
    if m<-EPS:sourcehits.append({'face':i,'source':raw[j]['name'],'source_triangle':raw[j]['triangle'],'minimum_clearance':m})
    if raw_polys[j].area>0:cover.append(poly.intersection(raw_polys[j]))
    if role==3:
     expected_source=D['plates'][name]['parts'][pc-1]['feet'][fc-1]['plane'];higher=max(pt[2]-height(expected_source,pt) for pt in inter)
     if higher>EPS:footstats[str(pc)+':'+str(fc)]['wrong_highest'].append({'face':i,'source':raw[j]['name'],'triangle':raw[j]['triangle'],'above_claimed':higher});failures.append([name,'foot_wrong_highest_source',i,j,higher])
   missing=poly.difference(unary_union(cover)).area
   if missing>1e-8:failures.append([name,'source_coverage',i,missing])
   if role==3:
    foot=D['plates'][name]['parts'][pc-1]['feet'][fc-1];expected_plane=foot['plane'];values=[height(e,p[:2])-height(expected_plane,p[:2]) for p in t];key=str(pc)+':'+str(fc);fs=footstats[key];fs['faces']+=1;fs['min_gap']=min(fs['min_gap'],min(values));fs['max_gap']=max(fs['max_gap'],max(values));fs['missing_area']+=missing
    if min(values)<-EPS or max(abs(v) for v in values)>.02:failures.append([name,'foot_gap',key,values])
  else:
   # Full real side/top triangle intersections with the unchanged complete original source.
   for j in raw_tree.query(poly):
    j=int(j);u=source_array[j]
    if np.any(np.max(t,axis=0)<np.min(u,axis=0)-EPS) or np.any(np.max(u,axis=0)<np.min(t,axis=0)-EPS):continue
    source_tests+=1;hit=intersections(t,u)
    if hit:sourcehits.append({'face':i,'source':raw[j]['name'],'source_triangle':raw[j]['triangle'],'intersection':[p.tolist() for p in hit]})
 if sourcehits:failures.append([name,'source_intersection_or_penetration',len(sourcehits)])
 for pc,part in enumerate(D['plates'][name]['parts'],1):
  topids=[i for i,a in enumerate(attrs) if a[0]==pc and a[2]==0];topunion=unary_union([polys[i] for i in topids]);orig=Polygon(part['geometry']['boundary'],part['geometry']['holes']);hd=topunion.boundary.hausdorff_distance(orig.boundary);footareas=[]
  if hd>P['position_tolerance_m']:failures.append([name,part['id'],'contour_distance',hd])
  for fc,f in enumerate(part['feet'],1):
   ids=[i for i,a in enumerate(attrs) if a[0]==pc and a[1]==fc and a[2]==3];g=unary_union([polys[i] for i in ids]);ref=Polygon(f['polygon_xy']);dist=g.boundary.hausdorff_distance(ref.boundary)
   if dist>P['position_tolerance_m']:failures.append([name,f['id'],'foot_contour_distance',dist])
   footareas.append({'id':f['id'],'actual_area':g.area,'area_difference':g.area-ref.area,'contour_distance_m':dist})
  refsurfs=[];local=Polygon(B['local_boundary']) if part['id']=='B26.inner.1' else None
  for q in part['source_pieces']:
   g=Polygon(q['polygon']['boundary'],q['polygon']['holes']);g=g.difference(local) if local is not None else g;refsurfs.append((g,[q['plane'][0],q['plane'][1],q['plane'][2]+3.25]))
  if local is not None:
   for q in B['surfaces']:
    e=plane(q['bottom_vertices']);e[2]+=3;refsurfs.append((Polygon([v[:2] for v in q['bottom_vertices']]),e))
  st=STRtree([g for g,e in refsurfs]);dev=0.;devtests=0;normal=[]
  for i in topids:
   t=tris[i];e=plane(t);nn=np.cross(t[1]-t[0],t[2]-t[0]);normal.append(3*abs(nn[2])/np.linalg.norm(nn))
   for j in st.query(polys[i]):
    j=int(j);g,ref=refsurfs[j];inter=polys[i].intersection(g)
    if inter.is_empty:continue
    for p in geompoints(inter):dev=max(dev,abs(height(e,p)-height(ref,p)));devtests+=1
  if dev>P['position_tolerance_m']:failures.append([name,part['id'],'full_surface_deviation',dev])
  plate_results.append({'part':part['id'],'projected_area':topunion.area,'area_difference':topunion.area-orig.area,'boundary_hausdorff_m':hd,'internal_holes':sum(len(g.interiors) for g in ([topunion] if topunion.geom_type=='Polygon' else topunion.geoms)),'surface_reference_extrema_checks':devtests,'max_top_height_deviation_m':dev,'normal_thickness_from_actual_top_normals':[min(normal),max(normal)],'feet':footareas})
 results[name]={'vertical_thickness_range':thickness_range,'vertical_thickness_extrema_checks':thickness_checks,'components':compinfo,'self_triangle_candidates':selftests,'self_intersections':selfhits,'source_tests':source_tests,'source_penetrations_or_intersections':sourcehits,'minimum_all_layer_lower_clearance_m':minclear,'feet':dict(footstats),'parts':plate_results}
out={'passed':not failures,'failures':failures,'results':results,'source_triangles_total':len(raw),'arithmetic_intersection_epsilon_m':EPS,'shared_contact_exemption_m':1e-7,'self_intersection_method':'Actual triangle AABB candidates, coplanar projected polygon intersections and noncoplanar plane cut interval overlap. Exempt only intersection points lying on exact shared vertex or shared edge; no blanket shared-vertex exemption.','limitations':['Scene-neighbor/weapon/exhaust scope checked separately; no structural certification from topology.'],'seconds':time.monotonic()-T};(R/'data/actual_geometry_check.json').write_text(json.dumps(out,indent=2));print(json.dumps({'passed':out['passed'],'failures':failures,'seconds':out['seconds']},indent=2));assert out['passed'],'Actual evaluated geometry check failed'
