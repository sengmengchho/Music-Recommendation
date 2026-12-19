"""Single-stage supervisor. Synthetic-only, bounded IPC and atomic receipts."""
import ctypes,hmac,os,sys,stat,hashlib,shutil,resource,json,time,signal,subprocess,fcntl,secrets
from pathlib import Path
from a2 import encode,sha,check,A,NAMES
from worker import GRANTS,SEALS,ADD_SEALS

HERE=Path(__file__).resolve().parent
G=1<<30
BASE=dict(wall=3600,cpu=3300,storage=2*G,free=8*G,rss=2*G)
SAFE={'route','train','validation'}
def available():
    return int(Path('/proc/meminfo').read_text().split('MemAvailable:')[1].split()[0])*1024


def swaps():
    return int(Path('/proc/vmstat').read_text().split('pswpout ')[1].split()[0])


def filehash(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def private(p,mode):
    s=p.lstat()
    check(s.st_uid==os.getuid() and stat.S_IMODE(s.st_mode)==mode and
          (stat.S_ISDIR(s.st_mode) if mode==0o700 else stat.S_ISREG(s.st_mode) and s.st_nlink==1),'mode')


def issue(secret,lock,scope='A-synthetic'):
    grant=dict(scope=scope,origin=A,lock=lock,nonce=secrets.token_hex(16))
    return grant,hmac.digest(secret,encode(grant),'sha256')


def claim(root,signed,lock,secret,scope='A-synthetic'):
    grant,mac=signed
    check(hmac.compare_digest(mac,hmac.digest(secret,encode(grant),'sha256')),'signature')
    private(root,0o700)
    check(scope in ('A-synthetic','C-synthetic') and grant==dict(scope=scope,origin=A,lock=lock,nonce=grant.get('nonce')) and
          len(grant['nonce'])==32 and all(c in '0123456789abcdef' for c in grant['nonce']),'authorization')
    token=root/('used-'+grant['nonce'])
    with token.open('xb') as f:
        private(token,0o600)
        f.write(encode(grant))
        f.flush()
        os.fsync(f.fileno())
    return filehash(token)


def usage():
    s=resource.getrusage(resource.RUSAGE_SELF)
    k=resource.getrusage(resource.RUSAGE_CHILDREN)
    return s.ru_utime+s.ru_stime+k.ru_utime+k.ru_stime


def resident(pid):
    raw=Path(f'/proc/{pid}/stat').read_text().rsplit(')',1)[1].split()
    return int(raw[21])*os.sysconf('SC_PAGE_SIZE'),(int(raw[11])+int(raw[12]))/os.sysconf('SC_CLK_TCK')


def space(root):
    return sum(p.lstat().st_size for p in root.iterdir())


def gate(now,limits):
    for k in ('wall','cpu','storage','rss'):
        check(now[k]<=limits[k],k)
    check(now['free']>=limits['free'],'free')
    check(now['swap']==0,'swap')


class Monitor:
    def __init__(self,root,**lower):
        private(root,0o700)
        self.root=root
        self.host=Path('/mnt')/os.environ['R02_HOST']
        check(self.host.parent==Path('/mnt') and self.host.is_mount(),'host')
        self.limits=BASE.copy()
        self.mem=available()
        check(self.mem>=4*G,'memory')
        self.limits['rss']=min(self.mem//2,2*G)
        for k,v in lower.items():
            check(k in ('wall','cpu','storage','rss') and 0<v<=self.limits[k])
            self.limits[k]=v
        self.t0=time.monotonic()
        self.c0=usage()
        self.s0=swaps()
        self.last=self.t0
        self.stats={'rss':0,'wall':0,'cpu':0,'storage':0,'swap':0,'free':int(os.environ['R02_FREE']),
                    'samples':0,'max_gap_ms':0,'available_at_start':self.mem}
        self.sample()

    def sample(self,pid=None,high=0):
        current=time.monotonic()
        delta=1000*(current-self.last)
        self.last=current
        self.stats['max_gap_ms']=max(self.stats['max_gap_ms'],delta)
        check(delta<=100,'interval')
        child,used=(0,0) if pid is None else resident(pid)
        if pid is not None:
            # Worker is a dedicated session leader. Stop on any subprocess.
            for task in Path(f'/proc/{pid}/task').iterdir():
                try:
                    check(not (task/'children').read_text().strip(),'child')
                except FileNotFoundError:
                    check(not task.exists(),'telemetry')
        rss=resident(os.getpid())[0]+max(high,child)
        values=dict(rss=rss,wall=current-self.t0,cpu=usage()-self.c0+used,
                    storage=space(self.root),swap=swaps()-self.s0)
        check(values['swap']==0,'swap')
        for k,v in values.items():
            self.stats[k]=max(self.stats[k],v)
        self.stats['free']=min(self.stats['free'],shutil.disk_usage(self.root).free,shutil.disk_usage(self.host).free)
        self.stats['samples']+=1
        gate(self.stats,self.limits)


def publish(mon,name,doc,interrupt=False):
    check(name in ('selection','evaluation','proof'),'destination')
    private(mon.root,0o700)
    tmp=mon.root/(name+'.part')
    dest=mon.root/(name+'.json')
    raw=encode(doc)
    mon.sample()
    check(space(mon.root)+len(raw)<=mon.limits['storage'],'storage')
    check(not tmp.exists() and not tmp.is_symlink(),'collision')
    try:
        with tmp.open('xb') as f:
            private(tmp,0o600)
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
        if interrupt:
            raise ValueError('publication')
        os.link(tmp,dest)
    finally:
        tmp.unlink(missing_ok=True)
    private(dest,0o600)
    mon.sample()
    return filehash(dest)


def run(mon,stage,inputs,grant='A-synthetic',cancel=None,corrupt=False):
    if stage!='stress':
        check(stage in GRANTS and set(inputs)==GRANTS[stage],'allowlist')
        check(stage in SAFE and grant=='A-synthetic' or stage=='evaluation' and grant=='C-synthetic','stage')
    else:
        check(inputs in ('cpu','wall','rss','cancel','storage'))
    raw=encode(dict(stage=stage,grant=grant,origin=A,inputs=inputs))
    check(len(raw)<=4<<20)
    digest=hashlib.sha256(raw).hexdigest()
    fd=ctypes.CDLL(None).memfd_create(b'synthetic',3)  # CLOEXEC, ALLOW_SEALING
    check(fd>=0,'memfd')
    try:
        os.fchmod(fd,0o600)
        check(os.write(fd,raw)==len(raw))
        fcntl.fcntl(fd,ADD_SEALS,SEALS)
        check(fcntl.fcntl(fd,1034)&SEALS==SEALS,'seals')
        mon.sample()
        p=subprocess.Popen([sys.executable,'-I','-B',str(HERE/'worker.py'),stage,grant,str(fd),
                            '0'*64 if corrupt else digest],pass_fds=(fd,),stdin=subprocess.DEVNULL,
                            start_new_session=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                            env={k:'1' for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS',
                            'ARROW_NUM_THREADS','NUMEXPR_NUM_THREADS','BLIS_NUM_THREADS')})
    finally:
        os.close(fd)
    result=bytearray()
    done=False
    try:
        os.set_blocking(p.stdout.fileno(),False)
        while True:
            block=p.stdout.read(65536)
            if block:
                result.extend(block)
            check(len(result)<=4<<20,'IPC')
            pid,status,ru=os.wait4(p.pid,os.WNOHANG)
            if pid:
                done=True
                p.returncode=os.waitstatus_to_exitcode(status)
                result.extend(p.stdout.read() or b'')
                mon.sample(high=ru.ru_maxrss*1024)
                check(len(result)<=4<<20,'IPC')
                check(p.returncode==0,'worker '+p.stderr.read(128).decode(errors='replace'))
                break
            mon.sample(p.pid)
            if cancel and cancel():
                raise ValueError('cancel')
            if not block:
                time.sleep(.008)
        msg=json.loads(result)
        check(msg['binding']==digest and msg['denied']==['open','socket','fork'],'receipt')
        return msg['out']
    finally:
        if not done:
            try:
                os.killpg(p.pid,signal.SIGKILL)
            except ProcessLookupError:
                pass
            p.wait(timeout=3)
        p.stdout.close()
        p.stderr.close()
        check(not Path(f'/proc/{p.pid}').exists(),'reap')
        try:
            os.killpg(p.pid,0)
        except ProcessLookupError:
            pass
        else:
            os.killpg(p.pid,signal.SIGKILL)
            raise ValueError('orphan')
