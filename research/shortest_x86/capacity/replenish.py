"""Opt-in causal phrase prediction. Run as a module with a Calgary directory."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from .phrase_curve import HERE, build, edit

MENU = ('identity', 'steady8', 'adaptive8', 'adaptive16')

# Cache the continuation of a rolling byte phrase. Direct-map collisions
# compete for the slot. Confidence 0, 1, 2..3, 4..7 defines the four tiers.
LOOKUP = """
        static unsigned tags[1<<17];
        static unsigned char nextByte[1<<17], strength[1<<17];
        static unsigned char ring[WINDOW];
        static U context, novelty;
        U index=hashKey(context)>>15;
        U level=strength[index], guess=nextByte[index];
        bool match=tags[index]==context && level;
"""
BIAS = """
            if(match && ((256+guess)>>(bit+1))==node){
                float bonus=level*.25f;
                base+=((guess>>bit)&1)?bonus:-bonus;
            }
"""
UPDATE = """
        U observed=node-256;
        bool hit=match && guess==observed;
#if ADAPT
        novelty=novelty-(novelty>>6)+(hit?0:64);
        U penalty=novelty>3072?3:1;
#else
        U penalty=1;
#endif
        if(hit) strength[index]=level<7?level+1:7;
        else if(level>penalty) strength[index]=level-penalty;
        else {
            tags[index]=context;
            nextByte[index]=observed;
            strength[index]=1;
        }
        // Polynomial rolling hash modulo 2^32, evict the oldest byte.
        constexpr U power=[](){U x=1;for(int i=0;i<WINDOW;i++)x*=257;return x;}();
        context=context*257+observed-power*ring[pos%WINDOW];
        ring[pos%WINDOW]=observed;
"""


def model(plan):
    if plan not in MENU:
        raise ValueError(plan)
    src = (HERE/'dual.cpp').read_text()
    if plan == 'identity':
        return src
    src = edit(src, 'U node=1;', LOOKUP+'U node=1;')
    line = 'float base=logit(prior), z[K],p[K];'
    src = edit(src, line, line+BIAS)
    line = 'h=h*256+(node-256);'
    src = edit(src, line, UPDATE+line)
    return (f'#define WINDOW {16 if plan.endswith("16") else 8}\n'
            f'#define ADAPT {int(plan.startswith("adaptive"))}\n'+src)


def run(path, plan):
    raw = path.read_bytes()
    with tempfile.TemporaryDirectory() as tmp:
        row, _ = build(Path(tmp), raw, raw, [], source=model(plan))
        image = (Path(tmp)/'image').read_bytes()
        row['ram_segment'] = int.from_bytes(image[160:168], 'little')
        return dict(row, plan=plan)


FILES = ('book1', 'obj2', 'pic')


def certify(results):
    old = json.loads((HERE/'phrase_curve.json').read_text())
    proof = (HERE/'Replenish.lean').read_text()
    for name in FILES:
        previous = old[name]['rows']
        rows = results[name]['rows']
        if (results[name]['input'] != old[name]['input'] or
                rows[0]['sha256'] != previous[0]['sha256'] or
                [r['plan'] for r in rows] != list(MENU) or
                [r['plan'] for r in previous] != ['identity','flat0','flat1','tier0','tier1']):
            raise ValueError('different input, control or incomplete menu')
        choices = rows + previous[1:]
        if any(type(r[k]) is not int or r[k] < 0 for r in choices
               for k in ('reader', 'dictionary', 'stream', 'total')):
            raise ValueError('invalid size')
        claims = [f"{r['reader']} + {r['dictionary']} + {r['stream']} = {r['total']}"
                  for r in choices]
        sizes = [r['total'] for r in choices]
        i = sizes.index(min(sizes))
        proof += f"\ntheorem {name}Costs : " + ' ∧ '.join(claims) + " := by decide\n"
        proof += f"theorem {name}Best : ({sizes} : List Nat)[{i}]? = some {sizes[i]} ∧ "
        proof += f"∀ n ∈ ({sizes} : List Nat), {sizes[i]} ≤ n := by decide\n"
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp)/'Check.lean'
        source.write_text(proof)
        subprocess.run(['lean', source], check=True)


if __name__ == '__main__':
    import hashlib
    path = Path(sys.argv[1])
    if path.is_dir():
        results = {name: dict(input=hashlib.sha256((path/name).read_bytes()).hexdigest(),
                              rows=[run(path/name, plan) for plan in MENU]) for name in FILES}
    else:
        results = json.loads(path.read_text())
    certify(results)
    print(json.dumps(results, indent=2))
