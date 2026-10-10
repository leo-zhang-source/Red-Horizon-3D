"""Bound numeric mesh compiler; executed only within the registered P11 build command."""
from pathlib import Path
import json,math,time
from collections import defaultdict,Counter
import numpy as np
import shapely
from shapely.geometry import Polygon,LineString,Point
from shapely.ops import unary_union,polygonize
from shapely.strtree import STRtree
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists());P=json.loads((R/'data/parameters.json').read_text());D=json.loads((ROOT/P['proposal']).read_text());B=json.loads((ROOT/P['bridge']).read_text());G=P['xy_grid_m'];T=time.monotonic()
def polys(g):
 if g.is_empty:return []
 if g.geom_type=='Polygon':return [g]
 return [p for c in getattr(g,'geoms',[]) for p in polys(c)]
def sp(g):return shapely.set_precision(g,G)
def field(e,xy):return e[0]*xy[0]+e[1]*xy[1]+e[2]
def rings(g):return [g.exterior]+list(g.interiors)
def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def earclip(vs):
 # Integer lattice arithmetic keeps near-collinear orientation decisions exact.
 ids=list(range(len(vs)));area=sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(vs,vs[1:]+vs[:1]));assert area!=0
 if area<0:ids.reverse()
 out=[]
 while len(ids)>3:
  found=False
  for ii,b in enumerate(ids):
   a=ids[ii-1];c=ids[(ii+1)%len(ids)];aa,bb,cc=vs[a],vs[b],vs[c]
   if cross(aa,bb,cc)<=0:continue
   blocked=False
   for j in ids:
    if j in [a,b,c]:continue
    pp=vs[j]
    if cross(aa,bb,pp)>=0 and cross(bb,cc,pp)>=0 and cross(cc,aa,pp)>=0:blocked=True;break
   if blocked:continue
   out.append((a,b,c));ids.pop(ii);found=True;break
  if not found:raise RuntimeError('Ear clipping cannot preserve all graph vertices')
 assert cross(vs[ids[0]],vs[ids[1]],vs[ids[2]])>0
 out.append(tuple(ids));return out
