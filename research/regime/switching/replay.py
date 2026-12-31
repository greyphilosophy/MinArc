import subprocess, sys, json
from pathlib import Path

sys.path.insert(0, str(Path("../../old").resolve()))
import stream_attack as st

path = Path("run3").resolve()
assert (path / "forecast").stat().st_size == 72089984
start = st.r.clock()
s = (path / "reader/decoder.cpp").read_text()
main = Path("main-3").read_bytes()
wrap = (path / "reader/payload").read_bytes()[-18275 - 4573 : -18275]
inner = st.decoder(path / "test", Path("/tmp/risk/b0"), main, wrap, True, lambda _: s)
raw = subprocess.check_output(["./image"], cwd=path / "test")
assert raw == Path("../raw").read_bytes()
report = dict(
    output=st.r.digest(raw),
    length=len(raw),
    trace=st.r.digest((path / "forecast").read_bytes()),
    replay=st.r.elapsed(start),
)
(path / "replay.json").write_text(json.dumps(report))
print(report)
