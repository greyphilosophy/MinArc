"""Find target observations that rule out entire stateful kernel templates."""


def independent_edges(data):
    # Find three edges with distinct destinations and distinct modular deltas.
    # A matching of size three never needs a fourth choice at a vertex.
    choices = {}
    for i in range(len(data)-1):
        x,y = data[i],data[i+1]
        group = choices.setdefault(y,{})
        if len(group) < 3:
            group.setdefault((y-x)&255, i)
    owner = {}

    def augment(y, visited):
        for d in choices[y]:
            if d not in visited:
                visited.add(d)
                if d not in owner or augment(owner[d], visited):
                    owner[d] = y
                    return True
        return False

    for y in choices:
        if augment(y,set()) and len(owner) == 3:
            return sorted(choices[v][d] for d,v in owner.items())


def discover(data):
    if not data:
        return {}
    result = {}
    for i in range(len(data)-3):
        x,y,z,w = data[i:i+4]
        if (w-3*z+3*y-x) % 256:
            result['registers'] = dict(index=i, observation=list(data[i:i+4]))
            break
    indices = independent_edges(data)
    if indices:
        result['branch'] = [dict(index=i, observation=list(data[i:i+2])) for i in indices]
    values = sorted(set(data))
    result['table'] = dict(values=values, lower=17+len(values))
    return result


def certificate(data, cuts, name):
    if cuts != discover(data):
        raise ValueError('stateful cuts disagree with target')
    proof = ''
    if 'registers' in cuts:
        row = cuts['registers']
        i = row['index']
        x,y,z,w = row['observation']
        proof += f"""
theorem {name}Registers (p : Program) (s : Registers) (n : Nat) (step : UInt8)
    (body : p.body = [.single .addAD,.single (.addD step)])
    (room : {i+4} ≤ n) (obs : ((stream p s n).drop {i}).take 4 = {row['observation']}) :
    False := by
  have h := registers p s n {i} step {x} {y} {z} {w} body room obs
  exact (show ¬ four {x} {y} {z} {w} by unfold four; decide) h
"""
    if 'branch' in cuts:
        args, facts, values = [], [], []
        for j,row in enumerate(cuts['branch']):
            i = row['index']
            x,y = row['observation']
            values.extend((x,y))
            args.append(f'(r{j} : {i+2} ≤ n) (h{j} : ((stream p s n).drop {i}).take 2 = [{x},{y}])')
            facts.append(f'(branch p s n {i} c d t v {x} {y} body r{j} h{j})')
        proof += f"""
theorem {name}Branch (p : Program) (s : Registers) (n : Nat) (c : Cond) (d t v : UInt8)
    (body : p.body = [.single (.alu (.add d)),.single (.skip c t v)])
    {' '.join(args)} : False :=
  incompatible d v {' '.join(map(str,values))}
    {' '.join(facts)} (by decide) (by decide)
"""
    if 'table' in cuts:
        row = cuts['table']
        proof += f"""
def {name}Values : List UInt8 := {row['values']}
set_option maxRecDepth 4096 in
set_option maxHeartbeats 4000000 in
theorem {name}Memory (p : Program) (s : Registers) (n elapsed : Nat)
    (d : UInt8) (limit : Option UInt8) (body : p.body = lookupBody d limit)
    (ok : time p s n = some elapsed)
    (obs : ∀ v ∈ {name}Values, v ∈ stream p s n) :
    {row['lower']} ≤ (image p).length :=
  tableFloor p s n elapsed d limit body ok {name}Values (distinctValues _ (by decide)) (by decide) obs
"""
    return proof
