import bpy,json
from pathlib import Path
R=Path(__file__).resolve().parent.parent
checks={}
checks['file_reopened']=Path(bpy.data.filepath).name=='capability_sample.blend'
for frame in [1,30,60]:
 bpy.context.scene.frame_set(frame);bpy.context.view_layer.update()
 l=bpy.data.objects['sample.slide.-1'];r=bpy.data.objects['sample.slide.1']
 gap=(r.location.x-4.5)-(l.location.x+4.5)
 checks['gap_'+str(frame)]=gap>=-0.01
 checks['parent_'+str(frame)]=bpy.data.objects['sample.leaf.-1'].parent==l
checks['open_gap_18m']=abs(gap-18)<.001
checks['lift_travel_3m']=abs(bpy.data.objects['sample.lift'].location.z-3)<.001
checks['render_exists']=(R/'renders/preview/00_capability_sample.png').stat().st_size>20000
checks['no_missing_dependencies']=not any(i.source=='FILE' and not i.packed_file and not Path(bpy.path.abspath(i.filepath)).exists() for i in bpy.data.images)
(R/'data/sample_check.json').write_text(json.dumps({'passed':all(checks.values()),'checks':checks},indent=2));print(checks)
assert all(checks.values())
