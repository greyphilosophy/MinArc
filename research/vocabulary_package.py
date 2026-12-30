"""Charge the reader explicitly. Keep MFD1 bytes stored, with no outer compression."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

from calgary_outcomes import table
from minarc import ROOT, digest
from optimization.abstraction import require
from optimization.bench_layout import meter, elapsed
from optimization.insufficiency import files

RESTORE = b"""from pathlib import Path
from calgary_outcomes import unpack
for name, data in unpack(Path('d').read_bytes()):
    with open(name, 'xb') as f:
        f.write(data)
"""


def package(folder, work, name):
    entries = files(folder)
    start = meter()
    sources = ["LICENSE", "minarc.py", "bank_codec.py", "calgary_outcomes.py", "switch_audit.py"]
    build = b"set -eu\n"
    if name in ("general", "functions"):
        if name == "general":
            require((work/name).read_bytes()[88:92] == b"OCM1", "expected OCM1 control")
        else:
            require((work/name).read_bytes()[36:41] == bytes([0,1,0,23,2]), "expected OCM1 functions")
            sources += ["lean-toolchain", "optimization/__init__.py", "optimization/abstraction.py",
                        "optimization/functions.py", "proofs/Functions.lean", "proofs/FunctionRun.lean"]
        sources += ["core/online.cpp", "core/codec.h", "core/online_model.h"]
        build += b"g++ -std=c++17 -O3 -fopenmp -s core/online.cpp -lz -o core/online\n"
    else:
        sources += ["lean-toolchain", "optimization/__init__.py", "optimization/abstraction.py"]
        sources += ["proofs/"+f+".lean" for f in
                    ("Primitives", "Abstraction", "Vocabulary", "AbstractRun")]
    path = work/(name+".zip")
    data = table(entries)+(work/name).read_bytes()
    with zipfile.ZipFile(path, "x") as z:
        z.writestr(zipfile.ZipInfo("d"), data)
        def write(key, value):
            z.writestr(zipfile.ZipInfo(key), value, compress_type=zipfile.ZIP_DEFLATED,
                       compresslevel=9)
        write("r", build + b"python3 restore.py\n")
        write("restore.py", RESTORE)
        for filename in sources:
            write(filename, (ROOT/filename).read_bytes())
    creation = elapsed(start)
    with tempfile.TemporaryDirectory(dir=work) as td:
        start = meter()
        with zipfile.ZipFile(path) as z:
            z.extractall(td)
        extraction = elapsed(start)
        start = meter()
        subprocess.run(["bash", "r"], cwd=td, check=True)
        recovery = elapsed(start)
        require(files(Path(td)) == entries, "package recovery failed")
    return dict(total=path.stat().st_size, overhead=path.stat().st_size-len(data),
                sha256=digest(path), creation=creation, extraction=extraction,
                restore=recovery, verified_files=len(entries))


if __name__ == "__main__":
    print(json.dumps(package(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]), indent=2))
