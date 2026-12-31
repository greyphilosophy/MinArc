"""Exact shared-cost menu optimization with optional Lean proof emission."""
import argparse
import json
import subprocess
import tempfile
import sys
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def simplify(program):
    """Cancel V1 inverses only at instruction boundaries, preserving operands."""
    tokens = []
    i = 0
    while i < len(program):
        op = program[i]
        size = {1: 2, 2: 3}.get(op, 1)
        if op == 0 or op > 19 or i + size > len(program):
            break
        if tokens and (tokens[-1][0], op) in ((7,7), (8,9), (9,8)):
            tokens.pop()
        else:
            tokens.append(program[i:i+size])
        i += size
    return b''.join(tokens) + program[i:]


def simplify_guild(program):
    """Normalize an 8192-byte Guild program. History operations are barriers."""
    from itertools import groupby

    parts = []
    for movable, ops in groupby(program, key=lambda op: op in '248gGfFpb'):
        group = ''.join(ops)
        if not movable:
            # Equal-cost aliases with simpler predictors (GuildTables).
            parts.append(group.replace('c', 't').replace('h', 'q'))
            continue
        # GuildPlanes: gathers commute with independent pointwise maps.
        bits = sum({'2': 1, '4': 2, '8': 3}.get(op, 0) for op in group)
        count, rem = divmod(bits % 13, 3)
        parts.append('8' * count + ('', '2', '4')[rem])
        pointwise = ''.join(op for op in group if op not in '248').replace('b', 'p')
        # GuildBytes: each substitution strictly decreases length.
        while True:
            before = pointwise
            for old, new in (('gG', ''), ('Gg', ''), ('gg', 'f'), ('GG', 'F'),
                             ('fF', ''), ('Ff', ''), ('fff', 'F')):
                pointwise = pointwise.replace(old, new)
            if pointwise == before:
                break
        parts.append(pointwise)
    return ''.join(parts)


def _reduce(row):
    # Keep original indices and order. Identical sets may have different spellings.
    return [i for i,(v,s) in enumerate(row)
            if not any(t <= s and (w < v or w == v and (t < s or j < i))
                       for j,(w,t) in enumerate(row))]


def _prices(fees, menu, unpaid):
    # Coordinate ascent. For one ID allocate up to each site's gap between
    # the cheapest option requiring it and the cheapest option avoiding it.
    rows = [[0]*len(fees) for _ in menu]
    for _ in range(2):
        for d in sorted(unpaid):
            left = fees[d]
            for row, shares in zip(menu, rows):
                shares[d] = 0
                take = skip = None
                for v, ids in row:
                    adjusted = v + sum(shares[j] for j in ids)
                    if d in ids:
                        take = adjusted if take is None else min(adjusted, take)
                    else:
                        skip = adjusted if skip is None else min(adjusted, skip)
                if take is not None:
                    shares[d] = left if skip is None else min(left, max(0,skip-take))
                    left -= shares[d]
    return rows


def _bounds(menu, rows):
    return [(min(v+sum(r[j] for j in ids) for v,ids in site), r)
            for site,r in zip(menu, rows)]


