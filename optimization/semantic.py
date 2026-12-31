"""Shared cost frontier. Equality requires a caller-supplied observation contract."""
from dataclasses import dataclass


@dataclass(frozen=True, order=True)
class Cost:
    stored: int
    instructions: int
    stack: int
    memory: int

    def dominates(self, other):
        return (self.stored<=other.stored and self.instructions<=other.instructions
                and self.stack<=other.stack and self.memory<=other.memory)


class Classes:
    """Pareto representatives keyed by semantics and continuation requirements."""
    def __init__(self):
        self.groups={}
        self.seen=0

    def offer(self,contract,cost,witness):
        self.seen+=1
        group=self.groups.setdefault(contract,[])
        if any(c.dominates(cost) for c,_ in group):return False
        group[:]=[(c,w) for c,w in group if not cost.dominates(c)]
        group.append((cost,witness))
        return True

    def representatives(self,contract):
        return sorted(self.groups[contract],key=lambda pair:pair[0])


def expand(families):
    """Recursively complete products of local equivalent expressions."""
    def rec(i,prefix):
        if i==len(families):
            yield prefix
            return
        for alt in range(len(families[i])):
            yield from rec(i+1,prefix+(alt,))
    yield from rec(0,())
