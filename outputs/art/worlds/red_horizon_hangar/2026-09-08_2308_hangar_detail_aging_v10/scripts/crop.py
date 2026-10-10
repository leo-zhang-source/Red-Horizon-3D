"""Crop and upscale a region so tiling artefacts can be judged at pixel scale."""
import sys
from pathlib import Path
import numpy as np
B = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(B / 'scripts'))
from sample_patch import read_png
from make_textures import write_png

src = Path(sys.argv[1])
y0, y1, x0, x1 = (int(v) for v in sys.argv[2:6])
scale = int(sys.argv[6]) if len(sys.argv) > 6 else 2
out = Path(sys.argv[7]) if len(sys.argv) > 7 else B / 'renders/concept/_crop.png'
a = read_png(src)[y0:y1, x0:x1]
a = np.repeat(np.repeat(a, scale, 0), scale, 1)
write_png(out, a)
print('CROP_OK', a.shape, out)
