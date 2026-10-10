import sys,json,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
assert json.loads((RUN/'data/check_r3.json').read_text())['passed']
assert json.loads((RUN/'data/visual_review.json').read_text())['passed']
bpy.context.scene.camera=bpy.data.objects['V03_exterior'];save(RUN/'models/checkpoints/mantis_lux_v03_review.blend')
print('FULL_CHECKPOINT_SAVED')
