from strict_json_schema import encode_json
"""Conservative complete-motion bounding volume distance to actual entry/path geometry."""
from actual_adapter import *
import numpy as np,re
# Record all semantic entry/access/path candidates, not a hand-selected convenient aperture.
pattern=re.compile(r'entry|entrance|airlock|access|approach|stair|corridor|door|hatch|ramp',re.I)
external={n:d for n,d in F['current'].items() if n not in owned and d['type']=='MESH'};external.update({n:d for n,d in F['restored'].items() if d['type']=='MESH'});entries={n:d for n,d in external.items() if pattern.search(n)};assert entries,'No entry/path identity found'
G=proposed(F);part_envelopes={}
for n,t in G.items():
 pts=[];v=np.asarray(t).reshape(-1,3);pitch=n in pitch_ids;fixed=F['current'][n]['parent']=='B14.laser.platform'
 if fixed:lo=v.min(axis=0);hi=v.max(axis=0)
 else:
  rp=float(np.linalg.norm(v-np.array(P['roots']['pitch']),axis=1).max()) if pitch else 0;ry=rp+37 if pitch else float(np.linalg.norm(v[:,:2]-[0,-789],axis=1).max());err=ry*math.radians(5)**2/8+rp*math.radians(2.5 if pitch else 0)**2/8+.0001
  for ya in range(-25,26,5):
   for pa in ([i*2.5 for i in range(9)] if pitch else [0]):pts.extend(np.asarray(transform(t,ya,pa,pitch)).reshape(-1,3))
  pts=np.asarray(pts);lo=pts.min(axis=0)-err;hi=pts.max(axis=0)+err
 part_envelopes[n]=(lo,hi)
rows=[];unresolved=[]
for name,d in entries.items():
 v=np.asarray(d['vertices']);lo,hi=v.min(axis=0),v.max(axis=0);min_gap=float('inf');closest=None
 for n,(a,b) in part_envelopes.items():
  separation=np.maximum(np.maximum(a-hi,lo-b),0);gap=float(np.linalg.norm(separation))
  if gap<min_gap:min_gap=gap;closest=n
 r={'entry_path_object':name,'actual_bounds':[lo.tolist(),hi.tolist()],'continuous_bbox_distance_lower_bound_m':min_gap,'closest_gun_part':closest};rows.append(r)
 if min_gap<=0:unresolved.append(r)
out={'method':'all22owned mesh whole-motion conservative envelopes vs actual entry/access/door/airlock/stair/path object AABBs. Positive box distance is a lower bound on actual surface/volume distance, includes full interval interpolation error.','matched_actual_objects':len(entries),'rows':rows,'unresolved_bbox_overlap':unresolved,'minimum_direct_clearance_lower_bound':min(r['continuous_bbox_distance_lower_bound_m'] for r in rows),'limits':['Semantic names enumerate all matching path meshes; complete all-neighbor sweep separately covers unnamed geometry','This measures no obstruction of actual existing geometry/envelopes; no navigation animation or human accessibility certification','Any box overlap is unresolved and cannot be called collision']};(RUN/'data/entry_clearance_actual_schema2.json').write_text(encode_json(out,indent=2));print('entry/path objects',len(entries),'minclearance',out['minimum_direct_clearance_lower_bound'],'unresolved',len(unresolved));assert not unresolved,'Direct entry bounding proof unresolved'
