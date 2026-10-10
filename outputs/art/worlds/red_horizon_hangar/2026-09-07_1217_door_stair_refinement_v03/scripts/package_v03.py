import bpy,os,json
SCRIPT_DIR=os.path.dirname(os.path.abspath(__file__))
RUN_DIR=os.path.dirname(SCRIPT_DIR)
sources=[('v03_修改与检查报告.md',os.path.join(RUN_DIR,'reports','v03_修改与检查报告.md')),('validation_v03.json',os.path.join(RUN_DIR,'data','validation_v03.json')),('change_report_v03.json',os.path.join(RUN_DIR,'data','change_report_v03.json')),('validate_v03.py',os.path.join(SCRIPT_DIR,'validate_v03.py')),('render_v03.py',os.path.join(SCRIPT_DIR,'render_v03.py'))]
for name,path in sources:
 text=bpy.data.texts.get('v03_'+name) or bpy.data.texts.new('v03_'+name);text.clear();text.write(open(path).read())
s=bpy.context.scene
assert sum(o.parent==bpy.data.objects['MaintenancePlatform_Access_Root'] for o in s.objects)==28
assert len([m for m in s.timeline_markers if m.camera])==5
assert bpy.data.objects['Review_DoorClearance_13x7'].hide_render
s['v03_DoorMinimumZ']=7.491287708282471;s['v03_ClearanceAudit']='PASS: X[-6.5,6.5], Y[-32,-20], Z[0,7]'
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(RUN_DIR,'models','Red_Horizon_ARES07_Aircraft_v03.blend'))
print('PACKAGED_V03',flush=True)
