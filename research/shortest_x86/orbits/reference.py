"""Check the entire mixed trace against independent all-file predictors."""
from . import search, joint
from ..suffix.screen import compile_model
from ..tempering.build import r
import subprocess


def compare(w, coefficient, signals, mixed, shared):
    start = r.clock()
    w.mkdir()
    ref = f'a{coefficient}d3'
    compile_model(w, ref, search.render)
    full = subprocess.check_output([w/'probe', signals, str(r.N)])
    r.check(r.sha256(full).hexdigest() == joint.grid()[ref]['forecast']['rows'][0]['forecast'])
    cut = 4 * 15875936
    r.check(max(full[2:cut:4]) < 10 and min(full[cut+2::4]) >= 10)
    expected = shared.read_bytes()[:cut] + full[cut:]
    r.check(mixed.read_bytes() == expected)
    return dict(sha=r.sha256(expected).hexdigest(), cost=r.elapsed(start))
