import bpy,json,os,hashlib
from mathutils import Vector
from mathutils.bvhtree import BVHTree
RUN_DIR=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR=os.path.join(RUN_DIR,'data')
s=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get()
def geom(o):
 ev=o.evaluated_get(dg);me=ev.to_mesh();me.calc_loop_triangles();vs=[ev.matrix_world@v.co for v in me.vertices];ts=[tuple(t.vertices) for t in me.loop_triangles];ev.to_mesh_clear();return vs,ts
def bvh(o):
 vs,ts=geom(o);return BVHTree.FromPolygons(vs,ts,all_triangles=True)
def bounds(o):
 vs,_=geom(o);return [[min(v[i] for v in vs) for i in range(3)],[max(v[i] for v in vs) for i in range(3)]] if vs else None
p='MaintenancePlatform_Access_';t=bpy.data.objects[p+'TreadModule'];n=bpy.data.objects[p+'YellowNosing'];deck=bpy.data.objects['MaintenancePlatform_Port_Deck']
checks={};checks['tread_array']=[(m.count,list(m.constant_offset_displace)) for m in t.modifiers if m.type=='ARRAY'];checks['tread_bounds']=bounds(t);checks['nosing_bounds']=bounds(n);checks['deck_bounds']=bounds(deck)
checks['step_to_deck_top_difference']=abs(bounds(t)[1][2]-bounds(deck)[1][2]);checks['step_to_deck_horizontal_gap']=abs(bounds(t)[1][1]-bounds(deck)[0][1])
checks['stringer_to_tread_surface_intersections']={o.name:len(bvh(o).overlap(bvh(t))) for o in s.objects if o.name.startswith(p+'Stringer')}
checks['stringer_bounds']={o.name:bounds(o) for o in s.objects if o.name.startswith(p+'Stringer')}
checks['feet_bounds']={o.name:bounds(o) for o in s.objects if o.name.startswith(p+'GroundFoot')}
checks['center_x']={n:sum(bpy.data.objects[p+n+suf].matrix_world.translation.x for suf in ('','.001'))/2 for n in ('Handrail','MidRail','Stringer')}
checks['all_stair_objects_parented']=all(o.parent==bpy.data.objects[p+'Root'] for o in s.objects if o.name.startswith(p) and o.name!=p+'Root')
checks['clearance_guide']={'hide_render':bpy.data.objects['Review_DoorClearance_13x7'].hide_render,'bounds':bounds(bpy.data.objects['Review_DoorClearance_13x7'])}
# Broad-phase inventory across the entire scene, beyond just named door components.
others=[]
for o in s.objects:
 if o.type not in ('MESH','CURVE') or o.hide_render or o.name.startswith('Door_'):continue
 b=bounds(o)
 if b and all(b[1][i]>[-6.5,-32,.015][i] and b[0][i]<[6.5,-20,7][i] for i in range(3)):others.append({'name':o.name,'bounds':b})
checks['other_objects_broadphase_clearance_candidates']=others
# Panel-to-panel actual triangle test excludes their mounting rack: no unintended interpenetration.
panels=[bpy.data.objects[f'Door_Telescopic_{i:02d}_Assembly'] for i in range(1,7)]
panelhits=[]
for i,a in enumerate(panels):
 for b in panels[i+1:]:
  # All geometric parts in neighboring panel assemblies must occupy disjoint Y bands.
  amin=min(bounds(o)[0][1] for o in a.children);amax=max(bounds(o)[1][1] for o in a.children);bmin=min(bounds(o)[0][1] for o in b.children);bmax=max(bounds(o)[1][1] for o in b.children)
  if min(amax,bmax)>max(amin,bmin):panelhits.append([a.name,b.name])
checks['overlapping_panel_depth_bands']=panelhits
checks['loose_part_bounds']={o.name:bounds(o) for o in s.objects if o.name.startswith(('Door_DetachedRoller','Door_GroundedFragment','Door_RollerScrape'))}
checks['humans']=[o.name for o in s.objects if o.name.startswith('ScaleHuman_')]
open(os.path.join(DATA_DIR,'validation_v03.json'),'w').write(json.dumps(checks,indent=2,ensure_ascii=False))
assert not checks['humans'];assert not panelhits
assert checks['step_to_deck_top_difference']<1e-5 and checks['step_to_deck_horizontal_gap']<1e-5
assert all(v==0 for v in checks['stringer_to_tread_surface_intersections'].values()),checks['stringer_to_tread_surface_intersections']
assert all(abs(v+6.8)<1e-5 for v in checks['center_x'].values())
assert checks['all_stair_objects_parented']
assert all(b[0][0]>=6.7 and b[1][0]<=9.5 for b in checks['loose_part_bounds'].values())
open(os.path.join(DATA_DIR,'validation_v03.json'),'w').write(json.dumps(checks,indent=2,ensure_ascii=False))
print(json.dumps(checks,ensure_ascii=False),flush=True)
