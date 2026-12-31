"""Check phase coverage, full byte ledgers, winner and Calgary replay."""
import json, subprocess, sys, tempfile
from pathlib import Path
from composition_search import HERE, N, PIN, INNER, TARGET, LIMIT, choices, sfx, clock, elapsed

PHASES = ('grid','boundary','address','shared')
SHARED = 'b601794d4dc6614f0877403a172a1d521ae6edf6209c5947ddcaf7d40d7768ac'

def certify(phases,final):
    rows, specs, costs = [], [], []
    for index,name in enumerate(PHASES):
        result = phases[name]
        expected = list(choices(name))
        if (result['phase'],result['inner'],result['corpus']) != (name,INNER,TARGET):
            raise ValueError('wrong reference')
        if result['rows'][0]['sha']!=(SHARED if index==3 else PIN):
            raise ValueError('wrong control')
        for r,spec in zip(result['rows'],expected,strict=True):
            if tuple(r[k] for k in ('shift','share','stride','policy','cut','salt'))!=spec:
                raise ValueError('wrong grammar')
            if (r['tail']!=588264-N-r['cut'] or min(r['loader'],r['packed'])<=0 or
                r['total']!=r['loader']+r['packed']+r['tail']):
                raise ValueError('ledger')
            specs.append('((' + ','.join(map(str,spec)).lower() + f'),{index})')
            costs.append('⟨'+','.join(map(str,(len(rows),r['loader'],r['packed'],r['tail'],r['total'])))+'⟩')
            rows.append(r)
    i = min(range(len(rows)),key=lambda j:rows[j]['total'])
    source = (HERE/'JointPrefix.lean').read_text()+'''
open JointPrefix
set_option maxRecDepth 10000
set_option maxHeartbeats 4000000
'''
    source += 'def observed : List ((Nat × Bool × Nat × Nat × Int × Nat) × Nat) := ['+','.join(specs)+']\n'
    source += 'theorem coverage : templates = observed := by rfl\n'
    source += 'def measured : List Row := ['+','.join(costs)+']\n'
    source += 'def winner : Row := '+costs[i]+'\n'
    source += 'theorem checked : check measured winner = true := by decide\n'
    source += f'theorem bound : ¬ ∃ r ∈ measured, r.total ≤ {LIMIT} := excluded measured winner {LIMIT} checked (by decide)\n'
    if final['parent']!=rows[i]['sha'] or final['packed']!=rows[i]['packed'] or final['tail']!=rows[i]['tail']:
        raise ValueError('wrong finalist')
    if final['loader']+final['packed']+final['tail']!=final['total'] or final['loader']<=0:
        raise ValueError('bad finalist price')
    source += 'def finalRow : Row := ⟨76,'+','.join(str(final[k]) for k in ['loader','packed','tail','total'])+'⟩\n'
    source += """theorem exactCost : finalRow.total = finalRow.loader + finalRow.packed + finalRow.tail := by decide
theorem optimal : finalRow ∈ finalRow::measured ∧ ∀ r ∈ finalRow::measured, finalRow.total ≤ r.total :=
  finalist measured winner finalRow checked (by decide)
theorem gap : 561481 < finalRow.total := by decide
"""
    rows.append(final)
    i = len(rows)-1
    with tempfile.TemporaryDirectory() as t:
        f = Path(t)/'Proof.lean'
        f.write_text(source)
        subprocess.run(['lean','-DwarningAsError=true',f],check=True)
    return dict(id=i,sha=rows[i]['sha'],bytes=rows[i]['total'],trials=len(rows),
                distinct=len(set(r['sha'] for r in rows)),proof=sfx.sha(source.encode()))

def verify_output(raw):
    sizes = [111261,768771,610856,102400,377109,21504,246814,53161,82199,513216,
             39611,71646,49379,93695]
    manifest = (HERE/'../calgary.sha256').read_text().splitlines()
    pos = 0
    for n,line in zip(sizes,manifest,strict=True):
        digest,name = line.split()
        if sfx.sha(raw[pos:pos+n])!=digest:
            raise ValueError(name)
        pos += n
    if pos!=len(raw) or sfx.sha(raw)!=TARGET:
        raise ValueError('output length or order')

def verify_winner(w,image,cert):
    if len(image)!=cert['bytes'] or sfx.sha(image)!=cert['sha']:
        raise ValueError('winner')
    (w/'packed').write_bytes(image)
    (w/'packed').chmod(0o755)
    sfx.tool(w,'gcc','-O2',HERE/'handoff.c','-o','observe')
    if sfx.sha(sfx.tool(w,'./observe'))!=INNER:
        raise ValueError('inner')

if __name__=='__main__':
    t=clock()
    if len(sys.argv)==1:
        receipt=json.loads((HERE/'joint_prefix.json').read_text())
        if certify(receipt['phases'],receipt['final'])!=receipt['certificate']:
            raise ValueError('certificate mismatch')
        print(receipt['certificate'])
    else:
        out, corpus, last, *paths = map(Path,sys.argv[1:])
        phases={name:json.loads((path/'results.json').read_text())
                for name,path in zip(PHASES,paths,strict=True)}
        final=json.loads((last/'results.json').read_text())
        cert=certify(phases,final)
        image=(last/'winner.run').read_bytes()
        verify_output(corpus.read_bytes())
        with tempfile.TemporaryDirectory() as w:
            verify_winner(Path(w),image,cert)
        receipt=dict(phases=phases,final=final,certificate=cert,verification=elapsed(t))
        out.write_text(json.dumps(receipt,indent=2)+'\n')
        print(cert)
