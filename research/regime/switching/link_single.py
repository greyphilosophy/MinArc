from pathlib import Path
import sys, json

sys.path.insert(0, str(Path("../../old").resolve()))
import stream_attack as st

i = int(sys.argv[1])
if i not in range(3, 9):
    raise ValueError("expected action 3 through 8")
path = Path("run" + str(i)).resolve()
path.mkdir()
start = st.r.clock()
s = Path("../combo/reader/decoder.cpp").read_text()
header = Path("../adaptive_expert.h").read_text()
rule = [
    "",
    "",
    "",
    "if(fnu>=10)e*=2.f;",
    "if(fnu>=10)e*=.5f;",
    "if(fnu<10)e*=.5f;",
    "if(fnu<10)e*=2.f;",
    "e*=1.25f;",
    "e*=.75f;",
][i]
header = st.r.once(
    header, "// Reuse the error history", rule + "\n// Reuse the error history"
)
s = st.r.once(s, '#include "adaptive_expert.h"', header)
main = Path("main-" + str(i)).read_bytes()
s = st.r.once(s, "packet+539338", "packet+" + str(42581 + len(main)))
wrap = Path("../combo/reader/payload").read_bytes()[-18275 - 4573 : -18275]
assert len(wrap) == 4573
inner = st.decoder(
    path / "reader", Path("/tmp/risk/b0"), main, wrap, False, lambda _: s
)
report = st.package(path / "pack", inner, main, wrap)
report["build"] = st.r.elapsed(start)
(path / "linked.json").write_text(json.dumps(report))
