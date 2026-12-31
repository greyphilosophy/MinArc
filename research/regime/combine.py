from pathlib import Path
import sys
from unittest.mock import patch
from link_width import build

if __name__ == "__main__":
    checkpoint, base, work, parent = map(lambda x: Path(x).resolve(), sys.argv[1:])
    sys.path.insert(0, str(checkpoint))
    import fork_search

    parent.mkdir()
    (parent / "forecast").symlink_to(work / "forecast")
    # Supply the new width reader once, then reuse the obj2 transform.
    with patch.object(fork_search, "reader", lambda s, *args: s):
        build(base, parent, work, "mapstream", lambda code: fork_search.inject(code, 3))
