"""Audit full prices, fit rankings and a standalone reconstruction receipt."""
import json
from pathlib import Path
import subprocess
import tempfile
from ..abstraction.proof import WIN_SHA, TRACE
from ..suffix.audit import verify_native
from ..suffix.runner import cpu
from .models import PLANS, bracket
from .screen import fit, refine, r

HERE = Path(__file__).resolve().parent
UNIT = 1 << 27
FIXED = 61369


def check(ok):
    if not ok:
        raise ValueError("invalid capacity evidence")


def number(n):
    check(type(n) is int and n>0)
    return n


def boolean(b):
    check(type(b) is bool)
    return str(b).lower()


def validate(data):
    screen = data["screen"]
    midpoints = refine(screen)
    check([x["width"] for x in data["extra"]]==midpoints)
    all_screen = screen+data["extra"]
    best_screen = min(all_screen,key=lambda x:number(x["loss"]))["width"]
    prefix = [number(x["loss"]) for x in screen]
    cost = dict(screen=sum(cpu(x["cost"]) for x in all_screen),forecast=0,pricing=0)
    records = data["full"]
    check([x["name"] for x in records]==list(PLANS))
    candidates = []
    for d in records:
        name = d["name"]
        state,words,growth = PLANS[name]
        check(isinstance(d["plan"],(list,tuple)) and tuple(d["plan"])==(state,words,growth))
        check(len(bytes.fromhex(d["trace"]))==32)
        check([x["coded"] for x in d["groups"]]==[15875936,2138496])
        main = number(d["main"])
        units = number(d["units"])
        check(units<=main*UNIT)
        if name=="base":
            check(d["trace"]==TRACE and main==493661 and d["rows"][1]["sha"]==WIN_SHA)
        if name!="base" or d["forecast"] is not None:
            check(cpu(d["forecast"])>0)
            cost["forecast"]+=cpu(d["forecast"])
        cost["pricing"]+=cpu(d["price"])
        check(len(d["rows"])==4)
        for x,(col,key) in zip(d["rows"],[(True,0),(True,87),(False,0),(False,87)]):
            check(x["columns"] is col and type(x["key"]) is int and x["key"]==key)
            check(len(bytes.fromhex(x["sha"]))==32)
            packed = number(x["packed"])
            check(number(x["total"])==FIXED+main+packed)
            floor = FIXED+packed+(units+UNIT-1)//UNIT
            candidates.append(dict(x,name=name,floor=floor))
    winner = min(candidates,key=lambda x:x["total"])
    best = winner["total"]
    curves = dict(prefix=prefix,payload=[d["main"] for d in records[:4]],
                  executable=[min(x["total"] for x in d["rows"]) for d in records[:4]])
    check(bracket(curves["executable"][:3])==[PLANS[k][0] for k in ("lower","upper")])
    fits = {name:fit(ys) for name,ys in curves.items()}
    frontier = []
    for name,(state,words,grow) in PLANS.items():
        row = min((x for x in candidates if x["name"]==name),key=lambda x:x["total"])
        other = FIXED+row["packed"]
        frontier.append(dict(name=name,state=state,words=words,adaptive=bool(grow),
            main=row["total"]-other,packed=row["packed"],total=row["total"],
            max_main_to_win=best-1-other,lower=row["floor"],
            vector_ram=4*(131584*state+28673*words)))
    summary = dict(winner=winner,frontier=frontier,compact=len(candidates),including_expanded=2*len(candidates),
                   bounded=sum(x["floor"]>=best for x in candidates),
                   fits=fits,best_screen=best_screen,screen_midpoints=midpoints,cpu=cost)
    return summary,curves


