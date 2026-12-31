"""Bottom-up pooling and exact Moore minimization for 16-bit byte history."""
from collections import Counter, defaultdict
from math import gcd, log2

SCALE = 1024


def row(counts):
    # Exact, reduced probabilities. Empty contexts fall back to uniform.
    if not counts:
        return tuple((i,1) for i in range(256))
    divisor = gcd(*counts.values())
    return tuple(sorted((i,n//divisor) for i,n in counts.items()))


def partition(data):
    """Charge one tag per node. Leaves store support and (byte,u32) pairs."""
    raw = defaultdict(Counter)
    for i in range(2,len(data)):
        raw[(data[i-2]<<8)|data[i-1]][data[i]] += 1
    uniform = row({})
    choices = {}

    def visit(history, depth):
        children = None
        if depth == 16:
            counts = raw.get(history,{})
        else:
            left, a = visit(history,depth+1)
            right, b = visit(history | (1 << depth),depth+1)
            counts = Counter(left)
            counts.update(right)
            children = SCALE+a+b
        if not counts:
            # A distinguished uniform fallback costs a tag and a support field.
            choices[history,depth] = uniform
            return counts, 10*SCALE
        key = row(counts)
        n = sum(counts.values())
        loss = sum(v*log2(n/v) for v in counts.values())
        single = SCALE*(10+40*len(key)) + round(loss*SCALE)
        if children is not None and children < single:
            return counts, children
        choices[history,depth] = key
        return counts,single

    _,cost = visit(0,0)
    labels, dictionary = [None]*65536, {}
    leaves = 0
    def assign(h,depth):
        nonlocal leaves
        if (h,depth) in choices:
            key = choices[h,depth]
            i = dictionary.setdefault(key,len(dictionary))
            leaves += 1
            for j in range(h,65536,1<<depth):
                labels[j] = i
        else:
            assign(h,depth+1)
            assign(h | (1<<depth),depth+1)
    assign(0,0)
    return labels,list(dictionary),dict(leaves=leaves, rows=len(dictionary),
        observed_histories=len(raw), estimated_bits=cost/SCALE+8*min(2,len(data)))


def minimize(labels):
    """The second input byte erases all original history. One refinement suffices."""
    if len(labels) != 65536:
        raise ValueError('need all 16-bit histories')
    blocks = [tuple(labels[i:i+256]) for i in range(0,65536,256)]
    groups = {}
    ids = [groups.setdefault((label,blocks[h&255]),len(groups))
           for h,label in enumerate(labels)]
    reps = [None]*len(groups)
    for h,i in enumerate(ids):
        if reps[i] is None:
            reps[i] = h
    edges = [tuple(ids[i:i+256]) for i in range(0,65536,256)]
    banks = {}
    states = [(labels[h],banks.setdefault(edges[h&255],len(banks))) for h in reps]
    for h,i in enumerate(ids):
        if states[i][0] != labels[h] or edges[h&255] != edges[reps[i]&255]:
            raise ValueError('invalid quotient')
    return ids, states, list(banks), reps


def witness(labels,a,b):
    """Shortest distinguishing input, or None for equivalent histories."""
    if labels[a] != labels[b]:
        return b''
    for x in range(256):
        if labels[(a&255)*256+x] != labels[(b&255)*256+x]:
            return bytes([x])
    return None


def synthesize(data):
    labels, rows, summary = partition(data)
    ids, states, banks, reps = minimize(labels)
    # Replay the actual transition system. Histories are reachable by two bytes.
    q = ids[0]
    h = 0
    for x in data:
        h = (256*h+x)&65535
        q = banks[states[q][1]][x]
        if q != ids[h]:
            raise ValueError('machine replay mismatch')
    summary.update(states=len(states),transition_banks=len(banks),
                   histories=len(ids),replayed=len(data))
    return summary,dict(rows=rows,states=states,banks=banks,representatives=reps,start=ids[0])
