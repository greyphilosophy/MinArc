"""Public, opt-in x86 semantic search entry point, independent of archive formats."""
from pathlib import Path
import subprocess
import sys

if __name__=='__main__':
    root=Path(__file__).resolve().parents[1]/'research'/'shortest_x86'
    args=sys.argv[1:]
    if args[:1] == ['optimality']:
        sys.exit(subprocess.call([sys.executable, '-m',
                                  'research.shortest_x86.optimality.run', *args[1:]]))
    if args[:1] == ['weight-reuse']:
        sys.exit(subprocess.call([sys.executable, '-m',
                                  'research.shortest_x86.inheritance.reuse', *args[1:]]))
    if args and args[0]=='selective':
        sys.exit(subprocess.call([sys.executable, '-m',
                                  'research.shortest_x86.inheritance.selective', *args[1:]]))
    if args[:1] == ['evidence-mixer']:
        sys.exit(subprocess.call([sys.executable, '-m', 'research.shortest_x86.evidence.run', *args[1:]]))
    if args[:1] == ['regional-mixer']:
        sys.exit(subprocess.call([sys.executable, '-m', 'research.shortest_x86.regional.run', *args[1:]]))
    if args[:1] == ['apm-fisher']:
        sys.exit(subprocess.call([sys.executable, '-m', 'research.shortest_x86.fisher.run', *args[1:]]))
    if args and args[0]=='transitions':
        sys.exit(subprocess.call([sys.executable, '-m',
                                  'research.shortest_x86.inheritance.transitions', *args[1:]]))
    if args[:1] == ['champion-logloss']:
        sys.exit(subprocess.call([sys.executable, '-m',
                                  'research.shortest_x86.spectral.champion', *args[1:]]))
    if args[:1] == ['spectral-persistence']:
        sys.exit(subprocess.call([sys.executable, '-m',
                                  'research.shortest_x86.spectral.persistence', *args[1:]]))
    if args[:1] == ['spectral-logloss']:
        sys.exit(subprocess.call([sys.executable, '-m',
                                  'research.shortest_x86.spectral.logloss', *args[1:]]))
    if args[:1] == ['spectral-amplitude']:
        module = 'amplitude_audit' if len(args) == 1 else 'amplitude'
        sys.exit(subprocess.call([sys.executable, '-m',
                                  'research.shortest_x86.spectral.' + module, *args[1:]]))
    if args[:1] == ['spectral-local']:
        module = 'local_audit' if len(args) == 1 else 'local'
        sys.exit(subprocess.call([sys.executable, '-m',
                                  'research.shortest_x86.spectral.' + module, *args[1:]]))
    if args[:1] == ['spectral-hidden']:
        module = 'hidden_audit' if len(args) == 1 else 'hidden'
        sys.exit(subprocess.call([sys.executable, '-m',
                                  'research.shortest_x86.spectral.' + module, *args[1:]]))
    if args[:1] == ['spectral']:
        module = 'audit' if len(args) == 1 else 'bench'
        sys.exit(subprocess.call([sys.executable, '-m',
                                  'research.shortest_x86.spectral.' + module, *args[1:]]))
    if args and args[0]=='calgary-split':
        module = 'bench' if args[1:2] == ['bench'] else 'audit'
        extra = args[2:] if module == 'bench' else args[1:]
        sys.exit(subprocess.call([sys.executable, '-m', 'research.shortest_x86.split.'+module, *extra]))
    if args and args[0] in ('-h','--help'):
        print('Rank Calgary file gaps or benchmark isolated readers: calgary-split [bench ROOT WORK CAL STEPS...]', flush=True)
    if args and args[0]=='hurwitz-neural':
        sys.exit(subprocess.call([sys.executable,'-m','research.shortest_x86.hurwitz.neural',*args[1:]]))
    if args and args[0]=='mixed-runs':
        sys.exit(subprocess.call([sys.executable,'-m','research.shortest_x86.mixed_runs.experiment',*args[1:]]))
    if args and args[0]=='neural-benford':
        sys.exit(subprocess.call([sys.executable,'-m','research.shortest_x86.output_search.benford_neural',*args[1:]]))
    if args and args[0]=='neural-routes':
        sys.exit(subprocess.call([sys.executable,'-m','research.shortest_x86.neural_routes.search',*args[1:]]))
    if args and args[0]=='primitive':
        sys.exit(subprocess.call([sys.executable,'-m','research.shortest_x86.applicability.primitive',*args[1:]]))
    if args and args[0]=='derived':
        sys.exit(subprocess.call([sys.executable,'-m','research.shortest_x86.applicability.derived',*args[1:]]))
    if args and args[0] in ('-h', '--help'):
        print('Compact Hurwitz neural search: hurwitz-neural OUT BENCH', flush=True)
        print('Vocabulary admission and eviction: admission {audit,bench,native}', flush=True)
    if args and args[0]=='admission':
        from research.shortest_x86.admission.cli import main
        main(args[1:])
        raise SystemExit(0)
    if args and args[0]=='successors':
        from research.shortest_x86.successors.cli import main
        main(args[1:])
        raise SystemExit(0)
    if args and args[0]=='quant-envelope':
        sys.exit(subprocess.call([sys.executable, '-m', 'research.shortest_x86.quant.envelope', *args[1:]]))
    if args and args[0]=='quant':
        sys.exit(subprocess.call([sys.executable, '-m', 'research.shortest_x86.quant.search', *args[1:]]))
    if args and args[0]=="universe-mass":
        from research.shortest_x86.recipe_proof.mass import main
        raise SystemExit(main(args[1:]))
    if args and args[0]=='generate-predictor':
        from research.shortest_x86.generator.search import main
        raise SystemExit(main(args[1:]))
    if args and args[0]=='futures':
        from research.shortest_x86.futures.profile import main
        raise SystemExit(main(args[1:]))
    tools={
        'output-overlap': 'output_search/overlap.py',
        'output-learned': 'output_search/learned.py',
        'output-levin': 'output_search/levin.py',
        'output-benford': 'output_search/benford.py',
        'benford-ranks': 'output_search/benford_ranks.py',
        'output-forum': 'output_search/forum.py',
        'output-schema': 'output_search/schema_search.py',
        'output-distant': 'output_search/distant.py',
        'output-inherit': 'output_search/inherit.py',
        'output-bounds': 'output_search/bounds_report.py',
        'output-range-floor': 'output_search/range_floor.py',
        'output-invent': 'output_search/invent.py',
        'output-residual': 'output_search/residual_search.py',
        'output-predict': 'output_search/predict.py',
        'output-rate': 'output_search/rate.py',
        'output-discover': 'output_search/discover.py',
        'output-object': 'output_search/object_search.py',
        'output-sequence': 'output_search/sequence_search.py',
        'output-grammar': 'output_search/grammar_search.py',
        'output-compact-grammar': 'output_search/compact_search.py',
        'output-mutate': 'output_search/mutate.py',
        'output-search': 'output_search/search.py',
        'proof-search': 'proof_search.py',
        'raw':'general_x86.py','fallthrough':'fallthrough.py','elf-frontier':'elf_frontier.py'}
    discover=('prepare-discovery','discover','audit-discovery','replay-discovery','bound-calgary','bound-file')
    if args and args[0]=='applicability':
        from research.shortest_x86.applicability.bench import main
        sys.argv.pop(1)
        main()
        raise SystemExit(0)
    if args and args[0]=='online-asym' and args[1:]==['audit']:
        from research.shortest_x86.online_asym.audit import audit
        audit()
        raise SystemExit(0)
    if args and args[0] in ('-h','--help'):
        print('Online correction search with online-asym {audit | WORK CONTROL FORECAST SIGNALS}',flush=True)
    if args and args[0] in ('inheritance','recurrence','calibration','guild','forum-port','shtuka','online-asym'):
        driver=root/'frontier_cli.py'
    elif args and args[0] in tools:
        driver=root/tools[args.pop(0)]
    elif args and args[0] in discover:
        driver=root/'discovery_engine.py'
    else:
        driver=root/'unified.py'
        if args and args[0] in ('-h','--help'):
            print('Additional search commands:',', '.join([*tools,*discover,'primitive','derived','applicability','recurrence','calibration','quant','neural-routes','universe-mass','guild','successors','forum-port','shtuka','futures','generate-predictor']),flush=True)
    raise SystemExit(subprocess.call([sys.executable,driver,*args]))
