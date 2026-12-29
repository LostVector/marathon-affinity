"""Manual, session-only Marathon watcher. No startup registration."""
import ctypes as c
import json, os, pathlib, sys, time
root=pathlib.Path(__file__).resolve().parent
pause=root/'watch.paused'
stop=root/'watch.stop'
status=root/'watch.status'
k=c.WinDLL('kernel32',use_last_error=True)
k.CreateMutexW.restype=k.CreateToolhelp32Snapshot.restype=c.c_void_p
mutex_name='Local\\Go2MarathonWatcherV2'
def log(text):
    line=time.strftime('%Y-%m-%d %H:%M:%S ')+text
    with (root/'Marathon-watch.log').open('a',encoding='utf8') as f: print(line,file=f)
    status.write_text(line,encoding='utf8')

class Process(c.Structure):
    _fields_=[('size',c.c_uint),('usage',c.c_uint),('pid',c.c_uint),('heap',c.c_size_t),
              ('rest',c.c_uint*5),('name',c.c_wchar*260)]

def game():
    snap=k.CreateToolhelp32Snapshot(2,0)
    if snap==c.c_void_p(-1).value:return None
    h=c.c_void_p(snap)
    try:
        p=Process();p.size=c.sizeof(p)
        ok=k.Process32FirstW(h,c.byref(p));found=[]
        while ok:
            if p.name.lower()=='marathon.exe':found.append(p.pid)
            ok=k.Process32NextW(h,c.byref(p))
        if len(found)!=1:return None
        k.OpenProcess.restype=c.c_void_p
        handle=c.c_void_p(k.OpenProcess(0x1000,False,found[0]))
        if not handle:return None
        try:
            ticks=(c.c_ulonglong*4)()
            if k.GetProcessTimes(handle,*[c.byref(ticks,i*8) for i in range(4)]):
                return found[0],ticks[0]
        finally:k.CloseHandle(handle)
    finally:k.CloseHandle(h)

def threads(pid):
    snap=k.CreateToolhelp32Snapshot(4,0)
    if snap==c.c_void_p(-1).value:return ''
    h=c.c_void_p(snap)
    try:
        t=(c.c_uint*7)();t[0]=28
        ok=k.Thread32First(h,t);ids=[]
        while ok:
            if t[3]==pid:ids.append(str(t[2]))
            t[0]=28
            ok=k.Thread32Next(h,t)
        return ','.join(ids)
    finally:k.CloseHandle(h)


import runpy
cpu=runpy.run_path(str(root/'Marathon.py'))
state=cpu['state']
ALL, FAST = cpu['verify']()

def candidate(mask, process_mask):
    return 0 < mask < process_mask and not (mask & ~process_mask)


def topology_description():
    if FAST == ALL:
        return 'Windows reports one CPU efficiency class. Observation only.'
    return 'Fast logical CPUs: ' + str([i for i in range(64) if FAST & (1 << i)])

def allowed(pid):
    k.OpenProcess.restype=c.c_void_p
    h=c.c_void_p(cpu['check'](k.OpenProcess(0x1000,False,pid)))
    try:
        process,system=c.c_size_t(),c.c_size_t()
        cpu['check'](k.GetProcessAffinityMask(h,c.byref(process),c.byref(system)))
        return process.value
    finally:k.CloseHandle(h)


def scan(session):
    process_mask = allowed(session[0])
    raw=threads(session[0])
    if not raw:return None
    candidates=[]
    for tid in map(int,raw.split(',')):
        h=k.OpenThread(0x800,False,tid)
        if not h:return None
        handle=c.c_void_p(h)
        try:
            if k.GetProcessIdOfThread(handle)!=session[0]:return None
            birth,_,mask=cpu['read'](handle)
            if candidate(mask, process_mask):
                candidates.append((tid,birth,mask,process_mask))
        finally:k.CloseHandle(handle)
    if len(candidates)==1:return candidates[0]

def active(session):
    if FAST == ALL or not state.exists():return False
    pid,tid,birth,_=json.loads(state.read_text())
    if pid!=session[0]:return False
    h=k.OpenThread(0x800,False,tid)
    if not h:return False
    handle=c.c_void_p(h)
    try:
        a,_,m=cpu['read'](handle)
        return k.GetProcessIdOfThread(handle)==pid and a==birth and m==FAST
    finally:k.CloseHandle(handle)

