"""In-memory synthetic filesystem/clock; never reads production geometry."""
import sys,json
sys.dont_write_bytecode=True
from independent_audit_r2 import audit,check_deadline
class FakePath:
    def __init__(self,path=''):self.path=path
    def __truediv__(self,x):return FakePath(self.path+'/'+str(x))
    def read_text(self):
        if self.path.endswith('/actual'):return '{"candidate":{}}'
        if self.path.endswith('/reference'):return '{"current":{}}'
        raise AssertionError('Unexpected synthetic path '+self.path)
scope={'actual_path':'actual','reference_path':'reference'}
result={'coordinate_checks':[],'mesh_checks':[]};root=FakePath();passed=[]
assert audit(root,root,scope,result,10,lambda:0)['status']=='limited_independent_arithmetic_checks_passed';passed.append('audit_within_deadline')
for name,clock in [('expired_at_entry',lambda:11),('expired_after_reads',iter([0,11]).__next__),('expired_at_exit',iter([0,0,11]).__next__)]:
    try:audit(root,root,scope,result,10,clock);raise AssertionError('Timeout accepted')
    except TimeoutError:passed.append(name)
try:check_deadline(270,lambda:270.000001);raise AssertionError('Late completion accepted')
except TimeoutError:passed.append('post_audit_deadline')
check_deadline(270,lambda:270);passed.append('inclusive_boundary')
print(json.dumps({'passed':len(passed),'fixtures':passed,'production_geometry_runs':0,'Blender_runs':0},indent=2))
