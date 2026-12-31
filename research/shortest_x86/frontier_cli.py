"""Check published minima, or rebuild a full Calgary round and replay its winner."""
import argparse
import json
from pathlib import Path
import tempfile


def bench(root,args):
    import frontier as f
    from frontier import r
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
    dq=subs.add_parser('dequant',help='repack the pinned Calgary checkpoint and certify the minimum')
    dq.add_argument('calgary',type=Path)
    dq.add_argument('control',type=Path)
    dq.add_argument('directory',type=Path)
    dq.add_argument('--jobs',type=int,default=1)
    dq.add_argument('--verify-existing',action='store_true',help='check a completed search with a fresh replay')
    stream=subs.add_parser('arithmetic',help='optimize the Calgary arithmetic stream and verify the ELF')
    stream.add_argument('calgary',type=Path)
    stream.add_argument('control',type=Path,help='pinned 572849-byte checkpoint')
    stream.add_argument('directory',type=Path,help='fresh result directory')
    stream.add_argument('--checkpoint',type=Path,required=True,
                        help='local stream-synthesis ZIP with the key 5 reader and counter table')
    stream.add_argument('--jobs',type=int,default=1)
    stream.add_argument('--cache',type=Path,help='reuse the pinned signals and levels')
    stream.add_argument('--rebuild-only',action='store_true',
                        help='rebuild the published winner and compare its digest, skipping native replay')
    structures=subs.add_parser('structures',help='screen five predictors and price their joint Calgary readers')
    structures.add_argument('calgary',type=Path,nargs='?')
    structures.add_argument('control',type=Path,nargs='?',help='pinned 572716-byte Calgary executable')
    structures.add_argument('directory',type=Path,nargs='?',help='fresh directory for evidence and winner.run')
    structures.add_argument('--cache',type=Path,help='verified arithmetic signals and levels')
    structures.add_argument('--checkpoint',type=Path,help='stream-synthesis ZIP with the local key 5 source')
    structures.add_argument('--line-control',type=Path,help='pinned 572220-byte line-break checkpoint')
    structures.add_argument('--jobs',type=int,default=1)
    modes=structures.add_mutually_exclusive_group()
    modes.add_argument('--audit',action='store_true',help='check frozen ledgers and Lean without Calgary')
    modes.add_argument('--rebuild-only',action='store_true',help='rebuild the published winner and compare its digest, skipping native replay')
    ir=subs.add_parser('intermediate',help='compare complete Calgary paths through decoded events')
    ir.add_argument('--audit',action='store_true')
    for arg in ['inputs','calgary','directory']:
        ir.add_argument(arg,type=Path,nargs='?')
    rank=subs.add_parser('context-rank',help='optimize 32 Calgary masks and replay the ELF')
    rank.add_argument('calgary',type=Path)
    rank.add_argument('control',type=Path)
    rank.add_argument('directory',type=Path,help='fresh result directory')
    nn=subs.add_parser('neural',help='fit and price quantized Calgary residuals')
    for name in ('directory','cache','events','calgary','inner','digits'):
        nn.add_argument(name,type=Path)
    proj=subs.add_parser('projections',help='screen sparse hidden units and compare linked Calgary programs')
    for name in ('directory','cache','seed','inner'):
        proj.add_argument(name,type=Path)
    shared=subs.add_parser('shared-hidden',help='compare shared Calgary hidden unit implementations')
    for name in ('directory','cache','seed','inner'):
        shared.add_argument(name,type=Path)
    args=parser.parse_args()
    if args.command=='shared-hidden':
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
        from shortest_x86.projections.shared import bench as compare_shared
        compare_shared(*(getattr(args,n).resolve() for n in ('directory','cache','seed','inner')))
        print((args.directory/'shared.json').read_text())
        return
    if args.command=='projections':
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
        from shortest_x86.projections.bench import bench as search_hidden
        search_hidden(*(getattr(args,n).resolve() for n in ('directory','cache','seed','inner')))
        print((args.directory/'result.json').read_text())
        return
    if args.command=='neural':
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
        from shortest_x86.neural.bench import bench as neural_bench
        neural_bench(*(getattr(args,n).resolve() for n in
                       ('directory','cache','events','calgary','inner','digits')))
        print((args.directory/'result.json').read_text())
        return
    if args.command=='context-rank':
        from context_rank.search import benchmark
        return benchmark(args.control,args.calgary,args.directory)
    if args.command=='intermediate':
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parent/'classes'))
        import intermediate
        if args.audit:
            if args.inputs:ir.error('--audit takes no positional arguments')
            report=json.loads((intermediate.HERE/'intermediate_results.json').read_text())
        else:
            if not args.directory:ir.error('expected INPUTS CALGARY NEW_DIRECTORY')
            args.directory.mkdir()
            report=intermediate.benchmark(args.inputs,args.calgary,args.directory/'winner.run')
            (args.directory/'ledger.json').write_text(json.dumps(report,indent=2))
        print(json.dumps(intermediate.audit(report)))
        return
    if args.command=='structures':
        from dequant.structures.runner import run as structures_search
        if not args.audit and not all((args.calgary,args.control,args.directory,args.cache,args.checkpoint,args.line_control)):
            structures.error('a native run requires CALGARY CONTROL DIRECTORY --cache DIR --checkpoint ZIP --line-control ELF')
        print(json.dumps(structures_search(args),indent=2))
        return
    if args.command=='arithmetic':
        from dequant.stream.runner import run as arithmetic
        print(json.dumps(arithmetic(args),indent=2))
        return
    if args.command=='dequant':
        from dequant.search import search, replay
        from dequant.certify import verify_receipt, prove
        if not args.verify_existing:
            search(args.directory,args.control,args.calgary,args.jobs)
        verify_receipt(args.directory,args.control,args.calgary)
        prove(args.directory)
        replay(args.directory,args.calgary)
        from dequant.summary import summarize
        print(json.dumps(summarize(args.directory),indent=2))
        return
    import frontier as f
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
