"""Closed synthetic sequence. No path, model or private-run options."""
import sys,os,hashlib,tempfile,signal,json,time,secrets,copy,hmac,stat,shutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from guard import (HERE,check,encode,sha,private,Monitor,issue,claim,run,publish,filehash,
                   NAMES,A,BASE,gate,G,available)
from a2 import B,C,fixture,route
ROOT=HERE.parents[1]
LOCK=HERE/'execution_manifest.json'
CASES=[]
PROBES={}


def expect(name,fn,reason=None,kind=ValueError):
    try:
        fn()
    except kind as e:
        if reason is not None:
            check(str(e).startswith(reason),name+' wrong failure '+str(e)[:80])
        CASES.append(name)
        return
    raise ValueError('failed negative test: '+name)


def ok(name,value):
    check(value,name)
    CASES.append(name)


def verify_lock(expected):
    check(filehash(LOCK)==expected,'lock')
    manifest=json.loads(LOCK.read_bytes())
    check(manifest['live_enabled'] is False and manifest['authority']=='R02-A-synthetic')
    for path,value in manifest['pins'].items():
        p=ROOT/path
        check(p.resolve()==p and p.is_relative_to(ROOT) and filehash(p)==value,'pin')
    check(manifest['fixture_digest']==sha(fixture()))
    check(manifest['cuts']==[A,B,C])
    check(manifest['limits']==BASE)
    return manifest


def ni(base,lower,mode):
    check(mode in ('novel','repeat_allowed') and 0<=base<=1 and -1<=lower<=1)
    margin=min(.05*base,.001 if mode=='novel' else .002)
    return lower>=0 if base==0 else lower > -margin


def check_bundle(bundle,reference):
    check(bundle['origin']==A,'origin')
    check(sha(bundle['aliases'])==reference['aliases'],'alias')
    check(sha(bundle)==reference['artifact'],'artifact')


def decide(val,artifact,lock):
    check(val['phase']=='validation' and val['origin']==A and val['model_hash']==artifact,'phase')
    check(set(val['arms'])==set(NAMES) and set(val['support'])=={'repeat_allowed','novel'})
    for mode,(listeners,pairs) in val['support'].items():
        check(min(listeners,pairs)>=100,'support')
        for arm in NAMES:
            stats=val['arms'][arm]['metrics'][mode]['warm']
            check((stats['eligible_queries'],stats['eligible_catalog_positives'])==(listeners,pairs),'pairing')
    scores=[val['arms'][n]['metrics']['repeat_allowed']['warm']['metrics']['10']['ndcg'] for n in NAMES]
    check(all(0<=s<=1 for s in scores))
    return dict(lock=lock,phase='validation',origin=A,model_hash=artifact,validation_hash=sha(val),
                scores=scores,chosen=NAMES[scores.index(max(scores))])


def verified_receipt(path,digest,original):
    private(path,0o600)
    raw=path.read_bytes()
    check(hashlib.sha256(raw).hexdigest()==digest and raw==encode(original),'receipt')
    return json.loads(raw)


def isolated():
    return tempfile.TemporaryDirectory(dir='/var/tmp',prefix='r02a-synthetic-')


