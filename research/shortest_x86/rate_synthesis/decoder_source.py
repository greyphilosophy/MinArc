"""Reproduce the pinned Calgary decoder variants from the control source."""
from pathlib import Path

from link import for_stream, replace_one

CONTROL = Path(__file__).resolve().parent / "newer" / "decoder.cpp"


def probe():
    # This older checkpoint uses a different probability scale and layer count.
    source = replace_one(CONTROL.read_text(), "#define LAYERS 16", "#define LAYERS 18")
    source = replace_one(source, "mid=q+((unsigned long long)(z-q)*b>>16);",
                         "mid=q+b*(z-q>>13)+(b*(z-q&0x1fff)>>13);")
    return for_stream(source, 497190)
