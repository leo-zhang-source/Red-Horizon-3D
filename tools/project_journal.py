#!/usr/bin/env python3
"""Local append-only journal: short metadata transactions, bounded own-group run."""
from pathlib import Path
import argparse,datetime,hashlib,json,re,sys
from journal_runtime import transaction,atomic,execute,LOCK_METRICS
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists())
DEFAULT=ROOT/'docs/learning'

def append(path,text):
    with path.open('a',encoding='utf-8') as out:out.write(text)

def note(kind,title,detail,evidence,status='待核实',identity=None,legacy_identity=None):
    key=hashlib.sha256((identity or kind+title+detail+evidence).encode()).hexdigest()
    stamp=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
    quoted='\n'.join('> '+line for line in str(detail).replace('\x00','').splitlines())
    body=f'\n## {stamp} · {title}\n\n- 状态：{status}\n- 证据：{evidence}\n- 编号：`{key[:12]}`\n\n{quoted}\n'
    return {'kind':kind,'title':title,'key':key,'body':body,'legacy':hashlib.sha256(legacy_identity.encode()).hexdigest() if legacy_identity else None}

def scan_log(path):
    path=path.resolve();records=[]
    if not path.exists():return records
    for line in path.read_text(errors='replace').splitlines():
        if 'EXPECTED_TEST_ONLY:' in line:continue
        if re.search(r'(^|\s)(SCRIPT ERROR:|ERROR:|WARNING:|Traceback \(most recent call last\):)',line):
            legacy='log:'+str(path.relative_to(ROOT))+':'+line if path.is_relative_to(ROOT) else None
            records.append(note('error','命令／引擎日志',line,str(path),identity='log:'+str(path)+':'+line,legacy_identity=legacy))
    return records

def commit(store,records,run_ids):
    added=[]
    # No command, scanning, hashing, discovery, or waiting while holding this lock.
    with transaction(store):
        state_path=store/'state.json'
        state=json.loads(state_path.read_text()) if state_path.exists() else {'seen':[],'runs':[]}
        seen=set(state['seen']);runs=set(state['runs'])
        for filename,title in [('ERROR_LOG.md','错误与修复记录'),('LESSONS.md','完成批次与可复用经验')]:
            if not (store/filename).exists():append(store/filename,f'# {title}\n\n自动捕获只证明事件出现，不自动判定根因或已修复。人工确认的结论带来源。\n')
        for record in records:
            key=record['key']
            if key in seen:continue
            if record.get('legacy') in seen:seen.add(key);continue
            append(store/('ERROR_LOG.md' if record['kind']=='error' else 'LESSONS.md'),record['body'])
            seen.add(key);added.append({'kind':record['kind'],'title':record['title'],'id':key[:12]})
        state['seen']=sorted(seen);state['runs']=sorted(runs|set(run_ids))
        atomic(state_path,state)
    return added

