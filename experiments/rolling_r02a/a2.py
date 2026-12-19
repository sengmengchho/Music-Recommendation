"""W1 synthetic adapter. No private input path or live entry point."""
import hashlib
import json
from collections import defaultdict
from datetime import datetime, timezone
from math import isfinite

A,B,C = [int(datetime.fromisoformat(f'2026-{d}T00:00:00+00:00').timestamp())
         for d in ('09-22','10-06','10-20')]
NAMES=('popularity','content','item_knn','als','hybrid')


def check(ok, msg='integrity'):
    if not ok:
        raise ValueError(msg)


def encode(obj):
    return json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False).encode()


def sha(obj):
    return hashlib.sha256(encode(obj)).hexdigest()


def fixture():
    rows=[]
    def add(u,i,t,mb=None):
        rows.append(dict(user_id=u,recording_msid=f'00000000-0000-4000-8000-{i:012d}',
                         recording_mbid=None if mb is None else f'10000000-0000-4000-8000-{mb:012d}',
                         title=f'Synthetic {i}',artist=f'Band {i%6}',album=f'Set {i%4}',
                         genre=None,tags=['toy'+str(i%5)],timestamp=t,available=t,row=len(rows)))
    for u in range(1,121):
        for i in range(6):
            add(u,(u+i)%36,A-30+i)
        add(u,u%36,A-1)
    add(1,100,A-2,100)
    add(2,101,A-2,101)
    add(3,101,A-2,102)
    for t in (A,B):
        for u in range(1,121):
            add(u,u%36,t)
            add(u,(u+8)%36,t+1)
            add(u,(u+8)%36,t+1+10)
        add(1,100,t+20)
        add(2,101,t+20)
        add(121,9,t)
        add(122,999,t)
        add(123,999,t+1)
    add(124,999,C)
    return rows


def route(rows,mode='event'):
    check(mode in ('event','strict'))
    out={'prefix':[], 'validation':[], 'evaluation':[], 'outside':0, 'late':0}
    seen=set()
    for r in rows:
        t=r['timestamp']
        check(type(t) is int and r['row'] not in seen)
        seen.add(r['row'])
        if t>=C:
            out['outside']+=1
            continue
        key,limit=('prefix',A) if t<A else (('validation',B) if t<B else ('evaluation',C))
        if mode=='strict':
            check(type(r.get('available')) is int and r['available']>=t,'availability')
            if r['available']>=limit:
                out['late']+=1
                continue
        out[key].append(r)
    check(sum(len(v) if isinstance(v,list) else v for v in out.values())==len(rows))
    return out


def load_libs():
    global np,pa,sp,clean_batch,SOURCE_COLUMNS,EVENT_SCHEMA,fit_aliases,direct_keys,TrainingAliases,resolved_keys
    global Mappings,LatestColumn,ContentEncoder,fitted_idf,user_profiles,Popularity,popularity_scores
    global ContentBased,neighbor_graph,truncate_graph,ItemKNN,ALS,confidence_from_log,AlternatingLeastSquares
    global Fusion,retrieve_head,RankingPolicy,popularity_order,Query,benchmark,threadpool_info,implicit
    import numpy as np
    import pyarrow as pa
    import implicit
    from scipy import sparse as sp
    from threadpoolctl import threadpool_info
    from src.preprocessing.clean import clean_batch
    from src.preprocessing.contract import SOURCE_COLUMNS,EVENT_SCHEMA
    from src.preprocessing.identity import fit_aliases,direct_keys,TrainingAliases,resolved_keys
    from src.features.mappings import Mappings
    from src.features.catalog import LatestColumn
    from src.features.content import ContentEncoder,fitted_idf,user_profiles
    from src.models.popularity import Popularity,popularity_scores
    from src.models.content_based import ContentBased
    from src.models.item_knn import neighbor_graph,truncate_graph,ItemKNN
    from src.models.als import ALS,confidence_from_log,AlternatingLeastSquares
    from src.models.hybrid import Fusion,retrieve_head
    from src.models.contracts import RankingPolicy,popularity_order
    from src.evaluation.benchmark import Query,benchmark
    pa.set_cpu_count(1)
    pa.set_io_thread_count(1)
    pa.array([1])
    import threading
    from tqdm import tqdm
    tqdm.monitor_interval=0
    tqdm.set_lock(threading.RLock())
    implicit.utils.check_blas_config()
    check(implicit.__version__=='0.7.3')
    check(all(lib['num_threads']==1 for lib in threadpool_info()),'threads')


