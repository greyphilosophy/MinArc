"""Public regression checks without the private trace."""
import ast
from pathlib import Path
from itertools import product

rows = [tuple(map(int, line.split())) for line in Path("sizes").read_text().splitlines()]
assert [r[:2] for r in rows] == list(product([0,128,1152],range(10)))
proof = Path("Grid.lean").read_text().splitlines()
tables = []
for i,name in enumerate(("hot","warm","cold")):
    table = [r[2] for r in rows[10*i:10*i+10]]
    line = next(line for line in proof if line.startswith(f"def {name} :="))
    assert ast.literal_eval(line.split(":=")[1].strip()) == table
    tables.append(table)
prices = [62865+sum(t) for t in product(*tables)]
assert len(prices)==1000 and prices[0]==433197 and min(prices)==433193
assert sum(1 for p in prices if p==433193)==8
assert min(62865+sum(t) for t in zip(*tables))==433195
