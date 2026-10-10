from pathlib import Path
import bpy, math, json, bmesh
from mathutils import Vector
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists())
RUN=Path(__file__).resolve().parent.parent

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system='METRIC'
    bpy.context.scene.unit_settings.scale_length=1

def coll(name):
    c=bpy.data.collections.get(name)
    if not c:
        c=bpy.data.collections.new(name);bpy.context.scene.collection.children.link(c)
    return c

def own(o,id,module,parent=None):
    o.name=id;o['asset_id']=id;o['module']=module
    for c in list(o.users_collection):c.objects.unlink(o)
    coll(module).objects.link(o)
    if parent:
        o.parent=parent;o.matrix_parent_inverse=parent.matrix_world.inverted()
    return o

def mat(name,c,metal=0,emit=0):
    m=bpy.data.materials.new(name);m.diffuse_color=(*c,1);m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*c,1);bs.inputs['Metallic'].default_value=metal;bs.inputs['Roughness'].default_value=.38
    bs.inputs['Emission Color'].default_value=(*c,1);bs.inputs['Emission Strength'].default_value=emit
    return m

def mesh(id,verts,faces,m,module,parent=None):
    data=bpy.data.meshes.new(id);data.from_pydata(verts,[],faces);data.update()
    o=bpy.data.objects.new(id,data);bpy.context.scene.collection.objects.link(o);own(o,id,module,parent)
    if m:o.data.materials.append(m)
    return o

def box(id,loc,size,m,module,parent=None,bevel=0):
    x,y,z=[a/2 for a in size]
    o=mesh(id,[(-x,-y,-z),(-x,-y,z),(-x,y,-z),(-x,y,z),(x,-y,-z),(x,-y,z),(x,y,-z),(x,y,z)],[(0,4,6,2),(1,3,7,5),(0,1,5,4),(2,6,7,3),(0,2,3,1),(4,5,7,6)],m,module)
    bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free()
    o.location=loc
    if parent:o.parent=parent
    if bevel:
        mod=o.modifiers.new('Edge relief','BEVEL');mod.width=bevel;mod.segments=2
        o.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
    return o

def empty(id,loc,module,parent=None):
    o=bpy.data.objects.new(id,None);coll(module).objects.link(o);o.location=loc;o.empty_display_size=6;o['asset_id']=id;o['module']=module
    if parent:o.parent=parent
    return o

def cyl(id,loc,r,depth,m,module,parent=None,n=32):
    verts=[(r*math.cos(i*math.tau/n),r*math.sin(i*math.tau/n),z) for z in [-depth/2,depth/2] for i in range(n)]
    faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    o=mesh(id,verts,faces,m,module);o.location=loc
    if parent:o.parent=parent
    return o

def ring(id,loc,ro,ri,h,m,module,parent=None,n=64):
    verts=[(r*math.cos(i*math.tau/n),r*math.sin(i*math.tau/n),z) for z,r in [(-h/2,ro),(-h/2,ri),(h/2,ro),(h/2,ri)] for i in range(n)]
    faces=[]
    for i in range(n):
        j=(i+1)%n
        faces.extend([(i,j,2*n+j,2*n+i),(n+j,n+i,3*n+i,3*n+j),(2*n+i,2*n+j,3*n+j,3*n+i),(j,i,n+i,n+j)])
    o=mesh(id,verts,faces,m,module);o.location=loc
    if parent:o.parent=parent
    return o

def beam(id,a,b,width,m,module):
    a,b=Vector(a),Vector(b);o=box(id,(a+b)/2,(width,width,(b-a).length),m,module);o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler();return o

def label(id,text,loc,size,m,module='presentation',rotation=(0,0,0)):
    d=bpy.data.curves.new(id,'FONT');d.body=text;d.size=size;d.align_x='CENTER';d.extrude=.01
    o=bpy.data.objects.new(id,d);coll(module).objects.link(o);o.location=loc;o.rotation_euler=rotation;o['asset_id']=id;o['module']=module;d.materials.append(m);return o

def camera(name,loc,target,ortho=None,lens=45):
    d=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,d);coll('presentation').objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.clip_end=15000;d.clip_start=.1;d.lens=lens
    if ortho:d.type='ORTHO';d.ortho_scale=ortho
    return o

def lighting():
    sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=24;sc.cycles.use_denoising=True;sc.cycles.device='CPU'
    sc.world=bpy.data.worlds.new('Studio void');sc.world.use_nodes=True;sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.11,.15,.22,1);sc.world.node_tree.nodes['Background'].inputs[1].default_value=.5
    for name,rot,power,col in [('Key',(.3,-.5,-.3),3,(.84,.89,1)),('Rim',(-.8,.5,2),2,(1,.64,.43))]:
        d=bpy.data.lights.new(name,'SUN');d.energy=power;d.angle=.12;d.color=col;o=bpy.data.objects.new(name,d);coll('presentation').objects.link(o);o.rotation_euler=rot
    sc.render.resolution_x=1500;sc.render.resolution_y=1100;sc.render.resolution_percentage=100
    sc.view_settings.view_transform='AgX';sc.render.image_settings.file_format='PNG'

def save(path):
    bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(path))

def render(cam,path):
    sc=bpy.context.scene;sc.camera=cam;sc.render.filepath=str(path);bpy.ops.render.render(write_still=True)
