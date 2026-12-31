"""Price packing two published ELFs as data. Never execute either file."""
import json
from pathlib import Path
import tempfile

from boot import HERE, build, compress, d, host, r


def price(archive_bytes, start, path):
    rival = next(v for v in json.loads((HERE/'rivals.json').read_text())
                 if v['archive'] == archive_bytes)
    t = r.clock()
    inner = path.read_bytes()
    if r.digest(inner) != rival['elf_sha256']:
        raise ValueError('wrong reference digest')
    with tempfile.TemporaryDirectory() as folder:
        w = Path(folder)
        host(w, start)
        packed = compress(w, inner[:start], d.seed_masks())
        # Only the CHECK reader is run. The normal link gives its storage price.
        blob = build(w, inner, packed, len(inner)-start, normalize=False)
        return dict(archive=archive_bytes, original=len(inner), prefix=start,
                    packed=len(packed), bootstrap=len(blob)-len(packed)-len(inner)+start,
                    size=len(blob), timing=r.elapsed(t))


if __name__ == '__main__':
    import sys
    print(json.dumps([price(567847, 23000, Path(sys.argv[1])),
                      price(548447, 35776, Path(sys.argv[2]))], indent=2))
