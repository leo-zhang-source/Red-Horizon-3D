#!/usr/bin/env python3
"""Read-only audit of the selected publication files; never prints secret values."""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').exists())
RUN = Path(__file__).resolve().parents[1]

def git_files(*args):
    return set(filter(None, subprocess.check_output(['git', 'ls-files', '-z', *args], cwd=ROOT).decode().split('\0')))

selected = git_files('--cached') | git_files('--others', '--exclude-standard')
baseline = json.loads((RUN / 'data/source_baseline.json').read_text())
secret_patterns = {
    'github_token': r'\bgh[pousr]_[A-Za-z0-9]{30,}\b',
    'github_pat': r'\bgithub_pat_[A-Za-z0-9_]{50,}\b',
    'openai_key': r'\bsk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{32,}\b',
    'aws_access_key': r'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b',
    'private_key': r'-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----',
    'slack_token': r'\bxox[baprs]-[A-Za-z0-9-]{20,}\b',
    'credential_url': r'https?://[^\s/\"\'<>:@]+:[^\s/\"\'<>@]{6,}@',
    'credential_assignment': r'''(?i)(?:api[_-]?key|access[_-]?token|client[_-]?secret|password)\s*[=:]\s*["'][^"'\n]{12,}["']''',
}
compiled = {k: re.compile(v) for k, v in secret_patterns.items()}
findings, broken_links, large_git_candidates = [], [], []
total = 0
text_count = 0
for rel in sorted(selected):
    p = ROOT / rel
    total += p.lstat().st_size
    if p.is_symlink():
        target = p.resolve()
        if not target.is_relative_to(ROOT):
            broken_links.append({'path': rel, 'reason': 'outside_repository'})
        else:
            t = str(target.relative_to(ROOT))
            if t not in selected and not any(x.startswith(t + '/') for x in selected):
                broken_links.append({'path': rel, 'reason': 'target_not_published'})
        continue
    if p.stat().st_size >= 50 * 1024 * 1024:
        large_git_candidates.append(rel)
    data = p.read_bytes()
    if b'\0' in data[:8192]:
        continue
    try:
        content = data.decode('utf-8')
    except UnicodeDecodeError:
        continue
    text_count += 1
    for name, pattern in compiled.items():
        for match in pattern.finditer(content):
            findings.append({'path': rel, 'line': content.count('\n', 0, match.start()) + 1, 'kind': name})

missing_runtime, checked_refs = [], 0
project = ROOT / 'godot_project'
for rel in sorted(selected):
    p = ROOT / rel
    if not rel.startswith('godot_project/') or p.suffix not in ('.tscn', '.tres', '.godot', '.import', '.gd'):
        continue
    content = p.read_text()
    if p.suffix == '.gd':
        refs = re.findall(r'''(?:load|preload)\(\s*["'](res://[^"']+)["']\s*\)''', content)
    else:
        refs = re.findall(r'''(?:path|run/main_scene|source_file)="(res://[^"]+)"''', content)
    if p.suffix == '.godot':
        refs += re.findall(r'''="\*(res://[^"]+)"''', content)
    for ref in refs:
        if ref.startswith('res://.godot/'):
            continue
        checked_refs += 1
        target = project / ref.removeprefix('res://')
        if str(target.relative_to(ROOT)) not in selected:
            missing_runtime.append({'from': rel, 'resource': ref})

changed_game = [rel for rel, sha in baseline['game_files'].items()
                if not (ROOT / rel).is_file() or hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() != sha]
omitted_game = sorted(set(baseline['game_files']) - selected)
control_unchanged = hashlib.sha256((ROOT / 'config/blender_workflow_control.json').read_bytes()).hexdigest() == baseline['inputs']['config/blender_workflow_control.json']
links_unchanged = all((ROOT / 'current' / n).is_symlink() and str((ROOT / 'current' / n).readlink()) == target
                      for n, target in baseline['current_links'].items())
result = {'selected_file_count': len(selected), 'selected_bytes': total, 'scanned_text_files': text_count,
          'credential_findings': findings, 'broken_published_symlinks': broken_links,
          'files_at_least_50_mib': large_git_candidates, 'runtime_references_checked': checked_refs,
          'missing_runtime_references': missing_runtime, 'game_files_in_baseline': len(baseline['game_files']),
          'changed_game_files': changed_game, 'omitted_game_files': omitted_game,
          'production_control_unchanged': control_unchanged, 'current_links_unchanged': links_unchanged,
          'limitations': ['Pattern scan is not a guarantee that all confidential data is detected.',
                         'Static resource scan cannot prove arbitrary dynamically constructed paths or runtime behavior.',
                         'No model production, visual acceptance, or human gameplay testing is performed.']}
result['passed'] = not any([findings, broken_links, large_git_candidates, missing_runtime, changed_game, omitted_game]) and control_unchanged and links_unchanged
(RUN / 'data/upload_audit.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(result, ensure_ascii=False, indent=2))
sys.exit(0 if result['passed'] else 1)
