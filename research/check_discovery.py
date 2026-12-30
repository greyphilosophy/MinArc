"""Audit the two ordinary-group smoke runs from WEIGHT_DISCOVERY.md."""
from pathlib import Path
import json
import sys
import hashlib


def audit(src, folder):
    trial = json.loads((folder/'trial.json').read_text())
    raw = src.read_bytes()
    wire = (folder/'wire').read_bytes()
    assert len(raw) == 32768 and raw == (folder/'decoded').read_bytes()
    assert hashlib.sha256(raw).hexdigest() == trial['raw_sha256']
    assert hashlib.sha256(wire).hexdigest() == trial['archive_sha256']
    assert wire[88:92] == b'JX01' and wire[100] == 1
    programs, prices = [], []
    for line in trial['ledger']:
        fields = line.split()
        if fields[0] == 'discover':
            assert int(fields[1]) == 32768 and 2 <= int(fields[2]) <= 104
        elif fields[0] == 'program':
            desc = bytes(map(int,fields[3:]))
            assert desc[3] < 16 and len(desc) == 5+(desc[3]>>2)
            assert max(desc[4:]) < 8 and set(desc[4:]) - {2,7}
            programs.append(desc)
        elif fields[0] == 'price':
            prices.append(tuple(map(int,fields[1:])))
    assert len(programs) == 2 and programs[0][4:] != programs[1][4:]
    dynamic = [p for p in prices if p[1] == 15]
    assert len(dynamic) == 2
    fixed = [p for p in prices if p[1] != 15]
    assert {0,*range(5,15)} <= {p[1] for p in fixed}
    route,mode,size = min(prices,key=lambda p:p[2])
    assert len(wire) == size+119 and wire[109:111] == bytes([route,mode])
    if mode == 15:
        assert wire[119:].startswith(programs[dynamic.index((route,mode,size))])
    trial['decode']['peak_kib'] = json.loads((folder/'decoder').read_text())['peak_process_KiB']
    trial['best_prior_group'] = min(p[2] for p in fixed)
    trial['finalist_streams_excluding_descriptors'] = [
        p[2]-len(d) for p,d in zip(dynamic,programs)]
    return trial


if __name__ == '__main__':
    inputs, results = map(Path,sys.argv[1:])
    print(json.dumps({name:audit(inputs/name,results/(name+'-result'))
                      for name in ('Calgary','Canterbury')},indent=2))
