"""Run Epstein's actual seismic filter bank with counterfactual weight masks."""
import hashlib
import subprocess
import sys
import tempfile
from pathlib import Path
from time import monotonic
from resource import getrusage, RUSAGE_CHILDREN

HERE = Path(__file__).resolve().parent
PIN = "41ef3da33f688146739e7b64b906b9f2072298b63571802ed8d7eb678d0458e2"


def experiment(header, geo):
    text = header.read_bytes().rstrip(b"\n") + b"\n\n"
    if hashlib.sha256(text).hexdigest() != PIN:
        raise ValueError("expected reviewed Eppie codec.hpp")
    manifest = (HERE.parents[1] / "calgary.sha256").read_text().splitlines()
    if hashlib.sha256(geo.read_bytes()).hexdigest() != next(
            l.split()[0] for l in manifest if l.split()[1] == "geo"):
        raise ValueError("wrong geo")
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        i = text.index(b"struct Geo {")
        j = text.index(b"\n};",i)+3
        (folder/"geo.inc").write_bytes(text[:text.index(b"// Inclusive")]+text[i:j])
        exe = folder/"run"
        subprocess.run(["g++","-I",tmp,"-O3","-fsanitize=float-cast-overflow","-fno-sanitize-recover=all","-std=c++17","-ffp-contract=off",
                        HERE/"geo.cpp","-o",exe],check=True)
        print("harness bytes",exe.stat().st_size,flush=True)
        subprocess.run([exe,geo],check=True)


if __name__ == "__main__":
    t = monotonic()
    experiment(*map(Path,sys.argv[1:]))
    usage = getrusage(RUSAGE_CHILDREN)
    print("wall user system peakKiB",monotonic()-t,usage.ru_utime,
          usage.ru_stime,usage.ru_maxrss)
