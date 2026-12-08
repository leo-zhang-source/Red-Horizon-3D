"""Bounded data-only shared-boundary feasibility, no candidate/Blender."""
import sys,json,time,struct
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).parent))
from envelope_partition_exact import *
RUN=Path(__file__).resolve().parent.parent;T=time.monotonic();p=json.loads((RUN/'data/parameters.json').read_text());raw=json.loads((RUN/'data/reference_target.json').read_text())['raw_vertices'];source=json.loads((RUN/'data/source_shell_geometry.json').read_text())
report={'model_created':False}
try:
 cells,metrics=partition(source,profile_rows(raw,p['profile_u']),T+45)
 points=sorted({tuple(v[:2]) for c in cells for v in c['polygon']});fp={q:tuple(float(x) for x in q) for q in points};edges={};heights={};added=0;collapsed=[]
 for ci,c in enumerate(cells):
  poly=c['polygon'];xy=[tuple(v[:2]) for v in poly]
  for a,b in zip(xy,xy[1:]+xy[:1]):
   if a==b:continue
   lo=[min(a[k],b[k]) for k in (0,1)];hi=[max(a[k],b[k]) for k in (0,1)]
   flo=list(map(float,lo));fhi=list(map(float,hi));axis=0 if a[0]!=b[0] else 1
   line=[q for q in points if all(flo[k]<=fp[q][k]<=fhi[k] for k in (0,1)) and all(lo[k]<=q[k]<=hi[k] for k in (0,1)) and cross(a,b,q)==0]
   line.sort(key=lambda q:(q[axis]-a[axis])/(b[axis]-a[axis]));added+=len(line)-2
   for q in line:heights.setdefault(q,[]).append(plane(c['owner']['vertices'],q))
   for q,r in zip(line,line[1:]):
    edge=tuple(sorted((q,r)));edges.setdefault(edge,[]).append(ci)
    f32=lambda z:struct.unpack('f',struct.pack('f',float(z)))[0]
    if tuple(map(f32,q))==tuple(map(f32,r)):collapsed.append({'cell':ci,'length_xy':float(((q[0]-r[0])**2+(q[1]-r[1])**2)**.5)})
  assert time.monotonic()<T+50,'Bounded shared-boundary diagnostic reached 50s'
 spreads=[float(max(z)-min(z)) for z in heights.values()]
 report.update(status='shared_boundaries_diagnosed_not_mesh_pass',metrics=metrics,points=len(points),edges=len(edges),edge_incidence={str(n):sum(len(v)==n for v in edges.values()) for n in sorted(set(map(len,edges.values())))},inserted_nodes=added,max_shared_height_spread=max(spreads),float32_collapsed_projected_edges=len(collapsed),collapsed_examples=collapsed[:10],remaining='No closed mesh, upper anchors, visual, reopen, or complete contact validation has run')
except Exception as e:report.update(status='shared_boundary_diagnostic_incomplete',error=repr(e))
report['seconds']=time.monotonic()-T;out=RUN/'data/shared_edges_preparation.json';assert not out.exists();out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps(report))
