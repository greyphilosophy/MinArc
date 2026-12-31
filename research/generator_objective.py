"""Counterfactual prices for one fixed-frame General member."""
import json
from pathlib import Path
import sys


def objective(row):
    g = row['stats']['generators']
    incumbent = g['prior_bytes']
    price = g['candidate_bytes']
    pages = row['page_prices']
    if price!=89+sum(3+best for _,_,best in pages):
        raise ValueError('bad frame price')
    # At most one page mode replaces each old body. A changed path can
    # preserve precisely the same prefix, so there is no switching charge.
    improved = [best for old,_,best in pages if best<old]
    goal = max(0,price-incumbent+1)
    gains = {}
    for k,without in row['without'].items():
        if without<price:
            raise ValueError('removing choices reduced the optimum')
        gains[k] = dict(graph=without-price,
                        archive=min(incumbent,without)-min(incumbent,price))
    # Even granting free bodies, with framing held constant, what is
    # the fewest pages that must change before the candidate can win?
    remaining = goal
    needed = 0
    for body in sorted((p[2] for p in pages),reverse=True):
        if remaining<=0:
            break
        remaining -= body
        needed += 1
    return dict(local_saved=g['legacy_bytes']-price,
                archive_saved=incumbent-min(incumbent,price),
                further_bytes_to_win=goal,
                minimum_pages_to_change=needed if remaining<=0 else None,
                floor_if_promoted_bodies_free=price-sum(improved),
                family_removal=gains)


if __name__=='__main__':
    for name in sys.argv[1:]:
        row = json.loads(Path(name).read_text())
        print(row['source'],json.dumps(objective(row)))
