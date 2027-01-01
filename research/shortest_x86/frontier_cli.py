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
    import sys
    if sys.argv[1:2] == ['head-search']:
        sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
        from research.shortest_x86.head_search.search import main as search
        return search(sys.argv[2:])
    parser=argparse.ArgumentParser(description=__doc__)
    subs=parser.add_subparsers(dest='command',required=True)
    heads=subs.add_parser('four-heads', help='price four 512-unit heads with shared word prediction')
    heads.add_argument('mode', choices=('audit','bench'))
    heads.add_argument('paths',type=Path,nargs='*',metavar='PATH')
    direct=subs.add_parser('tier-direct', help='mix word-rank forecasts into the incumbent arithmetic coder')
    direct.add_argument('mode', choices=('audit','bench'))
    direct.add_argument('paths',type=Path,nargs='*',metavar='PATH')
    tiers=subs.add_parser('tier-sharing', help='price and replay both rank-sharing ELFs against the pinned incumbent')
    tiers.add_argument('mode', choices=('audit','bench'))
    tiers.add_argument('paths',type=Path,nargs='*',metavar='PATH')
    port=subs.add_parser('forum-port',help='cross three forum features on the followers reader')
    port.add_argument('paths',type=Path,nargs=4,metavar='PATH')
    experts = subs.add_parser('causal-experts', help='price online Calgary expert graphs and layouts')
    experts.add_argument('mode', choices=['audit', 'bench', 'native', 'cached'])
    for arg in ('directory', 'corpus', 'control', 'cache'):
        experts.add_argument(arg, type=Path, nargs='?')
    learning=subs.add_parser('learning',help='measure eight online word learning variants')
    learning.add_argument('mode',choices=('audit','screen','bench','native'))
    learning.add_argument('paths',type=Path,nargs='*',metavar='PATH')
    calibration=subs.add_parser('calibration',help='compare stratified, uncertainty and packed reader screens')
    calibration.add_argument('mode', choices=('audit','prescreen','screen','bench'))
    calibration.add_argument('paths',type=Path,nargs='*',metavar='PATH')
    calibration.add_argument('--cache',type=Path,help='reuse pinned forecast and levels from a previous run')
    recurrence=subs.add_parser('recurrence',help='synthesize periodic residual filters and mixer routes')
    recurrence.add_argument('mode',choices=('audit','bench'))
    recurrence.add_argument('paths',type=Path,nargs='*',metavar='PATH')
    four=subs.add_parser('compact-four',help='minimize the fixed four-region cross4096 reader')
    four.add_argument('mode',choices=('audit','plain','trim','control','native','native-control'))
    four.add_argument('paths',type=Path,nargs='*',metavar='PATH')
    predictive=subs.add_parser('predictive-partitions',help='learn causal probability corrections on cross4096')
    predictive.add_argument('mode',choices=('audit','bench','replay','native','native-rule'))
    predictive.add_argument('paths',type=Path,nargs='*',metavar='PATH')
    group=subs.add_parser('neural-groups',help='bound and group the cross4096 neural stream')
    group.add_argument('mode',choices=('audit','bench','screen','native'))
    group.add_argument('paths',type=Path,nargs='*',metavar='PATH')
    fx=subs.add_parser('five-experts',help='price five neural mechanisms on the width-64 word model')
    fx.add_argument('mode',choices=('audit','bench','build','native'))
    fx.add_argument('paths',type=Path,nargs='*',metavar='PATH')
    inheritance=subs.add_parser('inheritance',help='carry or reset neural components at file boundaries')
    inheritance.add_argument('mode',choices=('audit','bench','build','native'))
    inheritance.add_argument('paths',type=Path,nargs='*',metavar='PATH')
    filters=subs.add_parser('orbit-filters',help='price character filters and specialized orbit routers')
    filters.add_argument('mode',choices=('audit','bench','build','native'))
    filters.add_argument('paths',type=Path,nargs='*',metavar='PATH')
    orbit_grid=subs.add_parser('orbit-grid',help='optimize quadratic coefficients and iteration depths')
    orbit_grid.add_argument('mode',choices=('audit','bench','build','native'))
    orbit_grid.add_argument('paths',type=Path,nargs='*',metavar='PATH')
    orbit=subs.add_parser('orbits',help='price fixed-point orbits on the recall model')
    orbit.add_argument('mode',choices=('audit','bench','build','native'))
    orbit.add_argument('paths',type=Path,nargs='*',metavar='PATH')
    rd=subs.add_parser('recall-depth',help='cross recall depth and retention at width 64')
    rd.add_argument('mode',choices=('audit','bench','build','native'))
    rd.add_argument('paths',type=Path,nargs='*',metavar='PATH')
    wr=subs.add_parser('width-recall',help='extend the width grid with ungated Recall + Clocks')
    wr.add_argument('mode',choices=('audit','bench','build','native'))
    wr.add_argument('paths',type=Path,nargs='*',metavar='PATH')
    wt=subs.add_parser('width-tiers',help='compare neural widths with resident word tiers')
    wt.add_argument('mode',choices=('audit','bench','build','native'))
    wt.add_argument('paths',type=Path,nargs='*',metavar='PATH')
    word_retention=subs.add_parser('word-retention',help='price word admission, replacement and resizing on Calgary')
    word_retention.add_argument('mode',choices=('audit','bench','build','native','joint','adaptive'))
    word_retention.add_argument('paths',type=Path,nargs='*',metavar='PATH')
    vocab=subs.add_parser('vocabulary',help='compare word capacity, retention and ranking on Calgary')
    vocab.add_argument('mode',choices=('audit','bench','build','native'))
    vocab.add_argument('paths',type=Path,nargs='*',metavar='PATH')
    fold=subs.add_parser('fold-loss',help='reuse the final prediction error in the neural mixer')
    fold.add_argument('paths',type=Path,nargs='*',metavar='PATH')
    loss=subs.add_parser('final-loss',help='audit or measure integer residual updates on final probabilities')
    loss.add_argument('paths',type=Path,nargs='*',metavar='PATH')
    rates=subs.add_parser('hidden-rates',help='extend the hidden correction grid through 12/1024')
    rates.add_argument('paths',type=Path,nargs='*',metavar='PATH')
    neural=subs.add_parser('neural-proof',help='certify or train the full neural mixer grid')
    neural.add_argument('paths',type=Path,nargs='*',metavar='PATH')
    subsets=subs.add_parser('association-subsets',help='audit or resume the five-switch neural portfolio')
    subsets.add_argument('--limit',type=int,default=1,help='maximum additional full Calgary builds')
    subsets.add_argument('paths',type=Path,nargs='*',metavar='PATH')
    recipes=subs.add_parser('recipe-proof',help='search recursive prefix edits or certify the archived Calgary run')
    recipes.add_argument('paths',type=Path,nargs='*',metavar='PATH')
    product=subs.add_parser('word-product',help='close vocabulary and class obligations')
    product.add_argument('paths',type=Path,nargs='*',metavar='PATH')
    ca=subs.add_parser('classage',help='combine word classes with age and use counts')
    ca.add_argument('mode',choices=('audit','bench','build','native'))
    ca.add_argument('paths',type=Path,nargs='*',metavar='PATH')
    sil=subs.add_parser('sil',help='test five causal extensions to followers.large')
    sil.add_argument('mode',choices=('audit','bench','build','native'))
    sil.add_argument('paths',type=Path,nargs='*',metavar='PATH')
    contours=subs.add_parser('contours',help='price compact stroke and neural raster readers in full Calgary ELFs')
    contours.add_argument('mode',choices=('audit','bench'))
    contours.add_argument('paths',type=Path,nargs='*',metavar='PATH')
    followers=subs.add_parser('followers',help='benchmark neural retrieval and word prediction')
    followers.add_argument('mode',choices=('audit','obligations','bench','build','native','joint'))
    followers.add_argument('paths',type=Path,nargs='*',metavar='PATH')
    suffix=subs.add_parser('suffix',help='reprice overlapping PPM suffixes on the PR 121 decoder')
    suffix.add_argument('mode',choices=('audit','bench','build','native'))
    suffix.add_argument('paths',type=Path,nargs='*',metavar='PATH')
    guild=subs.add_parser('guild',help='synthesize and price Guild forecasts in the Calgary mixer')
    guild.add_argument('mode',choices=('audit','bench','native'))
    guild.add_argument('paths',type=Path,nargs='*',metavar='PATH')
    tempering=subs.add_parser('tempering',help='audit or reproduce the Calgary annealing search')
    tempering.add_argument('mode',choices=('audit','bench','native','build'))
    tempering.add_argument('paths',type=Path,nargs='*',metavar='PATH')
    factor=subs.add_parser('factor99',help='price shared calculations on the PR 99 reader')
    factor.add_argument('paths',type=Path,nargs='*',metavar='PATH')
    plan_share=subs.add_parser('sharing',help='saturate Plan 26 sharing rewrites')
    plan_share.add_argument('paths',type=Path,nargs='*',metavar='PATH')
    architecture=subs.add_parser('architecture',help='synthesize and price Calgary predictive graphs')
    architecture.add_argument('--seven',action='store_true',help='search compact seven-bank residuals')
    architecture.add_argument('paths',type=Path,nargs='*',metavar='PATH',
                              help='CONTROL CALGARY CACHE NEW_DIRECTORY (omit to audit)')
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
    state=subs.add_parser('shtuka',help='screen equivalent states and price three mask readers')
    modes=state.add_mutually_exclusive_group()
    modes.add_argument('--audit',action='store_true')
    modes.add_argument('--generator',action='store_true',help='synthesize an exact standalone predictor generator')
    modes.add_argument('--shared-rules',action='store_true',help='discover shared laws for exact predictor rows')
    modes.add_argument('--relabel',action='store_true',help='reassign shared predictor groups and price complete executables')
    modes.add_argument('--futures',action='store_true',help='synthesize a recursive byte-history predictor and measure all futures')
    state.add_argument('inputs',type=Path,nargs='?')
    state.add_argument('directory',type=Path,nargs='?')
    branches=subs.add_parser('branches',help='prune Calgary predictor and transform choices')
    gain=subs.add_parser('gain',help='screen residual features and price Calgary branches')
    gain.add_argument('--audit',action='store_true')
    for arg in ['cache','calgary','image','directory']:
        gain.add_argument(arg,type=Path,nargs='?')
    mode=branches.add_mutually_exclusive_group()
    mode.add_argument('--audit',action='store_true')
    mode.add_argument('--compare',action='store_true',help='also replay the full grid')
    for arg in ['inputs','calgary','directory']:
        branches.add_argument(arg,type=Path,nargs='?')
    ir=subs.add_parser('intermediate',help='compare complete Calgary paths through decoded events')
    ir.add_argument('--prune',action='store_true',help='bound equivalent loader branches before emission')
    ir.add_argument('--compare',action='store_true',help='also rebuild all 80 images with --prune')
    ir.add_argument('--audit',action='store_true')
    for arg in ['inputs','calgary','directory']:
        ir.add_argument(arg,type=Path,nargs='?')
    layout=subs.add_parser('row-layout',help='minimize the packed seven-bank decoder')
    layout.add_argument('mode',choices=['audit','bench','cached','native'])
    for arg in ('directory','corpus','control','cache'):
        layout.add_argument(arg,type=Path,nargs='?')
    rowbank=subs.add_parser('rowbank',help='search seven shared rows on projected inputs')
    rowbank.add_argument('mode',choices=['audit','bench','cached','native'])
    for arg in ('directory','corpus','control','cache'):
        rowbank.add_argument(arg,type=Path,nargs='?')
    derivative=subs.add_parser('derivative-mixer', help='price causal two-layer mixer designs')
    derivative.add_argument('mode',choices=['audit','bench','cached','native'])
    for arg in ('directory','corpus','control','cache'):
        derivative.add_argument(arg,type=Path,nargs='?')
    joint=subs.add_parser('joint-hidden',help='cross shared projections and positional bases')
    for arg in ('directory','seed','cache','calgary'):
        joint.add_argument(arg,type=Path)
    sharing=subs.add_parser('shared-corrections', help='discover grouped second-stage updates')
    sharing.add_argument('mode',choices=['joint','joint-audit','audit','bench','cached','native'])
    for arg in ('directory','corpus','control','cache'):
        sharing.add_argument(arg,type=Path,nargs='?')
    pos=subs.add_parser("positional",help="discover Calgary mask bases and verify cached traces")
    for arg in ("control","cache","directory"):
        pos.add_argument(arg,type=Path)
    rank=subs.add_parser('context-rank',help='optimize 32 Calgary masks and replay the ELF')
    rank.add_argument('calgary',type=Path)
    rank.add_argument('control',type=Path)
    rank.add_argument('directory',type=Path,help='fresh result directory')
    residual=subs.add_parser('conditional',help='check or replay the conditional Calgary frontier')
    residual.add_argument('directory',type=Path,nargs='?',help='linked build directory or winning ELF')
    residual.add_argument('--calgary',type=Path,help='replay selected ELF on full concatenation')
    joint=subs.add_parser('weighted-joint',help='price Calgary coefficients, tables and side endpoints')
    joint.add_argument('control',type=Path)
    joint.add_argument('calgary',type=Path)
    joint.add_argument('events',type=Path)
    joint.add_argument('directory',type=Path)
    joint.add_argument('--replay',action='store_true')
    weighted=subs.add_parser('weighted-masks',help='synthesize Calgary mask arithmetic')
    weighted.add_argument('control',type=Path)
    weighted.add_argument('output',type=Path)
    weighted.add_argument('--replay',action='store_true')
    online=subs.add_parser("online-asym",help="learn independent tail corrections from decoded bits")
    online.add_argument("paths",type=Path,nargs=4,metavar="PATH")
    asym=subs.add_parser("asymmetric",help="audit folding and price asymmetric readers")
    asym.add_argument("paths",type=Path,nargs=3,metavar="PATH")
    asym.add_argument("--also",type=Path,action="append",default=[])
    sh=subs.add_parser("shannon",help="discover profitable forecast changes using Lean")
    sh.add_argument("paths",type=Path,nargs=3,metavar="PATH")
    modes=sh.add_mutually_exclusive_group()
    modes.add_argument("--stride",action="store_true",help="learn corrections on separated bands")
    modes.add_argument("--shared",action="store_true",help="group adjacent proposals under one charge")
    db=subs.add_parser("double-base",help="price sparse integer forecast corrections")
    db.add_argument("paths",type=Path,nargs=3,metavar="PATH")
    db.add_argument("--fallback",type=Path,help="also offer the pinned 569579-byte standalone image")
    db.add_argument("--free",action="store_true",help="omit the second-term penalty during fitting")
    hz=subs.add_parser('hurwitz',help='audit or rebuild the adaptive rank reader grid')
    hz.add_argument('corpus',type=Path,nargs='?')
    hz.add_argument('--output',type=Path)
    subs.add_parser('head-search',help='screen, replay and price five four-head switches')
    args=parser.parse_args()
    if args.command in ('tier-direct','four-heads'):
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
        if args.command=='four-heads':
            from research.shortest_x86.four_heads import bench as adapter
        else:
            from research.shortest_x86.tier_sharing import direct as adapter
        if args.mode=='bench' and len(args.paths)==4:
            report=adapter.run(*args.paths)
        elif args.mode=='audit' and not args.paths:
            report=adapter.audit()
        else:
            (heads if args.command=='four-heads' else direct).error('audit takes no paths, bench needs NEW_DIRECTORY SEED CALGARY SIGNALS')
        print(json.dumps(report,indent=2))
        return
    if args.command=='tier-sharing':
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
        from research.shortest_x86.tier_sharing import full
        if args.mode=='bench' and len(args.paths)==5:
            report=full.run(*args.paths)
        elif args.mode=='audit' and not args.paths:
            report=full.audit_prices()
        else:
            tiers.error('audit takes no paths, bench needs NEW_DIRECTORY SEED CALGARY SIGNALS INCUMBENT')
        print(json.dumps(report,indent=2))
        return
    if args.command=='hurwitz':
        from hurwitz.search import run
        print(json.dumps(run(args),indent=2))
        return
    if args.command=='weighted-joint':
        from synthesis.runner import run
        print(json.dumps(run(args),indent=2))
        return
    if args.command=="online-asym":
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
        from research.shortest_x86.online_asym.search import run
        run(*(p.resolve() for p in args.paths))
        return
    if args.command=="asymmetric":
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
        from research.shortest_x86.shannon_asym import run
        run(*(p.resolve() for p in args.paths+args.also))
        return
    if args.command=="shannon":
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
        if args.stride:
            from research.shortest_x86.shannon_stride import run
        elif args.shared:
            from research.shortest_x86.shannon_shared import run
        else:
            from research.shortest_x86.shannon_search import run
        run(*(p.resolve() for p in args.paths))
        return
    if args.command=="double-base":
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
        from research.shortest_x86.double_base import run, MENU, FREE
        run(*(p.resolve() for p in args.paths),menu=FREE if args.free else MENU,fallback=args.fallback)
        return
    if args.command=='forum-port':
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
        from research.shortest_x86.forum_port.portfolio import run
        run(*(p.resolve() for p in args.paths))
        return
    if args.command=='learning':
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
        from research.shortest_x86.learning.runner import run
        if len(args.paths)!={'audit':0,'screen':2,'bench':4,'native':4}[args.mode]:
            learning.error('audit takes no paths, screen needs NEW_DIRECTORY SIGNALS, bench/native need NEW_DIRECTORY SEED CALGARY SIGNALS')
        print(json.dumps(run(args.mode, *(p.resolve() for p in args.paths))))
        return
    if args.command=='calibration':
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
        from research.shortest_x86.recurrence.calibration import audit, experiment
        if args.mode=='audit' and not args.paths and not args.cache:
            print(json.dumps(audit.verify()))
        elif args.mode=='prescreen' and len(args.paths)==3:
            print(json.dumps(experiment.prescreen(*(p.resolve() for p in args.paths),cache=args.cache)))
        elif args.mode in ('screen','bench') and len(args.paths)==4:
            print(json.dumps(experiment.run(*(p.resolve() for p in args.paths),
                                            bench=args.mode=='bench',cache=args.cache)))
        else:
            calibration.error('audit takes no paths, prescreen needs NEW_DIRECTORY INCUMBENT SIGNALS, screen and bench also need CALGARY')
        return
    if args.command=='compact-four':
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
        from research.shortest_x86.predictive import compact, compact_audit
        paths=[p.resolve() for p in args.paths]
        if args.mode=='audit' and not paths:
            result=compact_audit.validate(compact_audit.archived())
        elif args.mode in compact_audit.MODES and len(paths)==2:
            result=compact.run(*paths,args.mode)
        elif args.mode in ('native','native-control') and len(paths)==2:
            result=compact_audit.native('trim' if args.mode=='native' else 'control',*paths)
        else:
            four.error('audit, plain/trim/control NEW_DIR PARTITION_BENCH, native/native-control NEW_BUILD CALGARY')
        print(json.dumps(result))
        return
    if args.command=='predictive-partitions':
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
        from research.shortest_x86.predictive import audit
        paths=[p.resolve() for p in args.paths]
        if args.mode=='audit' and len(paths)<=1:
            result=audit.verify(*paths)
        elif args.mode=='bench' and len(paths)==2:
            from research.shortest_x86.predictive import search
            result=search.run(*paths)
        elif args.mode=='replay' and len(paths)==3:
            from research.shortest_x86.predictive import replay
            result=replay.run(*paths)
        elif args.mode in ('native','native-rule') and len(paths)==2:
            result=audit.native(*paths,rule=args.mode=='native-rule')
        else:
            predictive.error('audit [BENCH], bench NEW_DIR CROSS4096, replay NEW_DIR BENCH CALGARY, native/native-rule BENCH CALGARY')
        print(json.dumps(result))
        return
    if args.command=='neural-groups':
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
        from research.shortest_x86.neural_groups import audit, search
        if args.mode=='audit' and not args.paths:
            result=audit.verify()
        elif args.mode in ('bench','screen') and len(args.paths)==2:
            result=search.run(*(p.resolve() for p in args.paths),audit=args.mode=='bench')
        elif args.mode=='native' and len(args.paths)==2:
            result=audit.native(*(p.resolve() for p in args.paths))
        else:
            group.error('audit takes no paths, bench/screen need NEW_DIR CROSS4096, native needs BENCH_DIR CALGARY')
        print(json.dumps(result))
        return
    if args.command=='recurrence':
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
        from research.shortest_x86.recurrence import audit, runner
        if args.mode=='audit' and not args.paths:
            print(json.dumps(audit.verify()))
        elif args.mode=='bench' and len(args.paths)==4:
            print(json.dumps(runner.run(*(p.resolve() for p in args.paths))))
        else:
            recurrence.error('audit takes no paths, bench needs NEW_DIRECTORY INCUMBENT SIGNALS CALGARY')
        return
    if args.command=='fold-loss':
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
        from research.shortest_x86.fold_loss import run
        if len(args.paths) not in (0,4):
            fold.error('supply no paths or NEW_DIRECTORY SEED CALGARY SIGNALS')
        print(json.dumps(run.rebuild(*(p.resolve() for p in args.paths)) if args.paths else run.audit()))
        return
    if args.command=='final-loss':
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
        from research.shortest_x86.final_loss import run
        if len(args.paths) not in (0,4):
            loss.error('supply no paths or NEW_DIRECTORY SEED CALGARY SIGNALS')
        print(json.dumps(run.rebuild(*(p.resolve() for p in args.paths)) if args.paths else run.audit()))
        return
    if args.command=='hidden-rates':
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
        from research.shortest_x86.neural_proof import rates as sweep
        if len(args.paths) not in (0,6):
            rates.error('supply no paths or NEW_DIRECTORY SEED CONTROL CALGARY SIGNALS LEVELS')
        print(json.dumps(sweep.run(*(p.resolve() for p in args.paths)) if args.paths else sweep.audit()))
        return
    if args.command=='neural-proof':
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
        from research.shortest_x86.neural_proof import audit, search
        if len(args.paths) not in (0,5):
            neural.error('supply no paths or NEW_DIRECTORY SEED CALGARY SIGNALS LEVELS')
        print(json.dumps(search.run(*(p.resolve() for p in args.paths)) if args.paths else audit.audit()))
        return
    if args.command=='association-subsets':
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
        from research.shortest_x86.association import portfolio
        if len(args.paths) not in (0,4) or args.limit<1:
            subsets.error('expected no paths or DIRECTORY SEED CALGARY SIGNALS and a positive limit')
        print(json.dumps(portfolio.run(*(p.resolve() for p in args.paths),limit=args.limit)
                         if args.paths else portfolio.status(),indent=2))
        return
    if args.command=='recipe-proof':
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
        from research.shortest_x86.recipe_proof import search
        if len(args.paths) not in (0,3):
            recipes.error('supply no paths or NEW_DIRECTORY PRIVATE_SEED CALGARY')
        print(json.dumps(search.run(*(p.resolve() for p in args.paths)) if args.paths else search.audit()))
        return
    if args.command=='word-product':
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
        from research.shortest_x86.word_product import search
        if len(args.paths) not in (0,4):
            product.error('supply no paths or NEW_DIRECTORY SEED CALGARY SIGNALS')
        print(json.dumps(search.build(*(p.resolve() for p in args.paths)) if args.paths else search.audit()))
        return
    if args.command=='contours':
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
        from research.shortest_x86.contours import run
        if args.mode=='audit' and not args.paths:
            print(json.dumps(run.audit_results()))
        elif args.mode=='bench' and len(args.paths)==3:
            run.bench(*(p.resolve() for p in args.paths))
        else:
            contours.error('audit takes no paths, bench needs NEW_DIRECTORY PINNED_ELF CALGARY')
        return
    if args.command in ('inheritance','orbit-filters','orbit-grid','orbits','five-experts','recall-depth','width-recall','width-tiers','word-retention','suffix','followers','vocabulary','sil','classage'):
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
        if args.command=='five-experts':
            from research.shortest_x86.five_experts import audit, runner
        elif args.command=='inheritance':
            from research.shortest_x86.inheritance import audit
            runner = audit
        elif args.command=='orbit-filters':
            from research.shortest_x86.orbits import filters as audit
            runner = audit
        elif args.command=='orbit-grid':
            from research.shortest_x86.orbits import joint as audit
            runner = audit
        elif args.command=='orbits':
            from research.shortest_x86.orbits import audit
            runner = audit
        elif args.command=='recall-depth':
            from research.shortest_x86.width_tiers import depth as audit
            runner = audit
        elif args.command=='width-recall':
            from research.shortest_x86.width_tiers import recall as audit
            runner = audit
        elif args.command=='width-tiers':
            from research.shortest_x86.width_tiers import audit, runner
        elif args.command=='word-retention':
            from research.shortest_x86.word_retention import audit, runner
        elif args.command=='vocabulary':
            from research.shortest_x86.vocabulary import audit, runner
        elif args.command=='classage':
            from research.shortest_x86.classage import audit, runner
        elif args.command=='sil':
            from research.shortest_x86.sil import audit, runner
        elif args.command=='followers':
            from research.shortest_x86.followers import audit, runner
            if args.mode=='obligations' and not args.paths:
                from research.shortest_x86.followers import obligations
                result = obligations.run()
                print(json.dumps(result))
                obligations.require_closed(result)
                return
        else:
            from research.shortest_x86.suffix import audit, runner
        if args.mode=='audit' and not args.paths:
            print(json.dumps(dict(winner=audit.verify(),cpu=runner.ledger())))
        elif args.mode!='audit' and len(args.paths)==4:
            print(json.dumps(runner.run(*(p.resolve() for p in args.paths),mode=args.mode)))
        else:
            parser.error('audit takes no paths, other modes need NEW_DIRECTORY SEED CALGARY SIGNALS')
        return
    if args.command=='guild':
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
        from research.shortest_x86.guild import search, feedback, check
        from research.shortest_x86.champions.native import verify_pinned
        if args.mode=='audit' and not args.paths:
            print(json.dumps(check.verify()))
            return
        if args.mode=='audit' or len(args.paths)!=4:
            guild.error('audit takes no paths, otherwise supply NEW_DIRECTORY SEED CALGARY SIGNALS')
        args4=[p.resolve() for p in args.paths]
        w,_,cal,_=args4
        search.run(*args4)
        winner=feedback.extend(*args4)
        rows,_=check.validate(*(json.loads((w/name).read_text()) for name in ('report.json','feedback.json')))
        (w/'Minimum.lean').write_text(check.certificate(rows))
        if args.mode=='native':
            pinned=check.verify()['winner']
            search.r.check(winner['sha']==pinned['sha'])
            verify_pinned(w/'winner.run',cal,w/'native.json',pinned['total'],pinned['sha'])
        print(json.dumps(winner))
        return
    if args.command=='tempering':
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
        from research.shortest_x86.tempering import audit, bench, replay
        paths=[p.resolve() for p in args.paths]
        if args.mode=='audit' and not paths:
            print(json.dumps(audit.verify()))
        elif args.mode=='bench' and len(paths)==4:
            print(json.dumps(bench.run(*paths)))
        elif args.mode in ('build','native') and len(paths)==3:
            replay.rebuild(*paths, execute=args.mode=='native')
        else:
            tempering.error('audit takes no paths, build/native need NEW_DIRECTORY SEED CALGARY, bench also needs CACHE')
        return
    if args.command=='row-layout':
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
        from research.shortest_x86.rowbank.compact import main as layout_main
        return layout_main(args)
    if args.command == 'causal-experts':
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
        from research.shortest_x86.sharing import experts as ex
        if args.mode == 'bench':
            inputs = (args.directory, args.corpus, args.control, args.cache)
            if not all(inputs):
                experts.error('provide NEW_DIRECTORY CALGARY CONTROL CACHE')
            ex.bench(*(p.resolve() for p in inputs))
        elif args.mode in ('native', 'cached'):
            if not args.directory or not args.corpus:
                experts.error('provide DIRECTORY CALGARY')
            ex.replay(args.directory, args.corpus, args.mode == 'native')
        else:
            report = json.loads((ex.HERE / 'experts.json').read_text())
            ex.check(ex.certificate(report) == (ex.HERE / 'ExpertLedger.lean').read_text())
            print(ex.audit(report))
        return
    if args.command=='weighted-masks':
        from synth.search import benchmark
        benchmark(args.control,args.output,args.replay)
        return
    if args.command=='conditional':
        from conditional import optimizer
        if args.calgary and not args.directory:
            parser.error('native replay needs a build directory or winning ELF')
        print(json.dumps(optimizer.run(args.directory,args.calgary) if args.directory
                         else optimizer.check(),indent=2))
        return
    if args.command=='joint-hidden':
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
        from shortest_x86.positional.joint import bench as joint_search
        return joint_search(*(getattr(args,k).resolve() for k in ('directory','seed','cache','calgary')))
    if args.command in ('shared-corrections','derivative-mixer','rowbank'):
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
        if args.command=='rowbank':
            from research.shortest_x86.rowbank import search as run, verify
            sharing=rowbank
        elif args.command=='derivative-mixer':
            from research.shortest_x86.derivative import search as run, verify
            sharing=derivative
        else:
            from research.shortest_x86.sharing import run, verify
        if args.mode in ('joint','joint-audit'):
            from research.shortest_x86.sharing import joint
            if args.mode=='joint-audit':
                return print(joint.published())
            if not all([args.directory,args.corpus,args.control,args.cache]):
                sharing.error('provide DIRECTORY CALGARY CONTROL CACHE')
            return print(joint.bench(*(p.resolve() for p in
                         [args.directory,args.cache,args.control,args.corpus])))
        if args.mode=='audit':
            data=json.loads((run.HERE/'report.json').read_text())
            run.check(verify.certificate(data)==(run.HERE/'Ledger.lean').read_text())
            print(verify.audit(data)[0])
            return
        if not args.directory or not args.corpus:
            sharing.error('provide DIRECTORY CALGARY')
        if args.mode=='bench':
            if not args.cache or not args.control:
                sharing.error('provide NEW_DIRECTORY CALGARY CONTROL CACHE')
            return run.benchmark(args.directory.resolve(),args.cache.resolve(),
                                 args.control.resolve(),args.corpus.resolve())
        return verify.verify(args.directory.resolve(),args.corpus.resolve(),args.mode=='native')
    if args.command=="positional":
        from positional.bench import bench as positional_bench
        return positional_bench(args.control,args.cache,args.directory)
    if args.command=='context-rank':
        from context_rank.search import benchmark
        return benchmark(args.control,args.calgary,args.directory)
    if args.command=='shtuka':
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parent/'classes'))
        import shtuka
        if (args.audit and args.inputs) or (not args.audit and not args.directory):
            state.error('expected --audit or INPUTS NEW_DIRECTORY')
        print(shtuka.run(args))
        return
    if args.command=='gain':
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parent/'classes'))
        import gain_search
        if not args.audit and not args.directory:
            gain.error('expected --audit or CACHE CALGARY IMAGE DIRECTORY')
        print(json.dumps(gain_search.run(args),indent=2))
        return
    if args.command=='branches':
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parent/'classes'))
        import branch_search
        if (args.audit and args.inputs) or (not args.audit and not args.directory):
            branches.error('expected --audit or INPUTS CALGARY NEW_DIRECTORY')
        print(json.dumps(branch_search.run(args)))
        return
    if args.command=='intermediate':
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parent/'classes'))
        if args.compare and (args.audit or not args.prune):
            ir.error('--compare requires --prune and live inputs')
        if args.prune:
            import pruning as intermediate
        else:
            import intermediate
        ledger='pruning_results.json' if args.prune else 'intermediate_results.json'
        if args.audit:
            if args.inputs:ir.error('--audit takes no positional arguments')
            report=json.loads((intermediate.HERE/ledger).read_text())
        else:
            if not args.directory:ir.error('expected INPUTS CALGARY NEW_DIRECTORY')
            args.directory.mkdir()
            report=intermediate.benchmark(args.inputs,args.calgary,args.directory/'winner.run')
            (args.directory/'ledger.json').write_text(json.dumps(report,indent=2))
        if args.compare:
            import subprocess
            subprocess.run([sys.executable,intermediate.HERE/'pruning.py',args.inputs,
                            args.calgary,args.directory],check=True)
            full=json.loads((args.directory/'full.json').read_text())
            print(json.dumps(intermediate.audit(report,full)))
        else:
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
    if args.command=='factor99':
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
        from research.shortest_x86.sharing import factor as engine
        if len(args.paths) not in (0,3):
            factor.error('supply CONTROL CALGARY NEW_DIRECTORY or no arguments')
        print(json.dumps(engine.benchmark(*args.paths) if args.paths else engine.published()))
        return
    if args.command=='sharing':
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parent/'architecture'))
        import sharing as engine
        if len(args.paths) not in (0,4):
            plan_share.error('supply CONTROL CALGARY CACHE NEW_DIRECTORY or no arguments')
        print(json.dumps(engine.benchmark(*args.paths) if args.paths else engine.audit()))
        return
    if args.command=='architecture':
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parent/'architecture'))
        from audit import check_published
        from runner import benchmark
        if len(args.paths) not in (0,4):
            architecture.error('supply CONTROL CALGARY CACHE NEW_DIRECTORY or no arguments')
        if args.seven:
            import seven
            print(json.dumps(seven.benchmark(*args.paths) if args.paths else seven.published(),indent=2))
            return
        print(json.dumps(benchmark(args.paths[3],*args.paths[:3]) if args.paths
                         else check_published(),indent=2))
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