def cleaned(rows):
    batch=pa.RecordBatch.from_arrays([pa.array([r.get(k) for r in rows],type=EVENT_SCHEMA.field(k).type)
                                      for k in SOURCE_COLUMNS],names=list(SOURCE_COLUMNS))
    clean,rejected,_=clean_batch(batch,'synthetic.parquet',0)
    check(not rejected.num_rows and clean.num_rows==len(rows))
    ids=direct_keys(clean.column('recording_msid'),clean.column('recording_mbid'))
    return clean.append_column('direct_recording_key',ids)


def pack(a):
    return [a.data.tolist(),a.indices.tolist(),a.indptr.tolist(),list(a.shape)]


def unpack(v):
    x=sp.csr_matrix((np.array(v[0],np.float32),np.array(v[1],np.int32),np.array(v[2],np.int32)),shape=v[3])
    x.check_format(full_check=True)
    return x


def mapping(users,items):
    return Mappings(np.array(users,np.int64),np.array(items,dtype='S'))


def train(rows):
    check(all(r['timestamp']<A for r in rows),'prefix')
    b=cleaned(rows)
    alias=fit_aliases([b],A)
    check(alias.ambiguous_count==1 and len(alias.unambiguous)==1,'alias')
    uid=b.column('user_id').to_numpy()
    keys=b.column('direct_recording_key').to_pylist()
    users,items=sorted(set(uid.tolist())),sorted(set(keys))
    m=mapping(users,items)
    u,i=m.user_indices(uid),m.item_indices(keys)
    check(min(u)>=0 and min(i)>=0)
    counts=sp.csr_matrix((np.ones(len(i),np.int32),(u,i)),shape=(len(users),len(items)))
    check(counts.sum()==len(rows) and counts.nnz==723 and counts.shape==(120,39))
    log=counts.astype(np.float32)
    log.data=np.log1p(log.data)
    times=b.column('timestamp').to_numpy()
    fields=['title','artist','album','genre','tags']
    documents=[{} for _ in items]
    for k in fields:
        col=LatestColumn(len(items))
        col.add(i,times,np.zeros(len(i),np.int32),np.arange(len(i)),np.lexsort((times,i)),b.column(k))
        check(col.times.max()<A,'metadata')
        for doc,val in zip(documents,col.values):
            doc[k]=val
    spec=dict(text_fields=fields[:4],ngram_range=[1,2],categorical_fields=fields[1:],buckets=50000)
    raw=ContentEncoder(spec,None).counts(documents)
    df=np.bincount(raw.indices,minlength=50000)
    idf=fitted_idf(df,len(items),2,.95)
    vectors=ContentEncoder(spec,idf).weight(raw)
    profiles=user_profiles(log,vectors)
    pop=popularity_scores(counts,'unique_users',1)
    cat,graph,_=neighbor_graph(counts,3,2,50,128,0.)
    graph=truncate_graph(graph,20)
    check(graph.nnz>0 and vectors.nnz>0 and max(np.diff(graph.indptr))<=20)
    confidence=confidence_from_log(log,40.)
    check(np.allclose(confidence.data,1+40*np.log1p(counts.data)))
    estimator=AlternatingLeastSquares(factors=32,regularization=.05,iterations=8,alpha=1.,
        num_threads=1,random_state=42,use_cg=True,dtype=np.float32)
    estimator.fit(confidence,show_progress=False)
    check(estimator.user_factors.shape==(120,32) and estimator.item_factors.shape==(39,32))
    return dict(origin=A,source=sha(rows),users=users,items=items,aliases=alias.unambiguous,
                ambiguous=alias.ambiguous_count,log=pack(log),pop=pop.tolist(),catalog=cat.tolist(),
                graph=pack(graph),vectors=pack(vectors),profiles=pack(profiles),
                df_hash=sha(df.tolist()),metadata_hash=sha(documents),als_users=estimator.user_factors.tolist(),
                als_items=estimator.item_factors.tolist())


