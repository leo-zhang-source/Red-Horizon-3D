"""Single frozen initial P53 build. Run only via registered journal/resource entry."""
import sys,time,platform,math,traceback
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).parent))
from common import *
START=time.monotonic()
def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def area(poly):return sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(poly,poly[1:]+poly[:1]))/2

def clip(poly,tri):
 if area(tri)<0:tri=list(reversed(tri))
 for a,b in zip(tri,tri[1:]+tri[:1]):
  old=poly;poly=[]
  if not old:break
  p=old[-1];fp=cross(a,b,p)
  for q in old:
   fq=cross(a,b,q)
   if (fp>=0)!=(fq>=0):
    t=fp/(fp-fq);poly.append(tuple(p[i]+t*(q[i]-p[i]) for i in range(len(p))))
   if fq>=0:poly.append(q)
   p,fp=q,fq
 return poly

def main():
 ensure_inputs();out=RUN/P['candidate'];assert not out.exists(),'Initial output already exists; no overwrite/retry'
 assert Path(bpy.data.filepath).resolve()==(ROOT/P['base']).resolve()
 before=snap();assert P['legacy'] in before['objects'];assert 'r08.fin.1.2' in before['objects']
 write('data/protection_before.json',before)
 # Append exactly one reference object with its own required datablocks.
 with bpy.data.libraries.load(str(ROOT/P['reference']),link=False) as (src,dst):
  assert P['target'] in src.objects;dst.objects=[P['target']]
 ref=dst.objects[0];bpy.context.scene.collection.objects.link(ref);bpy.context.view_layer.update()
 assert ref.parent is None,'Unexpected reference parenting';matrix=ref.matrix_world.copy();material=ref.data.materials[0]
 raw=[list(matrix@v.co) for v in ref.data.vertices];evaluated=geom(ref)
 write('data/reference_target.json',{'id':ref.name,'matrix':[list(x) for x in matrix],'parent':None,'raw_vertices':raw,'raw_polygons':[list(p.vertices) for p in ref.data.polygons],'evaluated':evaluated,'materials':[m.name for m in ref.data.materials]})
 rows={}
 for v in raw:rows.setdefault(round(v[1],5),[]).append(v)
 rows=[sorted(row,key=lambda v:v[0]) for _,row in sorted(rows.items(),reverse=True)]
 assert len(rows)==17 and all(len(r)==5 for r in rows),'Reference structure differs; do not infer upper blade'
 protected=[{'raw_vertex':v,'row':j,'column':k} for j,row in enumerate(rows) if 0<j<16 for k,v in enumerate(row) if k in (1,2,3)]
 write('data/preserved_upper_region.json',{'rule':'All three interior raw-row vertices at rows1..15; central strips interpolate retained anchors; reference evaluated surface is supplied separately for C comparison. Rows0/16 and lateral bands are root transitions.','anchors':protected,'source_evaluated_sha':digest(evaluated)})
 records,bvh,owners=shell();write('data/source_shell_geometry.json',records)
 # Profile fields: original height, lateral blend weight. Upper central strips remain unchanged.
 profile=[]
 for j,row in enumerate(rows):
  xs=[v[0] for v in row];us=[-1,-.4,0,.4,1];r=[]
  for u in P['profile_u']:
   k=next((k for k in range(4) if us[k]<=u<=us[k+1]),3);t=(u-us[k])/(us[k+1]-us[k]);x=xs[k]*(1-t)+xs[k+1]*t;z=row[k][2]*(1-t)+row[k+1][2]*t
   a=min(1,max(0,(1-abs(u))/.6));w=a*a*(3-2*a)
   if j in (0,16):w=0
   r.append((x,row[0][1],z,w))
  profile.append(r)
 source=[]
 for name,g in records.items():
  if 'upper' not in name:continue
  for ti,t in enumerate(g['triangles']):
   v=[g['vertices'][i] for i in t];den=cross(*v)
   if abs(den)<1e-12:continue
   source.append((name,ti,v,(min(x[0] for x in v),max(x[0] for x in v),min(x[1] for x in v),max(x[1] for x in v))))
 points={};faces2=[];seen=set();bindings=[]
 def add_point(q,s):
  a,b,c=s;den=cross(a,b,c);wa=cross(b,c,q)/den;wb=cross(c,a,q)/den;wc=1-wa-wb;basez=wa*a[2]+wb*b[2]+wc*c[2]+P['support_offset_m']
  if q[3]>1e-8:assert q[2]>=basez-1e-4,'Preserved blade intersects complete source shell'
  top=basez+(q[2]-basez)*q[3];key=(round(q[0],P['xy_merge_digits']),round(q[1],P['xy_merge_digits']))
  if key in points:
   i,bz,tz=points[key];assert abs(basez-bz)<.002 and abs(top-tz)<.002,'Inconsistent surface partition';return i
  i=len(points);points[key]=(i,basez,top);return i
 for j in range(16):
  for k in range(len(P['profile_u'])-1):
   a,b,c,d=profile[j][k],profile[j][k+1],profile[j+1][k+1],profile[j+1][k]
   for tri in [(a,b,c),(a,c,d)]:
    box=(min(v[0] for v in tri),max(v[0] for v in tri),min(v[1] for v in tri),max(v[1] for v in tri))
    for name,ti,sv,sb in source:
     if box[1]<sb[0] or sb[1]<box[0] or box[3]<sb[2] or sb[3]<box[2]:continue
     poly=clip(list(tri),sv)
     if len(poly)<3 or abs(area(poly))<1e-12:continue
     # Accept only visible actual source sheets, never a hidden repair/underside.
     delta=[]
     probes=poly+[tuple(sum(v[i] for v in poly)/len(poly) for i in range(4))]
     for q in probes:
      den=cross(*sv);z=(cross(sv[1],sv[2],q)*sv[0][2]+cross(sv[2],sv[0],q)*sv[1][2]+cross(sv[0],sv[1],q)*sv[2][2])/den
      hit=bvh.ray_cast(Vector((q[0],q[1],2000)),Vector((0,0,-1)),4000)[0]
      assert hit is not None,'No complete-shell support';delta.append(z-hit.z)
     if all(v<-.002 for v in delta):continue
     assert max(abs(v) for v in delta)<.002,'Mixed source authority within patch; no guessed bridge'
     ids=[add_point(q,sv) for q in poly];ids=[v for i,v in enumerate(ids) if i==0 or v!=ids[i-1]]
     if len(ids)>1 and ids[0]==ids[-1]:ids.pop()
     if area(poly)<0:ids.reverse()
     for n in range(1,len(ids)-1):
      f=(ids[0],ids[n],ids[n+1]);key=tuple(sorted(f))
      if len(set(f))<3 or key in seen:continue
      seen.add(key);faces2.append(f);bindings.append({'shell_object':name,'shell_triangle':ti})
 assert faces2,'No supported footprint'
 ordered=sorted(points.items(),key=lambda p:p[1][0]);vs=[];bottom=[];top=[]
 for (x,y),(i,bz,tz) in ordered:
  bottom.append(len(vs));vs.append((x,y,bz))
  if abs(tz-bz)<1e-8:top.append(bottom[-1])
  else:top.append(len(vs));vs.append((x,y,tz))
 fs=[];bearing=[];provenance=[]
 for f,binding in zip(faces2,bindings):
  fs.append(tuple(bottom[i] for i in reversed(f)));bearing.append(len(fs)-1);provenance.append(binding)
  fs.append(tuple(top[i] for i in f))
 # Every outline vertex has zero thickness; closure is shared topology, not an added plinth.
 bpy.data.objects.remove(ref,do_unlink=True);bpy.data.objects.remove(bpy.data.objects[P['legacy']],do_unlink=True)
 mesh=bpy.data.meshes.new('P53.single_fin.mesh');mesh.from_pydata([matrix.inverted()@Vector(v) for v in vs],[],fs);mesh.update()
 target=bpy.data.objects.new(P['target'],mesh);bpy.context.scene.collection.objects.link(target);target.matrix_world=matrix;target['asset_id']=P['target'];target['module']='fin';target['P53_candidate']='initial_unreviewed';mesh.materials.append(material)
 # Explicit face attribute remains tied to polygon and evaluated triangle mapping.
 attr=mesh.attributes.new('P53_bearing','INT','FACE')
 for i in bearing:attr.data[i].value=1
 for p in mesh.polygons:p.use_smooth=False
 bpy.context.view_layer.update();after=snap()
 expected=set(before['objects'])-{P['legacy']}|{P['target']};assert set(after['objects'])==expected,'Unexpected object set'
 changed=[n for n in before['objects'] if n!=P['legacy'] and before['objects'][n]!=after['objects'][n]]
 assert not changed,'Non-target changed: '+str(changed)
 for typ in ['materials','worlds']:
  assert all(after[typ].get(n)==r for n,r in before[typ].items()),'Original presentation modified'
 assert all(before[k]==after[k] for k in ['camera','render','world'])
 write('data/protection_build.json',{'scope':'build-time only; independent reopen remains','baseline_objects':len(before['objects']),'protected_objects':len(before['objects'])-1,'changed':changed})
 write('data/bearing_domain_pre_save.json',{'target':P['target'],'polygon_indices':bearing,'source_triangle_bindings':provenance,'point_mapping':{'bottom_indices':bottom,'top_indices':top},'offset_m':P['support_offset_m'],'rule':'Actual bottom triangles, each planar on one recorded complete-shell triangle plus vertical offset; central/side/top are free surfaces.'})
 bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True);assert out.stat().st_size<=67108864
 g=geom(target);m=target.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh();m.calc_loop_triangles();evbearing=[i for i,t in enumerate(m.loop_triangles) if t.polygon_index in set(bearing)];target.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh_clear()
 write('data/candidate_receipt.json',{'candidate':P['candidate'],'sha256':sha(out),'bytes':out.stat().st_size,'target':P['target'],'evaluated_geometry_sha256':digest(g),'bearing_evaluated_triangle_indices':evbearing,'free_evaluated_triangle_indices':[i for i in range(len(g['triangles'])) if i not in set(evbearing)],'classification_method':'vertical_upper_envelope','signed_gap_range_m':[0,0.02],'program_status':'candidate_saved_not_independently_checked','visual':'not_run','C':'pending','elapsed_seconds':time.monotonic()-START,'version':bpy.app.version_string,'binary':bpy.app.binary_path,'platform':platform.platform(),'renderer':bpy.context.scene.render.engine})
 write('data/candidate_evaluated.json',g)
 print('P53_INITIAL_SAVED',sha(out),flush=True)
if __name__=='__main__':
 try:main()
 except Exception as e:
  write('data/build_failure.json',{'error':str(e),'traceback':traceback.format_exc(),'elapsed_seconds':time.monotonic()-START,'model_pass':False});raise
