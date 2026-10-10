"""Transfer only the fixed target mesh into original context; no mesh reconstruction."""
import sys,json,hashlib,time
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from read_utils import bpy,geometry,digest
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file());R=Path(__file__).resolve().parents[1]
I=json.loads((R/'data/assembly_inputs.json').read_text());N='B16.core.contact.carrier.06'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for ref in I.values(): assert sha(ROOT/ref['path'])==ref['sha256'],ref
T=time.monotonic();candidate=ROOT/I['candidate']['path'];source=ROOT/I['source']['path'];out=R/'workfiles/carrier06_context_diagnostic.blend'
assert not out.exists(),'Do not overwrite existing candidate'
bpy.ops.wm.open_mainfile(filepath=str(candidate));target=bpy.data.objects[N];meshname=target.data.name;expected=digest(geometry(target));material_names=[m.name if m else None for m in target.data.materials]
bpy.ops.wm.open_mainfile(filepath=str(source));target=bpy.data.objects[N];oldmesh=target.data;oldname=oldmesh.name;assert [m.name if m else None for m in oldmesh.materials]==material_names
original_materials=list(oldmesh.materials);material_ids=set(bpy.data.materials)
with bpy.data.libraries.load(str(candidate),link=False) as (available,loaded):
 assert meshname in available.meshes;loaded.meshes=[meshname]
mesh=loaded.meshes[0];mesh.materials.clear()
for m in original_materials:mesh.materials.append(m)
target.data=mesh
assert oldmesh.users==0,'Shared source mesh must not be changed'
bpy.data.meshes.remove(oldmesh);mesh.name=oldname
for m in set(bpy.data.materials)-material_ids:
 assert m.users==0,'Unexpected imported material dependency'
 bpy.data.materials.remove(m)
assert digest(geometry(target))==expected,'Loaded target geometry differs'
bpy.ops.wm.save_as_mainfile(filepath=str(out))
(R/'data/assembly_result.json').write_text(json.dumps({'inputs':I,'output':{'path':str(out.relative_to(ROOT)),'sha256':sha(out)},'target':N,'candidate_geometry_digest':expected,'seconds':time.monotonic()-T,'blender':bpy.app.version_string,'status':'diagnostic_pending_reopen_and_C','geometry_reconstruction':False},indent=2))
print('B58 target mesh transferred; independent context reopen required')
