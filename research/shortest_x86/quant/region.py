"""Necessary conditions for strict improvement. All charges are in bits."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Family:
    lo: int
    hi: int
    decoder: int
    model: int
    per_weight: int
    payload_floor: int
    baseline: int
    gain_limit: int

    def region(self, incumbent):
        """Inclusive widths. Caller must prove both payload bounds for every fit."""
        if any(type(x) is not int or x < 0 for x in (*vars(self).values(), incumbent)):
            raise ValueError("nonnegative integer costs and widths required")
        lo, hi = self.lo, self.hi
        budget = incumbent - 1 - self.decoder - self.model
        # per_weight*n <= budget - payload_floor
        # (per_weight - gain_limit)*n <= budget - baseline
        for slope, rhs in ((self.per_weight, budget - self.payload_floor),
                           (self.per_weight - self.gain_limit, budget - self.baseline)):
            if slope > 0:
                hi = min(hi, rhs // slope)
            elif slope < 0:
                lo = max(lo, -(rhs // -slope))
            elif rhs < 0:
                return None
        return (lo, hi) if lo <= hi else None


def screen(plans, probe, count):
    # Only the forecast is compared here. Decoder prices remain unresolved.
    # All plans use zero initialization and the checked 15-bit trace.
    def frozen(p):
        return p[5] == 0 and p[4] > 32767

    active = [p for p in plans if not frozen(p)]
    rows = iter(probe(active, count) if active else [])
    return [dict(plan=p, gain=0.0, changed=0) if frozen(p) else next(rows)
            for p in plans]


def training_jobs(menu, incumbent):
    """One entry per discrete codec choice. Keep every fit at surviving widths."""
    for choice, family in menu.items():
        interval = family.region(incumbent)
        if interval is not None:
            for width in range(interval[0], interval[1] + 1):
                yield choice, width
