"""Bind fresh native verification to the measured portfolio and proof inputs."""
import json
from .model import require
from .search import sha, write, MAIN, OTHER


def summarize(work):
    def read(file):
        return json.loads((work/file).read_text())
    data, audit, spectral, proof, replay = map(read,
        ('search.json','audit.json','spectral.json','proof.json','verified.json'))
    require(data['winner']==replay['winner']==sha((work/'winner.run').read_bytes()),
            'verified image')
    require(data['bytes']==replay['bytes']==(work/'winner.run').stat().st_size,
            'verified file size')
    require(data['target']==replay['output'] and replay['files']==14 and
            replay['raw_bytes']==3141622, 'verified output')
    hashes = {item['file']:item['sha'] for item in proof['transcript']}
    require(hashes['Calgary.lean']==audit['witness']==sha((work/'Calgary.lean').read_bytes())
            and hashes['Samples.lean']==spectral['source']==sha((work/'Samples.lean').read_bytes()),
            'verified witnesses')
    if data['selected'] is None:
        loader,packed = 1094,12951
    else:
        best = data['rows'][data['selected']]
        loader,packed = best['loader'],best['packed']
    parts = dict(loader=loader,packed=packed,main=MAIN,seismic=37781,side=5702,picture=18275)
    require(sum(parts.values())==data['bytes'] and data['other']==OTHER,'whole-file bytes')
    phases = dict(search=data['total_search'], ledger=audit['check'],
                  coefficients=spectral['audit'], lean=proof['time'],
                  replay_and_compare=replay['with_comparison'])
    totals = {k:round(sum(p[k] for p in phases.values()),6) for k in ('user','system','cpu')}
    require(abs(totals['user']+totals['system']-totals['cpu'])<.00001,'CPU arithmetic')
    result = dict(bytes=parts, total_bytes=sum(parts.values()), saving=572864-data['bytes'],
                  winner=data['winner'], output=data['target'], phases=phases,
                  seconds=totals, native_included=replay['native'])
    write(work/'summary.json',result)
    return result
