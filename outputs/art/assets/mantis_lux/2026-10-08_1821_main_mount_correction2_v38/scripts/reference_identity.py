"""Type-aware exact reference identity; pure JSON, usable in Blender and static fixtures."""
def compare_reference(actual,expected):
    issues=[]
    common=('type','parent','matrix')
    for label,record in [('actual',actual),('expected',expected)]:
        for key in common:
            if key not in record:issues.append(label+' missing '+key)
        matrix=record.get('matrix')
        if not isinstance(matrix,list) or len(matrix)!=4 or any(not isinstance(row,list) or len(row)!=4 for row in matrix):issues.append(label+' invalid4x4 matrix')
    if issues:return issues
    for key in common:
        if actual[key]!=expected[key]:issues.append('different '+key)
    if actual['type']!=expected['type']:return issues
    typ=actual['type']
    if typ=='MESH':
        required=('materials','vertices','triangles')
        for label,record in [('actual',actual),('expected',expected)]:
            for key in required:
                if key not in record or not isinstance(record[key],list):issues.append(label+' missing/invalid mesh '+key)
            if any(key not in record or not isinstance(record[key],list) for key in required):continue
            if any(not isinstance(v,list) or len(v)!=3 for v in record['vertices']):issues.append(label+' invalid vertex shape')
            if any(not isinstance(t,list) or len(t)!=3 or any(not isinstance(i,int) or i<0 or i>=len(record['vertices']) for i in t) for t in record['triangles']):issues.append(label+' invalid triangle indices')
        if issues:return issues
        for key in required:
            if actual[key]!=expected[key]:issues.append('different '+key)
    elif typ=='EMPTY':
        for label,record in [('actual',actual),('expected',expected)]:
            for key in ['materials','vertices','triangles']:
                if record.get(key) not in (None,[]):issues.append(label+' EMPTY has '+key)
    else:issues.append('unsupported restoration reference type '+str(typ))
    return issues
