"""One neutral-only provenance capture. No setter, angle loop, geometry solver or save."""
from pathlib import Path
import sys,json,hashlib,time,platform,ctypes,struct,os,resource,traceback
sys.dont_write_bytecode=True
import bpy
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1];B38=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_1821_main_mount_correction2_v38'
sys.path.insert(0,str(B38/'scripts'));from scene_records import snapshot
T=time.monotonic();out={'capture_kind':'E0 neutral-only provenance, no numeric accuracy claims','errors':[],'unknowns':[]}
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for c in iter(lambda:f.read(1024*1024),b''):h.update(c)
 return h.hexdigest()
def write(n,d):
 with (RUN/'data'/n).open('x') as f:json.dump(d,f,indent=2,allow_nan=False)
def plain(v):
 if isinstance(v,bytes):return v.decode('utf8',errors='replace')
 if isinstance(v,(str,int,float,bool,type(None))):return v
 try:return [plain(x) for x in v]
 except TypeError:return repr(v)
def channels(o):return {'parent':o.parent.name if o.parent else None,'rotation_mode':o.rotation_mode,'location':list(o.location),'rotation_euler':list(o.rotation_euler),'rotation_quaternion':list(o.rotation_quaternion),'scale':list(o.scale),'delta_location':list(o.delta_location),'delta_rotation_euler':list(o.delta_rotation_euler),'delta_scale':list(o.delta_scale),'matrix_basis':[list(r) for r in o.matrix_basis],'matrix_parent_inverse':[list(r) for r in o.matrix_parent_inverse],'matrix_world':[list(r) for r in o.matrix_world],'constraints':[c.type for c in o.constraints],'animation_data_present':o.animation_data is not None}
def uuid_from_header(address):
 if not address:return {'status':'unknown_null_header'}
 head=ctypes.string_at(address,32);magic,cpu,subcpu,typ,ncmds,cmdsize,flags,reserved=struct.unpack('<8I',head)
 if magic!=0xfeedfacf or cmdsize>1048576 or ncmds>16384:return {'status':'unknown_header_format_or_bound','magic':hex(magic)}
 data=ctypes.string_at(address+32,cmdsize);pos=0
 for _ in range(ncmds):
  if pos+8>len(data):return {'status':'unknown_truncated_commands'}
  command,size=struct.unpack_from('<II',data,pos)
  if size<8 or pos+size>len(data):return {'status':'unknown_invalid_command_size'}
  if command==0x1b and size>=24:return {'status':'matched_loaded_image_UUID','uuid_hex':data[pos+8:pos+24].hex(),'cpu_type':cpu,'cpu_subtype':subcpu}
  pos+=size
 return {'status':'unknown_no_LC_UUID'}
