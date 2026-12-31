"""Compare learning route weights, conditional member frequencies, or both."""
from pathlib import Path
import sys
from overlap import LEARNED, main


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]), modes=LEARNED)
