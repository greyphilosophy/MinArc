"""Use proxy proposals, then price actual stateful x86-64 trajectories."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import struct
import tempfile
import subprocess
from . import competition_dual as dual, document_order

CALGARY = 'bib book1 book2 geo news obj1 obj2 paper1 paper2 pic progc progl progp trans'.split()


def frame(files):
    return struct.pack('<'+'I'*(len(files)+1), len(files), *map(len,files)) + b''.join(files)


def layout(data, lengths, spans, mode):
    if (not 4 <= len(data) < 2**31 or not 1 <= len(lengths) <= 255 or
            sum(lengths) != len(data) or any(type(x) is not int or x < 0 for x in lengths)
            or type(mode) is not int or mode not in (0,1,2) or not 1 <= len(spans) <= 4096):
        raise ValueError('invalid lengths or mode')
    end = 0
    for start,stop,reset in sorted(spans):
        if (any(type(x) is not int for x in (start,stop,reset)) or
                start != end or stop <= start or reset not in (0,1) or (reset and not mode)):
            raise ValueError('not a disjoint cover')
        end = stop
    if end != len(data) or spans[0][2]:
        raise ValueError('bad extent or initial reset')
    header = [len(lengths),*lengths]
    runs, chunks, end = [], [], 0
    for start,stop,reset in spans:
        end += stop-start
        runs.extend([end,start+(reset<<31)])
        chunks.append(data[start:stop])
    flags = ['-DCORPUS=1', '-DFORGET='+str(mode), '-DFILES='+','.join(map(str,header)),
             '-DRUNS='+','.join(map(str,runs))]
    return b''.join(chunks), flags, struct.pack('<'+'I'*len(header),*header)+data


def schedule(files, groups, mode=0):
    offsets = [0]
    for f in files:
        offsets.append(offsets[-1]+len(f))
    runs = []
    for group in groups:
        for j,i in enumerate(group):
            lo,hi = offsets[i:i+2]
            reset = int(bool(mode and runs and not j))
            if runs and not reset and runs[-1][1] == lo:
                runs[-1][1] = hi
            else:
                runs.append([lo,hi,reset])
    return runs


def content_regions(data):
    """Greedy nearest-neighbor traversal on equal-window byte histograms."""
    from collections import Counter
    n = min(64, max(1,len(data)//65536))
    bounds = [len(data)*i//n for i in range(n+1)]
    hist = [Counter(data[a:b]) for a,b in zip(bounds,bounds[1:])]
    # A distance is twice the unmatched byte mass (up to one byte of rounding).
    def distance(i,j):
        return sum(abs(hist[i][v]-hist[j][v]) for v in range(256))
    # Start at a medoid. Ties are resolved by original block index.
    left = set(range(n))
    last = min(left,key=lambda i:(sum(distance(i,j) for j in left),i))
    left.remove(last)
    runs = [[bounds[last],bounds[last+1],0]]
    while left:
        nxt = min(left,key=lambda i:(distance(last,i),i))
        left.remove(nxt)
        cut = int(distance(last,nxt)*n > len(data))
        if runs[-1][1] == bounds[nxt] and not cut:
            runs[-1][1] = bounds[nxt+1]
        else:
            runs.append([bounds[nxt],bounds[nxt+1],cut])
        last = nxt
    return runs


def proposals(files, probability=False):
    if not 1 <= len(files) <= 14 or not all(files):
        raise ValueError('expected 1..14 nonempty documents')
    n = len(files)
    prices = document_order.edges(files)
    groups,_,_ = document_order.search(n,prices)
    singletons = [[i] for i in range(n)]
    entries = [('canonical',singletons,0), ('reverse',singletons[::-1],0),
               ('ordered',groups,0), ('short',groups,1), ('fresh',groups,2),
               ('independent',singletons,2)]
    plans = [(name,mode,schedule(files,order,mode)) for name,order,mode in entries]
    order = [i for g in groups for i in g]
    for threshold in (0,128):
        regions = [[order[0]]]
        for prev,i in zip(order,order[1:]):
            benefit = prices[-1,i,i+1]-prices[prev,i,i+1]
            if benefit <= threshold:
                regions.append([])
            regions[-1].append(i)
        plans.append(('transfer'+str(threshold),2,schedule(files,regions,2)))
    split = content_regions(b''.join(files))
    plans.append(('content',0,[[a,b,0] for a,b,_ in split]))
    plans.append(('segments',2,split))
    if probability:
        from . import probability_order
        for name, groups, mode in probability_order.candidates(files):
            plans.append((name, mode, schedule(files, groups, mode)))
    return plans


def measure(files,plan):
    name,mode,spans = plan
    blob,row = dual.build_plan(b''.join(files),name,(1,32,32),verify=False,
        rate64=1,differ=12,guide=(8,1),phase=(64,248/64,32768),
        corpus=(list(map(len,files)),spans,mode))
    return blob,dict(row,mode=mode,spans=spans)


def certificate(lengths, plans, rows):
    """Compile only typed numbers and Booleans into the Lean ledger."""
    names = [
            'canonical','reverse','ordered','short','fresh','independent',
            'transfer0','transfer128','content','segments']
    if len(plans) == 12:
        names += ['probability', 'conditional']
    if ([r['name'] for r in rows] != names or
            [(r['name'],r['mode'],r['spans']) for r in rows] != list(plans)):
        raise ValueError('missing or reordered proposal')

    def nat(x):
        if type(x) is not int or x < 0:
            raise ValueError('expected natural number')
        return str(x)

    def literal(spans):
        return '['+','.join('⟨'+nat(a)+','+nat(b)+','+('true' if c else 'false')+'⟩'
                            for a,b,c in spans)+']'

    entries = []
    for r in rows:
        sizes = [r['builds'][k] for k in ('','-fno-tree-ter','-fno-inline')]
        if (any(type(v) is not int or v<=0 for v in sizes) or
                r['total'] != min(sizes) or r['builds'][r['option']] != r['total'] or
                r['stream']+r['reader'] != r['total']):
            raise ValueError('invalid price')
        wire = r['spans']
        if any(type(c) is not int or c not in (0,1) for _,_,c in wire):
            raise ValueError('bad reset flag')
        entries.append('⟨'+','.join([nat(r['mode']),literal(wire),literal(sorted(wire)),
                         nat(r['stream']),nat(r['reader']),str(sizes)])+'⟩')
    idx = min(range(len(rows)),key=lambda i:rows[i]['total'])
    return idx, ('\nopen MinArc.NeuralOrder\nset_option maxRecDepth 8192\n'
                 'set_option maxHeartbeats 8000000\ndef ledger : List Row := [\n'
                 + ',\n'.join(entries) + ']\n'
                 + f'def selected : Row := {entries[idx]}\n'
                 + f'theorem measured : certified {nat(sum(lengths))} ledger selected := by\n'
                 + '  unfold certified\n  decide\n#print axioms measured\n')


def check(lengths, plans, rows):
    idx, text = certificate(lengths,plans,rows)
    with tempfile.TemporaryDirectory() as tmp:
        proof = Path(tmp)/'Check.lean'
        source = Path(__file__).with_name('NeuralOrder.lean').read_text()
        if len(plans) == 12:
            companion = Path(__file__).with_name('ProbabilityOrder.lean').read_text()
            source = companion + '\n' + source.removeprefix('import Std')
        proof.write_text(source + text)
        subprocess.run(['lean',proof],check=True,timeout=180,stdout=subprocess.PIPE)
    return idx


def verify_report(files,report):
    """Regenerate the proposals and check cost evidence without executing an ELF."""
    if (report['lengths'] != list(map(len,files)) or
            report['inputs'] != list(map(dual.sfx.sha,files))):
        raise ValueError('input mismatch')
    probability = report.get('probability', False)
    if type(probability) is not bool:
        raise ValueError('invalid menu')
    idx = check(report['lengths'], proposals(files, probability), report['rows'])
    if idx != report['winner']:
        raise ValueError('incorrect winner')
    return report['rows'][idx]['total']


def finish(files, plans, results):
    lengths = list(map(len,files))
    rows = [r for _,r in results]
    idx = check(lengths,plans,rows)
    blob, winner = results[idx]
    expected = frame(files)
    with tempfile.TemporaryDirectory() as tmp:
        for i,(candidate,row) in enumerate(results):
            if i and row['total'] != winner['total']:
                continue
            if len(candidate) != row['total'] or dual.sfx.sha(candidate)!=row['sha256']:
                raise ValueError('image mismatch')
            image = Path(tmp)/str(i)
            dual.standalone.write(image,candidate)
            row['decode'] = dual.replay(image,expected)
    return blob, dict(inputs=list(map(dual.sfx.sha,files)),lengths=lengths,
                      winner=idx,rows=rows)


def optimize(files, jobs=1, probability=False):
    plans = proposals(files, probability)
    with ThreadPoolExecutor(jobs) as pool:
        results = list(pool.map(lambda p: measure(files,p),plans))
    image, report = finish(files,plans,results)
    if probability:
        report['probability'] = True
    return image, report


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('inputs',nargs='+',type=Path)
    parser.add_argument('--jobs',type=int,default=1)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--probability-order', action='store_true')
    args = parser.parse_args()
    image,report = optimize([p.read_bytes() for p in args.inputs],args.jobs,args.probability_order)
    dual.standalone.write(args.output,image)
    print(json.dumps(report,indent=2))