def certificate(data):
    summary,curves = validate(data)
    src = (HERE.parent/"quant"/"Envelope.lean").read_text()+"\n"
    src += (HERE/"Capacity.lean").read_text().removeprefix("import Envelope")
    src += "\nnamespace Capacity\nset_option maxRecDepth 4096\nset_option maxHeartbeats 4000000\n"
    ranking = [(number(x["width"]),number(x["loss"])) for x in data["screen"]+data["extra"]]
    src += f"theorem screenBest : ranked {ranking} {summary['best_screen']} = true := by decide\n"
    for name,ys in curves.items():
        fitrow = summary["fits"][name]
        m = fitrow["model"]
        src += f"theorem {name}Fit : fits {ys} {m} = true := by decide\n"
        src += f"theorem {name}Errors : [0,1,2].map (error {ys}) = {fitrow['errors']} := by decide\n"
    left,center,right = curves["executable"][:3]
    src += f"theorem bracket : refine {left} {center} {right} = [48,96] := by decide\n"
    rows = []
    for d in data["full"]:
        a,b,g = PLANS[d["name"]]
        recall,readout = (16,48) if d["name"]=="routed" else (0,a)
        for x in d["rows"]:
            rows.append(f"⟨⟨{a},{b},{boolean(bool(g))},{recall},{readout}⟩,{boolean(x['columns'])},"
                        f"{x['key']},{x['packed']},{d['main']},{d['units']}⟩")
    target = summary["winner"]["total"]
    from .architecture import INCUMBENT, screen as deployments
    for limit in (INCUMBENT, 561481, 513986, 511909):
        cuts = deployments(PLANS, limit)["excluded"]
        floors = [row["floor"] for row in cuts]
        src += f"theorem deployment{limit} : Deployment.excluded {limit} = {floors} := by decide\n"
    src += "def observed : List Row := [\n"+",\n".join(rows)+"]\n"
    src += f"""theorem checked : check observed {target} = true := by decide
theorem minimum : Universe observed {target} ∧ ∀ c, Universe observed c ∨ explicitWeights c → {target} ≤ c :=
  joint observed {target} checked (by decide)
theorem excluded : (observed.filter (fun r => decide ({target} ≤ r.bound))).length =
    {summary['bounded']} := by decide
end Capacity
"""
    if summary["bounded"]==len(rows):
        src += f"""
namespace Capacity
set_option maxRecDepth 4096
set_option maxHeartbeats 4000000
theorem robust (r : Row) (m : r ∈ observed) (n overhead : Nat)
    (h : Realizes r n) (price : fixed + r.packed ≤ overhead) :
    {target} ≤ overhead + n := by
  have all : observed.all (fun a => decide ({target} ≤ a.bound)) = true := by decide
  exact exclude r n overhead {target} h price (of_decide_eq_true (List.all_eq_true.mp all r m))
end Capacity
"""
    from .acquisition import certificate as online_certificate
    src += online_certificate(data)
    from .velocity import certificate as velocity_certificate
    src += velocity_certificate(data)
    from .efficiency import certificate as efficiency_certificate
    src += (HERE/"Efficiency.lean").read_text().removeprefix("import Std")
    src += efficiency_certificate(data)
    return src


def audit(data,lean="lean"):
    start = r.clock()
    summary,_ = validate(data)
    from .efficiency import report as efficiency_report, record as efficiency_record
    summary["update_efficiency"] = efficiency_report(data,efficiency_record())
    subprocess.run([lean,"-j2","-DwarningAsError=true",HERE/"Preflight.lean"],check=True)
    subprocess.run([lean,"-j2","-DwarningAsError=true",HERE/"ResidualPrices.lean"],check=True)
    subprocess.run([lean,"-j2","-DwarningAsError=true",HERE/"Activation.lean"],check=True)
    verify_native(summary["winner"],data["native"])
    summary["cpu"]["native"] = cpu(data["native"]["cost"])
    if "preliminary" in data:
        first = min(data["full"][1]["rows"],key=lambda x:x["total"])
        verify_native(first,data["preliminary"])
        summary["cpu"]["preliminary"] = cpu(data["preliminary"]["cost"])
    check(min(summary["cpu"].values())>0)
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder)/"Check.lean"
        path.write_text(certificate(data))
        subprocess.run([lean,"-j2","-DwarningAsError=true",path],check=True)
    summary["audit"] = r.elapsed(start)
    return summary


def snapshot():
    return json.loads((HERE/"results.json").read_text())
