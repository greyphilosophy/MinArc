"""Regenerate the compact forecast from a curvature work directory."""

from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "curvature"))
from measure import forecast, digest

if __name__ == "__main__":
    trace = Path("joint/trace")
    raw = Path("joint/raw15")
    if not all(
        Path(p).is_file() for p in ("joint/expert.h", "cache/signals", "cache/levels")
    ):
        raise ValueError("Run in the completed curvature screen directory")
    if trace.exists() or raw.exists():
        raise FileExistsError("Use a clean curvature checkpoint")
    forecast("joint")
    signals = np.memmap(raw, dtype="u1", mode="r", shape=(18022496, 8))
    signals[:, [4, 5, 7, 6]].tofile(trace)
    if (
        digest(trace)
        != "dbffca3eb80be72e0670a22bf9fa3cb844f4c0a0dd1e7756440de382120e10ae"
    ):
        raise ValueError("Forecast mismatch")
