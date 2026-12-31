"""Structured long-mode kernels with persistent AL and DL. Never execute inputs."""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

if __package__:
    from . import state_cuts
    from .alu_search import OPS, IMMEDIATE, UNARY, COPY, orbit_cover
else:
    import state_cuts
    from alu_search import OPS, IMMEDIATE, UNARY, COPY, orbit_cover


@dataclass(frozen=True)
class Kernel:
    init: tuple
    body: tuple
    table: bytes = b""


JCC = {"eq":116, "ne":117, "below":114, "aboveEq":115}
FIXED = {"addAD":b"\x00\xd0", "xorAD":b"\x30\xd0", "swap":b"\x86\xd0",
         "lookup":b"\x8a\x04\x13", "mul":b"\xf6\xe2"}


def encode(op):
    tag,*args = op
    if tag == "alu" and args[0] in OPS:
        return args[0]
    if tag == "setD":
        return bytes((178,*args))
    if tag == "addD":
        return bytes((128,194,*args))
    if tag == "wrapD":
        return bytes((128,250,*args,117,2,178,0))
    if tag == "skip":
        cond,test,v = args
        return bytes((60,test,JCC[cond],2,176,v))
    if tag == "high":
        return b"\xf6\xe2\x66\x05"+args[0].to_bytes(2,"little")+b"\x88\xe0"
    if tag == "div":
        return bytes((180,*args,246,242))
    if tag == "inner":
        count,body = args
        if not 1 <= count <= 255 or any(x[0]=="inner" for x in body):
            raise ValueError("invalid inner count or nesting")
        raw = b"".join(map(encode,body))
        if len(raw)>124:
            raise ValueError("inner rel8 overflow")
        return bytes((189,count,0,0,0))+raw+bytes((255,205,117,252-len(raw)))
    return FIXED[tag]


def image(p):
    if any(x[0]=="inner" for x in p.init):
        raise ValueError("inner loop outside body")
    pre = b"".join(map(encode,p.init))
    body = b"".join(map(encode,p.body))
    if len(body)>125 or len(pre)+len(body)+4>255 or len(p.table)>256:
        raise ValueError("image outside structured profile")
    main = pre+body+bytes((170,226,253-len(body),195))
    base = bytes((72,141,29,len(main),0,0,0)) if p.table else b""
    return base+main+p.table


class Trap(Exception):
    pass


def execute(block, a, d, table, budget):
    for tag,*args in block:
        budget -= 1
        if budget < 0:
            raise Trap
        if tag == "alu":
            a = OPS[args[0]](a)
        elif tag == "setD":
            d = args[0]
        elif tag == "addD":
            d = (d+args[0])&255
        elif tag == "addAD":
            a = (a+d)&255
        elif tag == "xorAD":
            a ^= d
        elif tag == "swap":
            a,d = d,a
        elif tag == "skip":
            cond,test,v = args
            zf,cf = a==test,a<test
            taken = {"eq":zf,"ne":not zf,"below":cf,"aboveEq":not cf}[cond]
            budget -= 1
            if not taken:
                a = v
                budget -= 1
        elif tag == "wrapD":
            budget -= 1
            if d == args[0]:
                d = 0
                budget -= 1
        elif tag == "lookup":
            if d >= len(table):
                raise Trap
            a = table[d]
        elif tag == "mul":
            a = (a*d)&255
        elif tag == "high":
            a = ((a*d+args[0])>>8)&255
            budget -= 2
        elif tag == "div":
            if not d or args[0] >= d:
                raise Trap
            a = (256*args[0]+a)//d
            budget -= 1
        elif tag == "inner":
            count,body = args
            for _ in range(count):
                a,d,budget = execute(body,a,d,table,budget)
                budget -= 2
        else:
            raise ValueError(tag)
    if budget < 0:
        raise Trap
    return a,d,budget


def verify(p, target, fuel):
    """Return setup and kernel timing only on byte-exact successful execution."""
    image(p)
    if not target:
        return None
    try:
        a,d,left = execute(p.init,0,0,p.table,fuel-bool(p.table))
        setup = (a,d,fuel-left)
        for expected in target:
            a,d,left = execute(p.body,a,d,p.table,left)
            left -= 2  # STOSB, LOOP
            if a != expected or left < 1:
                return None
        return (*setup,fuel-setup[2]-left+1)
    except Trap:
        return None


def obstruction(data):
    """Mine a counterexample to 256 hidden states. Missing one proves nothing."""
    for k in (2,3,4,8,16):
        seen = {}
        for i in range(min(len(data)-k,65536)):
            a = data[i]
            group = seen.setdefault(a,{})
            group.setdefault(data[i+1:i+1+k],i)
            if len(group)>256:
                return {"byte":a,"width":k,"positions":[group[w] for w in sorted(group)]}
    return None


def alu(tag, v):
    return ("alu",bytes((tag,v)))


