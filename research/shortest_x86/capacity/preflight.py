"""Training-free diagnostics and scheduling for the FIFO capacity search."""
from fractions import Fraction
import hashlib
import math
from pathlib import Path
import random


ROOT = Path(__file__).resolve().parents[1]


def rank(rows):
    """Exact elimination on small integer matrices."""
    basis = {}
    for row in rows:
        v = list(map(Fraction, row))
        for j in range(len(v)):
            if not v[j]:
                continue
            if j not in basis:
                basis[j] = [x / v[j] for x in v]
                break
            v = [x - v[j]*y for x, y in zip(v, basis[j])]
    return len(basis)


def modular_rank(rows):
    """A lower bound over Q, certified by pivots modulo the prime 65521."""
    basis = {}
    for row in rows:
        v = [x % 65521 for x in row]
        for j in range(len(v)):
            if not v[j]:
                continue
            if j not in basis:
                inv = pow(v[j], -1, 65521)
                basis[j] = [x*inv % 65521 for x in v]
                break
            v = [(x-v[j]*y) % 65521 for x,y in zip(v,basis[j])]
    return len(basis)


def structural_rank(rows):
    """Maximum bipartite matching bounds every nonvanishing minor."""
    edges = [[j for j,x in enumerate(row) if x] for row in rows]
    match = {}

    def augment(i, seen):
        for j in edges[i]:
            if j not in seen:
                seen.add(j)
                if j not in match or augment(match[j], seen):
                    match[j] = i
                    return True
        return False

    return sum(augment(i,set()) for i in range(len(rows)))


def byte_bounds(data):
    counts = [[0]*256 for _ in range(256)]
    for x,y in zip(data,memoryview(data)[1:]):
        counts[x][y] += 1
    unique = set(map(tuple,counts))
    nonzero = len(unique - {(0,)*256})
    upper = min(nonzero, structural_rank(counts))
    differences = [[x-y for x,y in zip(row,counts[0])] for row in counts]
    def interval(rows, ceiling):
        lower = modular_rank(rows)
        if lower < ceiling and ceiling <= 96:
            lower = ceiling = rank(rows)
        return [lower, ceiling]

    return dict(hankel_minor=interval(counts, upper),
                affine_output=interval(differences, min(len(unique)-1,upper)),
                state_bits=(len(unique)-1).bit_length(),
                scalar_hinges=sum(any(x+z != 2*y for x,y,z in zip(a,b,c))
                                  for a,b,c in zip(counts,counts[1:],counts[2:])))


def diagnostics(data):
    # Bigram counts in the low-nibble sequence. No wraparound.
    table = [[0]*16 for _ in range(16)]
    prev = data[0] & 15
    for byte in memoryview(data)[1:]:
        cur = byte & 15
        table[prev][cur] += 1
        prev = cur
    contrasts = [[x-y for x, y in zip(row, table[0])] for row in table]
    distinct = len(set(map(tuple, table)))
    bends = sum(any(x+z != 2*y for x,y,z in zip(a,b,c))
                for a,b,c in zip(table, table[1:], table[2:]))
    return dict(hankel_minor_rank=rank(table), affine_output_rank=rank(contrasts),
                state_bits=(distinct-1).bit_length(), scalar_hinges=bends)


def diversity(pairs, width, seed):
    """Average binary entropy of frozen random threshold features."""
    rng = random.Random(seed)
    total = 0.
    for _ in range(width):
        mask = rng.randrange(1, 65536)
        threshold = mask.bit_count()//2
        p = sum((x & mask).bit_count() > threshold for x in pairs)/len(pairs)
        if 0 < p < 1:
            total -= p*math.log2(p)+(1-p)*math.log2(1-p)
    return total


