"""Full Calgary, shared-prefix word dimensions on four residual heads."""
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from . import wide
from .model import once

CONTROL = 'v22000_h16'
DIGEST = 'c7da0f709b3a74d282a9aaebd9a93c236b26510f02f01a0618e6122824314e59'
GRID = {'tier_' + '_'.join(map(str, row)): row for row in product(
    (128, 512), (1024, 4096), (32, 64), (80, 128), (64, 256))}


def render(name, portable=False):
    src, trie = (wide.portable if portable else wide.generate)(CONTROL)
    if name == CONTROL:
        return src, trie
    hot, warm, a, b, c = GRID[name]
    src = once(src, 'WordDim=80;', f'WordDim={max(a,b,c)};')
    src = once(src, 'U previousWord,', f'''U rankWord[VOCAB+1];
int activeWord(U id){{
    if(!id)return WordDim;
    return rankWord[id] < {hot} ? {a} : rankWord[id] < {hot+warm} ? {b} : {c};
}}
void touchWord(U id){{
    const U pivot=rankWord[id];
    for(U j=1;j<=countWords;j++)rankWord[j]+=rankWord[j]<pivot;
    rankWord[id]=0;
}}
U previousWord,''')
    # Only the output vector prefix participates in the score and its gradient.
    src = once(src, 'wordDot(const WordVector', 'wordDot(int n,const WordVector')
    src = once(src, 'wordAdjust(WordVector', 'wordAdjust(int n,WordVector')
    loops = 'for(int j=0;j<WordDim;j++)'
    if src.count(loops) != 2:
        raise ValueError('word loop drift')
    src = src.replace(loops, 'for(int j=0;j<n;j++)')
    src = once(src, 'wordDot(w.weights', 'wordDot(activeWord(j),w.weights')
    src = once(src, 'wordAdjust(w.weights', 'wordAdjust(activeWord(j),w.weights')
    src = once(src, 'if(countWords<VOCAB)++countWords;',
               'if(countWords<VOCAB){rankWord[id]=countWords;++countWords;}')
    src = once(src, 'if(id){vocab[id].stamp', 'if(id){touchWord(id);vocab[id].stamp')
    return src, trie


def portable(name):
    return render(name, True)


def probe(root, signals, name):
    path = root/(name+'.forecast')
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        w = Path(tmp)
        wide.search.b.compile_model(w, name, portable)
        with path.open('xb') as out:
            subprocess.run([w/'probe', signals, str(wide.search.b.d.r.N)], stdout=out, check=True)
    return path


def run(root, cache, signals):
    if sys.byteorder != 'little':
        raise ValueError('little endian required')
    wide.search.b.signals(signals)
    wide.validate(cache)
    root.mkdir(mode=0o700)
    baseline = wide.pair(root, cache/'single_keep.forecast')
    if [baseline[k]['main'] for k in ('raw','long20')] != [493002,492914]:
        raise ValueError('single-bank mismatch')
    rows = {}
    report = dict(baseline=baseline, rows=rows, grid=GRID)
    for name in [CONTROL, *GRID]:
        start = time.monotonic()
        path = probe(root, signals, name)
        row = wide.pair(root, path)
        if name == CONTROL and (row['raw']['forecast'] != DIGEST or
                [row[k]['main'] for k in ('raw','long20')] != [493478,493393]):
            raise ValueError('uniform 80 control mismatch')
        row['seconds'] = time.monotonic()-start
        rows[name] = row
        report['best_so_far'] = min((v[k]['main'], n, k)
                                    for n,v in rows.items() for k in ('raw','long20'))
        (root/'partial.tmp').write_text(json.dumps(report, indent=2)+'\n')
        (root/'partial.tmp').replace(root/'tiers.json')
        print(name, row['raw']['main'], row['long20']['main'], flush=True)
    return report
