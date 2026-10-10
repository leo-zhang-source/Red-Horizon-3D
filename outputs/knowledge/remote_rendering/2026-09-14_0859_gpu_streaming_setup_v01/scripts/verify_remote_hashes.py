#!/usr/bin/env python3
"""Compare SHA-256 of every file in the GPU box's godot_project (minus .godot) with a sync manifest.

Usage: verify_remote_hashes.py <sync_manifest.json> <out.json>
Exit 0 when nothing from the manifest is missing or different on the box; extras are reported
separately because the box's own import may create files the Mac copy does not have.
"""
from pathlib import Path
import base64, json, subprocess, sys

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').exists())
sys.path.insert(0, str(ROOT / 'tools'))
import gpu_remote as g  # noqa: E402

REMOTE = g.PRELUDE + r'''
$base = Join-Path $R 'godot_project'
$h = @{}
Get-ChildItem $base -Recurse -File | ForEach-Object {
  $rel = $_.FullName.Substring($base.Length + 1).Replace('\', '/')
  if (-not $rel.StartsWith('.godot/')) { $h[$rel] = (Get-FileHash -Algorithm SHA256 -LiteralPath $_.FullName).Hash.ToLower() }
}
'RH_JSON ' + ($h | ConvertTo-Json -Compress)
'''


def main():
    manifest = json.loads(Path(sys.argv[1]).read_text())['files']
    out = Path(sys.argv[2])
    encoded = base64.b64encode(REMOTE.encode('utf-16-le')).decode()
    p = subprocess.run(['ssh', '-o', 'BatchMode=yes', g.HOST, f'powershell -NoProfile -NonInteractive -EncodedCommand {encoded}'],
                       capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=300)
    for line in g._stderr_lines(p.stderr):
        print(line)
    payload = next((l[len('RH_JSON '):] for l in p.stdout.splitlines() if l.startswith('RH_JSON ')), None)
    if p.returncode or payload is None:
        print(p.stdout)
        print(f'ERROR: remote hashing failed (exit {p.returncode})')
        return 1
    remote = json.loads(payload)
    missing = sorted(set(manifest) - set(remote))
    extra = sorted(set(remote) - set(manifest))
    changed = sorted(k for k in set(manifest) & set(remote) if manifest[k] != remote[k])
    result = {'manifest_files': len(manifest), 'remote_files': len(remote), 'identical': len(manifest) - len(missing) - len(changed),
              'missing_on_box': missing, 'changed_on_box': changed, 'extra_on_box': extra}
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        print(f'ERROR: refusing to overwrite {out}')
        return 1
    out.write_text(json.dumps(result, ensure_ascii=False, indent=1) + '\n')
    print(f"manifest {len(manifest)} | box {len(remote)} | identical {result['identical']} | "
          f"missing {len(missing)} | changed {len(changed)} | extra {len(extra)}")
    for label, items in (('changed', changed), ('missing', missing), ('extra', extra)):
        for k in items[:20]:
            print(f'  {label}: {k}')
    return 1 if missing or changed else 0


if __name__ == '__main__':
    sys.exit(main())