def schedule(data):
    from .models import PLANS
    if not data:
        raise ValueError("empty input")
    step = max(1, (len(data)+4095)//4096)
    history = [(data[i-1] << 8) | data[i] for i in range(1,len(data),step)] or [data[0]]
    lexical = [x for x in history if 97 <= (x & 255 | 32) <= 122]
    state = {w: diversity(history,w,17) for w,_,_ in PLANS.values()}
    word = {w: diversity(lexical,w,29) if lexical else 0 for _,w,_ in PLANS.values()}
    scores = {}
    for name,(w,v,grow) in PLANS.items():
        # Approximate growth by its initial width. Routed readout uses 48 units.
        active = 32 if grow else w
        readout = 48 if name == "routed" else active
        scores[name] = round((state[active]*readout/active + word[v]) /
                             math.sqrt(w*w + v*v), 9)
    return sorted(scores,key=scores.get,reverse=True),scores


def report(path):
    from .models import PLANS
    if path.is_dir():
        chunks = []
        for line in (ROOT.parent/'calgary.sha256').read_text().splitlines():
            digest,name = line.split()
            chunk = (path/name).read_bytes()
            if hashlib.sha256(chunk).hexdigest()!=digest:
                raise ValueError(f"unexpected Calgary file {name}")
            chunks.append(chunk)
        data = b''.join(chunks)
    else:
        data = path.read_bytes()
    order,scores = schedule(data)
    result = dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),
                  hankel_profile=hankel_profile(data),
                  exact_count_task=diagnostics(data),byte_count_bounds=byte_bounds(data),order=order,scores=scores,
                  retained=len(order),widths=sorted({p[0] for p in PLANS.values()}))
    if path.is_dir():
        best = {}
        for row in (ROOT/'champions/standings.tsv').read_text().splitlines():
            size,author,*_ = row.split('\t')
            if author in ('Jordan Parsons','Nunziante Immediata','Kamila Szewczyk'):
                best[author] = min(int(size),best.get(author,int(size)))
        result['historical_contest_bytes'] = best
        from .architecture import pretraining
        bounds = pretraining(PLANS, result["sha256"], best)
        from .acquisition import analyze, record
        from .audit import snapshot, validate
        archived = snapshot()
        validate(archived)
        bounds["online_information"] = analyze(archived,record())
        from .velocity import report as speed_report
        bounds["prediction_velocity"] = speed_report(archived)
        from .efficiency import report as efficiency_report, record as efficiency_record
        bounds["update_efficiency"] = efficiency_report(archived,efficiency_record())
        # A separate exact task, never an exclusion for nonlinear prediction.
        lower = result["byte_count_bounds"]["hankel_minor"][0]
        bounds["exact_linear_only"] = [name for name,(width,_,_) in PLANS.items()
                                       if width < lower]
        result["architecture_bounds"] = bounds
        result["order"] = [name for name in order if name in bounds["online"]]
        result["retained"] = len(result["order"])
    return result


def projection_curve(rows):
    """Pivoted orthogonal projections, exact squared Frobenius residuals."""
    work = [list(map(Fraction, row)) for row in rows]

    def dot(x, y):
        return sum(a*b for a, b in zip(x, y))

    curve = []
    while True:
        norms = [dot(row, row) for row in work]
        curve.append(sum(norms))
        peak = max(norms, default=0)
        if not peak:
            return curve
        pivot = work[norms.index(peak)]
        for i, row in enumerate(work):
            factor = dot(row, pivot) / peak
            work[i] = [x-factor*y for x, y in zip(row, pivot)]


def hankel_profile(data):
    """Fixed length low-bit past/future blocks, with overlapping counts."""
    result = []
    for depth in range(1, 5):
        n = 1 << depth
        counts = [0]*(n*n)
        word = 0
        for i, byte in enumerate(data):
            word = ((word << 1) | (byte & 1)) & (n*n-1)
            if i+1 >= 2*depth:
                counts[word] += 1
        rows = [counts[i:i+n] for i in range(0, n*n, n)]
        left, right = rank(rows[:n//2]), rank(rows[n//2:])
        errors = projection_curve(rows)
        joint = len(errors)-1
        result.append(dict(depth=depth, windows=sum(counts), rank=joint,
                           oldest_bit_ranks=[left, right],
                           shared_dimensions=left+right-joint,
                           greedy_99_dimensions=next(k for k, e in enumerate(errors)
                                                     if 100*e <= errors[0]),
                           residual_energy_fraction=[float(e/errors[0]) if errors[0] else 0
                                                     for e in errors]))
    return result
