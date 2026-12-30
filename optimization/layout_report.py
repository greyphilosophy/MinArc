"""Reconcile the complete archives, every priced offer and the measured CPU work."""
import json
from pathlib import Path
import sys

from calgary_outcomes import table,sha
from .bench_layout import files,KEYS,spec,layout


def summary(root,entries):
    def read(p):
        return json.loads((root/p).read_bytes())
    header = table(entries)
    data = b''.join(x for _,x in entries)
    layout.check((root/'input').read_bytes()==data and len(header)==143)
    recipe = spec(entries)
    wires = layout.programs(layout.generate(recipe),len(data))
    report = dict(sha256=sha(data).hex(),input_bytes=len(data),files=len(entries),
                  directory_bytes=len(header),stream_frame_bytes=88,
                  baseline_flags=['--bank','--sets','-j','1'],recipe=recipe,
                  control=read('base.json'),selection=read('assembly.json'),
                  candidates={},packages={})
    baseline = (root/'base').read_bytes()
    layout.check(sha(baseline).hex()==report['control']['output_sha256'])
    members = []
    for key,wire in zip(KEYS,wires,strict=True):
        r = read(key+'.json')
        blob = (root/key).read_bytes()
        layout.check(blob.startswith(wire) and len(wire)==r['program'] and
                     len(blob)==r['member']==len(wire)+min(r['wrapped']) and
                     sha(blob).hex()==r['sha256'] and r['exact_bytes']==len(data))
        members.append(blob)
        r['archive_bytes'] = len(header)+88+len(blob)
        report['candidates'][key] = r
    best,i = layout.choose(baseline[88:],members)
    layout.check(report['selection']['winner']==i and (root/'trial').read_bytes()[88:]==best)
    for name in ('base','trial'):
        package = root/(name+'-package')
        r = read(name+'-package/report.json')
        folder = header+(root/name).read_bytes()
        layout.check(sha(folder).hex()==r['archive_sha256'] and len(folder)==r['archive_bytes'])
        layout.check((package/'check/d').read_bytes()==folder and files(package/'check')==entries)
        layout.check(sha((package/'general.zpaq').read_bytes()).hex()==r['package_sha256'])
        report['packages'][name] = r
    report['search_cpu_s'] = round(report['control']['cpu_s'] +
        sum(v['encode']['cpu_s'] for v in report['candidates'].values()) +
        report['selection']['assembly']['cpu_s'],4)
    report['candidate_replay_cpu_s'] = round(sum(v['decode']['cpu_s']
        for v in report['candidates'].values()),4)
    return report


if __name__=='__main__':
    print(json.dumps(summary(Path(sys.argv[2]),files(Path(sys.argv[1]))),indent=2))
