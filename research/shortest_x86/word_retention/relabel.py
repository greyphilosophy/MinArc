"""Compare equivalent indices after a full length-class trace."""
from pathlib import Path
import sys

from ..vocabulary.relink import reprice
from .models import RELABEL, generate


def run(w,source):
    w.mkdir()
    for name in RELABEL:
        reprice(w/name,source,name,'length',generate)


if __name__=='__main__':
    run(*(Path(s).resolve() for s in sys.argv[1:]))
