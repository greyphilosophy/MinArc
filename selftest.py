"""Run the public CLI. No downloads, fixture archives or external data."""
import hashlib
import random
import subprocess
import sys
import tempfile
from pathlib import Path

root=Path(__file__).resolve().parent
def execute(*args,ok=True):
    p=subprocess.run([sys.executable,root/"minarc.py",*args],capture_output=True)
    if (p.returncode==0)!=ok:
        raise RuntimeError(f"{args} returned {p.returncode} {p.stderr[-300:]}")
with tempfile.TemporaryDirectory() as work:
    d=Path(work)
    source=d/"original input"
    cases=[b"",b"x",bytes(range(256))*70,random.Random(17).randbytes(4096),
           b"A"*(1<<20)+b"Z"*1234,b"<entry>MinArc lossless example.</entry>\n"*341]
    for i,data in enumerate(cases):
        source.write_bytes(data)
        archive=d/f"{i}.min"
        target=d/f"{i}.bin"
        execute("compress",source,archive,"--chunk-mib","1")
        execute("decompress",archive,target)
        if target.read_bytes()!=data:raise RuntimeError(f"mismatch {i}")
    execute("test",archive)
    execute("compress",source,archive,ok=False)
    execute("decompress",archive,target,ok=False)
    if target.read_bytes()!=data:raise RuntimeError("clobber")
    b=archive.read_bytes()
    if b[88:89] in (b'\0',b'R'):raise RuntimeError("model not exercised")
    for bad in [b[:-1],b+b"x",b[:30]+bytes([b[30]^1])+b[31:],b[:-1]+bytes([b[-1]^1])]:
        archive.write_bytes(bad)
        execute("decompress",archive,d/"invalid",ok=False)
        if (d/"invalid").exists():raise RuntimeError("partial file published")
    if (root/'core/slim').exists():
        if hashlib.sha256((root/'core/enwik9.asp').read_bytes()).hexdigest()!='2b826bbeb40bdf0fa571d2f285ed287f4c6be441cbf54d8015614441f46f3ac8':
            raise RuntimeError("model file mismatch")
        execute("compress",source,d/"badcache.min","--cache",source,ok=False)
print("PASS • six round trips, archive verification, overwrite and corruption checks")

if not (root/"core/slim").exists():
    subprocess.run([sys.executable, "-m", "unittest", "-v", "test_template", "test_bank", "test_outcomes", "test_alphabet", "test_derived", "test_portfolio",
                    "test_image_models", "test_image_refinement", "test_color_channels",
                    "optimization.test_guild", "optimization.test_guild_codec", "optimization.test_guild_proofs",
                    "optimization.test_segments", "optimization.test_reconstruction",
                    "optimization.test_bitpack", "optimization.test_frontier", "optimization.test_targets",
                    "optimization.test_sets", "optimization.test_insufficiency",
                    "optimization.test_layout", "test_x86_general", "test_automatic",
                    "test_geometry.WeightGeometry.test_invalid", "test_geometry.WeightGeometry.test_integrated",
                    "test_controller", "test_walsh.Walsh.test_archive"], cwd=root, check=True)
