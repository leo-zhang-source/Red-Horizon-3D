"""Output-only lossless scalar normalization; no geometry, thresholds or predicates."""
import json
import numpy as np

def native(value):
    if value is None or type(value) in (bool,int,float,str):return value
    if isinstance(value,np.generic):
        result=value.item()
        if type(result) not in (bool,int,float,str,type(None)):
            raise TypeError('Unsupported NumPy scalar preserving precision: '+str(value.dtype))
        return result
    if isinstance(value,(list,tuple)):return [native(v) for v in value]
    if isinstance(value,dict):
        if any(type(k) not in (str,int,float,bool,type(None)) for k in value):raise TypeError('Unsupported JSON mapping key type')
        return {k:native(v) for k,v in value.items()}
    raise TypeError('Unsupported JSON result type: '+type(value).__name__)

def encode_json(value,**kwargs):return json.dumps(native(value),**kwargs)
