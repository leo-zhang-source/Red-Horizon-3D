#!/usr/bin/env python3
"""Down-sample this batch's engine screenshots to JPEG for the HTML report (renders/preview/web/)."""
from pathlib import Path
from PIL import Image

BATCH = Path(__file__).resolve().parents[1]
SRC, OUT = BATCH / 'renders/preview', BATCH / 'renders/preview/web'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for png in sorted(SRC.glob('*.png')):
        im = Image.open(png).convert('RGB')
        width = 1280 if png.stem.startswith('14_') else 960
        if im.width > width:
            im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
        dest = OUT / (png.stem + '.jpg')
        im.save(dest, 'JPEG', quality=82, optimize=True, progressive=True)
        print(dest.name, im.size, f'{dest.stat().st_size // 1024} KB')
    # View 06 was placed inside the power cabinet: its lower 210 px is the cabinet lid, not the scene.
    bench = Image.open(SRC / '06_toolbench.png').convert('RGB').crop((0, 0, 1280, 510))
    bench = bench.resize((960, round(510 * 960 / 1280)), Image.LANCZOS)
    bench.save(OUT / '06_toolbench_crop.jpg', 'JPEG', quality=82, optimize=True, progressive=True)
    print('06_toolbench_crop.jpg', bench.size)


if __name__ == '__main__':
    main()
