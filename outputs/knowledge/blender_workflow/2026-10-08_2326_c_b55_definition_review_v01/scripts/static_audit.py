"""C-owned bounded static binding audit; no geometry or producer execution."""
import ast
import hashlib
import json
import pathlib
import resource
import sys

ROOT = pathlib.Path(__file__).resolve().parents[5]
B = ROOT / 'outputs/art/assets/mantis_lux/2026-10-08_2301_protocol_definition_completion_v55'
OUT = pathlib.Path(__file__).resolve().parents[1] / 'data/static_audit.json'


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def main():
    fixed = json.loads((B / 'data/fixed_handoff.json').read_text())
    internal = []
    external = []
    for item in fixed['files']:
        p = ROOT / item['path']
        internal.append(dict(path=item['path'], exists=p.is_file(), sha_match=p.is_file() and sha(p) == item['sha256'], bytes_match=p.is_file() and p.stat().st_size == item['bytes']))
    for item in fixed['external_inputs']:
        p = pathlib.Path(item['path']) if item.get('absolute') else ROOT / item['path']
        external.append(dict(path=item['path'], exists=p.is_file(), sha_match=p.is_file() and sha(p) == item['sha256']))
    st = json.loads((B / 'data/static_audit.json').read_text())
    rm = json.loads((B / 'data/reference_map_66.json').read_text())
    ni = json.loads((B / 'data/namespace_inventory.json').read_text())
    schema = json.loads((B / 'data/schema.json').read_text())
    budget = json.loads((B / 'data/budget_impact.json').read_text())
    source = {}
    for entry in st['source_refs']:
        p = pathlib.Path(entry['path']) if pathlib.Path(entry['path']).is_absolute() else ROOT / entry['path']
        source[p.name] = (p, sha(p))
    ast_emits = []
    ast_pair = []
    for name, (p, _) in source.items():
        tree = ast.parse(p.read_text())
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            fun = node.func
            attr = fun.attr if isinstance(fun, ast.Attribute) else fun.id if isinstance(fun, ast.Name) else ''
            if attr == 'emit' and node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                ast_emits.append((name, node.lineno, node.args[0].value))
            if attr == 'pair_tree':
                ast_pair.append((name, node.lineno))
    declared_emits = [(x['site'].split(':')[0], int(x['site'].split(':')[1]), x['table']) for x in st['direct_emit_sites']]
    declared_pair = [(x['site'].split(':')[0], int(x['site'].split(':')[1])) for x in st['pair_tree_calls']]
    mapped_emits = [(x['site'].split(':')[0], int(x['site'].split(':')[1]), x['table']) for t in rm['tables'] for x in t['sites']]
    named = set(ni['names'])
    unknown_namespaces = sorted({f['namespace'] for t in rm['tables'] for f in t['reference_fields']} - named)
    duplicate_pointers = {t['table']: [p for p in set(x['pointer'] for x in t['reference_fields']) if sum(x['pointer'] == p for x in t['reference_fields']) > 1] for t in rm['tables']}
    duplicate_pointers = {k:v for k,v in duplicate_pointers.items() if v}
    tables = [t['table'] for t in rm['tables']]
    record = budget['record_bytes']; meta = budget['global_metadata_bytes']
    formula = sum(meta + t['maximum_records']*record + 3*record*(t['maximum_records']*record + meta) for t in budget['logical_tables'])
    result = dict(
        handoff_sha=sha(B / 'data/fixed_handoff.json'),
        internal_count=len(internal), internal_bad=[x for x in internal if not x['sha_match'] or not x['bytes_match']],
        external_count=len(external), external_bad=[x for x in external if not x['sha_match']],
        source_count=len(source), source_bad=[name for name,(p,digest) in source.items() if not any(x['path'].endswith('/'+name) and x['sha256']==digest for x in st['source_refs'])],
        ast_emit_count=len(ast_emits), declared_emit_count=len(declared_emits), map_site_count=len(mapped_emits),
        emit_missing=sorted(set(ast_emits)-set(declared_emits)), emit_extra=sorted(set(declared_emits)-set(ast_emits)),
        map_site_missing=sorted(set(ast_emits)-set(mapped_emits)), map_site_extra=sorted(set(mapped_emits)-set(ast_emits)),
        ast_pair_count=len(ast_pair), declared_pair_count=len(declared_pair),
        pair_missing=sorted(set(ast_pair)-set(declared_pair)), pair_extra=sorted(set(declared_pair)-set(ast_pair)),
        tables_count=len(tables), tables_unique=len(set(tables)), namespaces_count=len(named), reference_rules=sum(len(t['reference_fields']) for t in rm['tables']),
        unknown_namespaces=unknown_namespaces, duplicate_pointers=duplicate_pointers,
        stage_count=len(st['required_stages']), stage_unique=len(set(st['required_stages'])),
        schema_tables_mandatory='66' in schema['all_tables'] and 'mandatory' in schema['all_tables'], schema_stages_match=schema['all_stages']==st['required_stages'],
        budget_formula_calculated=formula, budget_formula_reported=budget['including_indexes_independent_demand'],
        peak_rss_raw=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    )
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('internal_bad','external_bad','source_bad','emit_missing','emit_extra','map_site_missing','map_site_extra','pair_missing','pair_extra','unknown_namespaces','duplicate_pointers')}, ensure_ascii=False))
    print('bad', {k: result[k] for k in ('internal_bad','external_bad','source_bad','emit_missing','emit_extra','map_site_missing','map_site_extra','pair_missing','pair_extra','unknown_namespaces','duplicate_pointers') if result[k]})
    assert len(internal)==43 and len(external)==60
    assert not any(result[k] for k in ('internal_bad','external_bad','source_bad','emit_missing','emit_extra','map_site_missing','map_site_extra','pair_missing','pair_extra','unknown_namespaces','duplicate_pointers'))
    assert result['schema_tables_mandatory'] and result['schema_stages_match']
    assert formula == budget['including_indexes_independent_demand']


if __name__ == '__main__':
    main()
