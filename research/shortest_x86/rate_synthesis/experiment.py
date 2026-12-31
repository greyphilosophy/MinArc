"""Ordered batches shared by the optimizer and the archived record checks."""
from fit import generate
from palette import candidates
from synth import batch


def groups():
    return (
        ("control", [{"name": "base"}], 1),
        ("learned", generate(), 3),
        ("shared", list(candidates()), 2),
    )


def records(load, directory):
    rows = []
    for name, plans, _ in groups():
        group = load(directory / (name + ".json"))["rows"]
        if [row["plan"] for row in group] != plans:
            raise ValueError(f"{name} plans differ from the recorded batch")
        rows.extend(group)
    if len(rows) != 11:
        raise ValueError("expected eleven Calgary builds")
    return rows


def run(cache, corpus):
    for name, plans, workers in groups():
        batch(name, plans, workers, cache=cache, corpus=corpus)


if __name__ == "__main__":
    import argparse
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("corpus", type=Path)
    args = parser.parse_args()
    run(args.cache, args.corpus)
