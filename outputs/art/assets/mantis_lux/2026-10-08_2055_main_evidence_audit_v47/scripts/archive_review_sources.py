"""Bounded official source capture only. No Blender or geometry evaluation."""
from pathlib import Path
import hashlib, json, time, urllib.request
ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').exists())
RUN = Path(__file__).resolve().parents[1]
COMMIT = '9e2066aef7ef'
PATHS = [
    'source/blender/makesrna/intern/rna_object.cc',
    'source/blender/makesdna/DNA_object_types.h',
    'source/blender/python/intern/bpy_rna.cc',
    'source/blender/blenlib/intern/math_rotation_c.cc',
    'source/blender/blenkernel/intern/object.cc',
    'source/blender/blenkernel/intern/object_update.cc',
    'source/blender/blenlib/intern/math_matrix_c.cc',
    'source/blender/python/mathutils/mathutils_Matrix.cc',
]
started = time.monotonic()
out = RUN / 'data/source_archive'
out.mkdir(exist_ok=False)
records = []
for source in PATHS:
    url = 'https://raw.githubusercontent.com/blender/blender/' + COMMIT + '/' + source
    row = {'url': url, 'source_path': source, 'build_revision_locator': COMMIT,
           'binary_equivalence': 'unknown; no build attestation or instruction verification'}
    try:
        if time.monotonic() - started > 110:
            raise TimeoutError('Overall source capture budget reached')
        with urllib.request.urlopen(url, timeout=10) as response:
            content = response.read(3 * 1024 * 1024 + 1)
            if len(content) > 3 * 1024 * 1024:
                raise ValueError('Source file exceeds 3MiB cap')
            row.update(http_status=response.status, response_url=response.url)
        target = out / Path(source).name
        with target.open('xb') as f:
            f.write(content)
        row.update(path=str(target.relative_to(ROOT)), sha256=hashlib.sha256(content).hexdigest(),
                   bytes=len(content), status='retrieved_exact_revision_URL')
    except Exception as exc:
        row.update(status='unknown', error=type(exc).__name__ + ': ' + str(exc))
    records.append(row)
result = {'files': records, 'seconds': time.monotonic() - started,
          'scope': 'Four entry classes and direct dependencies; no search fallbacks or retries',
          'geometry_runs': 0, 'Blender_runs': 0, 'precision_proven': False}
with (RUN / 'data/source_archive_index.json').open('x') as f:
    json.dump(result, f, indent=2)
print(json.dumps(result, indent=2))
