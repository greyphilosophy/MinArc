"""Bounded fixed-payload optimality search. See Five.lean for exact scopes."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile

from historical import HA, adapt, build, cases, certified, clock, digest, elapsed, s
from predictor import EXPECTED_DECISIONS, compile_image, replay
from pasqda.optimal import FLAGS, MENU, RAW, columns, lower


def candidate(raw, key, diagnostic=False):
    t = clock()
    symbols = []
    def inspect(nm):
        for line in nm.splitlines():
            if b'_ZN7Counter8priorityEv' in line:
                addr, size, *_ = line.split()
                symbols.append((int(addr,16)-s.BASE,int(size,16)))
    with tempfile.TemporaryDirectory() as work:
        blob, row = build(raw, True, Path(work), transform=lambda src: lower(src,key,diagnostic),
                          flags=FLAGS[key[3]], trace=diagnostic, states=diagnostic, inspect=inspect)
    if not diagnostic:
        from iced_x86 import Decoder
        (start, length), = symbols
        if not row['offset'] <= start < start+length <= row['offset']+row['code']:
            raise ValueError('priority outside code')
        code = blob[start:start+length]
        op = RAW[key[0] or 1]
        site, = [ins.ip for ins in Decoder(64,code) if code[ins.ip:ins.ip+ins.len] == op]
        row.update(priority_bytes=length, priority_offset=start, scale_offset=start+site,
                   scale_hex=op.hex())
    row.update(key=key, build=elapsed(t))
    return blob,row


def evidence(raw):
    t = clock()
    src, payload = adapt(raw, True)
    _, cols, starts = columns(src)
    if cols[0][0] or cols[6][0] & 3 or len(payload) != 592292:
        raise ValueError('counter zero or stream size')
    return dict(payload_sha256=digest(payload), prefixes=starts,
                column_witnesses=[cols[j][:cut+1].hex() for j,cut in zip((2,4,6),starts)],
                extraction=elapsed(t))


def search(raw):
    t = clock()
    rows = []
    best = None
    for key in MENU:
        blob, row = candidate(raw,key)
        rows.append(row)
        if best is None or len(blob)<len(best):
            best, winner = blob, len(rows)-1
    return best, dict(candidates=rows, selected=winner, search=elapsed(t))


def inspect_trace(reference, observed):
    t = clock()
    size = 2*EXPECTED_DECISIONS
    if reference.stat().st_size != size or observed.stat().st_size != size+512:
        raise ValueError('decision or counter trace length')
    ref = reference.read_bytes()
    with observed.open('rb') as f:
        if f.read(size) != ref:
            raise ValueError('arithmetic decision mismatch')
        flags = f.read()
    if any(flags[1::2]) or max(flags) > 1 or not any(flags):
        raise ValueError('invalid priority observations')
    missing = [i for i,v in enumerate(flags[::2]) if not v]
    return dict(decisions=EXPECTED_DECISIONS, sha256=digest(ref), missing=missing,
                distinct_priorities=256-len(missing), compare=elapsed(t))


def prove(result):
    t = clock()
    rows = result['candidates']
    best = rows[result['selected']]
    if [tuple(r['key']) for r in rows] != MENU:
        raise ValueError('incomplete search')
    minimum = min(r['priority_bytes'] for r in rows)
    missing = result['trace']['missing']
    states = result['trace']['distinct_priorities']
    bits = (states-1).bit_length()
    text = (s.ROOT/'Five.lean').read_text() + '''
open Five
set_option maxRecDepth 4096
set_option maxHeartbeats 4000000
'''
    def check(statement):
        nonlocal text
        text += 'example : '+statement+' := by decide\n'
    def ledger(field, name, price):
        entries = ','.join(f"({tuple(r['key'])},{r[field]})" for r in rows)
        textrow = f'def {name} : List Row := [{entries}]\n'
        nonlocal text
        text += textrow
        check(f'{name}.map Prod.fst = menu')
        check(f'minimum {name} {price} = true')
    for encoded,cut in zip(result['column_witnesses'],[217,214,214],strict=True):
        data = list(bytes.fromhex(encoded))
        check(f'(({data} : List Nat).takeWhile (· == 0)).length = {cut} ∧ {cut} < {len(data)}')
    ledger('total','linked',best['total'])
    ledger('priority_bytes','expressions',minimum)
    for row in rows:
        if row['payload'] != 592292:
            raise ValueError('payload size')
        check(f"592292 + {row['code']} + {row['other']} = {row['total']}")
        op = 'multiply' if row['key'][0] == 2 else 'shift'
        check(f"bytes .{op} = {list(bytes.fromhex(row['scale_hex']))}")
    check(f'((List.range 256).filter (fun i => !({missing} : List Nat).contains i)).length = {states}')
    if bits:
        check(f'2^{bits-1} < {states} ∧ {states} ≤ 2^{bits}')
    else:
        check(f'{states} = 1')
    subprocess.run(['lean','-DwarningAsError=true','--stdin'],input=text,text=True,check=True)
    return dict(lean=elapsed(t), priority_min_bytes=minimum, state_min_bits=bits,
                price_min=best['total'], tied_images=sum(r['total']==best['total'] for r in rows))


def finish(result, reference, diagnostic, refpath, diagpath):
    rows = result['candidates']
    winner = rows[result['selected']]
    base = rows[MENU.index((0,0,0,1))]
    if tuple(diagnostic['key']) != tuple(winner['key']):
        raise ValueError('wrong diagnostic build')
    for row in (base,winner,reference,diagnostic):
        if (row['output_bytes'] != 3141622 or row['output_sha256'] != base['output_sha256']
                or row['payload'] != 592292):
            raise ValueError('output or payload mismatch')
    result.update(archive_sha256=HA, diagnostics=[reference,diagnostic],
                  trace=inspect_trace(refpath,diagpath))
    result.update(prove(result))
    phases = [result['extraction'],result['load'],result['search'],base['replay'],result['trace']['compare'],
              result['lean'],reference['build'],reference['replay'],
              diagnostic['build'],diagnostic['replay']]
    if base is not winner:
        phases.append(winner['replay'])
    if 'baseline_rebuild' in result:
        phases.append(result['baseline_rebuild'])
    if 'audit' in winner:
        phases.append(winner['audit'])
    result['phase_cpu_s'] = round(sum(x['cpu_s'] for x in phases),6)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive',type=Path)
    parser.add_argument('calgary',type=Path)
    parser.add_argument('--rattle',type=Path)
    parser.add_argument('--output',type=Path)
    args = parser.parse_args()
    start = clock()
    raw = args.archive.read_bytes()
    target = dict(cases(args.calgary))['calgary-solid']
    load = elapsed(start)
    image, result = search(raw)
    result.update(evidence(raw),load=load)
    winner = result['candidates'][result['selected']]
    base = result['candidates'][MENU.index((0,0,0,1))]
    if base is not winner:
        previous, rebuilt = candidate(raw,base['key'])
        if rebuilt['sha256'] != base['sha256']:
            raise ValueError('baseline rebuild mismatch')
        result['baseline_rebuild'] = rebuilt['build']
        replay(previous,base,target)
    replay(image,winner,target)
    if args.rattle:
        t = clock()
        winner['resolved'] = certified.audit(image,winner,os.environ.get('RATTLE_LEAN','lean'),args.rattle)
        winner['audit'] = elapsed(t)
    with tempfile.TemporaryDirectory() as folder:
        refpath,diagpath = Path(folder)/'ref',Path(folder)/'diag'
        blob,ref = compile_image(raw,None,True)
        replay(blob,ref,target,refpath)
        blob,diag = candidate(raw,winner['key'],True)
        replay(blob,diag,target,diagpath)
        finish(result,ref,diag,refpath,diagpath)
    if args.output:
        s.write(args.output,image)
    result['run'] = elapsed(start)
    print(json.dumps(result,indent=2))


if __name__ == '__main__':
    main()
