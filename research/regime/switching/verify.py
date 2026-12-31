"""Verify the blend packets in an empty folder without source bytes or policies."""

import hashlib
from pathlib import Path
import subprocess
import tempfile
import json

HERE = Path(__file__).resolve().parent
import sys

regime = HERE.parent
prior = json.loads((regime / "transfer.json").read_text())
expected = json.loads((regime / "results.json").read_text())

with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    subprocess.run(
        [
            "g++",
            "-O3",
            "-ffp-contract=off",
            "-std=c++17",
            "-I",
            regime,
            HERE / "unpack.cpp",
            "-o",
            tmp / "unpack",
        ],
        check=True,
    )
    for corpus in ("Calgary", "Canterbury"):
        archive = Path(sys.argv[1]).resolve() / (corpus + ".mix")
        raw = tmp / corpus
        subprocess.run([tmp / "unpack", archive, raw], cwd=tmp, check=True)
        if hashlib.sha256(raw.read_bytes()).hexdigest() != expected[corpus]["sha"]:
            raise ValueError("reconstruction mismatch")
        low = min(
            prior[n][corpus]["bytes"]["learned"]
            for n in ["policy", "refined", "signedrule"]
        )
        size = archive.stat().st_size
        if size >= low:
            raise ValueError("no savings")
        print(corpus, size, "bytes, saves", low - size, "vs best single policy")
