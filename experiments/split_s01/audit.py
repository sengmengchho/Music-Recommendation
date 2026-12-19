"""S01 count-only development audit. No model, fit, scoring or file outputs."""
import sys,os,resource,time,signal,stat,hashlib,errno,json,shutil
from pathlib import Path
START=time.monotonic()
G=1<<30
def check(x):
    if not x:
        raise RuntimeError("S01 gate")
check(sys.version_info[:3]==(3,12,9) and sys.flags.dont_write_bytecode)
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
for key in ("OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","OMP_NUM_THREADS","NUMEXPR_NUM_THREADS","ARROW_NUM_THREADS"):
    check(os.environ.get(key)=="1")
for kind,n in [(resource.RLIMIT_CPU,840),(resource.RLIMIT_AS,2*G),(resource.RLIMIT_CORE,0),(resource.RLIMIT_FSIZE,0)]:
    resource.setrlimit(kind,(n,n))
signal.alarm(900)
os.umask(0o077)
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import pyarrow.compute as pc
from experiments.discovery_d02.isolation import restrict, identity
from src.preprocessing.finalize import SPLIT_SCHEMA
pa.set_cpu_count(1)
pa.set_io_thread_count(1)
PINS={"train":("a0bf9f8f9524e94eb8cb0edd80d781d1f842b6a4d29cc3e5882855ddca121058",6549970),
      "validation":("5ed0a849fcda96cefed716e15e2bf60ef78cad2c2fc02271856ce297c3168da3",60025)}
N=sum(n for _,n in PINS.values())
DAY=86400
def utc(s):
    return int(np.datetime64(s,'s').astype('int64'))
