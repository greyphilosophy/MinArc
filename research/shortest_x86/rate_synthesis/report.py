from certificate import *
def cost(t):return t['user']+t['system']
def main():
    rows=assemble()
    best=min(rows,key=lambda r:r['total'])
    require(best['plan']['name']=='tiematrix2')
    base=rows[0]
    raw=load('native.json')
    evidence=load('proof.json')
    require(raw['exact'] and raw['bytes']==3141622 and raw['elf']==best['sha'] and raw['output']==replay.TARGET and raw['replay']['returncode']==0)
    require(evidence['certificate']==sha(P('Calgary.lean').read_bytes())==sha(render(rows).encode()))
    for name,r in [('tracebase',base),('tracewinner',best)]:
        obj=load(name+'.json')
        require(obj['output']==raw['output'] and obj['decisions']==18022496 and obj['elf']==r['sha'] and obj['files']==raw['files'])
    phases=[('Forecast pass on earlier checkpoint (preliminary)',load('capture.json')['cost']),
            ('Control forecast pass',load('capture15.json')['cost']),
            ('Reverse pass',load('gradient.json')['timing']),
            ('Forward directional check',load('check_gradient.json')['timing'])]
    for desc,n in [('Control rebuild','control'),('Six independent and factored settings','learned'),('Four two-rate settings','shared')]:
        phases.append((desc,load(D/(n+'.json'))['timing']))
    phases.extend([('Control trace-assisted rebuild and check',load('tracebase.json')['total']),
                   ('Winner trace-assisted rebuild and check',load('tracewinner.json')['total']),
                   ('Ledger audit and Lean',evidence['timing'])])
    n=raw['replay']
    s=raw['total']
    dt=load('check_gradient.json')
    lines=['# Calgary results','',
     f"**{best['total']:,} bytes** on 3,141,622 bytes of Calgary, or {best['total']*8/3141622:.8f} bits per byte. The unmodified standalone Linux x86-64 executable exited with status zero. Its output matched each of the 14 source files and their concatenation. The instrumented check also verified every one of the 18,022,496 arithmetic decisions.",'',
     f"Control ELF SHA-256 `{base['sha']}`",'',f"Winning ELF SHA-256 `{best['sha']}`",'',f"Output SHA-256 `{raw['output']}`",'',
     '## File sizes','','| ID | Candidate | Main | Packed reader and seismic header | Whole ELF | Saved vs control |',
     '|---:|---|---:|---:|---:|---:|']
    for i,r in enumerate(rows):
        lines.append(f"| {i} | {r['plan']['name']} | {r['main']:,} | {r['packed']:,} | {r['total']:,} | {base['total']-r['total']:+} |")
    lines+=['',
    'Each row includes 1,086 loader bytes (232 ELF and program headers, 704 instructions, 50 constants and name, 100 mask description), plus 37,781 seismic sample bytes, 5,702 side bytes and 18,275 image bytes. The 4,800 seismic header bytes are compressed with the inner program. All termination and padding is included. A raw 34-byte assignment table lives inside the packed reader. Its net effect, together with the constants, code and changes in compression, is already charged by measuring that reader.','',
    'The rows and columns families tie multipliers over each context or feature. The both32 and both20 models multiply those row and feature factors. The prune variant removes two rows assigned zero updates, including their contributions to the score. The tierows and tiematrix families share two multipliers across contexts or all individual connections respectively. The number on a tied candidate is the penalty H before fixed-point scaling. See fit.py and palette.py for the exact offers. All settings are Calgary-tuned. No transfer to a different corpus is claimed.','',
    '## What the derivative predicted','',
    f"A separate tangent sweep checked a non-separable direction. Its directional derivative was {dt['forward']:.10f} bits against {dt['reverse']:.10f} from the reverse gradient, an absolute difference of {dt['difference']:.3g}. This checks the internal algebra under a common local slope model. It does not predict the finite change exactly.",'',
    'The first-order change for the winning group assignment predicted 310.7 fewer main bytes. The complete encoder saved 191. After paying 76 extra bytes for the packed reader, the executable saved 115 bytes. Removing the two zero-rate rows in the prune proposal yielded an executable 96 bytes larger than control. This illustrates why we still re-encode the proposed designs.','',
    '## Timings','','| Stage | CPU seconds | Elapsed seconds |','|---|---:|---:|']
    for label,t in phases:lines.append(f"| {label} | {cost(t):,.3f} | {t['wall']:,.3f} |")
    total=sum(cost(t) for _,t in phases)+s['cpu_s']
    lines+=[f"| Standalone winner and comparison | {s['cpu_s']:,.3f} | {s['wall_s']:,.3f} |",f"| **Total** | **{total:,.3f}** | Overlapping phases |",'',
    f"The unmodified executable alone consumed {n['cpu_s']:,.3f} CPU seconds, {n['wall_s']:,.3f} seconds elapsed and {n['peak_kib']:,} KiB peak resident memory. The CPU is a virtualized Intel Xeon Platinum 8573C. Other processes shared the machine. No speedup is inferred.",'',
    'CPU is user plus system, including child processes and losing proposals within the measured stages. Elapsed times overlap. This is a checkpoint experiment using previously captured forecasts. The first standalone attempt ended with SIGKILL after approximately 49 minutes elapsed amid memory pressure. Its CPU time was unavailable and is excluded. Only the successful standalone retry counts in the total. The totals also exclude earlier checkpoint construction, cached trace production, the historical control replay, pilot compiler checks, development, small unit tests, interpreter startup outside the timers, writing final receipts, packaging and transfer. The timing table is not a cold compression estimate.','',
    'The prior unmodified control run is recorded in newer/verified.json. The matching executable was rebuilt byte for byte. This run verified the control with instrumented reconstruction and verified the winner both with instrumentation and as a standalone program. Each of the eleven builds passed the independent interval readback and post-exec inner image checks.']
    P('RESULTS.md').write_text('\n'.join(lines)+'\n')
if __name__=='__main__':main()
