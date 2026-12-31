"""Reconcile staged measurements and replay selection for one-frame OCX1 controls."""
import json
import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

import minarc as m


def check(src, old, new):
    control = json.loads((old/'receipt.json').read_text())
    trial = json.loads((new/'trial.json').read_text())
    reader = json.loads((new/'decoder').read_text())
    trial['decode']['peak_kib'] = reader['peak_process_KiB']
    assert control['input_sha256'] == trial['raw_sha256'] == m.digest(src)
    assert reader['output_sha256'] == control['decode']['output_sha256'] == m.digest(src)
    assert src.read_bytes() == (new/'decoded').read_bytes() == (old/'restored').read_bytes()
    assert m.digest(old/'wire') == control['encode']['output_sha256']
    assert m.digest(new/'wire') == trial['archive_sha256']
    costs = control['encode']['member_offers'][0]
    assert control['method'] == 'OCX1' and min(costs.values()) == costs['expert']
    spans, winners = 0, []
    for line in trial['ledger']:
        row = line.split()
        if row[0] == 'span':
            spans += 1
        elif row[0] == 'group':
            prices = {(0,3):int(row[2])}
        elif row[0] == 'price':
            key = int(row[1]), int(row[2])
            prices[key] = min(prices.get(key, int(row[3])), int(row[3]))
        elif row[0] == 'winner':
            route,mode,size = map(int,row[1:])
            assert prices[route,mode] == size == min(prices.values())
            winners.append(size)
    overhead = 88+13+8*spans+10*len(winners)
    assert overhead+sum(winners) == trial['bytes'] == (new/'wire').stat().st_size
    # Only the losing Joint 2 and OCM1 prices are needed. Both possible
    # winners are replayed from the actual complete native packets.
    def cached(exe,args,cwd,dest=None,stdin=None):
        if exe == 'pack.py':
            args[1].write_bytes(bytes(costs['packet']))
        elif exe == 'online':
            args[2].write_bytes((old/'wire').read_bytes()[88:])
            dest.write_bytes(bytes(costs['online']))
        elif exe == 'joint':
            # This receipt predates the optional image competition.
            dest.write_bytes(b'' if args[0]=='i' else (new/'packet').read_bytes())
        else:
            raise ValueError(exe)

    winner = new if trial['bytes'] < costs['expert']+88 else old
    with tempfile.TemporaryDirectory() as td, patch.object(m,'run',cached):
        ledger = []
        out = Path(td)/'selected'
        start = time.process_time()
        m.pack(src,out,Path(td),8*m.MIB,(),ledger=ledger)
        replay_cpu = time.process_time()-start
        assert ledger == [dict(costs,joint=trial['bytes']-88)]
        assert out.read_bytes() == (winner/'wire').read_bytes()
        assert out.stat().st_size == min(ledger[0].values())+88
    return dict(control=control,challenger=trial,reader=reader,overhead=overhead,
                streams=winners,selected_sha256=m.digest(winner/'wire'),
                cached_replay_cpu=replay_cpu,
                staged_encode_cpu=control['encode']['process_cpu_s']+
                trial['encode']['cpu']+trial['frame_cpu'])


if __name__ == '__main__':
    print(json.dumps(check(*map(Path,sys.argv[1:])),indent=2))
