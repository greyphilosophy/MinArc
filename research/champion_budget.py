"""Audit local replay outputs without executing submitted scripts."""
import argparse
import hashlib
import json
from pathlib import Path

from calgary_outcomes import table
from optimization.insufficiency import files
from research.calgary_witness import CHAMP, ROOT


def require(ok, what):
    if not ok:
        raise ValueError(what)


def checked(path, digest, size):
    data = path.read_bytes()
    require(len(data) == size and hashlib.sha256(data).hexdigest() == digest, path)
    return data


def audit(champion, extracted, trace, expansion, restored, five):
    evidence = ROOT / 'evidence'
    exp = json.loads((evidence/'expansion.json').read_text())
    splice = json.loads((evidence/'splice-replay.json').read_text())
    package = exp['packages']['trial']
    checked(champion, CHAMP, 511909)
    raw = checked(extracted/'d', splice['raw_sha256'], 498866)
    source = checked(extracted/'c.C',
                     '20b557d8a1eef86a91e8e65514e0e31d378f12b4910299f9de429cc1311588d9', 42370)
    script = checked(extracted/'r',
                     'a2cf21ca79cbd3771cacae38f7aac7034d8ea65455160a0a32de6c8af1cd55cc', 197)
    require(raw[:4].hex() == '69eaa6dd', 'initial word')
    require(hashlib.sha256(trace.read_bytes()).hexdigest() ==
            splice['probability_trace_sha256'], 'wrong predictor trace')
    decisions = sum(int(row.split(b',')[0]) < 8192 for row in trace.read_bytes().splitlines())
    require(decisions == 65440, 'wrong count')
    trial = expansion/'trial-package'
    checked(trial/'general.zpaq', package['package_sha256'], 647754)
    archive = checked(trial/'check'/'d', package['archive_sha256'], 618003)
    checked(five/'minarc.zpaq',
            '9ede5487565fb882f054956d47e43f212ebddc96477f9ee70153f0453bb8e925', 630769)
    entries = files(trial/'check')
    require(files(five/'check') == entries, 'F42 replay')
    stream = (expansion/'trial').read_bytes()
    directory = table(entries)
    require(len(directory) == 143 and directory + stream == archive, 'directory')
    output = checked(restored, exp['sha256'], 3141622)
    require(output == b''.join(data for _, data in entries), 'wrong reconstruction')
    prices = []
    for name, row in exp['candidates'].items():
        member = checked(expansion/name, row['sha256'], row['member'])
        require(len(member) == row['program'] + min(row['wrapped']), name)
        prices.extend(row['native'] + row['wrapped'])
    require(len(prices) == 36 and min(prices) == 617672, 'candidate prices')
    require(stream[88:] == (expansion/'N2').read_bytes(), 'selected member')
    return dict(champion_sha256=CHAMP, champion_bytes=511909,
                unpacked_bytes=dict(d=len(raw), reader=len(source), script=len(script)),
                net_pack_saving=len(raw)+len(source)+len(script)-511909,
                literal_prefix_budget=511909-1-len(raw),
                trace_sha256=splice['probability_trace_sha256'],
                prefix_decisions=decisions, serial_floor=len(raw)+1+decisions,
                general_36_prices=prices, general_segment_min=min(prices),
                general_bytes=dict(directory=len(directory), framing=88, program=100,
                                   segment=617672, package_net=647754-len(archive)),
                general_package=647754, f42_package=630769,
                restored_files=len(entries), restored_bytes=len(output),
                restored_sha256=exp['sha256'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('champion', 'extracted', 'trace', 'expansion', 'restored', 'five'):
        parser.add_argument(key, type=Path)
    print(json.dumps(audit(**vars(parser.parse_args())), indent=2))
