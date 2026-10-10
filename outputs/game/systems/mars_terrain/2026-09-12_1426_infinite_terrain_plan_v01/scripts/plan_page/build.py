#!/usr/bin/env python3
"""Assemble previews/plan_explained.html from page.css, body.html, seed_demo.js and figures.py output."""
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BATCH = HERE.parents[1]
HEAD = """<title>火星无限地表计划</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Sans+SC:wght@400;500;700;900&display=swap">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Martian+Mono:wght@400;600&display=swap">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Big+Shoulders+Stencil+Display:wght@800&display=swap">
"""


def main():
    subprocess.run([sys.executable, str(HERE / 'figures.py')], check=True)
    figs = BATCH / 'temp' / 'figures'
    body = (HERE / 'body.html').read_text(encoding='utf-8')
    body = re.sub(r'<!--FIG:(\w+)-->', lambda m: (figs / f'{m.group(1)}.svg').read_text(encoding='utf-8'), body)
    if '<!--FIG:' in body:
        raise SystemExit('unresolved figure placeholder')
    html = (HEAD + '<style>\n' + (HERE / 'page.css').read_text(encoding='utf-8') + '</style>\n' + body
            + '\n<script>\n' + (HERE / 'seed_demo.js').read_text(encoding='utf-8') + '</script>\n')
    out = BATCH / 'previews' / 'plan_explained.html'
    out.write_text(html, encoding='utf-8')
    print(out, len(html.encode('utf-8')), 'bytes')


if __name__ == '__main__':
    main()
