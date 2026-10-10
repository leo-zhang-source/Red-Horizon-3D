import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
from snapshot import object_record
from mathutils.bvhtree import BVHTree

def scene_settings():
 def node_data(tree):
  return {n.name:{i.identifier:(list(i.default_value) if hasattr(i.default_value,'__len__') and not isinstance(i.default_value,str) else i.default_value) for i in n.inputs if hasattr(i,'default_value')} for n in tree.nodes} if tree else None
 return {'lights':{o.name:{'matrix':[list(r) for r in o.matrix_world],'type':o.data.type,'energy':o.data.energy,'color':list(o.data.color),'size':getattr(o.data,'size',None),'angle':getattr(o.data,'angle',None)} for o in bpy.data.objects if o.type=='LIGHT'},'world':{'name':bpy.context.scene.world.name,'nodes':str(node_data(bpy.context.scene.world.node_tree))},'visibility':{o.name:[o.hide_render,o.hide_viewport,o.hide_get()] for o in bpy.data.objects if not o.name.startswith('armor.') and o.type!='CAMERA'}}
bpy.ops.wm.open_mainfile(filepath=str(RUN/'backups/source_v03.blend'));before=scene_settings()
bpy.ops.wm.open_mainfile(filepath=str(RUN/'workfiles/exterior_candidate.blend'));after=scene_settings();checks=[]
def ck(n,ok,d=None):checks.append({'name':n,'passed':bool(ok),'detail':d})
ck('original lights and world exact',before['lights']==after['lights'] and before['world']==after['world'])
ck('original non-target viewport/render visibility preserved',all(after['visibility'].get(n)==r for n,r in before['visibility'].items()))
bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get()
def tree(side):
 vs=[];fs=[]
 for name in ['hull.'+side,'ext.repair_skin.'+side]:
  o=bpy.data.objects[name];off=len(vs);vs.extend(o.matrix_world@v.co for v in o.data.vertices);fs.extend([off+i for i in p.vertices] for p in o.data.polygons)
 return BVHTree.FromPolygons(vs,fs)
u=tree('upper');l=tree('lower');gaps=json.loads((RUN/'data/source_gaps.json').read_text());bad=[]
for x,y,z,old in gaps:
 h=u.ray_cast(Vector((x,y,1000)),Vector((0,0,-1)))
 if h[0] is None or abs(h[0].z-(z+1))>.02:bad.append((x,y))
ck('legacy accidental upper gaps now covered by fitted service skin',not bad,{'samples':len(gaps),'bad':bad})
bad=[];n=0;mind=999
for o in bpy.data.objects:
 if not o.name.startswith('ext.plate.') or o.name.endswith('.seam'):continue
 for p in o.data.polygons:
  if abs(p.normal.z)<.05:continue
  loc=o.matrix_world@p.center;h=u.ray_cast(Vector((loc.x,loc.y,1000)),Vector((0,0,-1)))
  if h[0] is None:bad.append((o.name,'no support'));continue
  gap=loc.z-h[0].z;mind=min(mind,gap);n+=1
  if gap<.1:bad.append((o.name,round(gap,3)))
ck('plate surface centres outside source skin',not bad,{'samples':n,'minimum_clearance':mind,'bad':bad[:30]})
report={'passed':all(x['passed'] for x in checks),'checks':checks};(RUN/'data/check_additional_planar.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2));assert report['passed']
