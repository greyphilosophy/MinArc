"""Structured x86-64 ALU search. Never import the narrow movement bounds."""
from functools import lru_cache
from hashlib import sha256
from itertools import combinations
from pathlib import Path

if __package__:
    from . import orbit_bounds
    from .search import COPY, RET, STORE, MOV, replay
else:
    import orbit_bounds
    from search import COPY, RET, STORE, MOV, replay

IMMEDIATE = {
    176: ("mov", lambda a,v: v), 4: ("add", lambda a,v: a+v),
    44: ("sub", lambda a,v: a-v), 52: ("xor", lambda a,v: a^v),
    36: ("band", lambda a,v: a&v), 12: ("bor", lambda a,v: a|v),
}
UNARY = {
    "fec0": ("inc", lambda a: a+1), "fec8": ("dec", lambda a: a-1),
    "f6d8": ("neg", lambda a: -a), "f6d0": ("inv", lambda a: ~a),
    "d0e0": ("shl", lambda a: a<<1), "d0e8": ("shr", lambda a: a>>1),
    "d0c0": ("rol", lambda a: (a<<1)|(a>>7)),
    "d0c8": ("ror", lambda a: (a>>1)|(a<<7)),
    "d0f8": ("sar", lambda a: (a>>1)|(a&128)),
}
OPS = {bytes((op,v)): (lambda a, f=f, v=v: f(a,v)&255)
       for op,(_,f) in IMMEDIATE.items() for v in range(256)}
OPS.update({bytes.fromhex(k): (lambda a, f=f: f(a)&255) for k,(_,f) in UNARY.items()})


@lru_cache(maxsize=1)
def orbit_cover():
    """Smallest union of recurrence templates covering every zero-start pair."""
    pairs = {(f(0), f(f(0))) for f in OPS.values()}
    for size in range(1, 6):
        for cs in combinations(range(5), size):
            if all(any(y == (c*x)%256 for c in cs) for x,y in pairs):
                return cs
    raise ValueError("No valid orbit cover in template bank")


def discover(data, fuel=None):
    n = len(data)
    fuel = max(64, 3*n+2) if fuel is None else fuel
    if not n+2 <= fuel < 2**64:
        raise ValueError("require n+2 <= fuel < 2^64")
    best = COPY+data
    # Semantic cuts precede instruction enumeration, including orbit_cover.
    events = []
    nz = next((i for i,v in enumerate(data) if v), None)
    lower = min(n+1, 4) if nz is None else min(n+3, 6)
    rule = "zero" if nz is None else "nonzero"
    conflict = orbit_bounds.collision(data)
    if conflict:
        events.append(conflict)
        lower = conflict["lower"]

    windows = None if events else orbit_bounds.discover(data)
    if windows:
        lower = n+3 if fuel < 4*n+1 else min(n+3, 8)
        events.append(dict(rule="semantic", windows=windows, lower=lower,
                           minimum_ticks=4*n+1, eliminated="zero or one update per active iteration"))
    if not events:
        coeffs = orbit_cover()
        if n >= 3 and data[0] != data[1]:
            x,y,z = data[:3]
            def related(a,b):
                return any(b == (a*c)%256 for c in coeffs)
            if fuel < 3*n+1:
                lower,rule = n+3,"fuel"
            elif not ((x == 0 and related(y,z)) or related(x,y)):
                lower,rule = min(n+3, 8),"orbit"
        events.append(dict(rule=rule, lower=lower, coefficients=coeffs))

    def offer(code):
        nonlocal best
        if len(code) < len(best) and replay(code,n,fuel,alu=OPS) == data:
            best = code

    def loop(prefix, body):
        offer(prefix+body+bytes((226,254-len(body)))+RET)

    if nz is None:
        if n and fuel >= 2*n+1:
            loop(b"",STORE)
        if len(best) > n+1:
            offer(STORE*n+RET)
    elif n and lower < len(best):
        if not windows:
            loop(MOV[data[0]],STORE)
        # Try both store phases, then a paid initial value. Filter on
        # consecutive output pairs before replaying a full candidate.
        for op,f in (() if windows else OPS.items()):
            if len(best) == lower:
                break
            if f(data[0]) != data[1] or f(data[1]) != data[2]:
                continue
            if data[0] == 0:
                loop(b"",STORE+op)
            if f(0) == data[0]:
                loop(b"",op+STORE)
            loop(MOV[data[0]],STORE+op)
        # Invert the first observed transition to determine the immediate
        # after a unary operation, then verify the composed recurrence.
        if data[0] == 0 and lower < len(best) and len(best) > 8 and fuel >= 4*n+1:
            for key in UNARY:
                op = bytes.fromhex(key)
                g = OPS[op]
                start = g(0)
                for adjust in (bytes((4,(data[1]-start)&255)), bytes((52,data[1]^start))):
                    if OPS[adjust](g(data[1])) == data[2]:
                        loop(b"", STORE+op+adjust)
    if len(best) < lower or replay(best,n,fuel,alu=OPS) != data:
        raise ValueError("inconsistent raw witness")
    return best, dict(scope="WideALU.Produces", status="unchecked proposal",
                      n=n, fuel=fuel, lower=lower, upper=len(best), events=events,
                      target_sha256=sha256(data).hexdigest(), code_sha256=sha256(best).hexdigest(),
                      open=[] if lower == len(best) else ["exclude remaining structured blocks"])


