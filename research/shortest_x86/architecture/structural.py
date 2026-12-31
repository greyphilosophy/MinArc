"""Screen structural keys and price every challenger on the full Calgary trace."""
from graph import compile_graph, once
from runner import ROOT, SEED, RS, P, need, run, elapsed, clock, sha
import json
import shutil
import subprocess as sp

PAIRS = ((60,62), (40,41), (34,34), (10,10))
ROUTES = ("history", "correction")
PLANS = [None] + [(a,b,r) for a,b in PAIRS for r in ROUTES]


def generate(seed, plan):
    need(plan in PLANS, "unknown grammar production")
    src = compile_graph(seed, (2,0,1))
    if plan is None:
        return src
    a,b,route = plan
    # Update once on the first bit of each byte, using only completed history.
    step = (f"nest^=c=={a};" if a==b else
            f"if(c=={a})++nest;else if(c=={b}&&nest)--nest;")
    src = once(src, "U fails=0", "U nest=0; U fails=0")
    src = once(src, "U idx[]", "if(prefix==1){U c=hist&255;"+step+"} U idx[]")
    if route == "history":
        return once(src, "577+(hist&255)", "577+((hist^(nest<<7))&255)")
    src = once(src, "correction[1][16]", "correction[2][16]")
    return once(src, "active=correction[0]", "active=correction[nest&1]")


def screen(cache):
    t = clock()
    src = P("seed/adaptive_expert.h").read_text()
    code = (SEED/"interval.h").read_text()
    P("bits.cpp").write_text(code + """
int main(){Coder ac; unsigned char s[4];
while(fread(s,1,4,stdin)==4) ac.add(s[0]+256*s[1],s[3]);
printf("%zu",8*ac.data.size()+ac.pending+ac.count);}
""")
    run(".", "g++", "-O3", "bits.cpp", "-o", "bits")
    bits = []
    for i,plan in enumerate(PLANS):
        d = P(str(i))
        d.mkdir()
        (d/"adaptive_expert.h").write_text(generate(src,plan))
        run(d,"g++","-O3","-ffp-contract=off","-I.",ROOT/"forecast.cpp","-o","predict")
        tape = run(d,"./predict",cache/"signals",cache/"levels","262144")
        need(len(tape)==1048576,"short trace")
        bits.append(int(run(".","./bits",data=tape)))
        print(i,plan,bits[-1],flush=True)
    report = dict(plans=PLANS,bits=bits,screen=elapsed(t))
    P("ranking.json").write_text(json.dumps(report,indent=2))
    return report


def price(i, cache, corpus):
    import replay
    from pack import build

    start = clock()
    d = P(str(i))
    picture = (cache/"picture2").read_bytes()
    need(sha(picture)=="f107bf07e4e043a9c4c5294750236be8952ecf9f201897346314e4b30b7ce377","picture")
    with (d/"trace").open("wb") as out:
        sp.run(["./predict",cache/"signals",cache/"levels","18022496"],
               cwd=d,stdout=out,check=True)
    shutil.copy("seed/side",d/"wrap")
    run(d,"g++","-O3","-DJUMPS","-I",SEED,SEED/"fork_stream.cpp","-o","encode")
    with (d/"trace").open("rb") as tape:
        sp.run(["./encode"],cwd=d,stdin=tape,check=True)
    row = build(P("seed"),d,(d/"mapstream").read_bytes(),picture,2)
    image = d/"2"
    verified = replay.verify(image/"winner",corpus,RS/"calgary.sha256",image/"inner")
    need(verified["handoff"]["inner_sha256"]==row["inner"],"image")
    row["handoff"] = verified["handoff"]["inner_sha256"]
    row["full_cost"] = elapsed(start)
    (d/"price.json").write_text(json.dumps(row,indent=2))
    return row


def benchmark(control, corpus, cache):
    """Run in an empty directory. Paths must be absolute."""
    from prepare import bootstrap
    setup = bootstrap(control, corpus, cache)
    report = screen(cache)
    report["setup"] = setup
    reference = json.loads((ROOT/"report.json").read_text())
    baseline = next(row for row in reference["prices"] if row["name"]=="10/2")
    native = json.loads((ROOT/"native.json").read_text())
    need(native["elf"]==baseline["sha"] and native["exact"], "control receipt")
    rows = [baseline]
    for i in sorted(range(1,len(PLANS)),key=report["bits"].__getitem__):
        rows.append(price(i,cache,corpus))
        (P(str(i))/"trace").unlink()
    report["rows"] = rows
    report["winner"] = min(rows,key=lambda row:row["total"])["name"]
    P("structural.json").write_text(json.dumps(report,indent=2)+"\n")
    return report


if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser(description=benchmark.__doc__)
    for key in ("control","corpus","cache"):
        parser.add_argument(key,type=P)
    args = parser.parse_args()
    print(benchmark(args.control.resolve(),args.corpus.resolve(),args.cache.resolve())["winner"])
