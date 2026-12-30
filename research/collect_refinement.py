"""Regenerate the paired ledger and Lean price table from retained runs."""
import json
import struct
from pathlib import Path
import sys

from research.check_refinement import (ROOT, STANDARD, EVIDENCE, PROOF, MARK, REV, MNA,
    layout, sha, read, parts, ordinary, groups, totals, certificate, check)
from research.ordinary_images import inputs, jobs


def stage(lab,src,side):
    d=lab/side/src.name
    raw=src.read_bytes()
    r=read(d/'result.json')
    assert r.pop('n')==len(raw) and r.pop('sha256')==sha(raw)
    restored=(d/'out').read_bytes()
    assert restored==raw
    # Early control receipts only retained the source hash. Compute
    # an independent digest of every saved output during collection.
    r['restored_sha256']=sha(restored)
    wire=(d/'wire').read_bytes()
    r.update(layout=layout(wire,raw),whole=[],patches=[],patched=None,declined=False)
    log=(lab/(side+'-'+src.name+'.log')).read_text()
    assert 'Skipping' not in log
    for line in log.splitlines():
        words=line.split()
        if line=='image declined':
            r['declined']=True
        elif words[0] in ('patch','image'):
            r['patches' if words[0]=='patch' else 'whole'].append(list(map(int,words[1:])))
        elif words[0]=='patched':
            r['patched']=int(words[1])
        elif words[0]=='image_verify_s':
            r['inverse_cpu']=float(words[1])
    assert 'inverse_cpu' in r and (r['declined'] or r['patches'] or r['whole'])
    return r


def collect(lab,src):
    root=lab/'ordinary'/src.name
    raw=src.read_bytes()
    r=dict(source=src.name,n=len(raw),sha256=sha(raw),
           ordinary={k:read(root/(k+'.json')) for k in jobs(src)})
    members=ordinary(r)
    r['ordinary_digests']={k:sha((root/k).read_bytes()) for k in members if k!='literal'}
    if 'joint' in members:
        # Check the actual native plan independent of the retained frame.
        packet=(root/'joint').read_bytes()
        head=struct.pack('<4sQI32sII32s',b'MNA1',len(raw),8<<20,bytes.fromhex(sha(raw)),
                         len(raw),len(packet),bytes.fromhex(sha(packet)))
        r['ordinary_layout']=layout(head+packet,raw)
        if src.name in STANDARD:
            r['scheduled_hash']=sha(head+packet)
            r['scheduled_member']=sha(packet)
            assert (lab/'gradient'/src.name).read_bytes()==head+packet
    for side in ('base','trial'):
        r[side]=stage(lab,src,side)
    return r


def main(lab):
    files=inputs(lab)
    rows=[collect(lab,p) for p in files[:2]+sorted(files[2:])]
    data=dict(revision=REV,base=parts(lab/'control'),trial=parts(ROOT,lab/'control'),rows=rows,
              totals={key:totals(group) for key,group in groups(rows).items()})
    data['extra']={}
    for name in ('parent-enc','parent-dec','new-enc','new-dec','proofbase','tests',
                 'kernel','matrix','smoke'):
        if (lab/(name+'.json')).is_file():
            row=read(lab/(name+'.json'))
            assert row['code']==0
            data['extra'][name]=row
    if (lab/'smoke').exists():
        data['direct']={}
        for r in rows:
            stem=lab/'smoke'/r['source']
            receipt=Path(str(stem)+'.json')
            if receipt.exists():
                enc=read(receipt)
                dec=read(Path(str(stem)+'-dec.json'))
                assert enc['output_sha256']==r['trial']['archive']
                assert dec['output_sha256']==r['sha256']
                assert Path(str(stem)+'.mna').read_bytes()==(lab/'trial'/r['source']/'wire').read_bytes()
                assert Path(str(stem)+'.out').read_bytes()==(lab/'trial'/r['source']/'out').read_bytes()
                data['direct'][r['source']]=dict(encode=enc,decode=dec)
    suffix=certificate(data)
    PROOF.write_text(PROOF.read_text().split(MARK)[0].rstrip()+'\n\n'+suffix)
    check(data,lab)
    EVIDENCE.write_text(json.dumps(data,indent=2)+'\n')
    print(json.dumps(data['totals'],indent=2))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('enable assertions')
    main(Path(sys.argv[1]).resolve())
