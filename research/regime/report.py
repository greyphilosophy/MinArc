"""Regenerate tracked measurements from experiment logs and packets."""

from pathlib import Path
import json, hashlib, sys


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def collect(root):
    d = root / "independent"
    lines = (d / "compare.log").read_text().splitlines()
    loader = json.loads((root / "compact.json").read_text())
    if digest(root / "best.run") != loader["sha"]:
        raise ValueError("wrong executable")
    report = dict(
        loader=loader,
        base=json.loads((root / "combo/result.json").read_text()),
        width=min(
            (root / "width.log").read_text().splitlines(),
            key=lambda l: int(l.split()[0]),
        ),
        width_cpu=float((root / "width.log").read_text().splitlines()[-1].split()[4]),
        policy=(d / "policy").read_text().split(),
        train_cpu=float((d / "cost").read_text().split()[1]),
        comparison_cpu=float((d / "compare.cost").read_text().split()[1]),
        training=(d / "training").read_text().splitlines(),
        transfer=(root / "arms.log").read_text().splitlines(),
    )
    if (root / "main").read_bytes() != (root / "arm0").read_bytes():
        raise ValueError("mixer control")
    for i, name in enumerate(["Calgary", "Canterbury"]):
        blob = d / (name + ".bin")
        data = root / "raw" if not i else root.parent / "bench" / name
        row = dict(
            sha=digest(data),
            length=data.stat().st_size,
            packet=digest(blob),
            size=blob.stat().st_size,
        )
        for line in lines[4 * i + 1 : 4 * i + 4]:
            kind, body, meta, alerts, total, _ = line.split()
            row[kind] = dict(
                body=int(body),
                header=int(meta) + 4,
                alerts=int(alerts),
                total=int(total) + 4,
            )
        report[name] = row
    return report


if __name__ == "__main__":
    print(json.dumps(collect(Path(sys.argv[1]).resolve()), indent=2))
