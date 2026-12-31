"""Replay the expert on cached channels; check scale invariance at each update."""

from pathlib import Path

base = Path("base.cpp").read_text()
s = base[base.index("// Residual logistic mixer") : base.index("struct ExpertView:")]
s = s.replace(
    "for(int j=0;j<LAYERS;j++){\n            float step=e;",
    """for(int scale=-2;scale<=2;++scale)
            for(float r : {.53125f,1.46875f})
                for(float c : {.5625f,1.4375f})
                    if ((e*r)*c != (e*ldexpf(r,scale))*ldexpf(c,-scale)) abort();
        for(int j=0;j<LAYERS;j++){
            float step=e;""",
)
assert "ldexpf" in s
Path("model.h").write_text(s)