FENCE=utc('2026-11-03')
END=utc('2026-11-17')
INF=2**61
FIELDS=['user_id','timestamp','recording_msid','recording_mbid','direct_recording_key']
def open_inputs():
    base=Path.home()/'.local/share/music_recommendation/phase03'
    folder=base/'splits-v1'
    check(folder.resolve(strict=True)==folder)
    for d in [base,folder]:
        s=d.stat()
        check(s.st_uid==os.getuid() and not s.st_mode&0o022)
    check(stat.S_IMODE(base.stat().st_mode)==0o700)
    streams=[]
    for k in PINS:
        fd=os.open(folder/(k+'.parquet'),os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
        s=os.fstat(fd)
        check(stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and s.st_nlink==1 and not s.st_mode&0o022)
        streams.append((os.fdopen(fd,'rb'),identity(s)))
    return streams

def seal():
    restrict(decoding=True)
    try:
        os.open('/dev/null',os.O_RDONLY)
    except PermissionError as e:
        check(e.errno==errno.EPERM)
    else:
        raise RuntimeError("unsealed")

def decode(streams):
    for (f,stamp),(digest,n) in zip(streams,PINS.values(),strict=True):
        check(hashlib.file_digest(f,'sha256').hexdigest()==digest and stamp==identity(os.fstat(f.fileno())))
        f.seek(0)
    uid=np.empty(N,'i8')
    times=np.empty(N,'i8')
    item=np.empty(N,'i4')
    offset=0
    code={}
    links=[]
    for j,((f,stamp),(_,n)) in enumerate(zip(streams,PINS.values(),strict=True)):
        start=offset
        reader=pq.ParquetFile(f,pre_buffer=False)
        check(reader.schema_arrow.equals(SPLIT_SCHEMA) and reader.schema_arrow.metadata==SPLIT_SCHEMA.metadata and reader.metadata.num_rows==n)
        for b in reader.iter_batches(batch_size=32768,columns=FIELDS,use_threads=False):
            sl=slice(offset,offset+b.num_rows)
            offset+=b.num_rows
            uid[sl]=b.column(0).to_numpy()
            times[sl]=b.column(1).to_numpy()
            ms,mb,dr=b.column(2),b.column(3),b.column(4)
            def key(pre,a):
                return pc.binary_join_element_wise(pa.scalar(pre,pa.large_string()),a,pa.scalar('',pa.large_string()))
            expected=pc.coalesce(key('mbid:',mb),key('msid:',ms))
            check(not dr.null_count and dr.equals(expected))
            def encode(vals):
                enc=pc.dictionary_encode(vals)
                lut=np.array([code.setdefault(x,len(code)) for x in enc.dictionary.to_pylist()],dtype='i4')
                return lut[enc.indices.to_numpy()]
            item[sl]=encode(dr)
            both=pc.and_(pc.is_valid(ms),pc.is_valid(mb))
            if pc.any(both).as_py():
                links.append((np.flatnonzero(both.to_numpy(zero_copy_only=False))+sl.start,
                              encode(key('msid:',pc.filter(ms,both)))))
        check(offset-start==n and stamp==identity(os.fstat(f.fileno())))
        check((0 if j==0 else FENCE)<=times[start:offset].min()<=times[start:offset].max()<(FENCE if j==0 else END))
        f.close()
    check(offset==N and uid.min()>0)
    return uid,times,item,len(code),np.concatenate([r for r,_ in links]),np.concatenate([x for _,x in links])

def boundary(t):
    # Minimize summed absolute distances from 80% and 90%, with exact integer ties.
    n=len(t)
    g=np.flatnonzero(t[1:]!=t[:-1])+1
    if len(g)<2:
        return None
    a=np.abs(10*g-8*n)
    best=np.minimum.accumulate(a)
    j=int(np.argmin(best[:-1]+np.abs(10*g[1:]-9*n)))+1
    return int(g[np.argmin(a[:j])]),int(g[j])

def summary(values):
    if len(values)<5:
        return None
    return dict(zip(('p25','p50','p75'),np.percentile(values,[25,50,75]).tolist()))

def count(n):
    return int(n) if n==0 or n>=5 else '<5'

def duo(n,k):
    return [count(k),count(n-k)] if min(k,n-k)==0 or min(k,n-k)>=5 else ['suppressed','suppressed']

def audit(data,threshold=None,rolling=None):
    uid,t,x,size,lr,lm=data
    # 0 prefix, 1 validation, 2 experimental suffix, 3 outside
    part=np.full(len(t),3,'u1')
    groups=[]
    short=ties=0
    hist=[]
    for ix in USERS:
        if rolling is None:
            if len(ix)<threshold:
                short+=1
                continue
            ends=boundary(t[ix])
            if ends is None:
                ties+=1
                continue
            a,b=ends
            hist.append((len(ix),len(np.unique(x[ix])),len(np.unique(t[ix])),len(np.unique(t[ix]//DAY))))
        else:
            a,b,c=np.searchsorted(t[ix],[rolling-28*DAY,rolling-14*DAY,rolling])
            ix=ix[:c]
        tr,va,te=ix[:a],ix[a:b],ix[b:]
        if len(ix):
            groups.append((tr,va,te))
        for j,ii in enumerate((tr,va,te)):
            part[ii]=j
        if rolling is None:
            check(t[tr[-1]]<t[va[0]]<=t[va[-1]]<t[te[0]])
    n=len(groups)
    check(n>=5)
    train=np.sort(t[part==0])
    val=np.sort(t[part==1])
    check(len(train)>0 and len(val)>0)
    first=np.full(size,INF,'i8')
    degree=np.zeros(size,'i4')
    pairs=0
    shared_users=[]
    for tr,_,_ in groups:
        if len(tr):
            ids=np.unique(x[tr])
            degree[ids]+=1
            pairs+=len(ids)
            np.minimum.at(first,x[tr],t[tr])
    for tr,_,_ in groups:
        if len(tr):
            shared_users.append(bool(np.any(degree[x[tr]]>1)))
    users=len(shared_users)
    items=int((degree>0).sum())
    shared=int((degree>=2).sum())
    check(pairs==degree.sum() and items>0 and users>=5)
    # A single target exists from its first link until a competing link becomes visible.
    alias={}
    mask=part[lr]==0
    for r,m in zip(lr[mask],lm[mask]):
        d=alias.setdefault(int(m),{})
        d[int(x[r])]=min(int(t[r]),d.get(int(x[r]),INF))
    mapping={}
    for m,targets in alias.items():
        starts=sorted((s,k) for k,s in targets.items())
        mapping[m]=(starts[0][0],starts[0][1],starts[1][0] if len(starts)>1 else INF)
    def resolve(ids,q):
        out=ids.copy()
        for i,k in enumerate(ids.tolist()):
            a=mapping.get(k)
            if a and a[0]<q<=a[2]:
                out[i]=a[1]
        return np.unique(out)
    lengths=np.bincount(part,minlength=4).astype(int).tolist()
    check(sum(lengths)==len(t) and lengths[0]==len(train))
    result=dict(listeners=n,events=lengths,train_listeners=users,train_items=items,train_pairs=pairs,
                sparsity_pct=100*(1-pairs/(users*items)),csr_bytes=8*pairs+4*(users+1),
                items_shared_2plus=shared,items_shared_3plus=int((degree>=3).sum()),
                shared_pair_pct=100*int(degree[degree>=2].sum())/pairs,
                train_users_with_without_shared=duo(users,sum(shared_users)),
                alias_unique=sum(len(d)==1 for d in alias.values()),alias_conflict=count(sum(len(d)>1 for d in alias.values())))
    if rolling is None:
        result.update(threshold=threshold,qualifying=len(USERS)-short,short=count(short),ties=count(ties),
                      excluded=count(short+ties),history={k:summary(v) for k,v in zip(('events','items','timestamps','days'),zip(*hist))},
                      deviation_pp=[round(100*z/sum(lengths[:3])-target,5) for z,target in zip(lengths,[80,10,10])])
    for j,phase in [(1,'validation'),(2,'suffix')]:
        queries=[]
        for tr,va,te in groups:
            ix=(va,te)[j-1]
            if len(ix):
                q=int(t[ix[0]]) if rolling is None else rolling-(3-j)*14*DAY
                queries.append((q,tr,ix))
        nq=len(queries)
        if nq<5:
            result[phase]={'listeners':count(nq)}
            continue
        cuts=np.array([q for q,_,_ in queries])
        late=len(train)-np.searchsorted(train,cuts)
        sizes=np.searchsorted(train,cuts)
        check(np.all(sizes>0) or rolling is None)
        qstats=dict(listeners=nq,warm_cold_users=duo(nq,sum(len(tr)>0 for _,tr,_ in queries)),
                    queries_exposed_clean=duo(nq,int((late>0).sum())),late_train_event_query_pairs=int(late.sum()),
                    nominal_event_query_pairs=len(train)*nq,safe_train_events=summary(sizes),
                    exact_snapshots=len(np.unique(cuts)))
        if j==2:
            qstats.update(validation_at_or_after_first_suffix=int(len(val)-np.searchsorted(val,min(cuts))),
                          suffix_queries_with_without_late_validation=duo(nq,int((cuts<=val[-1]).sum())),
                          global_selection_order=bool(val[-1]<min(cuts)))
        if rolling is None:
            check(np.all(np.array([len(tr) for _,tr,_ in queries])<=sizes))
            qstats['selection_fence_in_out']=duo(nq,sum((t[ix[-1]]<FENCE if j==1 else q>=FENCE) for q,_,ix in queries))
        for safe in (False,True):
            stats=[]
            seen=np.zeros(size,'u1')
            for q,tr,ix in queries:
                lim=q if safe else INF
                check(not len(tr) or t[tr[-1]]<q)
                h=np.unique(x[tr])
                ids=resolve(np.unique(x[ix]),lim)
                warm=first[ids]<lim
                known=ids[warm]
                repeat=np.isin(known,h,kind='sort')
                novel=int((~repeat).sum())
                check(len(h)==0 or np.all(first[h]<lim))
                check(len(known)==novel+repeat.sum())
                seen[ids[warm]]|=1
                seen[ids[~warm]]|=2
                stats.append([len(ids),len(known),int(repeat.sum()),novel,len(tr)>0])
            mat=np.array(stats)
            if safe and rolling is None:
                subset=np.array([(t[ix[-1]]<FENCE if j==1 else q>=FENCE) for q,_,ix in queries])
                qstats['fenced_support']={}
                for idx,protocol in ((1,'allowed'),(3,'novel')):
                    ok=subset & (mat[:,idx]>0)
                    k=int(ok.sum())
                    qstats['fenced_support'][protocol]=[count(k),int(mat[ok,idx].sum()) if k==0 or k>=5 else 'suppressed']
            rec=dict(items=int((seen>0).sum()),warm_only=int((seen==1).sum()),cold_only=int((seen==2).sum()),
                     both=int((seen==3).sum()),pairs=int(mat[:,0].sum()),warm_pairs=int(mat[:,1].sum()),
                     cold_pairs=int((mat[:,0]-mat[:,1]).sum()))
            for index,name in enumerate(('allowed','repeat','novel'),1):
                yes=(mat[:,index]>0)&(mat[:,4]>0)
                k=int(yes.sum())
                rec[name]=dict(eligible_unsupported=duo(nq,k),positive_pairs=int(mat[yes,index].sum()) if k>=5 else count(k) if k==0 else 'suppressed',
                               floor=bool(k>=100 and mat[yes,index].sum()>=100))
            qstats['safe' if safe else 'pooled']=rec
        result[phase]=qstats
    return result

def arrange(data):
    global USERS
    uid,t=data[:2]
    ix=np.lexsort((t,uid))
    USERS=np.split(ix,np.flatnonzero(np.diff(uid[ix]))+1)

def toy():
    check(boundary(np.arange(20))==(16,18))
    check(boundary(np.array([1,1,2])) is None)
    check(boundary(np.array([1]*8+[2]*2+[3]*2))==(8,10))
    u=np.repeat(np.arange(10),20)
    t=FENCE-120+u*25+np.tile(np.arange(20),10)
    x=np.tile(np.arange(20)%4,10)
    x[16]=4
    x[20]=4
    data=u,t,x,6,np.array([0,21]),np.array([5,5])
    arrange(data)
    out=audit(data,20)
    check(out['events']==[160,20,20,0] and out['alias_conflict']=='<5')
    check(out['validation']['safe']['cold_pairs']==1 and out['validation']['pooled']['cold_pairs']==0)
    check(out['suffix']['safe']['repeat']['positive_pairs']==20)
    check(not out['suffix']['global_selection_order'])
    check(out['validation']['late_train_event_query_pairs']==720)
    check(out['validation']['safe']['novel']['positive_pairs']==0)
    check(duo(10,1)==['suppressed','suppressed'])
    return 'synthetic gates passed'

def run(live):
    check(shutil.disk_usage(Path.home()).free>=8*G and shutil.disk_usage('.').free>=8*G)
    check(int(Path('/proc/meminfo').read_text().split('MemAvailable:')[1].split()[0])*1024>=4*G)
    check(not any(int(x)>2 and os.readlink('/proc/self/fd/'+x) not in
                  ('/sys/kernel/mm/transparent_hugepage/enabled','/dev/urandom','/dev/ptmx') for x in os.listdir('/proc/self/fd') if x.isdigit() and os.path.exists('/proc/self/fd/'+x)))
    # Exercise projection in memory before sealing, including Arrow lazy imports.
    buf=pa.BufferOutputStream()
    pq.write_table(pa.Table.from_pylist([dict(user_id=1,timestamp=1,recording_msid='a',recording_mbid=None,
                    direct_recording_key='msid:a',source_file='toy',source_row=0,timestamp_utc=1000,recording_key='msid:a')],schema=SPLIT_SCHEMA),buf)
    toybuf=buf.getvalue()
    pq.ParquetFile(pa.BufferReader(toybuf)).read(columns=FIELDS,use_threads=False)
    pc.dictionary_encode(pa.array(['a']))
    pc.binary_join_element_wise(pa.scalar('a'),pa.array(['b']),pa.scalar(''))
    toy()
    if live:
        reg=Path('reports/split_strategy/split_feasibility_registry.md').read_bytes()
        check(hashlib.sha256(reg).hexdigest()==sys.argv[2])
        check(hashlib.sha256(Path(__file__).read_bytes()).hexdigest().encode() in reg)
        check(not Path('reports/split_strategy/split_feasibility_results.json').exists())
        streams=open_inputs()
    seal()
    if not live:
        check(next(pq.ParquetFile(pa.BufferReader(toybuf)).iter_batches(columns=FIELDS,use_threads=False)).num_rows==1)
        # Validate both hash gates and the complete protected decoder with memory-only files.
        import io
        global N
        class Fixture(io.BytesIO):
            def fileno(self):
                return 0
        fixtures=[]
        N=2
        for name,ts in zip(PINS,(1,FENCE)):
            trial=pa.BufferOutputStream()
            row=dict(user_id=1,timestamp=ts,recording_msid='a',recording_mbid='b',
                     direct_recording_key='mbid:b',source_file='toy',source_row=0,timestamp_utc=ts*1000,recording_key='mbid:b')
            pq.write_table(pa.Table.from_pylist([row],schema=SPLIT_SCHEMA),trial,compression='zstd')
            body=trial.getvalue().to_pybytes()
            PINS[name]=(hashlib.sha256(body).hexdigest(),1)
            fixtures.append((Fixture(body),identity(os.fstat(0))))
        check(len(decode(fixtures)[4])==2)
        print(toy())
        return
    data=decode(streams)
    arrange(data)
    check(len(USERS)==220)
    result=dict(inputs=PINS,rows=N,listeners=len(USERS),pins_verified=True,registry=sys.argv[2],
                per_user=[audit(data,m) for m in (20,10,50)],
                rolling={day:audit(data,rolling=utc(day)) for day in ('2026-10-20','2026-11-03','2026-11-17')})
    ru=resource.getrusage(resource.RUSAGE_SELF)
    result.update(wall_seconds=round(time.monotonic()-START,3),cpu_seconds=round(ru.ru_utime+ru.ru_stime,3),
                  peak_kib=ru.ru_maxrss,python=sys.version.split()[0],numpy=np.__version__,arrow=pa.__version__)
    payload=json.dumps(result,indent=2,allow_nan=False)
    check(len(payload)<131072)
    print(payload)

if __name__=='__main__':
    try:
        check(sys.argv[1:] == ['--synthetic'] or (len(sys.argv)==3 and sys.argv[1]=='--live'))
        run(sys.argv[1]=='--live')
    except BaseException as e:
        if '--live' not in sys.argv:
            raise
        tb=e.__traceback__
        while tb.tb_next:
            tb=tb.tb_next
        print('STOP',type(e).__name__,tb.tb_lineno,flush=True)
        sys.exit(1)
