"""One synthetic stage, launched only by the R02-A supervisor."""
import os, sys, json, hashlib, ctypes, signal, socket, fcntl, errno, resource, time
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parents[1])]
import a2
from a2 import check,encode,sha
from experiments.discovery_d02.isolation import restrict

check(os.uname().machine=='x86_64')
SEALS=15  # Linux F_SEAL_SEAL | SHRINK | GROW | WRITE
ADD_SEALS,GET_SEALS=1033,1034
GRANTS={'route':{'fixture'},'train':{'prefix'},'validation':{'artifact','validation'},
        'evaluation':{'artifact','evaluation','selection'}}


def payload(stage,authority,inputs):
    check(set(inputs)==GRANTS[stage],'allowlist')
    check(authority=='A-synthetic' and stage!='evaluation' or
          authority=='C-synthetic' and stage=='evaluation','stage')
    if stage=='route':
        check(sha(inputs['fixture'])==sha(a2.fixture()),'fixture')
        return a2.route(inputs['fixture'])
    if stage=='train':
        return a2.train(inputs['prefix'])
    art=inputs['artifact']
    if stage=='evaluation':
        check(inputs['selection']['phase']=='validation' and
              inputs['selection']['model_hash']==sha(art),'decision')
    return a2.score(art,inputs[stage],stage)


def main():
    parent=os.getppid()
    check(parent>1 and ctypes.CDLL(None).prctl(1,signal.SIGKILL,0,0,0)==0 and os.getppid()==parent)
    stage,authority,fd,digest=sys.argv[1:]
    restrict()
    from permitted import SYNTHETIC
    fd=int(fd)
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
    resource.setrlimit(resource.RLIMIT_CPU,(3300,3300))
    resource.setrlimit(resource.RLIMIT_AS,(1800<<20,1800<<20))
    check(len(os.sched_getaffinity(0))==1)
    check(sys.flags.isolated and sys.flags.dont_write_bytecode)
    if stage in ('train','validation','evaluation'):
        a2.load_libs()
    restrict(decoding=True)
    for attempt in [lambda:os.open('/dev/null',os.O_RDONLY),lambda:socket.socket(),lambda:os.fork()]:
        try:
            attempt()
        except OSError as err:
            check(err.errno==errno.EPERM)
        else:
            raise ValueError('sandbox')
    check(fcntl.fcntl(fd,GET_SEALS)&SEALS==SEALS)
    size=os.fstat(fd).st_size
    check(0<size<=4<<20)
    raw=os.pread(fd,size,0)
    os.close(fd)
    check(hashlib.sha256(raw).hexdigest()==digest,'descriptor')
    doc=json.loads(raw)
    check(doc['stage']==stage and doc['grant']==authority and doc['origin']==a2.A)
    if stage!='stress':
        check(set(doc['inputs'])==GRANTS[stage],'capabilities')
        for k,body in doc['inputs'].items():
            if k!='selection':
                check(sha(body) in SYNTHETIC[k],'nonfixture')
    if stage=='stress':
        check(authority=='A-synthetic')
        if doc['inputs']=='rss':
            pressure=bytearray(48<<20)
        if doc['inputs']=='cpu':
            while True:
                pass
        time.sleep(30)
        raise ValueError('timeout')
    out=payload(stage,authority,doc['inputs'])
    sys.stdout.buffer.write(encode({'binding':digest,'out':out,'denied':['open','socket','fork']}))


if __name__=='__main__':
    try:
        main()
    except BaseException as e:
        tb=e.__traceback__
        while tb.tb_next:
            tb=tb.tb_next
        print(type(e).__name__,tb.tb_lineno,file=sys.stderr)
        sys.exit(2)
