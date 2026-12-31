"""Compare the nine checked-in independent predictor ledgers for Calgary."""
import argparse
import json
from pathlib import Path

import compact_check
import grammar_check
import graph_check
import invent_check
import object_check
import prediction_check
import residual_check
import sequence_check
from optimality import check_claim
from search import HERE, calgary, digest


def inherited(report):
    parent = json.loads((HERE/'invent.json').read_text())
    if ([row['plan'] for row in report['rows']] !=
            ['parent','cold','warm','cold_neighbor','warm_neighbor'] or
            report['rows'][0]['sha'] != parent['winner']):
        raise ValueError('incorrect inheritance or coverage')


def summarize(data):
    target = digest(data)
    audits = dict(prediction=prediction_check.check, discovery=graph_check.check,
                  object=object_check.check, sequence=sequence_check.check,
                  grammar=grammar_check.check, compact=compact_check.check,
                  inherit=inherited, residual=residual_check.check, invent=lambda r: invent_check.audit(data,r))
    claims = {}
    for name, audit in audits.items():
        report = json.loads((HERE/(name+'.json')).read_text())
        if report['target'] != target:
            raise ValueError('incompatible target')
        audit(report)
        claims[name] = check_claim(report)
    best = min(claims, key=lambda name: claims[name]['upper_bound_bytes'])
    return dict(incumbent_ledger=best, ledgers=claims)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('calgary', type=Path)
    args = parser.parse_args()
    print(json.dumps(summarize(calgary(args.calgary)), indent=2))