def _closure(fees, menu):
    """Exact direct-vs-one-alternative closure. Return indices and dual flows."""
    n = len(menu)
    src, sink = n+len(fees), n+len(fees)+1
    graph = [{} for _ in range(sink+1)]
    def edge(i,j,c):
        graph[i][j],graph[j][i] = c,0
    direct, other, profit = [], [], []
    for site in menu:
        plain = [i for i,(_,ids) in enumerate(site) if not ids]
        shared = [i for i,(_,ids) in enumerate(site) if ids]
        if not plain or len(shared)>1:
            raise ValueError('closure needs a direct choice and at most one dependent alternative per site')
        a = min(plain,key=lambda i:site[i][0])
        b = shared[0] if shared else a
        direct.append(a)
        other.append(b)
        profit.append(max(0,site[a][0]-site[b][0]))
    infinity = sum(profit)+1
    for i,b in enumerate(other):
        edge(src,i,profit[i])
        for j in sorted(menu[i][b][1]):
            edge(i,n+j,infinity)
    for j,v in enumerate(fees):
        edge(n+j,sink,v)
    # Edmonds-Karp, residual source side gives the selected projects.
    while True:
        pred = {src:None}
        queue = deque([src])
        while queue and sink not in pred:
            u = queue.popleft()
            for v,cap in graph[u].items():
                if cap and v not in pred:
                    pred[v] = u
                    queue.append(v)
        if sink not in pred:
            break
        path = []
        v = sink
        while v != src:
            path.append((pred[v],v))
            v = pred[v]
        amount = min(graph[u][v] for u,v in path)
        for u,v in path:
            graph[u][v] -= amount
            graph[v][u] += amount
    plan = [other[i] if i in pred else direct[i] for i in range(n)]
    rows = [[graph[n+j].get(i,0) for j in range(len(fees))] for i in range(n)]
    return plan, rows


def solve(fees, menu, method='auto'):
    """Menu rows contain (local cost, transitive setup IDs) pairs."""
    if method not in ('dual','dp','branch','closure','auto'):
        raise ValueError('unknown strategy')
    fees = list(fees)
    if any(type(x) is not int or x<0 for x in fees):
        raise ValueError('invalid setup fee')
    original = [[(v,list(ids)) for v,ids in site] for site in menu]
    for site in original:
        if not site:
            raise ValueError('empty menu row')
        for v,ids in site:
            if type(v) is not int or v<0 or any(type(i) is not int or not 0<=i<len(fees) for i in ids):
                raise ValueError('invalid cost or setup ID')
    menu = [[(v,frozenset(ids)) for v,ids in site] for site in original]
    kept = [_reduce(site) for site in menu]
    unpaid = frozenset(range(len(fees)))
    def total(plan):
        ids = set()
        result = 0
        for s,i in zip(menu,plan,strict=True):
            v,ds = s[i]
            result += v
            ids.update(ds)
        return result + sum(fees[j] for j in ids)
    stats = dict(removed=sum(map(len,menu))-sum(map(len,kept)), hits=0, pruned=0)
    nodes = []
    def node(i, rem, k, kind, data):
        nodes.append((i,sorted(rem),k,kind,data))
        return len(nodes)-1
    if method == 'auto':
        method = 'closure' if all(any(not d for _,d in s) and
                                  sum(bool(d) for _,d in s)<=1 for s in menu) else 'branch'
    if method == 'closure':
        incumbent,rows = _closure(fees, menu)
    else:
        rows = _prices(fees,menu,unpaid)
        proposals = [[min(range(len(s)),key=lambda j: s[j][0]+sum(r[i] for i in s[j][1]))
                      for s,r in zip(menu,prices)]
                     for prices in (rows, [[0]*len(fees)]*len(menu), [fees]*len(menu))]
        incumbent = min(proposals,key=total)
    upper = total(incumbent)
    cache = {}

    def search(i, rem, cap):
        # Return either an exact optimum or a proof that cost >= cap.
        key = i,rem
        if key in cache:
            stats['hits'] += 1
            return cache[key]
        if i == len(menu):
            return 0,[],node(i,rem,0,'zero',None)
        if cap is not None:
            prices = _bounds(menu[i:], _prices(fees,menu[i:],rem))
            floor = sum(v for v,_ in prices)
            if floor >= cap:
                stats['pruned'] += 1
                return floor,None,node(i,rem,floor,'dual',prices)
        best, plan, children = cap, None, []
        for j in kept[i]:
            v,ds = menu[i][j]
            price = v+sum(fees[d] for d in rem & ds)
            child_cap = None if method=='dp' or best is None else max(0,best-price)
            tail, picks, child = search(i+1,rem-ds,child_cap)
            children.append(child)
            if picks is not None and (best is None or price+tail < best):
                best,plan = price+tail,[j]+picks
        result = best,plan,node(i,rem,best,'split',children)
        if plan is not None:
            cache[key] = result
        return result

    if method in ('closure','dual'):
        prices = _bounds(menu,rows)
        lower = sum(v for v,_ in prices)
        root = node(0,unpaid,lower,'dual',prices)
    else:
        lower, plan, root = search(0,unpaid,None if method=='dp' else upper)
        if plan is not None:
            incumbent = plan
    value = total(incumbent)
    if lower>value or (method!='dual' and lower!=value):
        raise ArithmeticError('certificate gap')
    return dict(method=method, indices=incumbent, cost=value, lower=lower,
                optimal=value==lower, states=len(nodes), **stats,
                proof=(fees,original,kept,nodes,root))


