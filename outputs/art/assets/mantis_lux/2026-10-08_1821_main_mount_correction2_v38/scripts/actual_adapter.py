"""Actual reopened geometry adapter. Does not generate proposed geometry."""
from pathlib import Path
import json,math
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1]
D=json.loads((RUN/'data/actual_geometry_r3.json').read_text());F={'current':D['candidate'],'restored':D['restored']};dispatch=json.loads((RUN/'data/dispatch.json').read_text());P=json.loads((ROOT/dispatch['parameters']['path']).read_text());M=json.loads((ROOT/dispatch['module_manifest']['path']).read_text());owned=set(M['roots']+M['support_geometry_ids']+M['body_rigid_only_ids']);pitch_ids={n for n in owned if F['current'][n]['parent']=='B14.laser.pitch'}
S=json.loads((ROOT/'outputs/art/assets/mantis_lux/2026-10-08_1727_low_main_mount_proposal_v34/data/seat_exact_domains.json').read_text())
def mesh_tri(d):return [[d['vertices'][i] for i in t] for t in d['triangles']]
def proposed(full):return {n:mesh_tri(full['current'][n]) for n in sorted(owned) if full['current'][n]['type']=='MESH'}
def evalp(p,v):return p[0]*v[0]+p[1]*v[1]+p[2]
def transform(tris,yaw,pitch=0,optical=False):
 a=math.radians(-pitch);b=math.radians(yaw);out=[]
 for t in tris:
  q=[]
  for x,y,z in t:
   if optical:u,v=y-P['roots']['pitch'][1],z-P['roots']['pitch'][2];y=P['roots']['pitch'][1]+u*math.cos(a)-v*math.sin(a);z=P['roots']['pitch'][2]+u*math.sin(a)+v*math.cos(a)
   u,v=x,y-P['roots']['yaw'][1];x=u*math.cos(b)-v*math.sin(b);y=P['roots']['yaw'][1]+u*math.sin(b)+v*math.cos(b);q.append([x,y,z])
  out.append(q)
 return out
