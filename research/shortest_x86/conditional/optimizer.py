"""Select by total linked price on the fixed Calgary residual menu."""

import json
import hashlib
from pathlib import Path
import subprocess
import resource
import time

HERE = Path(__file__).resolve().parent
NAMES = ["p0_3", "p1_3", "p2_3", "p3_3", "p4_3", "p5_3", "p0_2", "p0_4", "p0_1", "p0_5"]
RAW = "3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124"
WINNER = "f906c8121ae1c97c67afceec0ce25e9a9e4238f830e0678b37e66a9b6822b0d1"
BASE = "cb33d6603ac07dabc673d07be455dcf2b1ff5e3cc917c5a5b30093584a3f312e"


def require(x):
    if not x:
        raise ValueError("inconsistent conditional residual evidence")


def digest(b):
    return hashlib.sha256(b).hexdigest()


def total(row):
    return sum(row[k] for k in ("packed", "main", "geo", "side", "pic")) + 1089 - 4


def select(rows):
    require([r["name"] for r in rows] == NAMES and rows[0]["digest"] == BASE)
    for row in rows:
        require((row["geo"], row["side"], row["pic"]) == (37781, 4573, 18275))
        require(row["final"] == total(row) and row["packed"] > 0 and row["main"] > 0)
    # Group by reader context. The cheapest stream and cheapest prefix
    # may come from incompatible rows. Their sum is still a valid floor.
    incumbent = rows[0]
    for family in families(rows):
        if family["floor"] > total(incumbent):
            continue
        incumbent = min(
            [incumbent, *family["rows"]],
            key=lambda r: (total(r), NAMES.index(r["name"])),
        )
    return incumbent


def families(rows):
    for label, modes in (("refit", "0"), ("correction", "123"), ("table", "45")):
        group = [r for r in rows if r["name"][1] in modes]
        fixed = total(group[0]) - group[0]["packed"] - group[0]["main"]
        floor = fixed + min(r["packed"] for r in group) + min(r["main"] for r in group)
        yield dict(label=label, floor=floor, rows=group)


def collect(folder):
    rows = []
    for name in NAMES:
        d = folder / ("build-" + name)
        row = json.loads((d / "result.json").read_text())
        wire = (d / "winner").read_bytes()
        require(digest(wire) == row["digest"] and len(wire) == row["final"])
        require(row["rank"]["digits"] == 85 and row["rank"]["code"] == 28)
        require(len(row["layouts"]["rows"]) == 30)
        require(min(x["size"] for x in row["layouts"]["rows"]) - 9 == len(wire))
        main = (folder / ("main" + name[1])).read_bytes()
        begin = 1089 + row["packed"] + 37781
        require(wire[begin : begin + len(main)] == main and len(main) == row["main"])
        rows.append(
            dict(
                name=name,
                **{
                    k: row[k]
                    for k in (
                        "digest",
                        "inner",
                        "packed",
                        "main",
                        "geo",
                        "side",
                        "pic",
                        "final",
                    )
                }
            )
        )
    return rows


def check():
    evidence = json.loads((HERE / "receipt.json").read_text())
    return validate(evidence)


def validate(evidence):
    win = select(evidence["rows"])
    require(win == evidence["winner"] and win["digest"] == WINNER)
    lean = (HERE / "Measured.lean").read_text()
    prices = str([(r["packed"], r["main"]) for r in evidence["rows"]])
    require(
        ":= " + prices + "\n" in lean and "cost p = " + str(total(win)) + ")" in lean
    )
    require(evidence["projection"]["forced"] == evidence["projection"]["mask"] == 4095)
    actions = bytes.fromhex(evidence["actions"])
    require(len(actions) == 1024)

    def get(i):
        return (actions[i // 4] >> (2 * (i % 4))) & 3

    pairs = evidence["projection"]["witness"]
    require(len(pairs) == 12)
    observed = set(evidence["observed"])
    require(
        len(observed) == len(evidence["observed"]) == 2495
        and observed <= set(range(3072))
    )
    require(
        all(get(i) in (0, 1, 2) if i in observed else get(i) == 2 for i in range(4096))
    )
    require(sum(get(i) < 2 for i in observed) == 332)
    for bit, (a, b) in enumerate(pairs):
        require(
            a in observed and b in observed and a ^ b == 1 << bit and get(a) != get(b)
        )
    return win


def run(folder, calgary=None):
    win = check()
    if folder.is_file():
        image = folder.resolve()
        require(digest(image.read_bytes()) == WINNER)
    else:
        rows = collect(folder)
        require(rows == json.loads((HERE / "receipt.json").read_text())["rows"])
        image = (folder / ("build-" + win["name"]) / "winner").resolve()
    if calgary is not None:
        raw = calgary.read_bytes()
        require(digest(raw) == RAW and digest(image.read_bytes()) == win["digest"])
        start = time.monotonic()
        before = resource.getrusage(-1)
        restored = subprocess.check_output(
            [str(image)], env={}, stdin=subprocess.DEVNULL
        )
        after = resource.getrusage(-1)
        require(restored == raw)
        win = dict(
            win,
            cpu=after.ru_utime + after.ru_stime - before.ru_utime - before.ru_stime,
            wall=time.monotonic() - start,
            peak_kib=after.ru_maxrss,
            exact=len(raw),
        )
    return win


if __name__ == "__main__":
    print(check())
