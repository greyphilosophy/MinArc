"""Optional certificate discovery for the interval codec. No solver trust."""
import itertools


def discover(report, n):
    """Find integer document and subset charges. Failure is inconclusive."""
    import numpy as np
    from scipy.optimize import linprog

    if not 1 <= n <= 14:
        raise ValueError("expected 1..14 documents")
    edges = report['edges']
    # Each document has one incoming edge and at most one outgoing edge.
    # Expand a run to its incoming edge and internal consecutive arcs.
    matrix = np.zeros((len(edges), 2*n+1))
    for k,(prev,start,end,_) in enumerate(edges):
        matrix[k,start:end] = 1
        matrix[k,n+prev+1] = -1
        matrix[k,n+start+1:n+end] = -1
    rhs = np.array([r[-1] for r in edges])
    objective = np.array([1]*n + [-1]*(n+1))
    target = report['total']-2-4*n
    cuts = []
    for _ in range(16):
        result = linprog(-objective, matrix, rhs, bounds=(0,None))
        if not result.success:
            return None
        x = np.rint(result.x).astype(int)
        values = x[:n]-x[n+1:2*n+1]
        if (min(values) >= 0 and max(matrix@x-rhs) <= 0 and objective@x == target):
            return dict(values=values.tolist(),
                        potential=x[n+1:2*n+1].tolist()+[int(x[n])],
                        cuts=[[sorted(s),int(z)] for s,z in zip(cuts,x[2*n+1:]) if z])
        flows = [(p,i,j,-v) for (p,i,j,_),v in zip(edges,result.ineqlin.marginals)
                 if v < 0]
        # A route must enter every nonempty subset at least once.
        def violated():
            for mask in range(1,1<<n):
                s = {i for i in range(n) if mask >> i & 1}
                if s in cuts:
                    continue
                incoming = sum(w for p,i,j,w in flows if p not in s and
                               any(k in s for k in range(i,j)))
                if incoming < .999:
                    yield s
        added = list(itertools.islice(violated(), 32))
        if not added:
            break
        for s in added:
            cuts.append(s)
            column = [int(p not in s and any(k in s for k in range(i,j)))
                      for p,i,j,_ in edges]
            matrix = np.c_[matrix,column]
            objective = np.r_[objective,1]
    return None
