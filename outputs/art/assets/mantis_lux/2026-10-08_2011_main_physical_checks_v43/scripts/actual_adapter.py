"""Frozen actual neutral/external geometry and B42 actual poses only; no motion generator."""
from pathlib import Path
import json,math
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1]
B38=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_1821_main_mount_correction2_v38';B42=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_1935_main_pose_validation_v42'
D=json.loads((B38/'data/actual_geometry_r3.json').read_text());F={'current':D['candidate'],'restored':D['restored']};dispatch=json.loads((B38/'data/dispatch.json').read_text());P=json.loads((ROOT/dispatch['parameters']['path']).read_text());M=json.loads((ROOT/dispatch['module_manifest']['path']).read_text());owned=set(M['roots']+M['support_geometry_ids']+M['body_rigid_only_ids']);pitch_ids={n for n in owned if F['current'][n]['parent']=='B14.laser.pitch'}
POSES=json.loads((B42/'data/pose_index.json').read_text())
def mesh_tri(d):return [[d['vertices'][i] for i in t] for t in d['triangles']]
def pose_data(row):return json.loads((ROOT/row['path']).read_text())
def actual_pose_mesh(d):return {'vertices':d['world_vertices'],'triangles':d['triangles'],'type':d['type'],'parent':d['parent']}
def external_meshes():
 out={n:d for n,d in F['current'].items() if n not in owned and d['type']=='MESH'}
 for n,d in F['restored'].items():
  if d['type']=='MESH':
   if n in out:raise ValueError('Restored reference collides with current ID '+n)
   out[n]=d
 assert len(F['current'])==1938 and len(F['restored'])==22 and len(owned)==25 and len(pitch_ids)==13
 assert len(out)==1857 and sum(len(d['triangles']) for d in out.values())==96573
 return out
