from pathlib import Path
import bpy,json,struct,hashlib
from mathutils import Matrix,Vector,Quaternion
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists())
BATCH=Path(__file__).resolve().parent.parent
inputs=json.loads((BATCH/'data/inputs.json').read_text())
source=Path(inputs[0]['path']); blend=Path(inputs[1]['path'])
raw=source.read_bytes(); jslen=struct.unpack_from('<I',raw,12)[0]; doc=json.loads(raw[20:20+jslen]); tail=raw[20+jslen:]
nodes=doc['nodes']; original_count=len(nodes); parents={c:i for i,n in enumerate(nodes) for c in n.get('children',[])}
def local(n):
 if 'matrix' in n:return Matrix([n['matrix'][i:i+4] for i in range(0,16,4)]).transposed()
 return Matrix.LocRotScale(Vector(n.get('translation',[0,0,0])),Quaternion([n.get('rotation',[0,0,0,1])[i] for i in [3,0,1,2]]),Vector(n.get('scale',[1,1,1])))
world={}
def world_matrix(i):
 if i not in world:world[i]=(world_matrix(parents[i]) if i in parents else Matrix.Identity(4))@local(nodes[i])
 return world[i]
for i in range(original_count):world_matrix(i)
def group(name):
 if name.startswith('Aircraft_WheelChock'):return 'WheelChocks_Root'
 if name.startswith('Aircraft_RemovedEngineCowl'):return 'Hangar_Static_Root'
 if name in ['Aircraft_ServiceSocketPlug','Aircraft_ServiceSocketBoot','Aircraft_ServiceSocketLockRing','PowerCable_ToAircraft']:return 'ChargingCable_Root'
 if name.startswith(('Aircraft_','CTRL_Aircraft_')):return 'Aircraft_Root_Gameplay'
 if name.startswith(('Robot_','CTRL_Robot_')):return 'Robot_Service_Root'
 if name.startswith('MaintenancePlatform_'):return 'Maintenance_Root'
 return 'Hangar_Static_Root'
assign={i:group(n.get('name','')) for i,n in enumerate(nodes)}
groups={name:original_count+i for i,name in enumerate(['Hangar_Static_Root','Aircraft_Root_Gameplay','ChargingCable_Root','WheelChocks_Root','Robot_Service_Root','Maintenance_Root'])}
for name in groups:nodes.append({'name':name,'children':[]})
reparented=[]
for i in range(original_count):
 n=nodes[i];name=n['name'];n.setdefault('extras',{})['source_object_name']=name
 p=parents.get(i)
 if p is None or assign[p]!=assign[i]:
  if p is not None:nodes[p]['children'].remove(i);reparented.append(name)
  for key in ['matrix','translation','rotation','scale']:n.pop(key,None)
  n['matrix']=[v for row in world[i].transposed() for v in row]
  nodes[groups[assign[i]]]['children'].append(i)
for s in doc['scenes']:s['nodes']=list(groups.values())
doc['asset']['extras']={'source_version':'v11','source_sha256':hashlib.sha256(raw).hexdigest(),'purpose':'main hangar stage 2 gameplay'}
encoded=json.dumps(doc,separators=(',',':')).encode();encoded+=b' '*((-len(encoded))%4)
result=struct.pack('<III',0x46546c67,2,20+len(encoded)+len(tail))+struct.pack('<II',len(encoded),0x4e4f534a)+encoded+tail
(BATCH/'exports/Red_Horizon_ARES07_v11_gameplay.glb').write_bytes(result)
bpy.ops.wm.open_mainfile(filepath=str(blend))
dg=bpy.context.evaluated_depsgraph_get();bounds={}
for o in bpy.context.scene.objects:
 if o.type not in ['MESH','CURVE','FONT']:continue
 e=o.evaluated_get(dg); mesh=e.to_mesh(); pts=[e.matrix_world@v.co for v in mesh.vertices]
 if not pts: e.to_mesh_clear(); continue
 bounds[o.name]={'min':[min(v[i] for v in pts) for i in range(3)],'max':[max(v[i] for v in pts) for i in range(3)]}
 e.to_mesh_clear()
lights=[{'name':o.name,'position':[o.matrix_world.translation.x,o.matrix_world.translation.z,-o.matrix_world.translation.y],'color':list(o.data.color)} for o in bpy.context.scene.objects if o.type=='LIGHT']
refs={'source':str(blend),'version':'v11','expected_bounds_blender':bounds,'deck_bounds_blender':bounds['MaintenancePlatform_Port_Deck'],'stair_bounds_blender':bounds['MaintenancePlatform_Access_TreadModule'],'inspection_lights':lights,'assignments':{nodes[i]['name']:assign[i] for i in range(original_count)}}
(BATCH/'data/v11_reference.json').write_text(json.dumps(refs,indent=2))
(BATCH/'data/model_conversion.json').write_text(json.dumps({'original_nodes':original_count,'mesh_count':len(doc['meshes']),'embedded_images':len(doc['images']),'original_scene_root_count':original_count,'true_original_roots':original_count-len(parents),'cross_group_reparented':reparented,'binary_payload_unchanged':tail==raw[20+jslen:],'source_actions':len(bpy.data.actions)},indent=2))
print('V11_PREPARED',len(doc['meshes']),len(doc['images']),refs['deck_bounds_blender'],refs['stair_bounds_blender'])
