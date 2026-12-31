"""Independent cached replay of all reader variants, without rerunning the teacher."""
import json
from pathlib import Path
import resource
import subprocess
import sys
import tempfile
from .search import HERE, prepare, source, image, r
from ..champions import universe


def run(w, folder, corpus):
    start = r.clock()
    data = json.loads((HERE/'results.json').read_text())
    rows = data['rows']
    plans = {plan['name']:plan for plan in data['plans']}
    files = {line.split()[1]:(corpus/line.split()[1]).read_bytes()
             for line in (r.X.parent/'calgary.sha256').read_text().splitlines()}
    universe.verify_output(files)
    expected = b''.join(files.values())
    w.mkdir()
    packet, _ = prepare(w, folder)
    # These are the final two independent branches. Run them once, then
    # reuse their verified output only for byte-identical inputs and code.
    spans = []
    at = 0
    for name, data in files.items():
        if name in ('geo', 'pic'):
            spans.append(slice(at, at+len(data)))
        at += len(data)
    r.check(len(spans) == 2)
    common = None
    report = dict(output=r.sha256(expected).hexdigest(), size=len(expected), rows=[])
    for row in rows:
        t = r.clock()
        blob = (folder/(row['key']+'.run')).read_bytes()
        r.check(r.sha256(blob).hexdigest() == row['sha'])
        inner = r.handoff(blob)
        n = row['main']
        payload = inner[-(42267+n+22826):]
        plan = plans.get(row['key'].split('-')[0])
        src = source(w,n,row['columns'],plan)
        # Bind the actual payload and source to the recovered inner ELF
        # before replacing the forecast and update sites with trace checks.
        r.check(image(w,src,payload) == inner)
        for pattern in ('class Der{', 'post.forecast(pr)', 'post.learn(y);pru();',
                        '  for (Z i = 0; i < sizeof output;)'):
            r.check(src.count(pattern)==1)
        r.check(payload[:42267] == packet[:42267] and payload[-22826:] == packet[-22826:])
        suffix = src[src.index('    for(auto &row:table)'):]
        if common is None:
            reference = suffix
        else:
            r.check(suffix == reference and src.count('if(fnu==12){') == 1)
            src = src.replace('if(fnu==12){','if(fnu==12)break; if(fnu==12){')
        if plan and plan["k"] in (12,16,17):
            marker = "post.learn(y);pru();"
            src = src.replace(marker,"post.hist=2*post.hist+y;"+marker)
        image(w,src,payload,fast=True)
        run_start = r.clock()
        with tempfile.TemporaryDirectory() as td:
            out = subprocess.run([w/'image'], cwd=td, env={}, stdin=subprocess.DEVNULL,
                                 capture_output=True, check=True)
        recovered = bytearray(out.stdout)
        if common is None:
            common = [recovered[span] for span in spans]
        else:
            for span, chunk in zip(spans, common):
                r.check(recovered[span] == bytes(len(chunk)))
                recovered[span] = chunk
        r.check(recovered == expected and not out.stderr)
        report['rows'].append(dict(key=row['key'], sha=row['sha'], exact=True,
                                   decode=r.elapsed(run_start), full=r.elapsed(t)))
        report.update(cost=r.elapsed(start), peak_kib=resource.getrusage(-1).ru_maxrss,
                      parent_peak_kib=resource.getrusage(0).ru_maxrss)
        (w/'replay.json').write_text(json.dumps(report,indent=2)+'\n')
        print(row['key'], 'exact', flush=True)
    return report


if __name__ == '__main__':
    run(*(Path(x).resolve() for x in sys.argv[1:]))
