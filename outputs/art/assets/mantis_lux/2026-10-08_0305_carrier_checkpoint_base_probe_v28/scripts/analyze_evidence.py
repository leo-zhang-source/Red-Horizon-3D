"""Read frozen actual geometry; produce measurements and scientific diagrams only, no model."""
import json,hashlib,math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent
load=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
a=load(RUN/'data/actual_base_geometry.json');s=load(RUN/'data/base_summary.json');name='B14.core.base.05';base=a['t0'][name]['evaluated'];ts=base['triangles'];protected=set(s['accepted_carrier_support']['source_triangle_ids'])
stats={}
for version in a:
 stats[version]={}
 for obj in ['B14.core.base.05','B14.core.base.04','B14.core.base.07']:
  d=a[version][obj]['evaluated'];tt=d['triangles'];rec={}
  for band in ['inner151_178','outer178_193']:
   tris=[t for t in tt if t['role']=='upper' and t['radial_band']==band];ids={t['id'] for t in tris};edges=[e for e in d['adjacent_triangles'] if set(e['triangles'])<=ids]
   rec[band]={'triangle_ids':sorted(ids),'internal_edge_count':len(edges),'internal_max_dihedral':max(e['angle_degrees'] for e in edges),'internal_over20_count':sum(e['angle_degrees']>20 for e in edges),'max_split_geometric':max(t['max_split_vs_geometric_degrees'] for t in tris),'largest_edges':sorted(edges,key=lambda e:e['angle_degrees'],reverse=True)[:6]}
  stats[version][obj]=rec
outer=[t for t in ts if t['role']=='upper' and t['radial_band']=='outer178_193'];inner=[t for t in ts if t['role']=='upper' and t['radial_band']=='inner151_178'];outerids={t['id'] for t in outer};edges={}
for t in outer:
 for u,v in zip(t['vertices'],t['vertices'][1:]+t['vertices'][:1]):edges.setdefault(tuple(sorted((u,v))),[]).append(t['id'])
boundary=[np.array([base['vertices'][j] for j in e]) for e,ids in edges.items() if len(ids)==1]
def radial(p):return np.array([p[0],p[1]+67.5])
def ruled(p):
 xy=radial(p);r=np.linalg.norm(xy);d=xy/r;hits=[]
 for seg in boundary:
  u,v=radial(seg[0]),radial(seg[1]);mat=np.column_stack((d,-(v-u)))
  if abs(np.linalg.det(mat))<1e-10:continue
  rr,t=np.linalg.solve(mat,u)
  if -1e-5<=t<=1+1e-5 and rr>0:hits.append((float(rr),float(seg[0,2]+t*(seg[1,2]-seg[0,2]))))
 hits.sort()
 if len(hits)<2:return None
 lo,hi=hits[0],hits[-1]
 if hi[0]-lo[0]<1:return None
 return lo[1]+(hi[1]-lo[1])*(r-lo[0])/(hi[0]-lo[0])
def current_height(p):
 x,y=p[:2];hits=[]
 for t in outer:
  v=np.array(t['xyz']);mat=np.array([[v[0,0]-v[2,0],v[1,0]-v[2,0]],[v[0,1]-v[2,1],v[1,1]-v[2,1]]]);det=np.linalg.det(mat)
  if abs(det)<1e-12:continue
  u,w=np.linalg.solve(mat,np.array([x-v[2,0],y-v[2,1]]))
  if min(u,w,1-u-w)>=-1e-5:hits.append(float(u*v[0,2]+w*v[1,2]+(1-u-w)*v[2,2]))
 return max(hits) if hits else None
contactpath=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0012_core_contact_sample_v18/data/check_a4.json';check=load(contactpath)
foot=[x for x in check['bottom_contact_samples'] if x['object']=='B16.core.contact.outer.1'];samples=[]
for x in foot:
 if x['hit_object']!=name:continue
 p=x['point'];z=ruled(p);old=current_height(p)
 samples.append({'point':p,'historical_gap':x['signed_gap'],'actual_base_height':old,'ruled_height':z,'new_gap_if_foot_unchanged':None if z is None else p[2]-z,'base_delta':None if old is None or z is None else z-old})
