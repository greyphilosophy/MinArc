"""Counterexample-guided search over guarded affine cost inequalities."""
from itertools import product


def holds(guard, j, r):
    left, right = guard
    values = (0, j, r)
    return values[left] <= values[right] if left == right else values[left] < values[right]


def price(coeffs, j, r):
    a, b, c = coeffs
    return a*j + b*r + c


def counterexample(guard, coeffs):
    # Probe the relaxation, not just realizable programs. For fixed j,r
    # larger body/prologue costs cannot falsify a lower inequality.
    probes = (*range(9), 16, 64, 127, 128)
    for j, r in product(probes, repeat=2):
        if holds(guard, j, r):
            for pre in (0, 2):
                body = max(1+2*j, 1+2*r if not pre else 0)
                if price(coeffs, j, r) > pre + body + 3:
                    return j, r, pre, body
    return None


def synthesize(j, r, lower, upper):
    guards = [(0, 0)] + [(a,b) for a,b in product(range(3), repeat=2) if a != b]
    pool = [(g,c) for g in guards if holds(g,j,r)
            for c in product(range(4), range(4), range(10))
            if lower < price(c,j,r) <= upper]
    examples = []
    initial = len(pool)
    while pool:
        # Prefer a stronger conclusion, then simpler reusable guards.
        g,c = max(pool, key=lambda pair: price(pair[1],j,r))
        bad = counterexample(g,c)
        if bad is None:
            return dict(guard=g, coefficients=c, candidates=initial,
                        counterexamples=examples, proposed=price(c,j,r))
        x,y,p,b = bad
        examples.append(dict(guard=g, coefficients=c, j=x, r=y, pre=p, body=b))
        pool = [(h,d) for h,d in pool if not holds(h,x,y) or price(d,x,y) <= p+b+3]
    return None


def lemma(name, proposal):
    a,b,c = proposal["coefficients"]
    left,right = proposal["guard"]
    terms = ("0","j","r")
    guard = "True" if left == right else f"{terms[left]} < {terms[right]}"
    return f"""
theorem {name}Learned (j r pre body : Nat)
    (_guard : {guard}) (_move : 1+2*j ≤ body)
    (_reach : 2 ≤ pre ∨ 1+2*r ≤ body) :
    {a}*j + {b}*r + {c} ≤ pre+body+3 := by
  omega
"""


def extensions(z, x, y, n, fuel, lower, upper):
    """Learn from synthetic translations, phase splits and timing envelopes."""
    # Infer a translation-invariant recurrence y = a*z + b*x (mod 256).
    recurrence = [(a,b) for a,b in product(range(-3,4), repeat=2)
                  if all((a*u+b*(u+d)-u-2*d)%256 == 0
                         for u,d in product(range(4),range(-2,3)))]
    for a,b in recurrence:
        if (a*z+b*x-y)%256:
            return dict(kind="recurrence", coefficients=[a,b], proposed=n+3)

    d = (y-x+128)%256-128
    j = abs(d)
    # Find a signed linear form bounded by the number of unit steps
    # regardless of where the store falls in a shortest traversal.
    # Require tightness at both endpoint placements (store first or last).
    for c in range(-4,5):
        if abs(1+c) != 1:
            continue
        if any(abs(t+c*k) > abs(t) for t in range(-8,9)
               for k in range(min(t,0),max(t,0)+1)):
            continue
        # Reflection aliases starts separated by 128. Use the independent
        # unsigned prefix bound when it already excludes a free start.
        radial = min(z,256-z) > j
        if not radial and not j < (d+c*z)%256 < 256-j:
            continue
        # Learn the strongest polynomial a*n*j + b*n + c0 over the
        # cheapest remaining prologue and extra-iteration alternatives.
        def value(co, length, stride):
            a,b,h = co
            return a*length*stride+b*length+h

        pool = [co for co in product(range(3),range(5),range(5))
                if all(value(co,m,s) <= p+m*(t+1)+1
                       for m,s in product(range(1,8),range(9))
                       for p,t in ((1,s+1),(0,s+2)))]
        poly = max(pool, key=lambda co: value(co,n,j))
        minimum = value(poly,n,j)
        if minimum > fuel:
            return dict(kind="nonlinear", coefficient=None if radial else c, polynomial=poly,
                        required=minimum, proposed=n+3)
        if lower < 6+2*j <= upper:
            return dict(kind="signed", coefficient=c, proposed=6+2*j)
    return None


def extended_proof(name, proposal, z, x, y, j, f, n, proof):
    start = f"""  have h := constraints xs {f} _ {z} {x} {y} space limit (by decide)
    (by decide) (by decide) (by decide) h0 h1 h2 run
  rw [show jump {x} {y} = {j} by decide] at h
  rcases h with literal | ⟨pre,body,total,_,reachFact,a,t,ph,ep,eb,steps,time⟩
  · omega
"""
    if proposal["kind"] == "recurrence":
        a,b = proposal["coefficients"]
        formula = f"(({a})*(z:Int) + ({b})*(x:Int))%256 = (y:Int)%256"
        return f"""
theorem {name}Recurrence (z x y a t : Nat) (p : Phase z x y a t) :
    {formula} := by
  obtain ⟨d,u,v,_⟩ := p
  omega
""" + proof + start + f"""  have impossible := {name}Recurrence _ _ _ _ _ ph
  omega
"""
    c = proposal["coefficient"]
    if c is None:
        result = ""
        tail = start + f"""  rw [show jump 0 {z} = {min(z,256-z)} by decide] at reachFact
  have split : 1 ≤ a ∨ 2+{j} ≤ t := by omega
"""
    else:
        result = f"""
theorem {name}Signed (z x y a t j : Nat) (p : Phase z x y a t)
    (lo : (j:Int) < ((y:Int)-x+({c})*z)%256)
    (hi : ((y:Int)-x+({c})*z)%256 < 256-(j:Int)) :
    1 ≤ a ∨ 2+j ≤ t := by
  obtain ⟨d,u,v,h⟩ := p
  rcases h with h | ⟨k,r,l,w⟩
  · exact .inl h
  have e : ((y:Int)-x+({c})*z)%256 = (d-2*k)%256 := by omega
  omega
"""
        tail = start + f"""  have split := {name}Signed _ _ _ _ _ {j} ph (by decide) (by decide)
"""
    if proposal["kind"] == "nonlinear":
        a,b,h = proposal["polynomial"]
        result += f"""
theorem {name}Fuel (n j a t : Nat) (pos : 0 < n) (base : 1+j ≤ t)
    (extra : 1 ≤ a ∨ 2+j ≤ t) :
    {a}*(n*j) + {b}*n + {h} ≤ a+n*(t+1)+1 := by
  rcases extra with hp | ht
  · have m := Nat.mul_le_mul_left n (show j+2 ≤ t+1 by omega)
    rw [Nat.mul_add] at m
    omega
  · have m := Nat.mul_le_mul_left n (show j+3 ≤ t+1 by omega)
    rw [Nat.mul_add] at m
    omega
"""
        tail += f"""  rw [len] at time
  have need := {name}Fuel {n} {j} a t (by decide) steps split
"""
    return result + proof + tail + "  omega\n"