def status_is_complete(status):
    # Each positive whole token is independent; an immediately preceding "not"
    # negates that token. Other failure/pending qualifiers describe its scope.
    if not isinstance(status,str):return False
    tokens=re.findall(r'[a-z0-9]+',status.casefold())
    return any(token in {'complete','completed','delivered','validated'} and
               (i==0 or tokens[i-1]!='not') for i,token in enumerate(tokens))

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--store',type=Path,default=DEFAULT)
    sub=parser.add_subparsers(dest='action',required=True)
    sync=sub.add_parser('sync');sync.add_argument('--runtime-dir',type=Path,default=Path.home()/'Library/Application Support/Godot/app_userdata/Red Horizon 3D/logs')
    run=sub.add_parser('run');run.add_argument('--log',type=Path,required=True);run.add_argument('--timeout',type=int,default=300);run.add_argument('command',nargs=argparse.REMAINDER);run.add_argument('--blender-task');run.add_argument('--managed-task')
    sub.add_parser('managed-pause')
    record=sub.add_parser('record');record.add_argument('--kind',choices=['error','lesson'],required=True);record.add_argument('--title',required=True);record.add_argument('--detail',required=True);record.add_argument('--evidence',required=True);record.add_argument('--status',default='已核实')
    args=parser.parse_args();store=args.store.resolve();store.mkdir(parents=True,exist_ok=True)
    records=[];run_ids=[];exit_code=0;receipt=None
    if args.action=='managed-pause':
        from resource_runtime import pause_trial
        print(json.dumps(pause_trial(),ensure_ascii=False));return 0
    if args.action=='record':records.append(note(args.kind,args.title,args.detail,args.evidence,args.status))
    elif args.action=='run':
        args.log=args.log.resolve()
        if not args.managed_task:args.log.parent.mkdir(parents=True,exist_ok=True)
        command=args.command[1:] if args.command and args.command[0]=='--' else args.command
        if not command:parser.error('run needs a command after --')
        sys.path.insert(0,str(ROOT/'tools'))
        from blender_workflow_guard import preflight
        effective_task=args.managed_task or args.blender_task
        rejection=('conflicting task IDs' if args.managed_task and args.blender_task and args.managed_task!=args.blender_task else preflight(ROOT,command,args.log,effective_task))
        from resource_runtime import managed_rejection,execute as managed_execute
        rejection=rejection or managed_rejection(command,args.log,effective_task,args.blender_task)
        if effective_task:
            exit_code,receipt=managed_execute(store,command,args.log,args.timeout,effective_task,rejection=rejection,cwd=ROOT)
        else:
            exit_code,receipt=execute(store,command,args.log,args.timeout,rejection=rejection,cwd=ROOT)
        if rejection:records.append(note('error','建模命令未获外层流程放行',rejection,str(args.log),status='执行前已拦截'))
        if receipt.get('reason')!='exclusive log already exists':records.extend(scan_log(args.log))
        if exit_code:records.append(note('error','命令返回失败',f'exit_code={exit_code}',str(args.log)))
    else:
        runtime=args.runtime_dir;p=runtime/'runtime_errors.jsonl'
        if p.exists():
            for line in p.read_text(errors='replace').splitlines():
                try:r=json.loads(line)
                except json.JSONDecodeError:continue
                if r.get('project')!='Red Horizon 3D':continue
                detail=r.get('message') or r.get('code','');evidence=f"{p}；{r.get('file')}:{r.get('line')}"
                records.append(note('error','运行时自动捕获',detail,evidence,identity='runtime:'+str(r.get('time',''))+str(r.get('type'))+evidence+detail))
        for path in runtime.glob('godot*.log'):records.extend(scan_log(path))
        prior=json.loads((store/'state.json').read_text()) if (store/'state.json').exists() else {'runs':[]}
        registry=json.loads((ROOT/'docs/run_registry.json').read_text())
        for run_id,meta in registry['runs'].items():
            if run_id in prior['runs']:continue
            if not status_is_complete(meta.get('status','')):continue
            candidates=list((ROOT/'outputs').glob('**/'+run_id))
            if len(candidates)!=1:continue
            batch=candidates[0];evidence=[str(batch/q) for q in meta.get('primary_outputs',[]) if (batch/q).exists()]
            records.append(note('lesson','批次完成：'+meta.get('title',run_id),f"登记原始状态：{meta.get('status','')}。这只是元数据中的完成标记，不代表验收通过；可复用经验须根据报告核实后补充。",'；'.join(evidence),status='完成元数据已记录，经验待核实',identity='run:'+run_id))
            for path in (batch/'logs').glob('*.log'):records.extend(scan_log(path))
            run_ids.append(run_id)
    added=commit(store,records,run_ids)
    print(json.dumps({'added':added,'exit_code':exit_code,'metadata_locks':LOCK_METRICS,**({'operation':receipt['id'],'runtime_status':receipt['status']} if receipt else {})},ensure_ascii=False))
    return exit_code
if __name__=='__main__':sys.exit(main())
