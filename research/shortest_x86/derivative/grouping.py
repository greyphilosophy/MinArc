"""Discover a two-bit row per three-bit teacher-miss history."""

from ..sharing import run as shared
from ..positional.search import check


def pack(grad):
    check(len(grad) == 8 and all(len(row) == 16 for row in grad))
    order = shared.cluster(grad)
    return sum((i // 2) << (2 * key) for i, key in enumerate(order))


def discover(w, cache, base):
    loss, roles = shared.measure(w, cache, base, 262144, conditional=True)
    grad = [list(row) for row in list(zip(*roles))[:8]]
    return dict(loss=loss, grad=grad, word=pack(grad))
