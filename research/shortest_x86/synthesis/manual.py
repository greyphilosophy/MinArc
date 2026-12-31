"""Replay only the pinned private ELF without repeating the search."""
import argparse
from pathlib import Path

from .runner import native


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('image', 'corpus', 'receipt'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    manifest = Path(__file__).resolve().parents[2] / 'calgary.sha256'
    raw = b''.join((args.corpus / line.split()[1]).read_bytes()
                   for line in manifest.read_text().splitlines())
    native(args.image.read_bytes(), raw, args.receipt)


if __name__ == '__main__':
    main()
