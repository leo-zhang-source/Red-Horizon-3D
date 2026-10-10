"""One registered three-view render of frozen B38. No model save or pose setter."""
from pathlib import Path
import sys,json,hashlib,time,platform,resource,traceback
sys.dont_write_bytecode=True
import bpy
from mathutils import Vector
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists())
RUN=Path(__file__).resolve().parents[1];B38=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_1821_main_mount_correction2_v38'
sys.path.insert(0,str(B38/'scripts'))
from scene_records import snapshot,scalar_rna,matrec
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for x in iter(lambda:f.read(1048576),b''):h.update(x)
    return h.hexdigest()
def write(n,x):
    with (RUN/'data'/n).open('x') as f:json.dump(x,f,indent=2,allow_nan=False)
def extras():
    return {'lights':{x.name:{'RNA':scalar_rna(x),'nodes':matrec(x)} for x in bpy.data.lights},'cameras':{x.name:{'RNA':scalar_rna(x),'dof':scalar_rna(x.dof)} for x in bpy.data.cameras if x.name!='B50_DIAGNOSTIC_CAMERA'},'image_settings':scalar_rna(bpy.context.scene.render.image_settings)}
def external_dependencies():
    result=[]
    for x in bpy.data.libraries:result.append({'kind':'library','name':x.name,'path':x.filepath})
    for x in bpy.data.images:
        if x.source in {'FILE','TILED','MOVIE','SEQUENCE'} and not x.packed_file and not x.packed_files:
            result.append({'kind':'unpacked_image','name':x.name,'path':x.filepath})
    for x in bpy.data.fonts:
        if x.filepath not in {'','<builtin>'} and not x.packed_file:result.append({'kind':'unpacked_font','name':x.name,'path':x.filepath})
    return result
T=time.monotonic();scene=bpy.context.scene;before=None;extra_before=None;temp=None;camera_data=None;original={};result={'views':[],'errors':[],'root_setters':0,'model_saves':0,'label':'Frozen candidate diagnostic, not accepted; continuous and internal checks incomplete'}
try:
    request=json.loads((RUN/'data/registration_preview.json').read_text());candidate=ROOT/request['candidate']['path']
    assert Path(bpy.data.filepath).resolve()==candidate.resolve() and sha(candidate)==request['candidate']['sha256']
    write('render_started.json',{'time':time.time(),'candidate':request['candidate'],'attempt':1})
    before=snapshot();extra_before=extras();write('snapshot_before.json',before);write('extended_before.json',extra_before)
    assert before==json.loads((B38/'data/reopened_snapshot_r3.json').read_text()),'Frozen snapshot mismatch'
    dependencies=external_dependencies();write('external_dependencies.json',dependencies)
    assert not dependencies,'Unbound external dependencies; stop before render'
    assert scene.render.engine=='CYCLES' and scene.cycles.device=='CPU' and scene.cycles.samples==20
    assert scene.render.resolution_x==1600 and scene.render.resolution_y==1100
    assert scene.render.image_settings.file_format=='PNG'
    assert 'B50_DIAGNOSTIC_CAMERA' not in bpy.data.objects and 'B50_DIAGNOSTIC_CAMERA' not in bpy.data.cameras
    assert 'V06_stern' in bpy.data.objects
    original={'camera':scene.camera,'resolution_percentage':scene.render.resolution_percentage,'filepath':scene.render.filepath}
    camera_data=bpy.data.cameras.new('B50_DIAGNOSTIC_CAMERA');temp=bpy.data.objects.new('B50_DIAGNOSTIC_CAMERA',camera_data);scene.collection.objects.link(temp)
    camera_data.type='ORTHO';camera_data.clip_start=2;camera_data.clip_end=15000
    scene.render.resolution_percentage=75
    for view in request['views']:
        if view['id']=='context':scene.camera=bpy.data.objects['V06_stern']
        else:
            temp.location=view['location'];temp.rotation_euler=(Vector(view['target'])-temp.location).to_track_quat('-Z','Y').to_euler();camera_data.ortho_scale=view['ortho_scale'];scene.camera=temp
        bpy.context.view_layer.update()
        current=snapshot();current['objects'].pop(temp.name)
        assert current['objects']==before['objects'] and current['materials']==before['materials'] and current['worlds']==before['worlds'],'Protected scene changed before view'
        current['presentation']['camera']=before['presentation']['camera']
        for key in ('resolution_percentage','filepath'):current['presentation']['render'][key]=before['presentation']['render'][key]
        assert current['presentation']==before['presentation'],'Protected presentation changed'
        assert extras()==extra_before,'Original camera/light/image RNA changed'
        output=RUN/'renders/preview'/(view['id']+'.png');assert not output.exists();scene.render.filepath=str(output)
        record={'id':view['id'],'label':result['label'],'camera_name':scene.camera.name,'camera_matrix':[list(r) for r in scene.camera.matrix_world],'camera_RNA':scalar_rna(scene.camera.data),'render':scalar_rna(scene.render),'cycles':scalar_rna(scene.cycles),'view_settings':scalar_rna(scene.view_settings),'display_settings':scalar_rna(scene.display_settings),'original_protection_before_render':True}
        start=time.monotonic();bpy.ops.render.render(write_still=True);record['seconds']=time.monotonic()-start
        assert output.is_file() and output.stat().st_size>0,'PNG missing'
        record.update(path=str(output.relative_to(ROOT)),sha256=sha(output),bytes=output.stat().st_size);result['views'].append(record);write(view['id']+'_render.json',record)
        print('VIEW_COMPLETE',view['id'],record['seconds'],flush=True)
except BaseException:
    result['errors'].append(traceback.format_exc());traceback.print_exc()
finally:
    if original:
        scene.camera=original['camera'];scene.render.resolution_percentage=original['resolution_percentage'];scene.render.filepath=original['filepath']
    if temp is not None:bpy.data.objects.remove(temp,do_unlink=True)
    if camera_data is not None:bpy.data.cameras.remove(camera_data)
    bpy.context.view_layer.update()
    after=snapshot() if before is not None else None;extra_after=extras() if extra_before is not None else None
    write('snapshot_after.json',after);write('extended_after.json',extra_after)
    result.update(full_snapshot_unchanged=after==before if before is not None else False,extended_unchanged=extra_after==extra_before if extra_before is not None else False,temporary_camera_remaining='B50_DIAGNOSTIC_CAMERA' in bpy.data.objects or 'B50_DIAGNOSTIC_CAMERA' in bpy.data.cameras,seconds=time.monotonic()-T,rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,runtime={'Blender':bpy.app.version_string,'platform':platform.platform(),'python':sys.version},candidate_sha256_after=sha(Path(bpy.data.filepath)))
    result['completed']=len(result['views'])==3 and not result['errors'] and result['full_snapshot_unchanged'] and result['extended_unchanged'] and not result['temporary_camera_remaining'] and result['candidate_sha256_after']==request['candidate']['sha256']
    write('render_result.json',result);print(json.dumps({'completed':result['completed'],'views':len(result['views']),'seconds':result['seconds']}),flush=True)
if not result['completed']:raise RuntimeError('Diagnostic incomplete; preserve output and no automatic retry')
