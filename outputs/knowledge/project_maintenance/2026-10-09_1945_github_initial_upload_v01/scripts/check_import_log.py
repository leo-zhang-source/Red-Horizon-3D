#!/usr/bin/env python3
"""Record the actual import log result without treating a zero exit as sufficient."""
from pathlib import Path
import json
import re
import sys

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').exists())
RUN = Path(__file__).resolve().parents[1]
log = RUN / 'logs/10_clone_godot_import.log'
content = log.read_text(errors='replace')
errors = [line for line in content.splitlines() if re.search(r'(?:^|\s)(?:SCRIPT ERROR:|ERROR:|Parse Error:)', line)]
warnings = [line for line in content.splitlines() if 'WARNING:' in line]
cache = RUN / 'temp/remote_clone/godot_project/.godot'
result = {'godot_version': (RUN / 'logs/04_godot_version.log').read_text().strip(),
          'mode': 'headless editor resource import in a fresh remote clone',
          'import_cache_created': cache.is_dir(), 'error_lines': errors,
          'warning_lines': warnings, 'passed': cache.is_dir() and not errors,
          'limitations': 'Resource import only. Visual rendering, gameplay, full-screen performance, and Windows were not tested.'}
(RUN / 'data/godot_import_verification.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(result, ensure_ascii=False, indent=2))
sys.exit(0 if result['passed'] else 1)
