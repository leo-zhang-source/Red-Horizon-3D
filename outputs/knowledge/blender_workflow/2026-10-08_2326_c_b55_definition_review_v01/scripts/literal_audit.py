"""C literal oracle against frozen Evidence.encode semantics; no producer imports."""
import collections
import hashlib
import importlib.util
import json
import pathlib
import resource
from fractions import Fraction

ROOT = pathlib.Path(__file__).resolve().parents[5]
B = ROOT / 'outputs/art/assets/mantis_lux/2026-10-08_2301_protocol_definition_completion_v55'
OUT = pathlib.Path(__file__).resolve().parents[1] / 'data/literal_audit.json'
spec = importlib.util.spec_from_file_location('b55_definition_model', B / 'scripts/definition_model.py')
model = importlib.util.module_from_spec(spec)
spec.loader.exec_module(model)


def old_default(x):
    if isinstance(x, Fraction):
        return [str(x.numerator), str(x.denominator)]
    if isinstance(x, tuple):
        return list(x)
    if isinstance(x, set):
        return sorted(x)
    raise TypeError(type(x).__name__)


def old_json(x):
    return json.loads(json.JSONEncoder(default=old_default, allow_nan=False, separators=(',', ':')).encode(x))


def check_case(x):
    expected = old_json(x)
    projected = model.legacy_projection(x)
    decoded = model.untyped(model.typed(projected))
    return expected == projected == decoded and model.equal(expected, decoded)


def rejected(fn):
    try:
        fn()
    except (model.Reject, TypeError, ValueError):
        return True
    return False


def main():
    cases = {
        'fraction_tuple_set': check_case({'f': Fraction(-7, 9), 't': (Fraction(1, 3), -0.0), 's': {Fraction(1, 4), Fraction(3, 4)}}),
        'numeric_keys': check_case({None: 'nil', True: 'yes', 2: 'two', -0.0: 'zero'}),
        'literal_reserved': check_case({'$q': ['null', {'$q': 'literal'}], 'a': [False, 1, 1.0, -0.0]}),
        'negative_zero_hex': model.typed(model.legacy_projection(-0.0)) == ['f64', '-0x0.0p+0'],
        'old_unsupported_bytes': rejected(lambda: old_json({'x': b'x'})) and rejected(lambda: model.legacy_projection({'x': b'x'})),
        'projection_key_collision_rejected': rejected(lambda: model.legacy_projection({1: 'int', '1': 'str'})),
    }
    # CPython JSONEncoder accepts tuple/list/dict subclasses; B55's prototype
    # rejects these. This is a boundary to close or prove absent in fixed emitters.
    Pair = collections.namedtuple('Pair', 'x y')
    subclass = Pair(1, 2)
    cases['old_tuple_subclass_accepted'] = old_json(subclass) == [1, 2]
    cases['b55_tuple_subclass_rejected'] = rejected(lambda: model.legacy_projection(subclass))
    unsigned = {'seq': 1, 'scope': 'a'*64, 'meta': 'b'*64, 'previous': '0'*64, 'payload': model.typed({'x': ['2', '3']})}
    canonical = json.dumps(unsigned, ensure_ascii=True, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('ascii')
    direct_sha = hashlib.sha256(canonical).hexdigest()
    row = model.row(unsigned)
    cases['five_field_hash_exact'] = row['sha256'] == direct_sha and model.verify_row(row)
    cases['lf_excluded_row_sha'] = hashlib.sha256(canonical+b'\n').hexdigest() != direct_sha
    cases['tamper_rejected'] = rejected(lambda: model.verify_row(dict(row, seq=2)))
    scopes = {'PA':[{'key':['PA'],'left':[],'right':[],'self':True}], 'HP':[]}
    cases['missing_whole_scope_rejected'] = rejected(lambda: model.verify_catalog(scopes, {'PA':[], 'HP':[]}))
    cases['missing_whole_table_rejected'] = rejected(lambda: model.verify_catalog(scopes, {'PA':scopes['PA']}))
    cases['empty_scope_accepted'] = model.stream(['PA'], [('begin','PA'),('end','PA')])
    cases['reopen_rejected'] = rejected(lambda: model.stream(['PA'], [('begin','PA'),('end','PA'),('begin','PA')]))
    marker = model.Marker()
    marker.op('stream_hash'); marker.op('control_identity'); marker.op('create_exclusive')
    cases['parse_before_fsync_rejected'] = rejected(lambda: marker.op('parse_geometry'))
    marker.op('fsync_file_and_directory'); marker.op('parse_geometry')
    cases['historical_marker_spent'] = rejected(lambda: model.Marker(history=True).op('create_exclusive'))
    result = {'cases': cases, 'peak_rss_raw': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
              'old_tuple_subclass_example': str(subclass), 'scope_fixture_bytes': len(json.dumps(scopes).encode())}
    OUT.write_text(json.dumps(result, indent=2, sort_keys=True)+'\n')
    print(json.dumps(result, sort_keys=True))
    assert all(cases.values())


if __name__ == '__main__':
    main()
