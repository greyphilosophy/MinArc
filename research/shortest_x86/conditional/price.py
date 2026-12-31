import sys, struct, json, hashlib
from pathlib import Path
from context_rank import search
from loader_support import handoff


def digest(b):
    return hashlib.sha256(b).hexdigest()


def price(name):
    d = Path("build-" + name)
    row = json.loads((d / "linked.json").read_text())
    b = (d / "pack/packed").read_bytes()
    assert digest(b) == row["sha"]
    end = row["loader"] + row["packed"]
    assert struct.unpack_from("<I", b, 0x329)[0] == 0x400000 + end
    src = Path("compact3.py").read_text().replace("0x37B0", hex(end))
    (d / "compact.py").write_text(src)
    import importlib.util

    spec = importlib.util.spec_from_file_location("layout", d / "compact.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.BASE = row["sha"]
    small, report = mod.search(b)
    assert len(small) == len(b) - 8 and len(report["rows"]) == 30
    search.BASE = digest(small)
    win, rank = search.solve(small)
    expected = json.loads(Path("receipt.json").read_text())["rows"]
    pinned = next(r for r in expected if r["name"] == name)
    if digest(win) != pinned["digest"] or row["inner"] != pinned["inner"]:
        raise ValueError("unrecognized rebuild")
    for blob in [small, win]:
        assert digest(handoff(blob)) == row["inner"]
    path = d / "winner"
    path.write_bytes(win)
    path.chmod(0o755)
    row.update(layouts=report, rank=rank, final=len(win), digest=digest(win))
    (d / "result.json").write_text(json.dumps(row))
    print(name, len(win), flush=True)


for name in sys.argv[1:]:
    price(name)
