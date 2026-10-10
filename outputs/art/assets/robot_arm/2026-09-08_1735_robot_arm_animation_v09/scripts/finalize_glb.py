import json,struct,hashlib
from pathlib import Path
B=Path(__file__).resolve().parents[1]
N={'Robot_Deploy_OneShot':3.,'Robot_Work_Loop':4.,'Robot_Retract_OneShot':3.,'Robot_Maintenance_Full_OneShot':12.}
events=json.loads((B/'data/contact_events.json').read_text())['events'];reports=[]
for fn in ['RobotArm_ARES_Service_v09.glb','Red_Horizon_ARES07_Aircraft_v09.glb']:
 path=B/'models'/fn;raw=path.read_bytes();jl=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+jl]);bl=struct.unpack_from('<I',raw,20+jl)[0];binary=bytearray(raw[28+jl:28+jl+bl]);cache={}
 def values(idx):
  a=g['accessors'][idx];v=g['bufferViews'][a['bufferView']];components={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']];assert a['componentType']==5126
  size=components*4;stride=v.get('byteStride',size);off=v.get('byteOffset',0)+a.get('byteOffset',0)
  return [bytes(binary[off+i*stride:off+i*stride+size]) for i in range(a['count'])]
 def append_accessor(idx,tail,key):
  if key in cache:return cache[key]
  chunks=values(idx);chunks.append(tail);data=b''.join(chunks)
  binary.extend(b'\0'*((-len(binary))%4));view={'buffer':0,'byteOffset':len(binary),'byteLength':len(data)};binary.extend(data);vi=len(g['bufferViews']);g['bufferViews'].append(view)
  a=dict(g['accessors'][idx]);a.update(bufferView=vi,byteOffset=0,count=len(chunks));ai=len(g['accessors']);g['accessors'].append(a);cache[key]=ai;return ai
 for anim in g['animations']:
  duration=N[anim['name']]
  for sampler in anim['samplers']:
   assert sampler.get('interpolation','LINEAR')=='LINEAR'
   ii,oi=sampler['input'],sampler['output'];times=[struct.unpack('<f',x)[0] for x in values(ii)];assert abs(times[0])<1e-6
   if times[-1]<duration-1e-5:
    ni=append_accessor(ii,struct.pack('<f',duration),('time',ii,duration));g['accessors'][ni]['max']=[duration];g['accessors'][ni]['min']=[0.]
    no=append_accessor(oi,values(oi)[-1],('value',oi,duration));sampler['input']=ni;sampler['output']=no
   else:assert abs(times[-1]-duration)<1e-5
  anim.setdefault('extras',{}).update(fps=24,duration_seconds=duration,loop=anim['name']=='Robot_Work_Loop',terminal_boundary='Final sample held to the exact nominal clip duration; Blender author frames remain 1..N.',events=[e for e in events if e['clip']==anim['name']])
 source=json.loads((B/'data/robot_material_source.json').read_text())
 color=source['diffuse_color']
 roughness_ramp=next(n['ramp'] for n in source['nodes'] if n['name']=='Roughness limits')
 roughness_mean=sum(e['color'][0] for e in roughness_ramp)/len(roughness_ramp)
 map_inputs=next(n['inputs'] for n in source['nodes'] if n['name']=='v08 restrained metal roughness')
 lo=next(i['value'] for i in map_inputs if i['name']=='To Min');hi=next(i['value'] for i in map_inputs if i['name']=='To Max')
 roughness=lo+(hi-lo)*roughness_mean
 for material in g.get('materials',[]):
  if material['name']=='Robot | enamel over industrial steel':
   material.setdefault('pbrMetallicRoughness',{}).update(baseColorFactor=color,roughnessFactor=roughness)
   material.setdefault('extras',{})['v09_portable_pbr']='Existing diffuse colour and mean procedural roughness; Blender retains full original procedural material.'
 (B/'data/robot_export_material.json').write_text(json.dumps({'material':'Robot | enamel over industrial steel','base_color_linear':color,'roughness':roughness,'scope':'Only robot paint PBR fallback; all static materials unchanged.'},indent=2))
 g['buffers'][0]['byteLength']=len(binary);jb=json.dumps(g,separators=(',',':'),ensure_ascii=False).encode();jb+=b' '*((-len(jb))%4);binary.extend(b'\0'*((-len(binary))%4));out=struct.pack('<III',0x46546c67,2,12+8+len(jb)+8+len(binary))+struct.pack('<II',len(jb),0x4e4f534a)+jb+struct.pack('<II',len(binary),0x004e4942)+binary;path.write_bytes(out)
 joints=[g['nodes'][i].get('name') for skin in g['skins'] for i in skin['joints']];assert len(set(joints))==32
 report={'file':fn,'sha256':hashlib.sha256(out).hexdigest(),'size_bytes':len(out),'clips':N,'bones':sorted(set(joints)),'skin_count':len(g['skins'])};reports.append(report);print(report['file'],report['size_bytes'],'PASS')
(B/'data/glb_manifest.json').write_text(json.dumps(reports,indent=2))
