"""Unify lifted x86 code, bidirectional search, equivalences and arithmetic certificates."""
import argparse, json, sys, subprocess
from dataclasses import asdict
from pathlib import Path
import equivalence as eq
from equivalence import r, HERE
from reachability import launch, save, INNER, TARGET
from inverse_search import solve, demo
from semantic_lift import analyze
from unified_payload import demo as arithmetic, TRACE, MAIN, SIDE
sys.path.insert(0,str(HERE.parents[1]))
from optimization.semantic import Classes, Cost, expand


def fingerprint():
    files=['unified.S','equivalence.py','semantic_lift.py','pasqda/image.ld',
           'unified.py','../../optimization/semantic.py','encoding.py']
    return r.digest(b''.join((HERE/p).read_bytes() for p in files)+eq.REF.encode())


def load_corpus(corpus):
    target=bytearray()
    for line in (HERE.parent/'calgary.sha256').read_text().splitlines():
        sha,name=line.split()
        data=(corpus/name).read_bytes()
        if r.digest(data)!=sha:raise ValueError(name)
        target.extend(data)
    if len(target)!=3141622 or r.digest(target)!=TARGET:raise ValueError('corpus')
    return bytes(target)


def lift(blob,rattle=None):
    result=analyze(blob,eq.HEADER,len(blob)-eq.OFFSET+eq.HEADER,rattle=rattle)
    if result['unknown']:raise ValueError('unsupported instruction')
    return result


def price(w,src,sites):
    # Every address chain is a region. Reuse a checkpoint only for the
    # same source, reference, rule set and compiler.
    start=r.clock()
    layouts=list(eq.layouts())
    keys=list(expand([s[-1] for s in sites]))
    stamp=fingerprint()
    compiler=subprocess.check_output(['as','--version'],text=True).splitlines()[0]
    path=w/'frontier.json'
    state=dict(stamp=stamp,compiler=compiler,regions=[],remaining=len(keys),outside='unresolved')
    if path.exists():
        state=json.loads(path.read_text())
        if state['stamp']!=stamp or state['compiler']!=compiler:raise ValueError('stale frontier')
    for key in keys[len(state['regions']):]:
        body=eq.realize(src,sites,key)
        prices=eq.batch(w,[eq.rename(body,d) for d in layouts])
        state['regions'].append(dict(key=list(key),prices=prices))
        state['remaining']-=1
        save(path,state)
    state['timing']=r.elapsed(start)
    return state


def pareto(state,count):
    classes=Classes()
    for i,row in enumerate(state['regions']):
        # The affine alternative has the same instruction count. A carry
        # replaces MOV with PUSH/POP on a once-only execution path.
        saves=sum(row['key'][1:4])
        for j,n in enumerate(row['prices']):
            classes.offer(INNER,Cost(n,count+saves,8*bool(saves),2*saves),(i,j))
    return [dict(cost=asdict(c),region=i,layout=j)
            for c,(i,j) in classes.representatives(INNER)]


def evaluate(w,src,sites,state,frontier,inner,rattle):
    layouts=list(eq.layouts())
    rows=[]
    for p in frontier:
        t=r.clock()
        key=state['regions'][p['region']]['key']
        dest=layouts[p['layout']]
        text=eq.rename(eq.realize(src,sites,key),dest)
        blob,_=eq.assembly(w,text)
        if len(blob)!=p['cost']['stored'] or not blob.endswith((w/'digits').read_bytes()+
                (w/'payload').read_bytes()):raise ValueError('linked price or packet')
        audit=lift(blob,rattle)
        if audit['instructions']!=p['cost']['instructions']:raise ValueError('instruction estimate')
        child,stats=launch(w,'emit')
        if child!=inner:raise ValueError('inner mismatch')
        if not rows:
            (w/'winner.S').write_text(text)
            (w/'winner.run').write_bytes(blob)
            (w/'winner.run').chmod(0o700)
        rows.append(dict(**p,sha=r.digest(blob),inner=r.digest(child),dest=dest,
                         handoff=stats,timing=r.elapsed(t)))
    return rows


def front_check(a):
    f=a['frontier']
    if (f['remaining'] or f['outside']!='unresolved' or f['stamp']!=fingerprint()
        or [x['key'] for x in f['regions']]!=list(map(list,expand([[0,1]]*5)))):
        raise ValueError('region coverage')
    layouts=list(eq.layouts())
    for row in f['regions']:
        if len(row['prices'])!=len(layouts) or any(type(n)!=int or n<eq.OFFSET for n in row['prices']):
            raise ValueError('layout coverage')
    if a['before']['sha256']!=eq.REF or f['regions'][0]['prices'][0]!=572998:
        raise ValueError('baseline')
    expected=pareto(f,a['before']['instructions'])
    for p,v in zip(expected,a['finalists'],strict=True):
        if (any(v[k]!=p[k] for k in p) or v['dest']!=layouts[p['layout']] or
            v['inner']!=INNER):raise ValueError('frontier witness')
    top=a['finalists'][0]
    if (a['after']['sha256']!=top['sha'] or a['after']['code']+eq.OFFSET!=top['cost']['stored']
        or a['output']!=TARGET or a['tiny_full']['reachable'] or a['before']['unknown']
        or a['after']['unknown']):raise ValueError('winner')
    ar=a['arithmetic']
    if (ar['minimum']!=497190 or ar['trace']!=TRACE or ar['main']!=MAIN or ar['side']!=SIDE
        or ar['decisions']!=18022496 or ar['valid_last_bytes']!=list(range(197,210))
        or ar['excluded']['four_byte_misses']+len(ar['excluded']['partial_misses'])!=ar['minimum']):
        raise ValueError('payload')
    return top


