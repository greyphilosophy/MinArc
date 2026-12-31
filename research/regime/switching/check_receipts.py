import sys

if not __debug__:
    raise SystemExit("enable assertions")
from pathlib import Path
from hashlib import sha256
import json
from itertools import product


def load(file):
    return json.loads(Path(file).read_text())


base = load("run3/linked.json")
layouts = load("run3/compact.json")
check = load("run3/replay.json")
prior = load("../results.json")
assert base["sha"] == layouts["base"] and base["inner"] == layouts["inner"]
assert base["total"] == sum(
    base[k] for k in ("main", "side", "geo", "pic", "loader", "packed")
)
assert check["output"] == prior["Calgary"]["sha"] and check["length"] == 3141622
rows = layouts["rows"]
assert [(r["short"], r["shared"], r["zeros"]) for r in rows] == list(
    product([False, True], range(3), range(5))
)
for r in rows:
    assert (
        r["size"]
        == base["total"] - int(r["short"]) - [0, 2, 3][r["shared"]] - r["zeros"]
    )
size = rows[layouts["winner"]]["size"]
assert size == min(r["size"] for r in rows) == 571537
if len(sys.argv) > 1:
    elf = Path(sys.argv[1]).read_bytes()
    assert len(elf) == size and sha256(elf).hexdigest() == layouts["sha"]
trials = [line.split() for line in Path("single.log").read_text().splitlines()]
assert [int(line[0]) for line in trials] == list(range(9))
assert int(trials[3][-5]) == base["main"]
print("Complete bytes", size, "trials CPU", sum(float(t[-6]) for t in trials))
