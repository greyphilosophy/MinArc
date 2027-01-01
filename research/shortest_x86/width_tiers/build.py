import sys
from pathlib import Path
from ..suffix import bench
from .model import generate

if __name__ == '__main__':
    bench.run(*(Path(p).resolve() for p in sys.argv[1:5]), [sys.argv[5]], generate)