allout={};summaries=[]
for target,group in D['plates'].items():
 verts=[];faces=[];attrs=[];vlookup={};part_summaries=[]
 def vi(key,xyz):
  if key not in vlookup:vlookup[key]=len(verts);verts.append([float(np.float32(v)) for v in xyz])
  return vlookup[key]
 def face(ids,pc,fc,role,bridge):
  assert len(set(ids))==len(ids);faces.append(ids);attrs.append([pc,fc,role,bridge])
 for pc,part in enumerate(group['parts'],1):
  orig=Polygon(part['geometry']['boundary'],part['geometry']['holes']);domain=sp(orig);sources=[];local=Polygon(B['local_boundary']) if part['id']=='B26.inner.1' else None
  for q in part['source_pieces']:
   g=Polygon(q['polygon']['boundary'],q['polygon']['holes']);g=g.difference(local) if local is not None else g
   for poly in polys(g):sources.append({'g':poly,'plane':[q['plane'][0],q['plane'][1],q['plane'][2]+.25],'bridge':0,'source':q['source']})
  if local is not None:
   for q in B['surfaces']:
    vv=q['bottom_vertices'];a,b,c=np.array(vv);n=np.cross(b-a,c-a);e=[-n[0]/n[2],-n[1]/n[2],float(np.dot(n,a)/n[2])];sources.append({'g':Polygon([v[:2] for v in vv]),'plane':e,'bridge':1,'source':q['id']})
  sgeoms=[q['g'] for q in sources];stree=STRtree(sgeoms);feet=[Polygon(f['polygon_xy']) for f in part['feet']];foot_union=unary_union(feet)
  lines=[domain.boundary]
  for q in sources:
   h=sp(q['g']).intersection(domain)
   if not h.is_empty:lines.append(h.boundary)
  # Extend each foot edge across the plate. This makes every foot cell hole-free,
  # avoids a boolean union of overlapping solids, and creates a common top/bottom graph.
  xmin,ymin,xmax,ymax=domain.bounds;extent=4*math.hypot(xmax-xmin,ymax-ymin)
  for f in feet:
   cc=list(f.exterior.coords)
   for a,b in zip(cc,cc[1:]):
    dx,dy=b[0]-a[0],b[1]-a[1];l=math.hypot(dx,dy);dx*=extent/l;dy*=extent/l
    line=sp(LineString([(a[0]-dx,a[1]-dy),(b[0]+dx,b[1]+dy)]).intersection(domain))
    if not line.is_empty:lines.append(line)
  network=shapely.union_all(lines,grid_size=G);cells=[p for p in polygonize(network) if domain.covers(p.representative_point())];assert cells
  # No arbitrary missing/sliver area deletion: every polygonized cell is represented.
  missing=domain.difference(unary_union(cells)).area;assert missing<1e-8,missing
  rawpoints=set()
  for cell in cells:
   assert not cell.interiors,'Unexpected hole in arrangement'
   rawpoints.update((int(round(x/G)),int(round(y/G))) for x,y in list(cell.exterior.coords)[:-1])
  ptslist=list(rawpoints);point_tree=STRtree([Point(x*G,y*G) for x,y in ptslist]);patches=[];nodes=defaultdict(list);outside_by_cell=0.
  for cell in cells:
   cp=cell.representative_point();hits=list(stree.query(cp));covers=[i for i in hits if sgeoms[i].covers(cp)];si=max(covers,key=lambda i:field(sources[i]['plane'],(cp.x,cp.y))) if covers else int(stree.nearest(cp));ref=sources[si]
   if not covers:outside_by_cell+=cell.area
   # Reinsert all graph vertices on each edge so cell triangulations share split edges.
   ring=[(int(round(x/G)),int(round(y/G))) for x,y in list(cell.exterior.coords)[:-1]];dense=[]
   for a,b in zip(ring,ring[1:]+ring[:1]):
    seg=LineString([(a[0]*G,a[1]*G),(b[0]*G,b[1]*G)]);mid=[]
    for k in point_tree.query(seg):
     q=ptslist[int(k)]
     if cross(a,b,q)==0 and min(a[0],b[0])<=q[0]<=max(a[0],b[0]) and min(a[1],b[1])<=q[1]<=max(a[1],b[1]):mid.append(q)
    mid.sort(key=lambda q:(q[0]-a[0])*(b[0]-a[0])+(q[1]-a[1])*(b[1]-a[1]));dense.extend(mid[:-1])
   assert len(dense)>=3
   fc=next((j+1 for j,f in enumerate(feet) if sp(f).covers(cp)),0)
   # The arrangement classification may differ at rounded boundaries only.
   tris=earclip(dense)
   for q in dense:nodes[q].append(si)
   patches.append({'ring':dense,'triangles':tris,'source_index':si,'foot_code':fc,'bridge':ref['bridge'],'poly':cell})
  # Single shared world-space height per graph vertex, within frozen interface tolerance.
  nodez={};maxheightspread=0.;maxfloat=0.
  for xy,indices in nodes.items():
   world=(xy[0]*G,xy[1]*G);zz=[field(sources[i]['plane'],world) for i in set(indices)];spread=max(zz)-min(zz);maxheightspread=max(maxheightspread,spread);assert spread<=P['position_tolerance_m'],(part['id'],'height interface',world,spread)
   value=float(np.float32((min(zz)+max(zz))*.5));nodez[xy]=value;maxfloat=max(maxfloat,max(abs(value-z) for z in zz));assert maxfloat<=P['position_tolerance_m']
  edgeuses=defaultdict(list);zdeviation=0.;minarea=1e99
  for patch in patches:
   ring=patch['ring'];si=patch['source_index'];fc=patch['foot_code'];bridgeflag=patch['bridge']
   for tt in patch['triangles']:
    points=[ring[i] for i in tt];top=[];bottom=[]
    for xy in points:
     wx,wy=xy[0]*G,xy[1]*G;top.append(vi((pc,xy,'top'),[wx,wy,nodez[xy]+3]));bz=field(part['feet'][fc-1]['plane'],(wx,wy))+.005 if fc else nodez[xy];bottom.append(vi((pc,xy,'bottom',fc),[wx,wy,bz]));zdeviation=max(zdeviation,abs(nodez[xy]-field(sources[si]['plane'],(wx,wy))))
    face(top,pc,0,0,bridgeflag);face(bottom[::-1],pc,fc,3 if fc else 1,bridgeflag)
    for a,b in zip(points,points[1:]+points[:1]):edgeuses[tuple(sorted((a,b)))].append((a,b,fc,bridgeflag))
  def tid(xy):return vlookup[(pc,xy,'top')]
  def bid(xy,fc):return vlookup[(pc,xy,'bottom',fc)]
  def quad(a,b,c,d,fc,role):face([a,b,c],pc,fc,role,0);face([a,c,d],pc,fc,role,0)
  for key,uses in edgeuses.items():
   assert len(uses)<=2,(part['id'],'edge degree',key,len(uses))
   if len(uses)==1:
    a,b,fc,br=uses[0];quad(tid(b),tid(a),bid(a,fc),bid(b,fc),fc,2)
   elif uses[0][2]!=uses[1][2]:
    assert 0 in [uses[0][2],uses[1][2]],'Two feet directly adjacent'
    # choose edge along CCW foot interior, then wall outward from that foot.
    a,b,fc,br=next(u for u in uses if u[2]);quad(bid(b,0),bid(a,0),bid(a,fc),bid(b,fc),fc,4)
  xydev=domain.boundary.hausdorff_distance(orig.boundary);assert xydev<=P['position_tolerance_m'];assert zdeviation<=P['position_tolerance_m']
  part_summaries.append({'part':part['id'],'cells':len(cells),'nodes':len(nodes),'original_area':orig.area,'quantized_area':domain.area,'area_difference':domain.area-orig.area,'xy_contour_hausdorff_m':xydev,'max_incident_height_spread_m':maxheightspread,'max_body_bottom_z_representation_error_m':zdeviation,'numeric_source_overlay_cells_without_center_cover_area':outside_by_cell,'graph_missing_area':missing})
 # Actual float32 generated triangles, closed graph and orientation check before saving.
 incidence=defaultdict(list);degenerate=[]
 for fi,f in enumerate(faces):
  a,b,c=np.asarray([verts[i] for i in f]);area=float(np.linalg.norm(np.cross(b-a,c-a))*.5)
  if area==0:degenerate.append(fi)
  for a,b in zip(f,f[1:]+f[:1]):incidence[tuple(sorted((a,b)))].append((a,b,fi))
 assert not degenerate,degenerate[:20]
 wrong=[k for k,v in incidence.items() if len(v)!=2 or v[0][:2]!=v[1][:2][::-1]];assert not wrong,('unclosed/inconsistent',len(wrong),wrong[:10])
 allout[target]={'vertices':verts,'triangles':faces,'face_attributes':attrs,'parts':part_summaries};summaries.append({'object':target,'vertices':len(verts),'triangles':len(faces),'parts':part_summaries})
(R/'data/compiled_mesh.json').write_text(json.dumps(allout));(R/'data/compiler_report.json').write_text(json.dumps({'status':'compiled in registered model attempt; actual Blender reopen pending','summary':summaries,'elapsed_seconds':time.monotonic()-T,'xy_grid_m':G,'environment':{'python':__import__('sys').version,'shapely':shapely.__version__}},indent=2));print(json.dumps(summaries,indent=2))