valid=[x for x in samples if x['base_delta'] is not None];g=[x['signed_gap'] for x in foot if x['signed_gap'] is not None];gg=[x['new_gap_if_foot_unchanged'] for x in valid]
usedmat={v:a[v][name]['evaluated']['materials'][0] for v in a}
result={'input_hashes':{'actual_geometry':sha(RUN/'data/actual_base_geometry.json'),'a4_contact':{'path':str(contactpath.relative_to(ROOT)),'sha256':sha(contactpath)}},'statistics':stats,'used_material_identical':usedmat['R3']==usedmat['a4']==usedmat['t0'],'used_material':usedmat['t0'],'protected_upper_inner_ids':[t['id'] for t in inner],'proposed_outer_ids':sorted(outerids),'accepted_sources_subset_inner':protected<=set(t['id'] for t in inner),'outer_foot':{'historical_samples':len(foot),'hit_objects':{str(o):sum(x['hit_object']==o for x in foot) for o in set(x['hit_object'] for x in foot)},'historical_gap_range':[min(g),max(g)],'historical_abs_gap_over02':sum(abs(x)>.02 for x in g),'base05_samples':len(samples),'ruled_query_valid':len(valid),'ruled_delta_range':[min(x['base_delta'] for x in valid),max(x['base_delta'] for x in valid)],'unchanged_foot_new_gap_range':[min(gg),max(gg)],'unchanged_foot_new_abs_gap_over02':int(sum(abs(x)>.02 for x in gg)),'samples':samples},'method':'outer boundary matched radial ruled strip, preserve every inner triangle and bottom; outer foot must be refit under new explicit scope; numerical preflight only','new_model_count':0}
(RUN/'data/diagnostic_analysis.json').write_text(json.dumps(result,indent=2))
# Actual triangle projection using the original t0 low-view camera; no original image pixels read.
font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',19);small=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',15)
loc=np.array([70.,220.,237.]);target=np.array([25.,87.,238.4]);forward=(target-loc);forward/=np.linalg.norm(forward);right=np.cross(forward,[0,0,1]);right/=np.linalg.norm(right);up=np.cross(right,forward)
def proj(p,xoff=0):
 d=np.array(p)-loc;return (xoff+600+float(d@right)*1200/55,110+450-float(d@up)*1200/55)
im=Image.new('RGB',(1200,1070),'#111820');dr=ImageDraw.Draw(im);dr.text((25,20),'ACTUAL t0 BASE05 — original low-view camera projection (geometry only)',font=font,fill='white');dr.text((25,53),'Original camera: (70,220,237) → (25,87,238.4), orthographic width 55 m.',font=small,fill='#aebac6');dr.text((25,78),'Exact original viewport crop; no other-object occlusion or lighting. Color = geometric normal tilt.',font=small,fill='#aebac6')
for t in sorted(outer,key=lambda t:float((np.array(t['center'])-loc)@forward),reverse=True):
 q=[proj(p) for p in t['xyz']];f=max(0,min(1,(t['geometric_slope_degrees']-44)/16));color=(int(50+195*f),int(165-70*f),int(220-165*f));dr.polygon(q,fill=color,outline='#30424f')
for e in base['adjacent_triangles']:
 if set(e['triangles'])<=outerids and e['angle_degrees']>20:dr.line([proj(p) for p in e['xyz']],fill='#ffef70',width=2)
dr.rectangle((0,1010,1200,1070),fill='#111820');dr.text((25,1015),'Yellow = internal outer-face edges above 20 degrees. These are not the r178 knee.',font=small,fill='#ffef70');dr.text((25,1042),'Compare unchanged B25 local_low_oblique.png. Mapping supports geometric contribution, not pixel-causal proof.',font=small,fill='white');im.save(RUN/'renders/preview/actual_low_camera_normals_v2.png')
# Actual XY source maps share exactly the same axes and scale.
im=Image.new('RGB',(1440,840),'#111820');dr=ImageDraw.Draw(im)
for j,v in enumerate(['R3','t0']):
 xoff=j*720;dr.text((xoff+25,20),v+' actual base05 upper triangle layout',font=font,fill='white')
 def xy(p):return (xoff+55+p[0]*12,760-(p[1]-75)*12)
 for t in a[v][name]['evaluated']['triangles']:
  if t['role']!='upper':continue
  color='#416a80' if t['radial_band']=='outer178_193' else '#29423c'
  if v=='t0' and t['id'] in protected:color='#387d65'
  dr.polygon([xy(p) for p in t['xyz']],fill=color,outline='#b0c3c9')
 for x in samples[::7]:
  q=xy(x['point']);dr.ellipse((q[0]-2,q[1]-2,q[0]+2,q[1]+2),fill='#ffaa55')
 dr.text((xoff+25,795),'XY meters; green:61 carrier source faces (t0). Orange: outer-foot samples.',font=small,fill='white')
im.save(RUN/'renders/preview/actual_upper_source_maps_v2.png')
print(json.dumps({'used_material_identical':result['used_material_identical'],'outer_foot':{k:v for k,v in result['outer_foot'].items() if k!='samples'},'t0bands':{k:{x:y for x,y in v.items() if x not in ['triangle_ids','largest_edges']} for k,v in stats['t0'][name].items()},'source_subset':result['accepted_sources_subset_inner']}))
