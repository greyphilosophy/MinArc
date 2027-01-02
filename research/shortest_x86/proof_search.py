"""Synthesize Lean lower bounds and replay witnesses in tiny, expanded ALU or stateful profiles."""
import argparse
import sys
from hashlib import sha256
import json
from pathlib import Path
import subprocess

if __package__:
    from .obligation_search.conjecture import lemma, synthesize, extensions, extended_proof
    from .search import COPY, DEC, INC, MOV, RET, STORE, replay
else:
    from obligation_search.conjecture import lemma, synthesize, extensions, extended_proof
    from search import COPY, DEC, INC, MOV, RET, STORE, replay


def discover(data, fuel=None):
    n = len(data)
    if fuel is None:
        fuel = max(64, 3*n+2)
    if not n+2 <= fuel < 2**64:
        raise ValueError("require n+2 <= fuel < 2^64")
    best = COPY + data
    events = []
    facts = []

    def offer(code):
        nonlocal best
        if len(code) < len(best) and replay(code, n, fuel) == data:
            best = code

    def loop(prefix, body):
        if n and len(body) <= 126:
            code = prefix + body + bytes((226, 254-len(body))) + RET
            # These candidate loops emit once per iteration, independent
            # of RCX. Reject prefix mismatches before a long replay.
            if n <= 64 or replay(code, 64, fuel) == data[:64]:
                offer(code)

    def refine(rule, lower, indices=()):
        nonlocal facts
        facts = [(i, data[i]) for i in indices]
        events.append(dict(rule=rule, lower=lower, upper=len(best), facts=facts))
        if lower >= len(best):
            return
        if rule == "stores":
            i = next((k for k, v in enumerate(data) if v), None)
            if i is not None:
                refine("nonzero", min(n+3, 6), [i])
        elif rule == "nonzero" and n >= 4:
            # Only a repeated single-store block can still win.
            x, y = data[1:3]
            if x != y:
                d = (y-x+128) % 256 - 128
                j = abs(d)
                feasible = 1+2*j <= 126 and n*(2+j)+1 <= fuel
                if feasible:
                    # Equivalent phases emit the same progression. Retain
                    # the cheapest prologue, breaking ties by phase.
                    op = INC if d > 0 else DEC
                    phases = []
                    for k in range(j+1):
                        start = (data[0] - k*(1 if d > 0 else -1)) % 256
                        phases.append((b'' if not start else MOV[start], k))
                    prefix, k = min(phases, key=lambda p: len(p[0]))
                    loop(prefix, op*k + STORE + op*(j-k))
                refine("movement", min(n+3, 4+2*j) if feasible else n+3, [1, 2])
            else:
                loop(MOV[x], STORE)
                loop(b'', STORE+MOV[x])
                refine("tail", lower, indices)
        elif rule in ("movement", "tail"):
            for i in range(1, n-2):
                a, b, c = data[i:i+3]
                if (a+c-2*b) % 256:
                    refine("broken", n+3, range(i, i+3))
                    break
            else:
                if rule == "movement":
                    x, y = data[1:3]
                    j = min((x-y)%256, (y-x)%256)
                    r = min(data[0], 256-data[0])
                    proposal = extensions(data[0], x, y, n, fuel, lower, len(best))
                    if proposal and (proposal["kind"] != "signed" or r <= j):
                        refine(proposal["kind"], proposal["proposed"], range(3))
                        events[-1]["synthesis"] = proposal
                        return
                    proposal = synthesize(j, r, lower, len(best))
                    if proposal:
                        refine("conjecture", proposal["proposed"], range(3))
                        events[-1]["synthesis"] = proposal

    if not any(data):
        loop(b'', STORE)
        if n+1 < len(best):
            offer(STORE*n + RET)
    refine("stores", min(n+1, 4))
    last = events[-1]
    assert last["lower"] <= len(best) and replay(best, n, fuel) == data
    return best, dict(status="unchecked proposal", scope="TinyProof.Produces", n=n, fuel=fuel, events=events,
                      target_sha256=sha256(data).hexdigest(), code_sha256=sha256(best).hexdigest(),
                      lower=last["lower"], upper=len(best),
                      open=[] if last["lower"] == len(best) else
                      ["exclude cheaper initialization, reset or fuel-feasible loop"])


