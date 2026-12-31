from pathlib import Path
from ..suffix.bench import run
from .models import render


def build(root,seed,cal,signals,k):
    run(root/str(k),seed,cal,signals,[str(k)],render)


if __name__ == '__main__':
    import sys
    build(*map(lambda p:Path(p).resolve(),sys.argv[1:5]),int(sys.argv[5]))
