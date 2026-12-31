from pathlib import Path
import sys, json

sys.path.insert(0, str(Path("../../old").resolve()))
import stream_attack as st

start = st.r.clock()
work = Path.cwd()
s = Path("../combo/reader/decoder.cpp").read_text()
s = st.r.once(s, '#include "adaptive_expert.h"', Path("three.h").read_text())
main = Path("mapstream").read_bytes()
s = st.r.once(s, "packet+539338", "packet+" + str(42581 + len(main)))
wrap = Path("../combo/reader/payload").read_bytes()[-18275 - 4573 : -18275]
assert len(wrap) == 4573
inner = st.decoder(
    work / "rate_reader", Path("/tmp/risk/b0"), main, wrap, False, lambda _: s
)
report = st.package(work / "rate_pack", inner, main, wrap)
report["build"] = st.r.elapsed(start)
Path("linked.json").write_text(json.dumps(report))
