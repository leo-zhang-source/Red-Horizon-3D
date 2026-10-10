#!/usr/bin/env python3
"""Verify a separately downloaded GitHub clone without altering project sources."""
from pathlib import Path
import argparse
import hashlib
import json
import subprocess
import sys

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').exists())
RUN = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('clone', type=Path)
args = parser.parse_args()
clone = args.clone.resolve()
baseline = json.loads((RUN / 'data/source_baseline.json').read_text())
mismatches = []
for rel, expected in baseline['game_files'].items():
    p = clone / rel
    if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != expected:
        mismatches.append(rel)
head = subprocess.check_output(['git', '-C', str(clone), 'rev-parse', 'HEAD'], text=True).strip()
remote_head = subprocess.check_output(['git', 'ls-remote', 'origin', 'refs/heads/main'], cwd=ROOT, text=True).split()[0]
checks = {}
for label, command in [('git_fsck', ['git', '-C', str(clone), 'fsck', '--full']),
                       ('lfs_fsck', ['git', '-C', str(clone), 'lfs', 'fsck'])]:
    result = subprocess.run(command, capture_output=True, text=True)
    checks[label] = {'exit_code': result.returncode, 'output': (result.stdout + result.stderr).strip()}
result = {'clone_commit': head, 'remote_main_commit': remote_head,
          'checked_game_files': len(baseline['game_files']), 'mismatches': mismatches,
          'checks': checks, 'passed': not mismatches and head == remote_head and all(x['exit_code'] == 0 for x in checks.values())}
(RUN / 'data/clone_verification.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(result, ensure_ascii=False, indent=2))
sys.exit(0 if result['passed'] else 1)