def preflight(lock):
    expect('altered execution digest',lambda:verify_lock('0'*64),'lock')
    rows=fixture()
    split=route(rows)
    ok('UTC boundaries and ties',[len(split[k]) for k in ('prefix','validation','evaluation')]==[843,365,365]
       and split['outside']==1 and route(rows,'strict')==split)
    late=[dict(rows[0],available=A)]
    ok('late arrival excluded in strict, retained in event',route(late,'strict')['late']==1 and route(late)['prefix']==late)
    missing=[dict(rows[0],available=None)]
    expect('unknown arrival fails strict',lambda:route(missing,'strict'),'availability')
    ok('unknown arrival event-time label',route(missing)['prefix']==missing)
    expect('invalid arrival order',lambda:route([dict(rows[0],available=0)],'strict'),'availability')
    ok('strict NI boundary and zero',not ni(.1,-.001,'novel') and not ni(.1,-.002,'repeat_allowed')
       and ni(0,0,'novel') and not ni(0,-.00001,'repeat_allowed') and ni(.1,-.00099,'novel'))
    from permitted import SYNTHETIC
    ok('exact synthetic whitelist',sha(rows) in SYNTHETIC['fixture'] and sha(split['prefix']) in SYNTHETIC['prefix'])
    ok('outcome mixing rejected by stage pins',sha(split['prefix']+[split['evaluation'][0]]) not in SYNTHETIC['prefix']
       and sha(split['validation']) not in SYNTHETIC['evaluation'])
    ok('strict route parity for timely records',route(rows,'strict')==split)
    with isolated() as path:
        root=Path(path)
        secret=secrets.token_bytes(32)
        signed=issue(secret,lock)
        expect('invalid signed authority',lambda:claim(root,signed,lock,b'x'),'signature')
        expect('wrong manifest grant',lambda:claim(root,signed,'0'*64,secret),'authorization')
        claim(root,signed,lock,secret)
        expect('spent grant replay',lambda:claim(root,signed,lock,secret),kind=FileExistsError)
        m=Monitor(root)
        expect('validation denied to training',lambda:run(m,'train',dict(prefix=[],validation=[])),'allowlist')
        expect('evaluation denied to training',lambda:run(m,'train',dict(prefix=[],evaluation=[])),'allowlist')
        expect('evaluation denied to validation',lambda:run(m,'validation',dict(artifact={},validation=[],evaluation=[])),'allowlist')
        expect('A cannot unlock evaluation',lambda:run(m,'evaluation',dict(artifact={},evaluation=[],selection={})),'stage')
        expect('B cannot unlock evaluation',lambda:run(m,'evaluation',dict(artifact={},evaluation=[],selection={}),'B'),'stage')
        expect('invalid descriptor digest',lambda:run(m,'route',{'fixture':rows},corrupt=True),'worker')
        expect('unregistered fixture',lambda:run(m,'route',{'fixture':rows[:-1]}),'worker')
        expect('publication failure',lambda:publish(m,'proof',{'ok':1},True),'publication')
        ok('failed output removed',not (root/'proof.json').exists() and not (root/'proof.part').exists())
        publish(m,'proof',{'ok':1})
        expect('overwrite denied',lambda:publish(m,'proof',{}),kind=FileExistsError)
        ok('original receipt intact',(root/'proof.json').read_bytes()==encode({'ok':1}))
        os.chmod(root/'proof.json',0o644)
        expect('unsafe output mode',lambda:private(root/'proof.json',0o600),'mode')
    ok('scratch cleanup',not root.exists())


def stress():
    for key,limit in [('wall',.35),('cpu',.25),('rss',56<<20),('cancel',None)]:
        with isolated() as path:
            mon=Monitor(Path(path),**({key:limit} if limit else {}))
            expect('real worker stop '+key,
                   lambda:run(mon,'stress',key,cancel=lambda:key=='cancel' and time.monotonic()-mon.t0>.18),key)
            PROBES[key]=dict(limit=limit,observed=mon.stats,reaped=True)
    with isolated() as path:
        mon=Monitor(Path(path),storage=4096)
        publish(mon,'proof',{'filler':'a'*3500})
        expect('bounded scratch write',lambda:publish(mon,'selection',{'filler':'b'*1000}),'storage')
        ok('storage prevents overflow',not (Path(path)/'selection.json').exists())
        PROBES['storage']=dict(limit=4096,observed=mon.stats.copy(),blocked_next_write=True)
        expect('swap sentinel',lambda:gate({**mon.stats,'swap':1},BASE),'swap')
        expect('missing telemetry',lambda:gate({},BASE),kind=KeyError)
        expect('low storage sentinel',lambda:gate({**mon.stats,'free':1},BASE),'free')
        mon.last-=.11
        expect('monitor stall',mon.sample,'interval')


