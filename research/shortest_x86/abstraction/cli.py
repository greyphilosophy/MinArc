"""Audit the pinned certificate or rebuild privately from full Calgary inputs."""
import argparse
import json
from pathlib import Path
from .proof import HERE, audit


def snapshot():
    return [json.loads((HERE/p).read_text()) for p in
            ("ledger.json","../recipe_proof/native.json","prices/results.json","attempt.json","retry.json","last.json")]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action",required=True)
    commands.add_parser("audit")
    bench = commands.add_parser("bench")
    for name in ("folder","seed","trace","winner","corpus"):
        bench.add_argument(name,type=Path)
    args = parser.parse_args()
    if args.action=="audit":
        result = audit(*snapshot())
    else:
        from .bench import run
        result = run(*(getattr(args,k).resolve() for k in
                       ("folder","seed","trace","winner","corpus")))
    print(json.dumps(result,indent=2))
