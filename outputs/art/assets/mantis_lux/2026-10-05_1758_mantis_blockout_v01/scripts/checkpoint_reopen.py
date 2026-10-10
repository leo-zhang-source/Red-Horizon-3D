import bpy,json
from pathlib import Path
R=Path(__file__).resolve().parent.parent
checks={'checkpoint_name':Path(bpy.data.filepath).name=='mantis_lux_blockout_review.blend','hull_present':'hull.upper' in bpy.data.objects,'four_pivots':all('weapon.%d.yaw'%i in bpy.data.objects for i in range(4)),'core_present':'core.energy_column' in bpy.data.objects,'no_external_missing':not any(i.source=='FILE' and not i.packed_file and not Path(bpy.path.abspath(i.filepath)).exists() for i in bpy.data.images)}
(R/'data/checkpoint_reopen.json').write_text(json.dumps({'passed':all(checks.values()),'checks':checks,'objects':len(bpy.data.objects),'blender':bpy.app.version_string},indent=2));print(checks);assert all(checks.values())
