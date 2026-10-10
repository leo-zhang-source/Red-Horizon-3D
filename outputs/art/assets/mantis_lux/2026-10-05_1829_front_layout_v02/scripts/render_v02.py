import sys,time,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
args=sys.argv[sys.argv.index('--')+1:];folder=RUN/'renders/preview'/args[0];folder.mkdir(parents=True,exist_ok=True)
for n,pos,power,size in [('cargo',(-110,-280,-6.5),15000,45),('hangar',(180,-475,68),500000,180)]:
 d=bpy.data.lights.new('Interior '+n,'AREA');d.energy=power;d.shape='DISK';d.size=size;o=bpy.data.objects.new('Interior '+n,d);coll('presentation').objects.link(o);o.location=pos
stats={}
for cam in args[1:]:
 for c in bpy.data.collections:c.hide_render=False
 if cam in ['mission','maps']:
  for name in ['hull_upper','hull_armor','weapons','interior_roofs','map_roofs']:coll(name).hide_render=True
 if cam=='maps':
  for name in ['hull_lower','laser']:coll(name).hide_render=True
 start=time.monotonic();render(bpy.data.objects['CAM_'+cam],folder/(cam+'.png'));stats[cam]=time.monotonic()-start
 (folder/'times.json').write_text(json.dumps(stats,indent=2))
