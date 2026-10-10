import sys,math,time,resource,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent));from scene_records import *
sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=16;sc.cycles.use_denoising=True;sc.cycles.device='CPU';sc.render.resolution_x=1320;sc.render.resolution_y=990;sc.render.resolution_percentage=100
out=RUN/'renders/preview'/Path(bpy.data.filepath).stem;out.mkdir(parents=True,exist_ok=True)
views={
'hero':((1700,-2300,2300),(0,-60,45),2900),
'top':((0,0,3600),(0,0,0),2900),
'stern':((0,-3000,750),(0,-200,80),2850),
'side':((3000,-300,600),(0,-50,80),2250),
'belly':((1500,-2000,-1600),(0,-50,0),2850),
'propulsion':((710,-1130,300),(330,-626,30),670),
'laser':((260,-1060,267),(0,-785,114),370),
'turret':((847,-544,425),(633,-296,218),280),
'core':((450,-540,700),(0,-67.5,234),560),
'core_low':((350,-650,390),(0,-67.5,245),520),
'fin':((1060,-400,600),(758,-289,154),420),
'spine':((320,370,560),(0,375,160),720)}
sel=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else list(views)
fill=bpy.data.lights.new('B14.render_only_belly_fill','SUN');fill.energy=2;fo=bpy.data.objects.new(fill.name,fill);sc.collection.objects.link(fo);fo.rotation_euler=(math.pi,0,0)
metrics={}
for name in sel:
 loc,target,scale=views[name];d=bpy.data.cameras.new('B14.review.'+name);o=bpy.data.objects.new(d.name,d);sc.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.type='ORTHO';d.ortho_scale=scale;d.clip_end=15000;sc.camera=o;fo.hide_render=name!='belly';sc.render.filepath=str(out/(name+'.png'));t=time.monotonic();bpy.ops.render.render(write_still=True);metrics[name]=time.monotonic()-t
(out/('times_'+sel[0]+'.json')).write_text(json.dumps({'seconds':metrics,'rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'settings':'Cycles CPU 16 samples 1320x990; original lighting; belly-only temporary fill'},indent=2))
