"""Check published minima, or rebuild a full Calgary round and replay its winner."""
import argparse
import json
from pathlib import Path
import tempfile

import frontier as f
from frontier import r


def bench(root,args):
    setup={}
    trace=args.trace
    if trace is None:
        t=r.clock()
        folder=root/'reference'
        folder.mkdir()
        src,_=r.rec.unpack(args.archive,folder)
        r.rec.capture(folder,src,dict(r.cases(args.calgary))['calgary-solid'])
        trace=folder/'bits'
        setup['trace']=r.elapsed(t)
    if 2<=args.stage<=9:
        folder=root/'base'
        folder.mkdir()
        if args.signals:
            (folder/'signals').symlink_to(args.signals.resolve(strict=True))
        else:
            setup['capture']=f.capture(folder,args.archive,args.calgary,trace)
    w=root/'search'
    w.mkdir()
    extra=[args.incumbent] if args.stage==10 else []
    data,image,target=getattr(f,f'search{args.stage}')(w,args.archive,args.calgary,trace,*extra)
    data['index']=min(range(len(data['rows'])),key=lambda i:data['rows'][i]['total'])
    f.finish(data,image,target)
    if setup:
        data['one_time_setup']=setup
    r.s.write(args.output,image)
    return data


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    subs=parser.add_subparsers(dest='command',required=True)
    check=subs.add_parser('check')
    check.add_argument('stage',type=int)
    check.add_argument('--receipt',type=Path)
    run=subs.add_parser('bench')
    run.add_argument('stage',type=int)
    run.add_argument('archive',type=Path)
    run.add_argument('calgary',type=Path)
    run.add_argument('--trace',type=Path)
    run.add_argument('--signals',type=Path)
    run.add_argument('--incumbent',type=Path)
    run.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.stage<1 or not hasattr(f,f'grid{args.stage}'):
        parser.error('unknown stage')
    if args.command=='bench' and args.stage==10 and not args.incumbent:
        parser.error('stage 10 needs --incumbent from stage 9')
    if args.command=='check':
        data=json.loads(args.receipt.read_text()) if args.receipt else f.receipt(args.stage)
        if data['stage']!=args.stage:
            raise ValueError('stage mismatch')
        f.validate_replay(data)
        print(f.prove(data))
    else:
        with tempfile.TemporaryDirectory() as tmp:
            print(json.dumps(bench(Path(tmp).resolve(),args),separators=(',',':')))


if __name__=='__main__':
    main()
