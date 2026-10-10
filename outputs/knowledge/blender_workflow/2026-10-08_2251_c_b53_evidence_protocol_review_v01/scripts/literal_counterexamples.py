"""Tiny independent protocol thought-experiments; not a production validator."""
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import resource
import signal

signal.alarm(300)
OUT = Path(__file__).resolve().parents[1] / "data/literal_counterexamples.json"
canonical = lambda x: json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(",",":"),allow_nan=False).encode("ascii")
sha = lambda x: hashlib.sha256(x).hexdigest()
old = json.loads(json.dumps({"id":"r","v":Fraction(1,2)},default=lambda q:[str(q.numerator),str(q.denominator)]))
new_typed = {"id":"r","v":{"$q":["1","2"]}}
new_untyped = {"id":"r","v":Fraction(1,2)}
legacy_projection = json.loads(json.dumps(new_untyped,default=lambda q:[str(q.numerator),str(q.denominator)]))

descriptor = {"version":1,"logical_table":"partition_pairs","registration_sha256":"a"*64,"schema_sha256":"b"*64,"binding":{}}
D = sha(canonical(descriptor))
scope_a = {"meta":D,"call":"partition","face_id":"A","root_left":[1],"root_right":[1]}
scope_b = {"meta":D,"call":"partition","face_id":"B","root_left":[2],"root_right":[2]}
def local_packet(scopes):
    catalog = [{"content":s,"sha256":sha(canonical(s))} for s in scopes]
    rows=[]; previous="0"*64
    for i,s in enumerate(scopes,1):
        unsigned={"seq":i,"scope":sha(canonical(s)),"meta":D,"previous":previous,"payload":{"id":"p","left":s["root_left"],"right":s["root_right"],"kind":"self_diagonal_or_reversed"}}
        digest=sha(canonical(unsigned)); rows.append(dict(unsigned,sha256=digest)); previous=digest
    raw=b"".join(canonical(row)+b"\n" for row in rows)
    return {"catalog_sha256":sha(canonical(catalog)),"row_file_sha256":sha(raw),"last_row_sha256":previous,"row_count":len(rows),"catalog_count":len(catalog)}

one=local_packet([scope_a]); two=local_packet([scope_a,scope_b])
result={
    "scope":"literal protocol illustration only; no B53 code, geometry or real tables executed",
    "fraction_old_json_value":old,
    "fraction_EP1_tagged_wire_value":new_typed,
    "fraction_EP1_untyped_value_repr":repr(new_untyped),
    "direct_expand_equals_old_json_value":new_untyped==old,
    "after_explicit_legacy_projection_equals_old_json_value":legacy_projection==old,
    "expected_scope_from_external_toy_source":["A","B"],
    "self_consistent_one_scope_packet":one,
    "self_consistent_two_scope_packet":two,
    "inference":"Both packets can close their own descriptor/catalog/row hashes. Only an independently bound expected-scope enumerator can reject the omission of B from the one-scope packet."
}
assert not result["direct_expand_equals_old_json_value"] and result["after_explicit_legacy_projection_equals_old_json_value"]
assert one["row_count"]==1 and two["row_count"]==2
assert resource.getrusage(resource.RUSAGE_SELF).ru_maxrss < 1024**3
OUT.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
print(json.dumps({"old_vs_direct_expand_equal":result["direct_expand_equals_old_json_value"],"legacy_projection_equal":result["after_explicit_legacy_projection_equals_old_json_value"],"scope_packet_counts":[one["row_count"],two["row_count"]]},ensure_ascii=False))
