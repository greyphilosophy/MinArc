"""Read-only per-window recommendations from a trusted local Guild Atlas."""
import argparse
import json
import sqlite3
import zlib
from contextlib import closing
from pathlib import Path

from .optimizer import solve


def positive(n):
    return type(n) is int and n > 0


def refinement(receipt, root, header):
    """Use the actual replayed packet, never an unselected trial's size."""
    if not isinstance(receipt, dict) or receipt.get('exact') is not True:
        return
    if not root or receipt.get('root') != root or not positive(header):
        return
    if receipt.get('outer_header') != header or not positive(receipt.get('outer_header')):
        return
    plan = receipt.get('plan')
    if not isinstance(plan, list) or len(plan) != 3 or any(type(x) is not int for x in plan):
        return
    kind, width, mode = plan
    skip = receipt.get('skip')
    if not (0 <= kind < 7 and 1 <= width <= 128 and mode in (0, 1, 2)
            and (width > 1 or not mode) and type(skip) is int
            and 0 <= skip < (4, 4, 2, 2, 4, 4, 1)[kind]):
        return
    if not all(positive(receipt.get(k)) for k in
               ('total', 'packet_bytes', 'header', 'coefficients', 'residual')):
        return
    if (receipt['header'] != 13 or receipt['coefficients'] != 8 * width
            or receipt['packet_bytes'] != 13 + 8 * width + receipt['residual']
            or receipt['total'] != header + receipt['packet_bytes']):
        return
    return dict(origin='smith', codec='local/numerical/infer', path=[],
                bytes=receipt['total'], plan=plan, skip=skip,
                encode_ns=receipt.get('encode_ns'), decode_ns=receipt.get('decode_ns'))


def choose(rows):
    # One site, shared installed decoders. Keep the incumbent first on ties.
    menu = [[(row['bytes'], []) for row in rows]]
    return rows[solve([], menu)['indices'][0]]


def compare(context, layers, receipt=None):
    topology = layers['topology']
    root = topology[0][2]
    mapped = []
    for i, (_, (_, codec, size), cpu) in enumerate(zip(
            topology, layers['description_complexity'], layers['computational_cost'],
            strict=True)):
        if not positive(size):
            raise ValueError('invalid mapped price')
        mapped.append(dict(origin='mapped', visit=i, codec=codec, bytes=size, cpu=cpu))
    baseline = min(mapped, key=lambda row: row['bytes'])
    slow = [dict(origin='slow', codec=row['codec'], path=row['path'],
                 bytes=row['price'], cpu=row.get('cpu'),
                 **{k: row[k] for k in ('selector', 'law') if k in row})
            for row in context.get('slow', []) if positive(row.get('price'))]
    incumbent = choose([baseline, *slow])
    options = [incumbent]
    fused = context.get('fused_minarc')
    if (fused and positive(fused.get('total')) and positive(fused.get('table_bytes'))
            and positive(fused.get('header_bytes'))
            and fused['total'] >= fused['table_bytes'] + fused['header_bytes']):
        options.append(dict(origin='fused', codec=fused['codec'], path=fused['path'],
                            bytes=fused['total'], compute=fused.get('compute')))
    smith = refinement(receipt, root, context.get('fast_header'))
    if smith:
        options.append(smith)
    winner = choose(options)
    return dict(mapped=baseline, with_slow=incumbent, recommended=winner,
                saved_bytes=baseline['bytes'] - winner['bytes'])


def read_run(path, registry, seed):
    uri = Path(path).resolve().as_uri() + '?mode=ro'
    with closing(sqlite3.connect(uri, uri=True)) as db:
        db.execute('BEGIN')
        key = (registry, seed)
        run = db.execute('SELECT root,layers FROM runs WHERE registry=? AND seed=?', key).fetchone()
        if not run:
            raise LookupError('unknown registry or seed')
        root, packed = run
        context, layers = json.loads(zlib.decompress(packed))
        if layers['topology'][0][2] != root:
            raise ValueError('inconsistent Atlas root')
        receipt = None
        if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='numerical_models'").fetchone():
            row = db.execute("SELECT receipt FROM numerical_models "
                             "WHERE registry=? AND seed=? AND origin='smith'", key).fetchone()
            if row:
                receipt = json.loads(row[0])
    return dict(registry=registry, seed=seed, root=root, **compare(context, layers, receipt))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('database', type=Path)
    parser.add_argument('registry')
    parser.add_argument('seed', type=int, nargs='+')
    args = parser.parse_args()
    for seed in args.seed:
        print(json.dumps(read_run(args.database, args.registry, seed)))


if __name__ == '__main__':
    main()