def certificate(a):
    top=front_check(a)
    n=top['cost']['stored']
    rows=a['frontier']['regions']
    s=(HERE/'SemanticSearch.lean').read_text()+'\nopen SemanticSearch\nset_option maxRecDepth 4096\n'
    for i,row in enumerate(rows):
        xs=row['prices']
        s+=f'def row{i} : List Nat := {xs}\n'
        s+=f'theorem low{i} : ∀ k ∈ row{i}, {n} ≤ k := by decide\n'
    s+='def measured := ['+','.join('row'+str(i) for i in range(len(rows)))+']\n'
    s+=f'theorem winner : {n} ∈ row{top["region"]} := by decide\n'
    s+=f'theorem minimum : Fits measured {n} ∧ ¬ ∃ k, Fits measured k ∧ k < {n} := by\n'
    s+=f'  apply least measured {n} ⟨row{top["region"]},by simp [measured],winner⟩\n'
    s+='  intro row hr\n  simp only [measured,List.mem_cons,List.not_mem_nil] at hr\n'
    s+='  rcases hr with '+' | '.join(['rfl']*len(rows)+['h'])+'\n'
    s+=''.join(f'  · exact low{i}\n' for i in range(len(rows)))+'  · contradiction\n'
    return s


def prove(a):
    t=r.clock()
    for name in ['InverseSearch.lean','UnifiedPayload.lean']:
        subprocess.run(['lean','-j1','-DwarningAsError=true',HERE/name],check=True)
    subprocess.run(['lean','-j1','-DwarningAsError=true','--stdin'],input=certificate(a),text=True,check=True)
    return r.elapsed(t)


def benchmark(w,base,corpus,trace,rattle=None):
    start=r.clock()
    raw=base.read_bytes()
    target=load_corpus(corpus)
    src,s=eq.setup(w,raw)
    inner,base_handoff=launch(w,'emit')
    sites=eq.choices(src,s)
    if [len(v[-1]) for v in sites]!=[2]*5:raise ValueError('unexpected address classes')
    a=dict(output=r.digest(target),before=lift(raw,rattle),base_handoff=base_handoff,
           sites=[v[2] for v in sites],setup=r.elapsed(start))
    t=r.clock()
    a['tiny']=demo()
    a['tiny_prefix']=solve(target[:32])
    a['tiny_full']=solve(target,byte_limit=len(raw)-1)
    a['backward']=r.elapsed(t)
    a['arithmetic']=arithmetic(w,trace,base)
    print('Trace minimum',a['arithmetic']['minimum'],flush=True)
    f=a['frontier']=price(w,src,sites)
    candidates=pareto(f,a['before']['instructions'])
    print('Pareto witnesses',candidates,flush=True)
    a['finalists']=evaluate(w,src,sites,f,candidates,inner,rattle)
    a['after']=lift((w/'winner.run').read_bytes(),rattle)
    save(w/'pending.json',a)
    a['proof']=prove(a)
    a['timing']=r.elapsed(start)
    save(w/'round17.json',a)
    print(a['finalists'][0],a['timing'])


def cli():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='mode',required=True)
    run=sub.add_parser('calgary',help='search the pinned Calgary specialist and verify every finalist handoff')
    for name in ['reference','corpus','trace','work']:run.add_argument(name,type=Path)
    run.add_argument('--rattle',type=Path)
    check=sub.add_parser('check',help='recheck the finite price certificate')
    check.add_argument('receipt',type=Path,nargs='?',default=HERE/'round17.json')
    replay=sub.add_parser('replay',help='fresh, full native replay of the pinned winner')
    replay.add_argument('image',type=Path)
    replay.add_argument('corpus',type=Path)
    tiny=sub.add_parser('tiny',help='minimum in the straight-line AL grammar')
    tiny.add_argument('target',help='hex bytes')
    tiny.add_argument('--bytes',type=int)
    tiny.add_argument('--steps',type=int)
    see=sub.add_parser('inspect',help='lift a known code extent without execution')
    see.add_argument('image',type=Path)
    see.add_argument('start',type=int)
    see.add_argument('end',type=int)
    see.add_argument('--rattle',type=Path)
    args=p.parse_args()
    if args.mode=='calgary':
        benchmark(args.work.resolve(),args.reference,args.corpus,args.trace,args.rattle)
    elif args.mode=='check':
        a=json.loads(args.receipt.read_text())
        print(prove(a),front_check(a)['cost'])
    elif args.mode=='tiny':
        print(json.dumps(solve(bytes.fromhex(args.target),args.bytes,args.steps)))
    elif args.mode=='inspect':
        print(json.dumps(analyze(args.image.read_bytes(),args.start,args.end,rattle=args.rattle,details=True)))
    else:
        import verify_frontier
        row=front_check(json.loads((HERE/'round17.json').read_text()))
        print(json.dumps(verify_frontier.verify(args.image.read_bytes(),args.corpus,
              dict(sha256=row['sha'],total=row['cost']['stored']))))


if __name__=='__main__':cli()
