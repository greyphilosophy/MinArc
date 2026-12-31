"""Receipt-based verification of the MinArc compact ELF loader on Linux x86-64.

The caller pins a prior edge through a separately trusted digest. A writable
cache directory alone never establishes a fact. Inputs are read as data.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import subprocess
import tempfile

import boot
from boot import HERE, r

MANIFEST = 'd43489f46927be191f12ca3259b04b4f4fd871e549d4f3abf2de734c2014fc54'
ROUND10 = '9fecfa6aeecf241ced596eadc1d0979f8929d57c5c68ff246e887b6af733a678'
OUTER = 'd5f48e1c4bd7cd9b4ceceacfe39361cf8d29ac174eec9f94e16808616f7b8902'
SOURCE = '631ff067fce97fb1e1fc47934a8b627b845fe403d60dffe50ccbb86dec128aba'
CONTEXT = 'linux-x86_64/minarc-memfd/empty-env/empty-cwd/no-input/adequate-resources/v1'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def serialize(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'))+'\n').encode()


def choose(incumbent, candidates):
    return boot.choose(incumbent, [price if action == 'carry' else incumbent
                                  for price, action in candidates])


def identity(outer, inner, interface):
    reference = (HERE/'round10.json').read_bytes()
    if digest(reference) != ROUND10 or digest((HERE.parent/'calgary.sha256').read_bytes()) != MANIFEST:
        raise ValueError('changed Calgary reference requires revalidation')
    return dict(outer=digest(outer), inner=digest(inner), interface=interface,
                target=json.loads(reference)['winner']['output_sha256'], manifest=MANIFEST,
                context=CONTEXT, reference=ROUND10,
                verifier={p:digest((HERE/p).read_bytes()) for p in
                          ('compact.S','handoff.c','Carry.lean','carry.py','boot.py')})


def source_evidence(binding):
    # Round 10 observed the same inner program through an earlier wrapper.
    # Trusting that replay for another launcher assumes the same execution
    # semantics. It is never applied to the external files contract.
    old = json.loads((HERE/'round10.json').read_bytes())
    if (binding['interface']=='stdout' and binding['inner']==old['rows'][old['index']]['inner']
            and binding['target']==old['winner']['output_sha256']
            and binding['context']==CONTEXT and binding['manifest']==MANIFEST):
        return 'round10-replay-under-equivalent-launch'
    return None


def lookup(path, pin, binding):
    if not pin or not path.is_file():
        return None
    data = path.read_bytes()
    if digest(data) != pin:
        return None
    cert = json.loads(data)
    if cert.get('binding') != binding:
        return None
    return cert


def observe(w, inner):
    # w is a fresh private build directory containing only our trusted link.
    tool = r.s.backend().tool
    tool(w, 'gcc', '-O2', '-Wall', '-Wextra', '-Werror', HERE/'handoff.c', '-o', 'observe')
    seen = subprocess.check_output(['./observe'], cwd=w, timeout=90)
    if seen != inner:
        raise ValueError('launcher did not emit the expected bytes')
    (w/'seen').write_bytes(seen)
    (w/'expected').write_bytes(inner)


def check_lean(w, size):
    msg = subprocess.check_output(['lean','-DwarningAsError=true','--run',HERE/'Carry.lean',
                                   w/'seen',w/'expected'],text=True,timeout=240)
    if msg.strip() != f'matched {size}':
        raise ValueError('missing Lean check')


def certify(cache, outer, inner, interface, rebuild, pin=None):
    start = r.clock()
    binding = identity(outer, inner, interface)
    evidence = source_evidence(binding)
    action = 'carry' if evidence else 'conditional'
    cache.mkdir(parents=True, exist_ok=True)
    path = cache/(digest(serialize(binding))+'.json')
    expected = dict(binding=binding, source=evidence, action=action, outer_bytes=len(outer),
                    inner_bytes=len(inner), handoff='byte-identical', full_replay=False)
    cached = lookup(path, pin, binding)
    costs = {}
    if cached != expected:
        with tempfile.TemporaryDirectory() as folder:
            w = Path(folder)
            t = r.clock()
            if rebuild(w) != outer or (w/'packed').read_bytes() != outer:
                raise ValueError('candidate differs from the freshly linked MinArc loader')
            costs['rebuild'] = r.elapsed(t)
            t = r.clock()
            observe(w, inner)
            costs['handoff'] = r.elapsed(t)
            t = r.clock()
            check_lean(w, len(inner))
            costs['lean'] = r.elapsed(t)
        with tempfile.NamedTemporaryFile(dir=cache,delete=False) as file:
            file.write(serialize(expected))
        os.replace(file.name, path)
    receipt = path.read_bytes()
    if receipt != serialize(expected):
        raise ValueError('receipt changed')
    return dict(certificate=expected, cache_hit=cached==expected, pin=digest(receipt),
                certificate_bytes=len(receipt), phases=costs, timing=r.elapsed(start))


def external(cache, candidate, reference, pin=None):
    start = r.clock()
    inner, outer = reference.read_bytes(), candidate.read_bytes()
    if digest(inner)!=SOURCE or digest(outer)!=OUTER:
        raise ValueError('expected the pinned December 19 decoder and its 568668-byte wrapper')
    def rebuild(w):
        boot.host(w, 23000)
        stream = boot.compress(w, inner[:23000], boot.d.seed_masks())
        if len(stream)!=12429 or len(inner)!=578044:
            raise ValueError('unexpected input layout')
        return boot.build(w, inner, stream, 555044, normalize=False)
    result = certify(cache, outer, inner, 'files', rebuild, pin)
    result['charged'] = dict(loader=1195, packed=12429, streams=555044, total=len(outer))
    result['end_to_end'] = r.elapsed(start)
    return result


def native(cache, image, inner, row, pin=None):
    def rebuild(w):
        front = r.normalize(inner[:24744])+inner[24744:29544]
        boot.host(w,len(front))
        packed = boot.compress(w,front,row['masks'])
        if digest(packed)!=row['sha256']:
            raise ValueError('selected prefix changed')
        return boot.build(w, inner, packed, boot.TAIL, masks=row['masks'])
    return certify(cache, image, inner, 'stdout', rebuild, pin)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path)
    p.add_argument('wrapper',type=Path)
    p.add_argument('reference',type=Path)
    p.add_argument('--pin',help='trusted certificate SHA-256 from a previously verified run')
    args = p.parse_args()
    print(json.dumps(external(args.cache,args.wrapper,args.reference,args.pin),indent=2))
