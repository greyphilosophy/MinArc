"""Independent trace-assisted verification from pinned hidden-projection inputs."""
import json
import sys
import tempfile
from pathlib import Path

from ..precision.search import image, run
from .bench import clock, elapsed
from .search import check, sha256


def verify(program, sources, cache, calgary):
    t = clock()
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'classes'))
    from transform_classes import handoff, digest
    from verify_native import corpus
    blob = program.read_bytes()
    check(digest(blob) == '6276048f2113d68554a544f7d98c96d5dbeac514644613365d21c3c12b74896f')
    inner = handoff(blob)
    with tempfile.TemporaryDirectory() as td:
        w = Path(td)
        here = Path(__file__).resolve().parent
        for line in (here / 'sources.sha256').read_text().splitlines():
            expected, name = line.split()
            data = (sources / name).read_bytes()
            check(digest(data) == expected)
            (w / name).write_bytes(data)
        src = (w / 'reader').read_text()
        packet = (w / 'packet').read_bytes()
        check(image(w, src, packet) == inner)
        run(w, 'g++', '-O3', '-ffp-contract=off', '-I', w,
            '-I', here, w / 'scan.cpp', '-o', 'scan')
        run(w, './scan', cache / 'signals', cache / 'levels')
        trace = digest((w / 'forecast').read_bytes())
        check(trace == '5691f24a82653a94aed08f32110d08b763e798400e24ebabadfe36e44d82a18d')
        image(w, src, packet, True)
        result = dict(inner=digest(inner), trace=trace, build=elapsed(t))
        start = clock()
        output = run(w, './image')
        check(output == corpus(calgary))
        result.update(output=sha256(output).hexdigest(), size=len(output),
                      decode=elapsed(start), total=elapsed(t))
        return result


if __name__ == '__main__':
    print(json.dumps(verify(*(Path(x).resolve() for x in sys.argv[1:])), indent=2))