def theorem(report, name="bound"):
    n, f, low = (report[k] for k in ("n", "fuel", "lower"))
    last = report["events"][-1]
    facts, rule = last["facts"], last["rule"]
    args = ""
    for k, (i, v) in enumerate(facts):
        src = f"xs.tail[{i-1}]" if rule == "broken" else f"xs[{i}]"
        args += f" (h{k} : {src}? = some {v})"
    proof = f"""
theorem {name} (xs : List Nat) (len : xs.length = {n}){args}
    (code : List UInt8) (exec : Produces {f} code xs) : {low} ≤ code.length := by
  have space : xs.length + 2 ≤ {f} := by omega
  have limit : {f} < modulus := by decide
  have run := relax _ _ _ exec
"""
    if rule == "broken":
        i, a = facts[0]
        b, c = facts[1][1], facts[2][1]
        proof += f"""  have broken : Broken xs.tail := ⟨{i-1},{a},{b},{c},h0,h1,h2,by unfold AP; decide⟩
  have h := (literalMinimum xs {f} space limit broken).2 _ run
"""
    elif rule in ("signed", "nonlinear", "recurrence"):
        z,x,y = (v for _,v in facts)
        j = min((x-y)%256, (y-x)%256)
        return extended_proof(name, last["synthesis"], z,x,y,j,f,n,proof)
    elif rule == "conjecture":
        z,x,y = (v for _,v in facts)
        j = min((x-y)%256, (y-x)%256)
        r = min(z, 256-z)
        proof = lemma(name, last["synthesis"]) + proof + f"""  have h := constraints xs {f} _ {z} {x} {y} space limit (by decide)
    (by decide) (by decide) (by decide) h0 h1 h2 run
  rw [show jump {x} {y} = {j} by decide, show jump 0 {z} = {r} by decide] at h
  rcases h with literal | ⟨pre,body,total,move,reachFact,_⟩
  · omega
  have derived := {name}Learned {j} {r} pre body (by decide) move reachFact
"""
    elif rule == "movement":
        x, y = facts[0][1], facts[1][1]
        j = min((x-y)%256, (y-x)%256)
        proof += f"""  have h := movementFloor xs {f} _ {x} {y} space limit (by decide) (by decide)
    (by decide) h0 h1 run
  rw [show jump {x} {y} = {j} by decide, len] at h
"""
    else:
        price = "(.inl rfl)"
        if facts:
            proof += f"  have nz : Nonzero xs := ⟨{facts[0][1]}, List.mem_of_getElem? h0, by decide⟩\n"
            price = "(.inr ⟨rfl,nz⟩)"
        proof += f"  have h := genericFloor xs {f} _ {2 if facts else 0} space limit {price} run\n  unfold floorCost at h\n"
    return proof + "  omega\n"


def certificate(data, code, report, name="bound"):
    """Keep large inputs out of Lean. Instantiate small witnesses directly."""
    proof = theorem(report, name)
    n, f = len(data), report["fuel"]
    if code.startswith(COPY):
        return proof + f"""
theorem {name}Witness (data : List UInt8) (len : data.length = {n}) :
    Produces {f} (copyBytes data) (data.map UInt8.toNat) ∧
    (copyBytes data).length = {len(code)} := by
  exact ⟨.copy data (by omega), by simp [copyBytes, len]⟩
"""
    if n > 64:
        return proof

    def block(raw):
        ops = []
        while raw:
            if raw.startswith(STORE):
                ops.append(".put")
                raw = raw[1:]
            else:
                op, raw = raw[:2], raw[2:]
                ops.append(".inc" if op == INC else ".dec" if op == DEC else f".mov {op[1]}")
        return "[" + ",".join(ops) + "]"

    if len(code) >= 4 and code[-3] == 226:
        pc = len(code)-1 + code[-2]-256
        p, b = block(code[:pc]), block(code[pc:-3])
        term = f"loopBytes {p} {b} []"
        run = f".loop {p} {b} [] {n} _ (by decide) (by decide) (by decide) (by decide) (by decide)"
    else:
        b = block(code[:-1])
        term, run = f"straight {b}", f".flat {b} (by decide)"
    return proof + f"""
set_option maxRecDepth 4096 in
set_option maxHeartbeats 2000000 in
theorem {name}Witness : Produces {f} {list(code)} {list(data)} ∧
    ({list(code)} : List UInt8).length = {len(code)} := by
  rw [show ({list(code)} : List UInt8) = {term} by decide]
  exact ⟨{run}, by decide⟩
"""


