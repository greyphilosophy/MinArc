"""Check the recorded experiment without executing any archived program."""
import sys
from zipfile import ZipFile
from certificate import D, P, load, model, render, require, sha
from experiment import records
from decoder_source import probe
from link import for_stream

ARCHIVE = "94527262e2ce80a8c35124a29ba30864fa8bde7a57469809defe615b96ffacd4"


def verify():
    rows = records(load, D)
    for r in rows:
        require(r["other"] == 61758 and r["loader"] == 1086)
        require(r["total"] == sum(r[k] for k in ("packed", "main", "other", "loader")))
    require(rows[0]["sha"] == load("newer/verified.json")["winner"])
    best = min(rows, key=lambda r: r["total"])
    folder = D / "tiematrix2"
    require(best == load(folder / "row.json"))
    expert, _ = model(best["plan"])
    require(expert == (folder / "expert.h").read_text())
    require(load("check_gradient.json")["difference"] < 1e-6)
    require(render(rows) == P("Calgary.lean").read_text())
    require(sha(P("Calgary.lean").read_bytes()) == load("proof.json")["certificate"])
    native = load("native.json")
    trace = load("tracewinner.json")
    require(native["exact"] and native["size"] == best["total"])
    require(native["elf"] == best["sha"] == trace["elf"])
    require(native["output"] == native["reference"] == trace["output"])
    files = native["files"]
    require(len(files) == 14 and sum(f["size"] for f in files) == native["bytes"] == 3141622)
    require([(f["sha256"], f["name"]) for f in files] ==
            [tuple(line.split()) for line in P("calgary.sha256").read_text().splitlines()])
    # The published ZIP and its manifest remain immutable. Updated drivers
    # have separate local checksums, never substituted into ZIP validation.
    local = {}
    for line in P("DRIVERS.sha256").read_text().splitlines():
        digest, name = line.split()
        require(sha(P(name).read_bytes()) == digest)
        local[name] = digest
    manifest = {}
    for line in P("ARCHIVE.sha256").read_text().splitlines():
        digest, name = line.split()
        name = name.removeprefix("./")
        manifest[name] = digest
        if P(name).is_file() and name != "README.md" and name not in local:
            require(sha(P(name).read_bytes()) == digest)
    require(sha(probe().encode()) == manifest["probe/decoder.cpp"])
    for r in rows:
        _, source = model(r["plan"])
        name = f"out/{r['plan']['name']}/decoder.cpp"
        require(sha(for_stream(source, r["main"]).encode()) == manifest[name])
        require(manifest[f"out/{r['plan']['name']}/winner.run"] == r["sha"])
    print("Verified 11 recorded builds,", rows[0]["total"] - best["total"], "bytes saved")
    return manifest


if __name__ == "__main__":
    manifest = verify()
    if len(sys.argv) == 2:
        archive = P(sys.argv[1])
        require(sha(archive.read_bytes()) == ARCHIVE)
        with ZipFile(archive) as z:
            for name, digest in manifest.items():
                require(sha(z.read(name)) == digest)
        print("Verified", len(manifest), "archived files")