def sequence(lock,poison=False):
    with isolated() as path:
        root=Path(path)
        mon=Monitor(root)
        secret=secrets.token_bytes(32)
        grant=issue(secret,lock)
        claim(root,grant,lock,secret)
        routed=run(mon,'route',{'fixture':fixture()})
        ok('routed partitions match fixture '+str(poison),routed==route(fixture()))
        if poison:
            # Additional events remain solely in the out-of-scope segment.
            more=fixture()+[dict(fixture()[0],timestamp=C+1,available=C+1,row=99999,title='FUTURE')]
            check(route(more)['prefix']==routed['prefix'])
            routed['evaluation'][0]['title']='FUTURE'
            routed['validation'][0]['artist']='FUTURE'
        bundle=run(mon,'train',{'prefix':routed['prefix']})
        ok('training-only sparse and metadata '+str(poison),len(bundle['users'])==120 and len(bundle['items'])==39
           and len(bundle['log'][0])==723 and bundle['source']==sha(routed['prefix']) and bundle['ambiguous']==1)
        reference={'aliases':sha(bundle['aliases']),'artifact':sha(bundle)}
        check_bundle(bundle,reference)
        if not poison:
            for k,v,msg in [('origin',B,'origin'),('aliases',{},'alias'),('pop',[],'artifact')]:
                expect('tamper '+msg,lambda:check_bundle({**bundle,k:v},reference),msg)
        val=run(mon,'validation',{'artifact':bundle,'validation':routed['validation']})
        if not poison:
            expect('inadequate support',lambda:decide({**val,'support':{'novel':[99,120],'repeat_allowed':[120,241]}},
                   reference['artifact'],lock),'support')
            expect('mismatched denominators',lambda:decide({**val,'support':{'novel':[101,120],'repeat_allowed':[120,241]}},
                   reference['artifact'],lock),'pairing')
        decision=decide(val,reference['artifact'],lock)
        digest=publish(mon,'selection',decision)
        receipt=verified_receipt(root/'selection.json',digest,decision)
        if not poison:
            expect('receipt tamper',lambda:verified_receipt(root/'selection.json','0'*64,decision),'receipt')
        # Explicit synthetic C fixture only. No B path can request this stage.
        # Bind release to the exact decision and consume the independent capability.
        c_secret=secrets.token_bytes(32)
        c_lock=sha([lock,'C-synthetic',digest,reference['artifact']])
        c_grant=issue(c_secret,c_lock,'C-synthetic')
        expect('unrelated release key '+str(poison),lambda:claim(root,c_grant,c_lock,secret),'signature')
        claim(root,c_grant,c_lock,c_secret,'C-synthetic')
        expect('spent release '+str(poison),lambda:claim(root,c_grant,c_lock,c_secret,'C-synthetic'),kind=FileExistsError)
        check_bundle(bundle,reference)
        suffix=run(mon,'evaluation',{'artifact':bundle,'selection':receipt,'evaluation':routed['evaluation']},'C-synthetic')
        expect('selection from suffix denied '+str(poison),lambda:decide(suffix,reference['artifact'],lock),'phase')
        publish(mon,'evaluation',suffix)
        ok('five arms, cold fallback and both protocols '+str(poison),
           val['support']==suffix['support']=={'repeat_allowed':[120,241],'novel':[120,120]})
        mon.sample()
        data=dict(model_hash=sha(bundle),selection_digest=digest,validation_hash=sha(val),evaluation_hash=sha(suffix),
                  support=val['support'],arms=list(NAMES),sandbox_denials_per_worker=['open','socket','fork'])
        stats=mon.stats
    check(not root.exists())
    return data,stats


def main():
    os.umask(0o077)
    check(sys.version_info[:3]==(3,12,9) and sys.flags.isolated and sys.flags.dont_write_bytecode)
    check(len(sys.argv)==3 and sys.argv[1]=='--synthetic')
    lock=sys.argv[2]
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    signal.signal(signal.SIGTERM,lambda *_:sys.exit(143))
    verify_lock(lock)
    preflight(lock)
    stress()
    first,s1=sequence(lock)
    second,s2=sequence(lock,True)
    ok('independent synthetic replay and future injection parity',first==second)
    verify_lock(lock)
    print(json.dumps(dict(lock=lock,python=sys.version.split()[0],host=os.environ['R02_HOST'],tests=CASES,
          checks=len(CASES),stress=PROBES,successful_sequences=[s1,s2],deterministic=first,
          scope='artificial only',status='PASS'),indent=2))


if __name__=='__main__':
    main()
