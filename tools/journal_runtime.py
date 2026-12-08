"""Short journal metadata transactions and bounded exact-group supervision.
No resource scheduler or host sandbox. Detached/new-session descendants are outside
this process-group contract. Unknown group exit freezes subsequent run admission.
"""
from contextlib import contextmanager
from pathlib import Path
import fcntl,json,os,signal,subprocess,time,uuid
TERM_GRACE=.50
KILL_CONFIRM=2.0
QUERY_TIMEOUT=.20
POLL=.05
LOCK_METRICS=[]

@contextmanager
def transaction(store):
    store.mkdir(parents=True,exist_ok=True)
    with (store/'journal.lock').open('a') as lock:
        began=time.monotonic();deadline=began+.50
        while True:
            try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);break
            except BlockingIOError:
                if time.monotonic()>=deadline:raise TimeoutError('journal metadata lock unavailable')
                time.sleep(.005)
        acquired=time.monotonic()
        try:yield
        finally:
            released=time.monotonic();fcntl.flock(lock,fcntl.LOCK_UN)
            LOCK_METRICS.append({'wait_s':acquired-began,'held_s':released-acquired})
            if released-acquired>.20:raise TimeoutError('metadata lock held more than .20s')

def atomic(path,value):
    tmp=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
    with tmp.open('w',encoding='utf-8') as f:
        json.dump(value,f,ensure_ascii=False,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
    tmp.replace(path)

def control(store):
    p=store/'runtime_control.json'
    return json.loads(p.read_text()) if p.exists() else {'blocked':False}

def group_rows(pgid):
    began=time.monotonic()
    cp=subprocess.run(['/bin/ps','-axo','pid=,ppid=,pgid=,stat='],text=True,capture_output=True,timeout=QUERY_TIMEOUT,check=True)
    rows=[]
    for line in cp.stdout.splitlines():
        a=line.split()
        if len(a)!=4:raise ValueError('malformed process table')
        pid,ppid,group=map(int,a[:3])
        if group==pgid:rows.append({'pid':pid,'ppid':ppid,'pgid':group,'stat':a[3]})
    if time.monotonic()-began>QUERY_TIMEOUT:raise TimeoutError('full group query exceeded budget')
    return rows

def stop_group(proc,query=group_rows):
    receipt={'pid':proc.pid,'pgid':proc.pid,'actions':[],'confirmed':False,'started':time.monotonic()}
    try:
        # Query even if leader has exited: descendants may still own the group.
        rows=query(proc.pid)
        if rows:
            try:os.killpg(proc.pid,signal.SIGTERM);receipt['actions'].append('TERM')
            except ProcessLookupError:pass
        deadline=time.monotonic()+TERM_GRACE
        while time.monotonic()<deadline:
            proc.poll();rows=query(proc.pid)
            if not rows:receipt['confirmed']=True;break
            time.sleep(POLL)
        if not receipt['confirmed']:
            try:os.killpg(proc.pid,signal.SIGKILL);receipt['actions'].append('KILL')
            except ProcessLookupError:pass
            deadline=time.monotonic()+KILL_CONFIRM
            while time.monotonic()<deadline:
                proc.poll();rows=query(proc.pid)
                if not rows:receipt['confirmed']=True;break
                time.sleep(POLL)
        receipt['remaining']=rows
    except (OSError,ValueError,subprocess.SubprocessError) as e:receipt['error']=repr(e)
    receipt.update(exitcode=proc.poll(),finished=time.monotonic())
    return receipt

def execute(store,command,log,timeout,rejection=None,query=group_rows,popen=subprocess.Popen,cwd=None):
    """One operation receipt; no stale journal state crosses command execution."""
    op_id=uuid.uuid4().hex
    receipt_path=store/'operations'/(op_id+'.json')
    receipt_path.parent.mkdir(parents=True,exist_ok=True)
    stops=store/'stops';stops.mkdir(exist_ok=True)
    receipt={'id':op_id,'command':command,'log':str(log),'status':'registered','admission_closed':False,'started':time.time()}
    proc=None;out=None;code=127;closed=False
    try:
        # Exclusive log reservation and store admission serialize only startup.
        with transaction(store):
            if control(store).get('blocked') or any(stops.glob('*.active')) or any(stops.glob('*.pending')):
                receipt.update(status='rejected',reason='store has unconfirmed stopped group');atomic(receipt_path,receipt)
                return 125,receipt
            try:out=log.open('x')
            except FileExistsError:
                receipt.update(status='rejected',reason='exclusive log already exists');atomic(receipt_path,receipt)
                return 1,receipt
            if rejection:
                out.write('WORKFLOW_BLOCKED: '+rejection+'\n');code=3
                receipt.update(status='guard_rejected',exitcode=code,admission_closed=True);atomic(receipt_path,receipt)
                return code,receipt
            proc=popen(command,cwd=cwd,stdout=out,stderr=subprocess.STDOUT,start_new_session=True)
            receipt.update(status='running',pid=proc.pid,pgid=proc.pid);atomic(receipt_path,receipt)
        limit=time.monotonic()+timeout
        while proc.poll() is None:
            if time.monotonic()>=limit:raise subprocess.TimeoutExpired(command,timeout)
            time.sleep(min(POLL,max(0,limit-time.monotonic())))
        code=proc.returncode
        # A completed leader is insufficient evidence of complete group exit.
        rows=query(proc.pid)
        if rows:
            receipt['reason']='leader exited with group members'
            code=125
            raise RuntimeError('leader left process group members')
        receipt.update(status='completed',exitcode=code,confirmed=True,admission_closed=True)
    except BaseException as e:
        if isinstance(e,KeyboardInterrupt):code=130
        elif isinstance(e,subprocess.TimeoutExpired):code=124
        elif isinstance(e,OSError):code=127
        else:code=125
        receipt.update(status='stop_requested',reason=repr(e),admission_closed=False)
        # Freeze new admissions before signalling or waiting. Clear only our token
        # after all own group members are confirmed gone; another fault stays blocked.
        pending=stops/(op_id+'.pending')
        active=stops/(op_id+'.active')
        try:
            # Emergency hint denies future entrants even if the metadata lock is
            # unavailable. It is NOT the linearization point of admission closure.
            with pending.open('x') as marker:
                marker.write(op_id);marker.flush();os.fsync(marker.fileno())
            quiescent=False
            try:
                with transaction(store):
                    # Same transaction as the final admission check and Popen.
                    pending.rename(active)
                    receipt.update(status='stopping',admission_closed=True,
                                   admission_closed_at=time.time())
                    atomic(receipt_path,receipt)
                    quiescent=True
            except TimeoutError as lock_error:
                receipt.update(admission_quiescence_unknown=True,
                               admission_error=repr(lock_error))
            # Cleanup still runs after failure to obtain the admission barrier.
            if proc is not None:
                cleanup=stop_group(proc,query=query);receipt['cleanup']=cleanup
                exited=cleanup['confirmed']
            else:exited=True
            confirmed=exited and quiescent
            if confirmed:active.rename(stops/(op_id+'.confirmed'))
            receipt.update(status='stopped' if confirmed else 'stop_unconfirmed',
                           confirmed=confirmed,group_exit_confirmed=exited,exitcode=code)
            if not confirmed:code=125;receipt['exitcode']=125
        except BaseException as cleanup_error:
            receipt.update(status='stop_unconfirmed',confirmed=False,cleanup_error=repr(cleanup_error),exitcode=125);code=125
        if out:out.write('ERROR: '+receipt['reason']+'\n')
    finally:
        if out:out.flush();out.close()
        receipt['finished']=time.time()
        # Per-operation path is single-writer; does not hold global metadata lock.
        atomic(receipt_path,receipt)
    return code,receipt
