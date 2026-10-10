#!/usr/bin/env python3
"""Local, append-only project journal. No game edits or automatic claims of fixes."""
from pathlib import Path
import argparse, datetime, hashlib, json, re, subprocess, sys, fcntl
ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').exists())
DEFAULT = ROOT / 'docs/learning'

def append(path, text):
    with path.open('a', encoding='utf-8') as out: out.write(text)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--store', type=Path, default=DEFAULT)
    sub=parser.add_subparsers(dest='action',required=True)
    sync=sub.add_parser('sync');sync.add_argument('--runtime-dir',type=Path,default=Path.home()/'Library/Application Support/Godot/app_userdata/Red Horizon 3D/logs')
    run=sub.add_parser('run');run.add_argument('--log',type=Path,required=True);run.add_argument('--timeout',type=int,default=300);run.add_argument('command',nargs=argparse.REMAINDER)
    run.add_argument('--blender-task', help='Existing outer Mantis task ID; not a new authorization')
    note=sub.add_parser('record');note.add_argument('--kind',choices=['error','lesson'],required=True);note.add_argument('--title',required=True);note.add_argument('--detail',required=True);note.add_argument('--evidence',required=True);note.add_argument('--status',default='已核实')
    args=parser.parse_args();store=args.store.resolve();store.mkdir(parents=True,exist_ok=True)
    # Serialize concurrent editor/session and scheduled updates.
    with (store/'journal.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        state_path=store/'state.json';state=json.loads(state_path.read_text()) if state_path.exists() else {'seen':[],'runs':[]}
        seen=set(state['seen']);added=[]
        for name,title in [('ERROR_LOG.md','错误与修复记录'),('LESSONS.md','完成批次与可复用经验')]:
            if not (store/name).exists():append(store/name,f'# {title}\n\n自动捕获只证明事件出现，不自动判定根因或已修复。人工确认的结论带来源。\n')
        def record(kind,title,detail,evidence,status='待核实',identity=None):
            key=hashlib.sha256((identity or kind+title+detail+evidence).encode()).hexdigest()
            if key in seen:return
            seen.add(key);stamp=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
            filename='ERROR_LOG.md' if kind=='error' else 'LESSONS.md'
            # Escape headings/code fences in untrusted log text so they remain quoted data.
            quoted='\n'.join('> '+line for line in str(detail).replace('\x00','').splitlines())
            append(store/filename,f'\n## {stamp} · {title}\n\n- 状态：{status}\n- 证据：{evidence}\n- 编号：`{key[:12]}`\n\n{quoted}\n')
            added.append({'kind':kind,'title':title,'id':key[:12]})
        def scan_log(path):
            path = path.resolve()
            if not path.exists():return
            for line in path.read_text(errors='replace').splitlines():
                if 'EXPECTED_TEST_ONLY:' in line:continue
                if re.search(r'(^|\s)(SCRIPT ERROR:|ERROR:|WARNING:|Traceback \(most recent call last\):)',line):
                    # Accept the earlier relative-path identity without repeating old MD entries.
                    if path.is_relative_to(ROOT):
                        legacy = 'log:'+str(path.relative_to(ROOT))+':'+line
                        if hashlib.sha256(legacy.encode()).hexdigest() in seen:
                            seen.add(hashlib.sha256(('log:'+str(path)+':'+line).encode()).hexdigest())
                            continue
                    record('error','命令／引擎日志',line,str(path),identity='log:'+str(path)+':'+line)
        exit_code=0
        if args.action=='record':record(args.kind,args.title,args.detail,args.evidence,args.status)
        elif args.action=='run':
            args.log = args.log.resolve()
            command=args.command[1:] if args.command and args.command[0]=='--' else args.command
            if not command:parser.error('run needs a command after --')
            args.log.parent.mkdir(parents=True,exist_ok=True)
            from blender_workflow_guard import preflight
            rejection = preflight(ROOT, command, args.log, args.blender_task)
            # Exclusive creation keeps failed and successful attempts separately reviewable.
            with args.log.open('x') as log:
                try:
                    if rejection:
                        exit_code=3
                        log.write('WORKFLOW_BLOCKED: '+rejection+'\n')
                        record('error', '建模命令未获外层流程放行', rejection, str(args.log), status='执行前已拦截')
                    else:
                        result=subprocess.run(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,timeout=args.timeout)
                        exit_code=result.returncode
                except subprocess.TimeoutExpired:
                    exit_code=124;log.write('ERROR: command timed out\n')
                except OSError as error:
                    exit_code=127;log.write('ERROR: '+str(error)+'\n')
            scan_log(args.log)
            if exit_code:record('error','命令返回失败',f'exit_code={exit_code}',str(args.log))
        else:
            runtime=args.runtime_dir
            p=runtime/'runtime_errors.jsonl'
            if p.exists():
                for line in p.read_text(errors='replace').splitlines():
                    try:r=json.loads(line)
                    except json.JSONDecodeError:continue  # writer may be appending the last line
                    if r.get('project')!='Red Horizon 3D':continue
                    detail=r.get('message') or r.get('code','');evidence=f"{p}；{r.get('file')}:{r.get('line')}"
                    record('error','运行时自动捕获',detail,evidence,identity='runtime:'+str(r.get('time',''))+str(r.get('type'))+evidence+detail)
            # Includes parse/startup failures that occur before the autoload can register.
            for p in runtime.glob('godot*.log'):scan_log(p)
            registry=json.loads((ROOT/'docs/run_registry.json').read_text())
            for run_id,meta in registry['runs'].items():
                if run_id in state['runs']:continue
                # Historical runs are seeded by bootstrap below; only new completions are ingested.
                if not any(word in meta.get('status','') for word in ['complete','delivered','validated']):continue
                candidates=list((ROOT/'outputs').glob('**/'+run_id))
                if len(candidates)!=1:continue
                batch=candidates[0];evidence=[str(batch/p) for p in meta.get('primary_outputs',[]) if (batch/p).exists()]
                record('lesson','批次完成：'+meta.get('title',run_id),'已检测到登记完成。这里只记录完成事实；可复用经验须根据报告核实后补充。','；'.join(evidence),status='完成元数据已记录，经验待核实',identity='run:'+run_id)
                for p in (batch/'logs').glob('*.log'):scan_log(p)
                state['runs'].append(run_id)
        state['seen']=sorted(seen)
        tmp=state_path.with_suffix('.tmp');tmp.write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n');tmp.replace(state_path)
        print(json.dumps({'added':added,'exit_code':exit_code},ensure_ascii=False))
        return exit_code
if __name__=='__main__':sys.exit(main())
