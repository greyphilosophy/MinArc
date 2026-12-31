"""Find a minimum set of observed triples refuting all one-update laws."""
LAWS = ('delta', 'period', 'stable', 'shl', 'shr', 'rol', 'ror', 'sar')
ALL = (1 << len(LAWS))-1


def compatible(x, y, z):
    def shifts(v):
        return ((v*2)&255, v>>1, ((v*2)&255)|(v>>7),
                (v>>1)|((v&1)<<7), (v>>1)|(v&128))
    tests = [(y-x)%256 == (z-y)%256, x == z, y == z]
    tests.extend((y,z) == pair for pair in zip(shifts(x), shifts(y)))
    return sum(1 << i for i, ok in enumerate(tests) if ok)


def discover(data):
    # Equal masks are interchangeable for the proof. Keep the earliest.
    observations = {}
    live = ALL
    for i in range(len(data)-2):
        mask = compatible(*data[i:i+3])
        observations.setdefault(mask, i)
        live &= mask
        if not mask:
            break
    if live:
        return None
    # Dynamic programming over intersections. No candidates are assembled.
    best = {ALL: ()}
    for mask, i in observations.items():
        for old, indices in list(best.items()):
            key, proposed = old & mask, indices+(i,)
            if key not in best or (len(proposed), proposed) < (len(best[key]), best[key]):
                best[key] = proposed
    return [dict(index=i, triple=list(data[i:i+3]), survives=compatible(*data[i:i+3]))
            for i in best[0]]


def certificate(windows, fuel):
    seen = {}
    for w in windows:
        for j, value in enumerate(w['triple']):
            i = w['index']+j
            if seen.setdefault(i, value) != value:
                raise ValueError('inconsistent observations')
    args = '\n    '.join(f'(p{i} : xs[{i}]? = some {v})' for i,v in sorted(seen.items()))
    lines = ['  have reject : ∀ l, ¬ Consistent xs l := by', '    intro l h', '    cases l with']
    for bit, law in enumerate(LAWS):
        w = next(w for w in windows if not w['survives'] & (1 << bit))
        i = w['index']
        x,y,z = w['triple']
        lines.extend([f'    | {law} =>',
                      f'      have bad := h {i} {x} {y} {z} p{i} p{i+1} p{i+2}',
                      f'      exact (show fits .{law} {x} {y} {z} ≠ true by decide) bad'])
    lines.extend([f'  rcases semanticShape xs code {fuel} (by rw [len]; decide) (by decide) run with lit | ⟨_,law | cost⟩',
                  '  · omega', '  · obtain ⟨l,h⟩ := law', '    exact (reject l h).elim', '  · omega'])
    return args, '\n'.join(lines)


def collision(data):
    seen = {}
    for i in range(len(data)-1):
        v,w = data[i],data[i+1]
        j,u = seen.setdefault(v,(i,w))
        if u != w:
            return dict(rule="successor", lower=len(data)+3, indices=(j,i), values=(v,u,w))
    return None
