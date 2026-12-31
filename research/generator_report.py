"""Join the independent graph audit to the later mode-65 benchmark."""
import hashlib
import json
from pathlib import Path
import sys
import time
from .generator_objective import objective


def read(path):
    return json.loads(path.read_text())


def digest(data):
    return hashlib.sha256(data).hexdigest()


def report(folder,bench):
    prior = read(folder/'weight.json')
    dyn = read(Path('evidence/learning-dynamics.json'))
    sizes = prior['components'].copy()
    for key in list(sizes)+['optimization/'+s+'.py' for s in
                            ('graph_codec','segments','reconstruction','steiner','generators')]:
        if key.endswith('.py'):
            sizes[key] = Path(key).stat().st_size
    sizes['core/joint'] = dyn['encoder']
    sizes['core/joint_read'] = dyn['reader']
    reader = sum(sizes[p] for p in ('core/joint_read','core/restore','minarc.py','bank_codec.py'))
    extra = sum(sizes['optimization/'+s+'.py'] for s in
                ('__init__','graph_codec','segments','reconstruction','generators'))
    result = dict(components=sizes,install=sum(sizes.values()),reader=reader,
                  reader_with_generated=reader+extra,
                  replay_native=prior['native_hashes']['core/joint_read'],
                  screen=read(folder/'direction.json'),corpora={})
    for name in ('Calgary','Canterbury'):
        start = time.process_time()
        row = read(folder/(name+'.json'))
        if (folder/(name+'-pre.json')).exists():
            pilot = read(folder/(name+'-pre.json'))
            row['pilot'] = {k:pilot[k] for k in ('encode','replay','price_audit','peak_replay_kib')}
            row['pilot']['bytes'] = pilot['stats']['generators']['candidate_bytes']
        d = dyn['corpora'][name]
        path = bench/(name+'-dynamics')
        wire = (path/'selected.mna').read_bytes()
        raw = (folder.parent/'cache'/name).read_bytes()
        if not (digest(wire)==d['selected'] and len(wire)==d['size']<=row['selected']
                and (path/'restored').read_bytes()==raw
                and digest(raw)==d['raw']==row['raw']==d['decode']['output_sha256']):
            raise ValueError('mismatched native evidence')
        row['objective'] = objective(row)
        graph = row['stats']['generators']
        updated = objective(dict(row,stats=dict(generators=dict(graph,prior_bytes=len(wire)))))
        check = time.process_time()-start
        encode = d['staged_cpu'] + graph['cpu_ns']/1e9
        row['updated'] = dict(archive=d['selected'],exact=True,minimum=len(wire),
                              objective=updated,encode_cpu=encode,decode=d['decode'],
                              graph_audit_cpu=row['price_audit']['cpu'],compare_cpu=check,
                              native_audit_cpu=d['verify_cpu'],
                              total_cpu=encode+d['decode']['cpu_s']+check+
                              row['price_audit']['cpu']+d['verify_cpu'])
        result['corpora'][name] = row
    return result


if __name__=='__main__':
    print(json.dumps(report(*map(Path,sys.argv[1:])),indent=2))