def block(raw):
    terms = []
    while raw:
        if raw.startswith(STORE):
            terms.append("none")
            raw = raw[1:]
        else:
            op,raw = raw[:2],raw[2:]
            term = (f".{IMMEDIATE[op[0]][0]} {op[1]}" if op[0] in IMMEDIATE
                    else "."+UNARY[op.hex()][0])
            terms.append(f"some ({term})")
    return "["+",".join(terms)+"]"


def certificate(data, code, report, name="bound"):
    n,f,low = report["n"],report["fuel"],report["lower"]
    event = report["events"][-1]
    rule = event["rule"]

    args,finish = "", "  omega"
    if rule == "semantic":
        args,finish = orbit_bounds.certificate(event["windows"], f)
    elif rule == "successor":
        j,i = event["indices"]
        v,u,w = event["values"]
        args = f"""(p : xs[{j}]? = some {v}) (q : xs[{j+1}]? = some {u})
    (s : xs[{i}]? = some {v}) (t : xs[{i+1}]? = some {w})"""
        finish = f"""  have h := collisionFloor xs code {f} {j} {i} {v} {u} {w}
    (by rw [len]; decide) (by decide) p q s t (by decide) run
  omega"""
    elif rule in ("orbit","fuel"):
        x,y,z = data[:3]
        args = f"(rest : List UInt8) (obs : xs = {x}::{y}::{z}::rest)"
        finish = f"""  have h := window _ _ _ _ obs (by decide)
  have reject : ¬ Window {name}Rel {x} {y} {z} := by
    unfold Window {name}Rel
    decide
  rcases h with lit | ⟨_,_,big | bad⟩
  · omega
  · omega
  · exact (reject bad).elim""" if rule == "orbit" else """  have h := window _ _ _ _ obs (by decide)
  omega"""
    elif rule == "nonzero":
        i = next(k for k,v in enumerate(data) if v)
        args = f"(obs : xs[{i}]? = some {data[i]})"
        finish = f"""  have h := nz ⟨{data[i]},List.mem_of_getElem? obs,by decide⟩
  omega"""
    prelude = setup = ""
    if "coefficients" in event:
        expressions = ["0","x","x+x","x+x+x","x+x+x+x"]
        relation = " ∨ ".join("y = "+expressions[c] for c in event["coefficients"])
        setup = f"  obtain ⟨base,nz,window⟩ := bounds _ {name}Cover xs code {f} (by omega) (by decide) run"
        prelude = f"""
def {name}Rel (x y : UInt8) := {relation}
theorem {name}Cover : Covers {name}Rel := by
  intro op
  cases op <;> simp [{name}Rel,step,UInt8.sub_eq_add_neg] <;> decide

"""
    proof = prelude + f"""
theorem {name} (xs code : List UInt8) (len : xs.length = {n}) {args}
    (run : Produces {f} code xs) : {low} ≤ code.length := by
{setup}
{finish}
"""
    if code.startswith(COPY):
        return proof + f"""
theorem {name}Witness (xs : List UInt8) (len : xs.length = {n}) :
    Produces {f} ([243,164,195]++xs) xs ∧ ([243,164,195]++xs).length = {len(code)} := by
  exact ⟨.copy xs (by omega), by simp [len]⟩
"""
    if n > 64:
        return proof
    if len(code) >= 4 and code[-3] == 226:
        pc = len(code)-1+code[-2]-256
        p,b = block(code[:pc]),block(code[pc:-3])
        term = f"loopCode {p} {b} []"
        witness = f".loop {p} {b} [] {n} _ (by decide) (by decide) (by decide) (by decide) (by decide)"
    else:
        term = f"bytes {block(code[:-1])} ++ [195]"
        witness = f".flat {block(code[:-1])} (by decide)"
    return proof + f"""
set_option maxRecDepth 4096 in
set_option maxHeartbeats 2000000 in
theorem {name}Witness : Produces {f} {list(code)} {list(data)} ∧
    ({list(code)} : List UInt8).length = {len(code)} := by
  rw [show ({list(code)} : List UInt8) = {term} by decide]
  exact ⟨{witness},by decide⟩
"""


def source(proofs, *, embedded=False):
    root = Path(__file__).with_name("obligation_search")
    # Recursive.lean already imports Std when embedding the ALU model.
    header = "" if embedded else "import Std.Tactic.BVDecide\n"
    body = []
    for name in ("Model", "ALU", "Semantic"):
        for line in (root/(name+".lean")).read_text().splitlines():
            if not line.startswith("import "):
                body.append(line)
    return header+"\n".join(body)+"\nnamespace WideALU\n"+proofs+"\nend WideALU\n"