def score(bundle,rows,phase):
    lo,hi={'validation':(A,B),'evaluation':(B,C)}[phase]
    check(bundle['origin']==A and all(lo<=r['timestamp']<hi for r in rows),'phase')
    m=mapping(bundle['users'],bundle['items'])
    a=TrainingAliases(A,bundle['aliases'],bundle['ambiguous'])
    b=cleaned(rows)
    keys=resolved_keys(b,a)
    ids=m.item_indices(keys)
    log=unpack(bundle['log'])
    cat=np.array(bundle['catalog'],np.int32)
    models=[Popularity(np.array(bundle['pop'])), ContentBased(unpack(bundle['vectors']),unpack(bundle['profiles'])),
            ItemKNN(cat,unpack(bundle['graph']),log[:,cat],log.shape[1]),
            ALS(np.array(bundle['als_users'],np.float32),np.array(bundle['als_items'],np.float32))]
    policy=RankingPolicy(popularity_order(models[0].scores))
    fusion=Fusion('minmax',(.10,.20,.40,.30),(.10,.40,.10,.40),10000)
    grouped=defaultdict(set)
    for r,k in zip(rows,keys,strict=True):
        grouped[r['user_id']].add(k)
    queries=[]
    for u,actual in sorted(grouped.items()):
        idx=int(m.user_indices([u])[0])
        hist=log.getrow(idx).indices if idx>=0 else np.array([],np.int32)
        eligible=m.item_indices(sorted(actual))
        known=frozenset(int(i) for i in eligible if i>=0)
        queries.append(Query(idx,hist,known,known.difference(hist),len(actual)-len(known)))
    check(-1 in ids and queries[-1].listener==-1 and not queries[-1].repeat_allowed)
    check(all(model.score(-1) is None for model in models[1:]))
    check(all(min(q.repeat_allowed,default=0)>=0 and q.novel==q.repeat_allowed.difference(q.history) for q in queries))
    denom={mode:[sum(q.listener>=0 and bool(getattr(q,mode)) for q in queries),
                 sum(len(getattr(q,mode)) for q in queries if q.listener>=0)] for mode in ('repeat_allowed','novel')}
    check(all(min(v)>=100 for v in denom.values()),'support')
    def hybrid(q,mode,n):
        exclude=q.history if mode=='novel' else ()
        heads=[retrieve_head(x.score(q.listener),256,exclude) for x in models]
        return policy.rank(fusion.score(heads,len(q.history),log.shape[1]),n,exclude=exclude)
    results={}
    for j,name in enumerate(NAMES):
        result=benchmark(models[j] if j<4 else None,queries,policy,(5,10,20),rank_query=hybrid if j==4 else None)
        for mode,z in result['protocols'].items():
            check([z['warm']['eligible_queries'],z['warm']['eligible_catalog_positives']]==denom[mode])
            check(z['all']['queries']==len(queries) and z['all']['unsupported_queries']==2)
            if j:
                check(z['cold']['all_fallback_queries']==3)
            for q in queries:
                mask=q.history if mode=='novel' else ()
                rank=hybrid(q,mode,20) if j==4 else policy.rank(models[j].score(q.listener),20,exclude=mask)
                check(len(set(rank.items))==20 and not set(mask).intersection(rank.items))
                check(min(rank.items)>=0 and max(rank.items)<log.shape[1])
        results[name]=dict(hash=result['ranking_sha256'],metrics=result['protocols'])
    return dict(origin=A,phase=phase,model_hash=sha(bundle),support=denom,arms=results)
