"""Benchmark causal alternatives against cached native offers from PR 63."""
from pathlib import Path
from unittest.mock import patch
import hashlib
import json
import resource
import sys
import time

import minarc as m
from optimization import generators as c, graph_codec as graph

def check(ok):
    if not ok:
        raise ValueError('cache mismatch or invalid certificate')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def price(edges, n, omit=None):
    # Reverse shortest path, independent of the forward packing recurrence.
    dist = [n+1]*((n+8191)//8192)+[0]
    for i,j,k,size in reversed(edges):
        if k!=omit:
            dist[i] = min(dist[i],size+dist[j])
    return min(n,dist[0])


def run(folder,name,work):
    base = json.loads((folder/'weight.json').read_text())
    prior = base['corpora'][name]
    src = folder.parent/'cache'/name
    raw = src.read_bytes()
    wire = (folder/(name+'.min')).read_bytes()
    check(sha(raw)==prior['raw_sha256'] and sha(wire)==prior['archive_sha256'])
    check(sha((m.CORE/'joint_read').read_bytes())==base['native_hashes']['core/joint_read'])
    work.mkdir()
    dest = work/'new'
    stats,proofs = {},[]
    orig = c.encode_page
    def log(history,page):
        record,proof = orig(history,page)
        proofs.append((len(page),proof))
        return record,proof
    def native(data,tmp):
        check(data==raw)
        return wire[88:]
    start,wall = time.process_time(),time.perf_counter()
    with patch.object(m,'member',side_effect=native),patch.object(c,'encode_page',side_effect=log):
        m.pack(src,dest,work,8*m.MIB,(),stats=stats,automatic=True,causal=True)
    encode = dict(cpu=time.process_time()-start,wall=time.perf_counter()-wall)
    start,wall = time.process_time(),time.perf_counter()
    legacy = next(r for r in json.loads((m.ROOT/'evidence/steiner.json').read_text())['results']
                  if r['source']==name)
    limits = [row[0] for row in legacy['price_table']]
    def total(omit=None):
        return 89+sum(graph.PAGE.size+min(limit,price(p['prices'],n,omit))
                      for (n,p),limit in zip(proofs,limits,strict=True))
    audit = stats['generators']
    check(audit['legacy_bytes']==legacy['legacy'] and total()==audit['candidate_bytes'])
    table = [[k,min(n,p['minimum']),min(k,p['minimum'])] for (n,p),k in zip(proofs,limits)]
    check(all(min(n,p['minimum'])==price(p['prices'],n) for n,p in proofs))
    check(dest.stat().st_size==audit['selected_bytes']==min(audit['prior_bytes'],total()))
    without = {name:total(k) for k,name in enumerate(c.NAMES)}
    checked = dict(cpu=time.process_time()-start,wall=time.perf_counter()-wall)
    start,wall = time.process_time(),time.perf_counter()
    check(dest.read_bytes()==wire)
    # The outer archive reader runs again. Memoize only a byte-identical
    # JX01 packet under the exact cached decoder, never a new G packet.
    def memo(packet,temp,out,*args):
        check(packet.read_bytes()==wire[88:])
        decoded = (folder/(name+'.back')).read_bytes()
        check(sha(decoded)==prior['decoded_sha256'])
        out.write_bytes(decoded)
    with patch.object(m,'uncode',side_effect=memo):
        m.recover(dest,work/'restored',work,())
    check((work/'restored').read_bytes()==raw)
    replay = dict(cpu=time.process_time()-start,wall=time.perf_counter()-wall)
    cpu = prior['integrated_encode_cpu']-prior['frame']['cpu']+encode['cpu']
    return dict(source=name,n=len(raw),raw=sha(raw),archive=sha(wire),selected=len(wire),
                stats=stats,page_prices=table,without=without,prior_encode=prior['integrated_encode_cpu'],
                replaced_frame=prior['frame'],encode=encode,charged_encode=cpu,
                cached_decode=prior['decode'],replay=replay,price_audit=checked,
                charged_total=cpu+prior['decode']['cpu']+replay['cpu']+checked['cpu'],
                peak_replay_kib=resource.getrusage(0).ru_maxrss,exact=True)


if __name__=='__main__':
    folder = Path(sys.argv[1]).resolve()
    for name in ('Calgary','Canterbury'):
        result = run(folder,name,folder/(name+'-run'))
        (folder/(name+'.json')).write_text(json.dumps(result,indent=2))
        print(name,result['selected'],result['stats']['generators'],flush=True)