def candidates(data, cuts=None, incumbent=None):
    """Invert early transitions, then replay each survivor on the full target."""
    cuts = cuts or {}
    x = data[0]
    yield "constant",Kernel((),())
    yield "constant",Kernel((),(alu(176,x),))
    if len(data)<3:
        return
    y,z = data[1:3]
    delta = (y-x)&255
    initial = (x-delta)&255
    seed = (alu(176,initial),) if initial else ()
    yield "stride",Kernel(seed,(alu(4,delta),))
    # Reconstruct the state immediately before the first addition.
    accel = (z-2*y+x)&255
    if 'registers' not in cuts:
        d = (delta-accel)&255
        pre = ((alu(176,(x-d)&255),) if x!=d else ()) + ((("setD",d),) if d else ())
        yield "registers",Kernel(pre,
                                 (("addAD",),("addD",accel)))
    if 'branch' not in cuts:
        for i in range(1,min(257,len(data))):
            test = (data[i-1]+delta)&255
            if data[i]!=test:
                for cond in JCC:
                    yield "branch",Kernel(seed,(alu(4,delta),("skip",cond,test,data[i])))
                break
    # MOV AL,[RBX+RDX] with an inline cyclic table and a paid LEA.
    if incumbent is None or 'table' not in cuts or cuts['table']['lower'] < incumbent():
        for period in range(1,min(257,len(data))):
            if data[period] == x and data[:min(512,len(data))-period] == data[period:512]:
                wrap = (("wrapD",period),) if period<256 else ()
                yield "table",Kernel((),(("lookup",),("addD",1))+wrap,data[:period])
                break
    for m in range(1,256):
        # Infer the bias for the low byte of a multiplicative recurrence.
        bias = (y-x*m)&255
        if (y*m+bias)&255 == z:
            for a in range(256):
                if (a*m+bias)&255 == x:
                    update = (alu(4,bias),) if bias else ()
                    yield "multiply",Kernel((alu(176,a),("setD",m)),(("mul",),)+update)
                    break
        # For a zero seed, high byte x determines the top bias byte.
        low,high = 0,255
        for a,b in zip(data[:63], data[1:64]):
            edge = 256*((b-x)%256)-a*m
            low,high = max(low,edge),min(high,edge+255)
            if low>high:
                break
        if low<=high:
            for u in range(low,high+1):
                yield "wide",Kernel((("setD",m),),(("high",256*x+u),))
        # Bound AH from two consecutive quotient observations.
        hi = max(0,(m*y-x+255)//256,(m*z-y+255)//256)
        if hi < m and (256*hi+x)//m==y and (256*hi+y)//m==z:
            a = max(0,m*x-256*hi)
            if a<=255 and (256*hi+a)//m==x:
                yield "divide",Kernel((alu(176,a),("setD",m)),(("div",hi),))
    # A counted inner loop accumulates an arithmetic progression in DL.
    cumulative = 0
    for count in range(2,256):
        cumulative ^= count-1
        if cumulative == x:
            yield "nested",Kernel((),(("inner",count,(("xorAD",),("addD",1))),))
        if count*count%256 == accel and count*(count-1)//2%256 == x:
            yield "nested",Kernel((),(("inner",count,(("addAD",),("addD",1))),))


def term(op):
    tag,*args = op
    if tag=="alu":
        raw = args[0]
        value = (f".{IMMEDIATE[raw[0]][0]} {raw[1]}" if raw[0] in IMMEDIATE
                 else "."+UNARY[raw.hex()][0])
        return f".alu ({value})"
    if tag=="skip":
        return f".skip .{args[0]} {args[1]} {args[2]}"
    if tag=="inner":
        return f".inner {args[0]} ["+",".join(map(term,args[1]))+"]"
    return "."+tag+"".join(" "+str(v) for v in args)


def program(p):
    init = ",".join(map(term,p.init))
    body = ",".join(term(op) if op[0]=="inner" else ".single ("+term(op)+")" for op in p.body)
    return f"⟨[{init}],[{body}],{list(p.table)}⟩"


def discover(data, fuel=None):
    n = len(data)
    fuel = max(64,16*n+2) if fuel is None else fuel
    if not n+2<=fuel<2**64:
        raise ValueError("require n+2 <= fuel < 2^64")
    best, family, detail = COPY+data,"literal",{}
    # Any collision among the first 65537 emitted states forces a second
    # occurrence of this entire suffix, even beyond the short-window scan.
    conflict = ({"unique_suffix":65536}
                if len(data)>65536 and data.find(data[65536:])==65536
                else obstruction(data))
    low = n+3 if conflict else min(n+3,4)
    cover = orbit_cover()
    if (not conflict and n>=2 and data[0]!=data[1]
            and all(data[1] != (c*data[0])%256 for c in cover)):
        low = min(n+3,8)
    cuts = {} if conflict else state_cuts.discover(data)
    counts = {}
    if data and not conflict:
        for name,p in candidates(data,cuts,lambda: len(best)):
            if len(best) == low:
                break
            counts[name] = counts.get(name,0)+1
            code = image(p)
            if len(code)>=len(best):
                continue
            timing = verify(p,data,fuel)
            if timing is not None:
                best,family = code,name
                detail = dict(program=program(p),timing=timing,table_bytes=len(p.table))
    if low > len(best):
        raise ValueError("inconsistent kernel bound")
    if family=="literal" and best[3:]!=data:
        raise ValueError("literal replay failed")
    return best,dict(scope="Stateful.Produces",status="unchecked proposal",n=n,fuel=fuel,
                     target_sha256=sha256(data).hexdigest(),code_sha256=sha256(best).hexdigest(),
                     family=family,cuts=cuts,cover=cover,screened=counts,conflict=conflict,lower=low,upper=len(best),
                     steps=n+2 if family=="literal" else sum(detail["timing"][2:]),
                     open=[] if low==len(best) else ["exclude cheaper stateful kernels"],**detail)


def window_evidence(data, hit, name):
    a,k = hit["byte"],hit["width"]
    words = []
    for i in hit["positions"]:
        if not 0 <= i < len(data)-k or data[i]!=a:
            raise ValueError("invalid continuation position")
        words.append(list(data[i+1:i+1+k]))
    prefix = f"""
def {name}Words : List (List UInt8) := {words}
set_option maxRecDepth 8192 in
set_option maxHeartbeats 4000000 in
theorem {name}Distinct : {name}Words.Nodup := by
  exact (unique 0 _ (by decide : rising 0 {name}Words = true)).1
"""
    args = f"(seen : ∀ w ∈ {name}Words, Window xs {a} {k} w)"
    return prefix,args


def certificate(data, code, report, name="bound"):
    n,f,low = report["n"],report["fuel"],report["lower"]
    prefix,args = "",""
    body = "  have h := floor xs code _ run\n  omega"
    hit = report["conflict"]
    if hit and "unique_suffix" in hit:
        if hit != {"unique_suffix":65536} or n<=65536 or data.find(data[65536:])!=65536:
            raise ValueError("invalid suffix observation")
        args = "(fresh : Fresh xs 65536)"
        body = "  have h := suffixFloor xs code _ run fresh\n  omega"
    elif hit:
        a,k = hit["byte"],hit["width"]
        prefix,args = window_evidence(data,hit,name)
        body = f"""  have h := exclude xs code _ run {a} {k} _ {name}Distinct seen (by decide)
  omega"""
    elif low > 4:
        x,y = data[:2]
        terms = ("0","x","x+x","x+x+x","x+x+x+x")
        rel = " ∨ ".join("y = "+terms[c] for c in report["cover"])
        prefix = f"""
def {name}Rel (x y : UInt8) := {rel}
theorem {name}Cover : WideALU.Covers {name}Rel := by
  intro op
  cases op <;> simp [{name}Rel,WideALU.step,UInt8.sub_eq_add_neg] <;> decide
"""
        args = f"(rest : List UInt8) (obs : xs = {x}::{y}::rest)"
        body = f"""  have h := orbit _ {name}Cover xs code _ run _ _ _ obs (by decide)
    (by unfold {name}Rel; decide)
  omega"""
    if not hit:
        prefix += state_cuts.certificate(data,report["cuts"],name)
    proof = prefix+f"""
set_option maxRecDepth 8192 in
theorem {name} (xs code : List UInt8) (len : xs.length = {n}) {args}
    (run : Produces {f} code xs) : {low} ≤ code.length := by
{body}
"""
    if report["family"]=="literal":
        return proof+f"""
theorem {name}Witness (xs : List UInt8) (len : xs.length = {n}) :
    Produces {f} ([243,164,195]++xs) xs ∧ ([243,164,195]++xs).length = {len(code)} := by
  exact ⟨.literal xs (by omega),by simp [len]⟩
"""
    a,d,setup,elapsed = report["timing"]
    proof += f"""
def {name}Program : Program := {report["program"]}
set_option maxRecDepth 8192 in
theorem {name}Encoding : image {name}Program = {list(code)} ∧
    start {name}Program = some (⟨{a},{d}⟩,{setup}) := by decide
"""
    if n<=64 and report["steps"]<=512:
        proof += f"""
set_option maxRecDepth 8192 in
set_option maxHeartbeats 4000000 in
theorem {name}Witness : Produces {f} {list(code)} {list(data)} := by
  rw [← {name}Encoding.1, show ({list(data)} : List UInt8) =
    stream {name}Program ⟨{a},{d}⟩ {n} by decide]
  exact .kernel _ _ _ {setup} {elapsed} (by decide) (by decide) {name}Encoding.2
    (by decide) (by decide)
"""
    return proof


def source(proofs, *, embedded=False, shared=False):
    root = Path(__file__).with_name("obligation_search")
    body = []
    models = () if shared else ("Model", "ALU")
    for item in (*models, "Stateful", "StateCuts"):
        body.extend(line for line in (root/(item+".lean")).read_text().splitlines()
                    if not line.startswith("import "))
    if not embedded:
        for item in ("Futures","State"):
            body.extend(line for line in (root.parent/'futures'/(item+".lean")).read_text().splitlines()
                        if not line.startswith("import "))
    header = "" if embedded else "import Std\n"
    return header+"\n".join(body)+"\nnamespace Stateful\n"+proofs+"\nend Stateful\n"
