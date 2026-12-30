"""Replay a pinned winner with closed input and check every Calgary boundary."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

import frontier as f
from frontier import r


def verify(image,corpus,row):
    start=r.clock()
    if r.digest(image)!=row['sha256'] or len(image)!=row['total']:
        raise ValueError('unrecognized image')
    with tempfile.TemporaryDirectory() as tmp:
        r.s.write(Path(tmp)/'restore',image)
        out=subprocess.check_output(['./restore'],cwd=tmp,env={},stdin=subprocess.DEVNULL,
                                    timeout=7200)
        if {p.name for p in Path(tmp).iterdir()}!={'restore'}:
            raise ValueError('unexpected files')
    pos=0
    entries=[]
    for line in (f.HERE.parent/'calgary.sha256').read_text().splitlines():
        sha,name=line.split()
        raw=(corpus/name).read_bytes()
        part=out[pos:pos+len(raw)]
        if r.digest(part)!=sha or part!=raw:
            raise ValueError(f'member mismatch at {pos}, {name}')
        entries.append(dict(name=name,offset=pos,size=len(raw),sha256=sha))
        pos+=len(raw)
    if len(entries)!=14 or len(out)!=pos or pos!=3141622:
        raise ValueError('unexpected manifest or trailing bytes')
    return dict(image_sha256=r.digest(image),output_sha256=r.digest(out),members=entries,
                output_bytes=pos,timing=r.elapsed(start))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',type=int)
    parser.add_argument('image',type=Path)
    parser.add_argument('calgary',type=Path)
    args=parser.parse_args()
    data=f.receipt(args.stage)
    if args.stage == 16:
        import reach_certificate
        row=reach_certificate.audit(data)['best']
        print(json.dumps(verify(args.image.read_bytes(),args.calgary,dict(sha256=row['sha'],total=row['size'])),indent=2))
        raise SystemExit
    elif args.stage == 15:
        import inline_match
        inline_match.check(data)
    elif args.stage == 14:
        import approximate
        approximate.check(data)
    elif args.stage == 13:
        import knowledge
        knowledge.check(data)
    elif args.stage == 12:
        import relations
        relations.check(data)
    elif args.stage == 11:
        import families
        families.check(data)
    else:
        f.validate_replay(data)
    print(json.dumps(verify(args.image.read_bytes(),args.calgary,f.selected(data)),indent=2))