def verify(result):
    """Check the generated proof using the compiled modules on LEAN_PATH."""
    with tempfile.TemporaryDirectory() as d:
        path = Path(d)/'Result.lean'
        path.write_text(certificate(result))
        subprocess.run(['lean','-DwarningAsError=true',path],cwd=ROOT,check=True,stdout=sys.stderr)


def certificate(result):
    """Emit a Lean proof DAG, with explicit original menus and witnesses."""
    fees,menu,kept,nodes,root = result['proof']
    def seq(values):
        return '['+','.join(values)+']'
    def row(site):
        return seq(f'⟨{cost},{deps}⟩' for cost,deps in site)
    out = ['import proofs.Optimize','open MinArc.Joint MinArc.Optimize',
           'set_option maxRecDepth 8192','set_option maxHeartbeats 8000000',
           f'def setup : List Nat := {fees}']
    for i,s in enumerate(menu):
        out.append(f'def site{i} : Plan := {row(s)}')
    out.append(f'def suffix{len(menu)} : Menu := []')
    for i in reversed(range(len(menu))):
        out.append(f'def suffix{i} : Menu := site{i} :: suffix{i+1}')
    for idx,(i,rem,k,kind,data) in enumerate(nodes):
        fs = seq(f'({fees[d]},{d})' for d in rem)
        out.append(f'theorem lb{idx} : Bound {fs} suffix{i} {k} := by')
        if kind == 'zero':
            out.append('  exact zero')
        elif kind == 'dual':
            prices = seq(f'({v},{r})' for v,r in data)
            out.append(f'  exact dual (rs := {prices}) (by decide +kernel)')
        else:
            picks = row(menu[i][j] for j in kept[i])
            out.append(f'  change Bound _ (site{i} :: suffix{i+1}) _')
            out.append(f'  refine reduce {picks} (by decide +kernel) ?_')
            for j,child in zip(kept[i],data,strict=True):
                child_k = nodes[child][2]
                out.append(f'  refine branch (b := {child_k}) ?_ (by decide +kernel) ?_')
                out.append(f'  exact lb{child}')
            out.append('  exact done')
    witness = row(s[i] for s,i in zip(menu,result['indices'],strict=True))
    out.append(f'def winner : Plan := {witness}')
    out.append('theorem feasible : allowed setup suffix0 winner := checked (by decide +kernel)')
    out.append(f"theorem measured : cost setup winner = {result['cost']} := by decide +kernel")
    out.append(f"theorem lower : Bound setup.zipIdx suffix0 {result['lower']} := lb{root}")
    if result['optimal']:
        out.append('theorem minimum : Optimal setup suffix0 winner := certify feasible measured lower')
        out.append('#print axioms minimum')
    else:
        out.append('#print axioms lower')
    return '\n'.join(out)+'\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('problem',type=Path)
    parser.add_argument('--method',choices=['auto','dual','closure','dp','branch'],default='auto')
    parser.add_argument('--proof',type=Path)
    parser.add_argument('--verify',action='store_true')
    args = parser.parse_args()
    data = json.loads(args.problem.read_text())
    result = solve(data['fees'],data['menu'],args.method)
    if args.verify:
        verify(result)
    if args.proof:
        with args.proof.open('x') as f:
            f.write(certificate(result))
    print(json.dumps({k:v for k,v in result.items() if k!='proof'}))

if __name__ == '__main__':
    main()
