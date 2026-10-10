"""Bound numeric mesh compiler; executed only within the registered P11 build command."""
from pathlib import Path
import json,math,time
from collections import defaultdict,Counter
import numpy as np
import shapely
from shapely.geometry import Polygon,LineString,Point
from shapely.ops import unary_union,polygonize
from shapely.strtree import STRtree
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists());P=json.loads((ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0354_shield_final_correction_v30/data/parameters.json').read_text());D=json.loads((ROOT/P['proposal']).read_text());B=json.loads((ROOT/P['bridge']).read_text());G=P['xy_grid_m'];T=time.monotonic()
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
# Instrumentation only: fixed inputs, one execution marker, and evidence output.
import hashlib,sys,platform
from shapely.geometry import mapping
EXPECTED_XY=(572.4270629882812,-155.94488525390625)
EXPECTED_SPREAD=.07573994237563397
def file_sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for chunk in iter(lambda:f.read(1048576),b''):h.update(chunk)
 return h.hexdigest()
INPUTS=json.loads((R/'data/inputs.json').read_text())
for item in INPUTS:assert file_sha(ROOT/item['path'])==item['sha256'],item['path']
with (R/'data/execution_started.json').open('x') as marker:
 json.dump({'diagnostic_execution_budget':1,'model_budget':0,'argv':sys.argv,'status':'started','script_sha256':file_sha(Path(__file__))},marker,indent=2)
def describe(g):
 # Evidence representation only. Do not change or filter the mathematical inputs.
 if g is None:return {'representation_status':'missing_none','geometry':None,'reason':'pre_union boundary is None; no exact spatial ancestry can be inferred from this entry'}
 try:
  if g.is_empty:return {'representation_status':'empty','geometry':mapping(g),'wkb_sha256':hashlib.sha256(g.wkb).hexdigest(),'area':g.area,'length':g.length,'bounds':[],'valid':g.is_valid}
  return {'representation_status':'represented','geometry':mapping(g),'wkb_sha256':hashlib.sha256(g.wkb).hexdigest(),'area':g.area,'length':g.length,'bounds':list(g.bounds),'valid':g.is_valid}
 except (AttributeError,TypeError,ValueError,NotImplementedError) as error:
  return {'representation_status':'unsupported','geometry':None,'python_type':type(g).__name__,'error_type':type(error).__name__,'error':str(error),'reason':'Evidence serializer cannot represent this item; no spatial ancestry is claimed'}
def membership(q,xy):
 p=Point(xy);g=q['g'];return {'covers':g.covers(p),'distance_m':g.distance(p),'plane_bottom_z':field(q['plane'],xy)}
def write_failed_trace(part,orig,domain,sources,feet,line_metadata,network,cells,patches,node,indices,zz,spread):
 world=[node[0]*G,node[1]*G];inc=[q for q in patches if node in q['ring']];records=[]
 raw=json.loads((ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0135_shield_source_probe_v23/data/source_geometry.json').read_text())
 def source_record(i,representative):
  q=sources[i];s=q['source'];mesh=raw[s['source_object']];tri=mesh['triangles'][s['triangle_index']];v=[mesh['vertices'][j] for j in tri['vertex_indices']];g=Polygon([p[:2] for p in v]);return {'index':i,'source':s,'bottom_plane':q['plane'],'approved_domain':describe(q['g']),'representative':membership(q,representative),'failed_node':membership(q,world),'raw_triangle_vertices':v,'raw_domain_representative':{'covers':g.covers(Point(representative)),'distance_m':g.distance(Point(representative))},'raw_domain_node':{'covers':g.covers(Point(world)),'distance_m':g.distance(Point(world))}}
 def edge_record(a,b):
  aa=[a[0]*G,a[1]*G];bb=[b[0]*G,b[1]*G];edge=LineString([aa,bb]);origins=[]
  for li,m in enumerate(line_metadata):
   line=m['pre_union'];line_description=describe(line)
   if line_description['representation_status']!='represented':
    row={k:v for k,v in m.items() if k not in ['original','pre_union','unrounded_extended_line']}
    row.update(line_index=li,pre_union=line_description,exact_overlap_length=None,edge_length_not_within_1_5_grid_buffer=None,min_distance=None,original=describe(m['original']) if 'original' in m else m.get('original_edge'),provenance_status='unmatched_missing_empty_or_unsupported_metadata',limitation='Entry preserved in original lines/network; serializer skips spatial comparison only. Inclusion here does not establish ancestry of this edge.')
    if 'unrounded_extended_line' in m:row['unrounded_extended_line']=describe(m['unrounded_extended_line'])
    origins.append(row)
    continue
   distance=edge.distance(line)
   if distance>G*2:continue
   residual=edge.difference(line.buffer(G*1.5)).length
   exact=edge.intersection(line).length
   if exact==0 and residual>edge.length*.999:continue
   row={k:v for k,v in m.items() if k not in ['original','pre_union','unrounded_extended_line']};row.update(line_index=li,pre_union=describe(line),exact_overlap_length=exact,edge_length_not_within_1_5_grid_buffer=residual,min_distance=distance,original=describe(m['original']) if 'original' in m else m.get('original_edge'))
   if 'unrounded_extended_line' in m:row['unrounded_extended_line']=describe(m['unrounded_extended_line'])
   origins.append(row)
  return {'world_endpoints':[aa,bb],'length_m':edge.length,'network_exact_overlap_length':edge.intersection(network).length,'provenance_candidates':origins,'provenance_note':'exact_overlap is observed; 1.5grid proximity is candidate provenance, not proof of unique ancestry'}
 for patch in inc:
  ring=patch['ring'];where=[i for i,p in enumerate(ring) if p==node];edges=[]
  for j in where:edges.extend([edge_record(ring[j-1],ring[j]),edge_record(ring[j],ring[(j+1)%len(ring)])])
  cp=patch['trace_representative'];si=patch['source_index'];rows=[source_record(int(i),cp) for i in sorted(set(indices)|set(patch['trace_tree_hits'])|set(patch['trace_covers'])|{si})];g=patch['poly'];chosen=sources[si]['g'];rawring=patch['trace_raw_ring'];records.append({'cell_id':patch['trace_id'],'polygon':describe(g),'raw_integer_ring':rawring,'dense_integer_ring':ring,'dense_world_ring':[[x*G,y*G] for x,y in ring],'representative_xy':cp,'representative_inside_cell':g.covers(Point(cp)),'selection_branch':patch['trace_branch'],'tree_hits':patch['trace_tree_hits'],'cover_indices':patch['trace_covers'],'selected_source_index':int(si),'foot_code':patch['foot_code'],'source_memberships':rows,'cell_area_outside_chosen_approved_domain':g.difference(chosen).area,'cell_area_outside_approved_root':g.difference(orig).area,'cell_area_outside_snapped_root':g.difference(domain).area,'incident_edges':edges})
 result={'status':'expected_failed_assertion_reproduced_and_stopped' if tuple(world)==EXPECTED_XY and abs(spread-EXPECTED_SPREAD)<1e-12 else 'unexpected_failure_stopped','part_id':part['id'],'world_xy':world,'integer_xy':node,'spread_m':spread,'unchanged_threshold_m':P['position_tolerance_m'],'incident_source_indices_with_duplicates':[int(i) for i in indices],'incident_source_indices_unique':[int(i) for i in sorted(set(indices))],'incident_heights':{str(i):field(sources[i]['plane'],world) for i in sorted(set(indices))},'incident_cells':records,'root_domain':describe(orig),'snapped_root_domain':describe(domain),'failed_node_root_membership':{'original_covers':orig.covers(Point(world)),'original_distance':orig.distance(Point(world)),'snapped_covers':domain.covers(Point(world)),'snapped_distance':domain.distance(Point(world))},'unrepresented_line_metadata':[dict({k:v for k,v in m.items() if k not in ['original','pre_union','unrounded_extended_line']},line_index=i,pre_union=describe(m['pre_union']),original=describe(m['original']) if 'original' in m else m.get('original_edge')) for i,m in enumerate(line_metadata) if describe(m['pre_union'])['representation_status']!='represented'],'provenance_limitation':'Missing/empty/unsupported pre_union entries remain unchanged in the mathematical network. Their IDs and available original metadata are recorded, but exact edge ancestry is not inferred from absence or proximity.','cell_count':len(cells),'source_count':len(sources),'grid_m':G,'B27_bridge_distance_m':Point(world).distance(Polygon(B['local_boundary'])),'environment':{'python':sys.version,'executable':sys.executable,'shapely':shapely.__version__,'geos':shapely.geos_version_string,'platform':platform.platform()},'model_created':False,'compiler_advanced_past_assertion':False,'alternative_algorithm_executed':False,'input_hash_mismatches_after':[q['path'] for q in INPUTS if file_sha(ROOT/q['path'])!=q['sha256']]}
 (R/'data/incident_trace.json').write_text(json.dumps(result,indent=2));print(json.dumps({'status':result['status'],'cell_ids':[q['cell_id'] for q in records],'branches':[q['selection_branch'] for q in records],'source_indices':result['incident_source_indices_unique'],'spread_m':spread,'input_hash_mismatches':result['input_hash_mismatches_after']},indent=2))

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
  lines=[domain.boundary];line_metadata=[{'kind':'approved_root_outer','original':orig,'pre_union':domain.boundary}]
  for source_idx,q in enumerate(sources):
   h=sp(q['g']).intersection(domain)
   if not h.is_empty:
    lines.append(h.boundary);line_metadata.append({'kind':'source_piece_boundary','source_index':source_idx,'source':q['source'],'original':q['g'],'pre_union':h.boundary})
  # Extend each foot edge across the plate. This makes every foot cell hole-free,
  # avoids a boolean union of overlapping solids, and creates a common top/bottom graph.
  xmin,ymin,xmax,ymax=domain.bounds;extent=4*math.hypot(xmax-xmin,ymax-ymin)
  for foot_index,f in enumerate(feet):
   cc=list(f.exterior.coords)
   for a,b in zip(cc,cc[1:]):
    dx,dy=b[0]-a[0],b[1]-a[1];l=math.hypot(dx,dy);dx*=extent/l;dy*=extent/l
    line=sp(LineString([(a[0]-dx,a[1]-dy),(b[0]+dx,b[1]+dy)]).intersection(domain))
    if not line.is_empty:
     lines.append(line);line_metadata.append({'kind':'extended_foot_edge','foot_index':foot_index,'original_edge':[a,b],'unrounded_extended_line':LineString([(a[0]-dx,a[1]-dy),(b[0]+dx,b[1]+dy)]).intersection(domain),'pre_union':line})
  network=shapely.union_all(lines,grid_size=G);cells=[p for p in polygonize(network) if domain.covers(p.representative_point())];assert cells
  # No arbitrary missing/sliver area deletion: every polygonized cell is represented.
  missing=domain.difference(unary_union(cells)).area;assert missing<1e-8,missing
  rawpoints=set()
  for cell in cells:
   assert not cell.interiors,'Unexpected hole in arrangement'
   rawpoints.update((int(round(x/G)),int(round(y/G))) for x,y in list(cell.exterior.coords)[:-1])
  ptslist=list(rawpoints);point_tree=STRtree([Point(x*G,y*G) for x,y in ptslist]);patches=[];nodes=defaultdict(list);outside_by_cell=0.
  for cell_index,cell in enumerate(cells):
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
   patches.append({'ring':dense,'triangles':tris,'source_index':si,'foot_code':fc,'bridge':ref['bridge'],'poly':cell,'trace_id':'root.cell.%04d'%cell_index,'trace_representative':[cp.x,cp.y],'trace_tree_hits':[int(i) for i in hits],'trace_covers':[int(i) for i in covers],'trace_branch':'covers_max_height' if covers else 'nearest','trace_raw_ring':ring})
  nodez={};maxheightspread=0.;maxfloat=0.
  for xy,indices in nodes.items():
   world=(xy[0]*G,xy[1]*G);zz=[field(sources[i]['plane'],world) for i in set(indices)];spread=max(zz)-min(zz);maxheightspread=max(maxheightspread,spread)
   try:
    assert spread<=P['position_tolerance_m'],(part['id'],'height interface',world,spread)
   except AssertionError:
    write_failed_trace(part,orig,domain,sources,feet,line_metadata,network,cells,patches,xy,indices,zz,spread)
    expected=(part['id']=='B26.root.1' and world==EXPECTED_XY and abs(spread-EXPECTED_SPREAD)<1e-12)
    if not expected:raise
    print('Recorded the expected original assertion and stopped. Earlier numeric nodes were evaluated; no production mesh, Blender or replacement algorithm executed.')
    raise SystemExit(0)
   value=float(np.float32((min(zz)+max(zz))*.5));nodez[xy]=value;maxfloat=max(maxfloat,max(abs(value-z) for z in zz));assert maxfloat<=P['position_tolerance_m']
  raise RuntimeError('Known failed root event was not reproduced; stop without advancing to any other part')