def source(proofs):
    root = Path(__file__).with_name("obligation_search")
    models = [(root / (m+".lean")).read_text() for m in ("Model", "Machine", "Rules", "Reach")]
    return ("\n".join(models).replace("import Model\n", "").replace("import Machine\n", "")
            .replace("import Rules\n", "") + "\nnamespace TinyProof\n" + proofs + "\nend TinyProof\n")


def check(lean, path):
    subprocess.run([lean, "-j2", "-DwarningAsError=true", str(path)], check=True)


def main():
    if sys.argv[1:2] == ["arch-discovery"]:
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
        from research.shortest_x86.arch_discovery.bench import main as discover
        sys.argv.pop(1)
        return discover()
    if sys.argv[1:2] == ["neural-improve"]:
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
        from research.shortest_x86.neural_improve.search import main as improve_search
        sys.argv.pop(1)
        return improve_search()
    if sys.argv[1:2] == ["compact-routes"]:
        sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
        from research.shortest_x86.compact_routes.cli import main as compact_search
        sys.argv.pop(1)
        return compact_search()
    if sys.argv[1:2] == ["fib-champion"]:
        sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
        from research.shortest_x86.fib_champion.port import main as champion_search
        sys.argv.pop(1)
        return champion_search()
    if sys.argv[1:2] == ["fibonacci"]:
        sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
        from research.shortest_x86.fibonacci.bench import main as fib_search
        sys.argv.pop(1)
        return fib_search()
    if sys.argv[1:2] == ["six-windows"]:
        sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
        from research.shortest_x86.six_windows.cli import main as six_search
        sys.argv.pop(1)
        return six_search()
    if sys.argv[1:2] == ["joint-windows"]:
        sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
        from research.shortest_x86.joint_windows.cli import main as joint_search
        sys.argv.pop(1)
        return joint_search()
    if sys.argv[1:2] == ["capacity"]:
        sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
        from research.shortest_x86.capacity.cli import main as capacity_search
        sys.argv.pop(1)
        return capacity_search()
    if sys.argv[1:2] == ["abstract"]:
        sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
        from research.shortest_x86.abstraction.cli import main as abstract_search
        sys.argv.pop(1)
        return abstract_search()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--lean", default="lean")
    parser.add_argument("--fuel", type=int)
    parser.add_argument("--grammar", choices=("tiny", "alu", "state"), default="tiny")
    args = parser.parse_args()
    if args.grammar == "state":
        if __package__:
            from . import state_search as engine
        else:
            import state_search as engine
    elif args.grammar == "alu":
        if __package__:
            from . import alu_search as engine
        else:
            import alu_search as engine
    else:
        engine = sys.modules[__name__]
    data = args.target.read_bytes()
    code, report = engine.discover(data, args.fuel)
    args.out.mkdir(parents=True, exist_ok=False)
    path = args.out / "Certificate.lean"
    path.write_text(engine.source(engine.certificate(data, code, report)))
    check(args.lean, path)
    report["status"] = "open" if report["open"] else "Lean lower meets replayed upper"
    (args.out / "witness.bin").write_bytes(code)
    result = json.dumps(report, indent=2)
    (args.out / "report.json").write_text(result+"\n")
    print(result)


if __name__ == "__main__":
    main()
