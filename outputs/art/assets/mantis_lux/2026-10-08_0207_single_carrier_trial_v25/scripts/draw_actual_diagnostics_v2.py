"""New geometry diagrams from actual reopened JSON, using Pillow; no existing image editing."""
from pathlib import Path
import json,hashlib,math
import numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());R=Path(__file__).resolve().parent.parent
raw=R/'data/check_t0.json';d=json.loads(raw.read_text());g=d['actual_target_geometry'];v=np.array(g['vertices']);tri=np.array([t['v'] for t in g['triangles']]);xyz=v[tri];normal=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0]);normal/=np.linalg.norm(normal,axis=1)[:,None];centers=xyz.mean(axis=1)
font=lambda n:ImageFont.load_default(size=n)
def canvas(title,note):
 im=Image.new('RGB',(1400,1000),'#f5f7fa');dr=ImageDraw.Draw(im,'RGBA');dr.text((55,35),title,font=font(29),fill='#18354d');dr.text((55,81),note,font=font(18),fill='#485868');dr.text((55,945),'Actual reopened candidate: '+d['candidate_sha256'][:24]+'... | B25 scoped diagnostic',font=font(17),fill='#485868');return im,dr
def mapper(p):
 lo=p.min(axis=0);hi=p.max(axis=0);scale=min(1200/(hi[0]-lo[0]),620/(hi[1]-lo[1]));mid=(hi+lo)/2
 return lambda q:(700+(q[0]-mid[0])*scale,480-(q[1]-mid[1])*scale)
im,dr=canvas('carrier.05 - actual lower-face wire','World XY projection at equal scale. Blue: actual triangles; orange: authorized nominal boundary.')
project=mapper(v[:,:2]);seen=set();bottom=np.where(normal[:,2]<-1e-6)[0]
for ti in bottom:
 ids=list(tri[ti])
 for a,b in zip(ids,ids[1:]+ids[:1]):
  e=tuple(sorted((int(a),int(b))))
  if e not in seen:dr.line([project(v[a]),project(v[b])],fill='#346984',width=1);seen.add(e)
prov=json.loads((R/'data/provenance_t0.json').read_text());domain=prov['domain']
for a,b in zip(domain,domain[1:]+domain[:1]):dr.line([project(a),project(b)],fill=(205,94,30,210),width=2)
dr.text((75,850),f"130 lower triangles | {len(v)} solid vertices | all {len(seen)} lower edges drawn",font=font(21),fill='#18354d')
dr.text((75,884),f"World X {v[:,0].min():.3f}..{v[:,0].max():.3f} m; Y {v[:,1].min():.3f}..{v[:,1].max():.3f} m",font=font(19),fill='#485868');im.save(R/'renders/preview/diagnostic_lower_wire_v2.png')
im,dr=canvas('carrier.05 - actual wire and face normals','Diagnostic Z display expanded 6x. Red: every fourth actual face normal. Not an appearance render.')
center=v.mean(axis=0);view=np.array([1.,-1.,1.6]);view/=np.linalg.norm(view);right=np.cross(view,[0.,0.,1.]);right/=np.linalg.norm(right);up=np.cross(right,view);up/=np.linalg.norm(up)
def proj(p):
 q=(p-center)*np.array([1.,1.,6.]);return np.stack([q@right,q@up],axis=-1)
pv=proj(v);project=mapper(pv);depth=((centers-center)*[1,1,6])@view
for ti in np.argsort(depth):
 pts=[project(pv[j]) for j in tri[ti]];color=(50,111,157,32) if normal[ti,2]<-1e-6 else (38,151,127,26) if normal[ti,2]>1e-6 else (99,108,116,38)
 dr.polygon(pts,fill=color);dr.line(pts+[pts[0]],fill=(35,62,76,160),width=1)
for ti in range(0,len(tri),4):
 a=np.array(project(proj(centers[ti])));b=np.array(project(proj(centers[ti]+.25*normal[ti])));dr.line([tuple(a),tuple(b)],fill='#be3840',width=2);delta=b-a
 if np.linalg.norm(delta)>1:
  delta/=np.linalg.norm(delta);side=np.array([-delta[1],delta[0]]);dr.polygon([tuple(b),tuple(b-6*delta+3*side),tuple(b-6*delta-3*side)],fill='#be3840')
dr.text((65,850),'Blue lower faces / green top / gray outer walls. All wire edges remain visible.',font=font(20),fill='#18354d');dr.text((65,884),f"Actual world Z {v[:,2].min():.6f}..{v[:,2].max():.6f} m; exaggerated display only",font=font(19),fill='#485868');im.save(R/'renders/preview/diagnostic_wire_normals_v2.png')
(R/'data/diagnostic_plot_metadata_v2.json').write_text(json.dumps({'source_check_sha256':hashlib.sha256(raw.read_bytes()).hexdigest(),'candidate_sha256':d['candidate_sha256'],'source':'actual independently reopened mesh vertices/triangles','renderer':'Pillow/numpy from bundled runtime; matplotlib unavailable, original proposal not executed','views':['diagnostic_lower_wire_v2.png','diagnostic_wire_normals_v2.png'],'normal_sampling':'every fourth actual triangle','normal_world_length':.25,'display_only_z_expansion':6,'model_changed':False,'existing_images_edited':False},indent=2));print('Two actual geometry diagnostics drawn')
