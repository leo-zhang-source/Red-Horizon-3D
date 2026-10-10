import sys,time,resource
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['r0']
bpy.ops.wm.open_mainfile(filepath=str(RUN/'workfiles/mechanical_design_candidate.blend'))
sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=24;sc.cycles.device='CPU';sc.cycles.use_denoising=True;sc.render.resolution_x=1500;sc.render.resolution_y=1050;sc.render.resolution_percentage=100
out=RUN/'renders/preview'/args[0];out.mkdir(exist_ok=True,parents=True)
d=bpy.data.lights.new('V07_RENDER_ONLY_FILL','SUN');d.energy=2.5;d.angle=.6;o=bpy.data.objects.new('V07_RENDER_ONLY_FILL',d);sc.collection.objects.link(o);o.rotation_euler=(math.pi,0,0)
views=[('stern','V06_stern'),('bow','V06_bow'),('side','V06_side'),('top','V04_top'),('laser','V07_laser'),('turret','V07_turret'),('drive','V07_drive'),('radiator','V07_radiator'),('service','V07_service'),('portal','V04_portal'),('laser_inside','V07_laser_inside')]
times={};projection={}
if len(args)>1:
 requested=set(args[1].split(','));views=[v for v in views if v[0] in requested]
from bpy_extras.object_utils import world_to_camera_view
points={'L':[0,-850,65],'T1':[-633,-310,208],'T2':[633,-310,208],'P1':[-360,-705,-90],'P2':[360,-705,-90],'S':[300,-330,180],'ENTRY':[180,-817,-6],'BOW':[0,870,0],'STERN':[0,-900,0]}
for n,c in views:
 o.hide_render=n not in ['side','drive','service','laser_inside'];start=time.monotonic();cam=bpy.data.objects[c]
 render(cam,out/(n+'.png'));times[n]=time.monotonic()-start
 projection[n]={k:list(world_to_camera_view(sc,cam,Vector(p))) for k,p in points.items()}
# A removable outer-shell view reveals the actual guide assembly without altering the saved model.
saved_visibility={ob.name:ob.hide_render for ob in bpy.data.objects}
for ob in bpy.data.objects:
 if ob.type=='MESH':ob.hide_render=not ob.name.startswith(('laser.','ext.laser.','design.laser.'))
o.hide_render=False;start=time.monotonic();render(bpy.data.objects['V07_laser'],out/'laser_mechanism.png');times['laser_mechanism']=time.monotonic()-start
for ob in bpy.data.objects:ob.hide_render=saved_visibility[ob.name]
# Color the four module families in a transient render copy only.
colors={'L':mat('REVIEW laser',(.95,.25,.05)), 'T':mat('REVIEW turret',(.1,.5,1)), 'P':mat('REVIEW propulsion',(.1,.85,.55)), 'S':mat('REVIEW service',(.9,.7,.1))}
for ob in bpy.data.objects:
 if ob.type!='MESH':continue
 n=ob.name;key='L' if n.startswith(('laser.','ext.laser.','design.laser.')) else 'T' if n.startswith(('weapon.','ext.weapon.','design.turret.')) else 'P' if n.startswith(('next.drive.','design.drive.')) else 'S' if n.startswith(('ext.radiator.','ext.belly_service.','design.radiator.','design.belly_service.')) else None
 if key:
  ob.data=ob.data.copy();ob.data.materials.clear();ob.data.materials.append(colors[key])
o.hide_render=False;start=time.monotonic();render(bpy.data.objects['V06_stern'],out/'modules.png');times['modules']=time.monotonic()-start
(out/'times.json').write_text(json.dumps({'seconds':times,'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'settings':'Cycles CPU 24 samples 1500x1050; transient underside fill and module color pass only'},indent=2));(out/'projection.json').write_text(json.dumps(projection,indent=2))