def apply(session,key):
    tid,birth,mask,process_mask=key
    if FAST == ALL or process_mask != ALL or not (mask & ~FAST):return False
    if game()!=session or pause.exists() or stop.exists():return False
    if active(session):return True
    if cpu['verify']()!=(ALL,FAST) or allowed(session[0])!=ALL:return False
    if scan(session) != key:return False
    h=c.c_void_p(cpu['check'](k.OpenThread(0x820,False,tid)))
    try:
        if k.GetProcessIdOfThread(h)!=session[0]:return False
        a,_,m=cpu['read'](h)
        if (a,m)!=(birth,mask):return False
        tmp=state.with_suffix('.watchtmp')
        tmp.write_text(json.dumps([session[0],tid,birth,mask]))
        if stop.exists() or pause.exists() or game()!=session:return False
        tmp.replace(state)
        old=cpu['check'](k.SetThreadAffinityMask(h,FAST))
        try:
            if old!=mask or cpu['read'](h)[2]!=FAST:raise ValueError('Affinity changed during verification')
        except Exception:
            cpu['check'](k.SetThreadAffinityMask(h,old))
            raise
        log('Verified thread %d on fast cores. Waiting for next launch.'%tid)
        return True
    finally:k.CloseHandle(h)

def monitor():
    log(topology_description())
    if c.sizeof(c.c_void_p)!=8:raise ValueError('Requires 64-bit Python')
    done=current=key=reported=None
    paused=False
    log('Running. Waiting for Marathon.')
    while not stop.exists():
        if pause.exists():
            if not paused:log('Paused. Existing affinity unchanged.')
            paused=True;current=key=None;time.sleep(1);continue
        if paused:log('Resumed.');paused=False
        session=game()
        if session!=current:
            current=session;key=reported=None
            log('Scanning for a unique restricted thread.' if session else 'Waiting for next launch.')
        if not session or session==done:time.sleep(1);continue
        try:
            if active(session):
                done=session;log('Already applied. Waiting for next launch.');continue
            row = scan(session)
            now = time.monotonic()
            if row is None:
                key = None
            elif row != key or now - last_sample > 2.5:
                key = row
                first_sample = last_sample = now
            else:
                last_sample = now
                if now - first_sample >= 6:
                    tid, _, mask, process_mask = key
                    if FAST == ALL or process_mask != ALL or not (mask & ~FAST):
                        if key != reported:
                            log(f'Observed thread {tid} with mask {mask:#x} '
                                f'(process mask {process_mask:#x}).')
                            reported = key
                    elif apply(session, key):
                        done = session
        except (OSError,ValueError) as exc:
            log('Check failed: '+str(exc));key=None;time.sleep(4)
        time.sleep(1)

def undo():
    session=game()
    if not session or not active(session):
        print('No saved active change for the current game.')
        return
    pid,tid,birth,mask=json.loads(state.read_text())
    if not candidate(mask,ALL):raise ValueError('Invalid saved affinity')
    h=c.c_void_p(cpu['check'](k.OpenThread(0x820,False,tid)))
    try:
        a,_,m=cpu['read'](h)
        if k.GetProcessIdOfThread(h)!=pid or (a,m)!=(birth,FAST):raise ValueError('Thread changed')
        cpu['check'](k.SetThreadAffinityMask(h,mask))
        if cpu['read'](h)[2]!=mask:raise ValueError('Restore not verified')
        state.unlink()
        print('Restored original affinity.')
    finally:k.CloseHandle(h)

if __name__=='__main__':
    if sys.argv[1:]==['topology']:
        print(topology_description())
        sys.exit()
    if sys.argv[1:]==['undo']:
        pause.touch()
        undo()
        sys.exit()
    if sys.argv[1:]:sys.exit('Usage: python Watch.py [topology|undo]')
    mutex=k.CreateMutexW(None,False,mutex_name)
    if not mutex or c.get_last_error()==183:sys.exit()
    try:
        stop.unlink(missing_ok=True);pause.unlink(missing_ok=True)
        monitor()
    except Exception as e:log('Error: '+str(e))
    finally:log('Stopped. Existing affinity unchanged.')
