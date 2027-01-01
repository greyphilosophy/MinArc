"""Recurrent capacity search and measured x86 minimum."""
import argparse
import json
from pathlib import Path
from .audit import audit, snapshot
from .bench import run
from .screen import screen, fit, refinement


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action",required=True)
    commands.add_parser("audit")
    commands.add_parser("preflight").add_argument("input",type=Path)
    for action,keys in [("bench",("folder","seed","corpus","signals")),
                        ("screen",("folder","signals"))]:
        p = commands.add_parser(action)
        if action == "bench":
            p.add_argument("--preflight",action="store_true")
        for key in keys:
            p.add_argument(key,type=lambda x:Path(x).resolve())
    args = parser.parse_args()
    if args.action=="preflight":
        from .preflight import report as inspect
        report = inspect(args.input)
    elif args.action=="audit":
        report = audit(snapshot())
    elif args.action=="screen":
        rows = screen(args.folder,args.signals)
        report = dict(rows=rows,fit=fit([x['loss'] for x in rows]),extra=refinement(args.folder,args.signals,rows))
    else:
        report = run(args.folder,args.seed,args.corpus,args.signals,preflight=args.preflight)
    print(json.dumps(report,indent=2))
