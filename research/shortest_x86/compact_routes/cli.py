"""Reproduce the private compact policy search or check the published certificate."""
import argparse
import json
from pathlib import Path
from .proof import snapshot, audit


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest='action',required=True)
    commands.add_parser('audit')
    bench=commands.add_parser('bench')
    bench.add_argument('--all-ties',action='store_true',help='replay every surviving table')
    for key in ('folder','seed','upper','routed','calgary','control'):
        bench.add_argument(key,type=lambda p:Path(p).resolve())
    args=parser.parse_args()
    if args.action=='audit':
        report=audit(snapshot())
    else:
        from .bench import run
        report=run(args.folder,args.seed,args.upper,args.routed,args.calgary,args.control,all_ties=args.all_ties)
    print(json.dumps(report,indent=2))
