import bpy
from pathlib import Path
B=Path(__file__).resolve().parents[1]
bpy.data.objects['Camera_v05_03_Rear_Pair'].data.lens=32
for p in [B/'reports/Revision_v05.md',B/'data/validation.json',B/'scripts/build_v05.py']:
 t=bpy.data.texts.get(p.name) or bpy.data.texts.new(p.name);t.clear();t.write(p.read_text())
bpy.ops.wm.save_as_mainfile(filepath=str(B/'models/Red_Horizon_ARES07_Aircraft_v05.blend'))
