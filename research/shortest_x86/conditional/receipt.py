from optimizer import *

rows = collect(Path("."))
cnt = __import__("numpy").load("pure.npz")["cnt"].reshape(-1, 2)
result = dict(
    rows=rows,
    winner=select(rows),
    projection=json.load(open("projection.json")),
    actions=Path("actions").read_bytes().hex(),
    observed=[i for i, p in enumerate(cnt) if sum(p) > 0],
    hashes={
        p: digest(Path(p).read_bytes()) for p in ["omit", "tape", "base.cpp", "wrap"]
    },
)
Path("receipt.json").write_text(json.dumps(result, indent=2) + "\n")

Path("Measured.lean").write_text(
    """import Std
namespace Conditional
def cost (p : Nat × Nat) := 1089 + p.1 + p.2 + 37781 + 4573 + 18275 - 4
def offers : List (Nat × Nat) := """
    + str([(r["packed"], r["main"]) for r in rows])
    + """
theorem measured : (∃ p ∈ offers, cost p = MINIMUM) ∧
    (∀ p ∈ offers, MINIMUM ≤ cost p) := by decide
end Conditional
""".replace("MINIMUM", str(select(rows)["final"]))
)

print(check())