candidate=Path(bpy.data.filepath);before=None
try:
 request=json.loads((RUN/'data/registration_e0.json').read_text());expected=ROOT/request['candidate']['path']
 assert candidate.resolve()==expected.resolve();assert sha(candidate)==request['candidate']['sha256']
 write('capture_started.json',{'time':time.time(),'candidate':request['candidate'],'capture_attempt':1,'model_writes':False,'root_setter_calls':0})
 before=snapshot();write('neutral_snapshot_before.json',before)
 frozen=json.loads((B38/'data/reopened_snapshot_r3.json').read_text());out['neutral_snapshot_matches_B38_R3']=before==frozen
 if before!=frozen:out['errors'].append('neutral_snapshot_differs_from_frozen')
 attrs=['version','version_string','version_cycle','build_hash','build_branch','build_commit_date','build_commit_time','build_date','build_time','build_type','build_cflags','build_cxxflags','build_linkflags','build_platform','binary_path']
 out['blender_build']={}
 for name in attrs:
  try:out['blender_build'][name]={'status':'matched_runtime_attribute','value':plain(getattr(bpy.app,name))}
  except (AttributeError,TypeError) as e:out['blender_build'][name]={'status':'unknown_attribute_unavailable','reason':repr(e)}
 out['runtime']={'platform':platform.platform(),'uname':list(platform.uname()),'python':sys.version,'python_executable':sys.executable,'float_info':plain(sys.float_info),'ctypes_float_bytes':ctypes.sizeof(ctypes.c_float),'ctypes_double_bytes':ctypes.sizeof(ctypes.c_double),'byteorder':sys.byteorder,'binary_sha256':sha(Path(bpy.app.binary_path)),'environment_precision_claim':'Identity only; no libm ULP/FMA/denormal bound established'}
 out['build_options']={name:plain(getattr(bpy.app.build_options,name)) for name in dir(bpy.app.build_options) if not name.startswith('_') and isinstance(getattr(bpy.app.build_options,name),(bool,int,str))}
 meta=json.loads((ROOT/json.loads((B38/'data/dispatch.json').read_text())['module_manifest']['path']).read_text());ids=meta['roots']+meta['support_geometry_ids']+meta['body_rigid_only_ids'];out['owned_channels']={n:channels(bpy.data.objects[n]) for n in ids};out['object_count']=len(bpy.data.objects)
 prop=bpy.types.Object.bl_rna.properties['rotation_euler'];out['RNA_rotation_euler']={'identifier':prop.identifier,'type':prop.type,'subtype':prop.subtype,'array_length':prop.array_length,'description':prop.description,'RNA_metadata_is_not_storage_or_roundoff_proof':True}
 # Read current library identities and floating environment. Do not call sin/cos or change fenv.
 lib=ctypes.CDLL(None);images=[];out['symbol_origins']={}
 try:
  count=lib._dyld_image_count;count.argtypes=[];count.restype=ctypes.c_uint32
  names=lib._dyld_get_image_name;names.argtypes=[ctypes.c_uint32];names.restype=ctypes.c_char_p
  headers=lib._dyld_get_image_header;headers.argtypes=[ctypes.c_uint32];headers.restype=ctypes.c_void_p
  total=count();out['loaded_image_count']=total
  if total>8192:raise ValueError('Loaded-image metadata bound exceeded')
  for i in range(total):
   raw=names(i);name=raw.decode('utf8',errors='replace') if raw else ''
   if i!=0 and not any(s in name for s in ['libsystem_m','libSystem.','libsystem_c.','libsystem_platform.','libdyld.']):continue
   rec={'dyld_index':i,'path':name,'identity':uuid_from_header(headers(i))};p=Path(name)
   if p.is_file():rec['on_disk_sha256']=sha(p)
   else:rec['on_disk_sha256']=None;rec['disk_identity_note']='No standalone path; loaded UUID/path retained, possibly shared cache. No substitute library assumed.'
   images.append(rec)
 except (AttributeError,ValueError,OSError,struct.error) as e:out['unknowns'].append({'node':'dyld_library_identity','reason':repr(e)})
 out['relevant_loaded_images']=images
 class DlInfo(ctypes.Structure):_fields_=[('dli_fname',ctypes.c_char_p),('dli_fbase',ctypes.c_void_p),('dli_sname',ctypes.c_char_p),('dli_saddr',ctypes.c_void_p)]
 try:
  dladdr=lib.dladdr;dladdr.argtypes=[ctypes.c_void_p,ctypes.POINTER(DlInfo)];dladdr.restype=ctypes.c_int
  for name in ['sin','cos','sinf','cosf','fegetround']:
   try:
    fun=getattr(lib,name);info=DlInfo();found=dladdr(ctypes.cast(fun,ctypes.c_void_p),ctypes.byref(info));out['symbol_origins'][name]={'resolved':bool(found),'image':plain(info.dli_fname),'symbol':plain(info.dli_sname),'not_proof_of_Blender_callsite_or_error':True}
   except (AttributeError,OSError) as e:out['symbol_origins'][name]={'resolved':False,'reason':repr(e)}
 except (AttributeError,OSError) as e:out['unknowns'].append({'node':'dladdr','reason':repr(e)})
 try:
  getround=lib.fegetround;getround.argtypes=[];getround.restype=ctypes.c_int;out['floating_environment']={'fegetround_raw':getround(),'mapping_to_FE_constant':'requires matching header/ABI evidence; no constant assumed here','FMA_contract':'unknown','flush_to_zero_denormals':'unknown','trig_error_contract':'unknown'}
 except (AttributeError,OSError) as e:out['floating_environment']={'status':'unknown','reason':repr(e)}
 # Bounded app-bundle source inventory only. No network, global search or source execution.
 root=Path(bpy.app.binary_path).parent.parent/'Resources';wanted={'rna_object.cc','rna_object.c','math_rotation_c.cc','math_rotation.c','object.cc','object.c','mathutils_Matrix.cc','mathutils_Matrix.c','math_matrix_c.cc','math_matrix.c'};matches=[];entries=0;limited=False
 for directory,dirs,files in os.walk(root):
  dirs[:]=[d for d in dirs if d not in {'.git','__pycache__'}]
  entries+=len(dirs)+len(files)
  if entries>30000 or time.monotonic()-T>40:limited=True;break
  for name in files:
   if name in wanted:
    p=Path(directory)/name;matches.append({'path':str(p),'sha256':sha(p)})
 out['bundled_source_inventory']={'root':str(root),'entries_examined':entries,'cap_reached':limited,'matches':matches,'scope':'Only four entry classes and direct matrix helper source names in app Resources; no exhaustive/global search'}
except BaseException as e:out['errors'].append({'exception':repr(e),'traceback':traceback.format_exc()});traceback.print_exc()
finally:
 after=snapshot() if before is not None else None
 if after is not None:write('neutral_snapshot_after.json',after)
 out['protection']={'full_snapshot_unchanged':after==before if before is not None else None,'candidate_sha256_after':sha(candidate) if candidate.is_file() else None,'scene_saved':False,'root_setter_calls':0}
 if before is not None and after!=before:out['errors'].append('snapshot_changed')
 if candidate.is_file() and sha(candidate)!='fdd7299bd0f6db63ad80cac0d4c8c87657a7bac2b3738cc4145fdc84b9eac41a':out['errors'].append('candidate_sha_changed')
 out['script_seconds']=time.monotonic()-T;out['rss_bytes']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss;out['capture_completed']=not out['errors'];out['continuous_error_proven']=False
 write('e0_capture.json',out);print(json.dumps({'capture_completed':out['capture_completed'],'errors':out['errors'],'unknown_count':len(out['unknowns']),'seconds':out['script_seconds'],'Blender_build':out.get('blender_build'),'continuous_error_proven':False},indent=2),flush=True)
if out['errors']:raise RuntimeError('E0 capture failed; preserve evidence and do not retry')
