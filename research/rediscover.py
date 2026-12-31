"""Reproducible blinded-by-interface challenges and Calgary audit."""
import hashlib
import json
import platform
import random
import resource
import sys
import time
import zlib
from pathlib import Path
from optimization import rediscover as r


def cases(seed):
    rng = random.Random(seed)
    n = 32768
    yield 'noise', rng.randbytes(n)
    yield 'quadratic', bytes((seed + 7*i*i + 11*i) % 256 for i in range(n))
    yield 'period', (rng.randbytes(173)*n)[:n]
    for name, a, b, c, d in [('recurrence', 37, 79, 3, -1),
                             ('fresh', 21, 113, -2, 3),
                             ('noisy', 17, 159, 1, 1)]:
        x = bytearray(rng.randbytes(b))
        for i in range(b, n):
            noise = rng.choice([-1, 0, 0, 0, 1]) if name == 'noisy' else 0
            x.append((c*x[i-a]+d*x[i-b]+noise) % 256)
        yield name, bytes(x)
    x = bytearray(rng.randbytes(53))
    for i in range(53, n):
        x.append((x[i-53] ^ x[i-14]) if i % 23 else rng.randrange(256))
    yield 'xor', bytes(x)
    yield 'switch', rng.randbytes(n//2) + bytes(x % 256 for x in range(n//2))


def timed(fn, *args):
    cpu, wall = time.process_time(), time.perf_counter()
    out = fn(*args)
    return out, [time.process_time()-cpu, time.perf_counter()-wall]


def check(data, packet):
    decoded, cost = timed(r.decode, packet)
    if data != decoded:
        raise ValueError('replay failed')
    return cost


def audit(data, memory=()):
    base, before = timed(r.control, data)
    result, after = timed(r.search, data, memory)
    packet = result.pop('packet')
    result.update(size=len(data), sha256=hashlib.sha256(data).hexdigest(),
                  baseline_encode=before, search=after, baseline_decode=check(data, base),
                  decode=check(data, packet))
    return result


def run(folder, log):
    train = {name: audit(data) for name, data in cases(1)}
    # Persist programs only. No input bytes or decoder state cross runs.
    log.write_text(json.dumps([v['program'] for v in train.values() if v['program']]))
    memory = [tuple(tuple(map(tuple, rule)) for rule in program)
              for program in json.loads(log.read_text())]
    test = {}
    for name, data in cases(903):
        row = audit(data, memory)
        # Only the evaluator knows which generated family matches the training task.
        program = train[name]['program']
        packet = r.encode(data, program) if program else r.control(data)
        row.update(frozen=len(packet), frozen_decode=check(data, packet))
        test[name] = row
    calgary = {}
    for line in Path('research/calgary.sha256').read_text().splitlines():
        digest, name = line.split()
        data = (folder/name).read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(name)
        calgary[name] = audit(data)
    return dict(train=train, test=test, calgary=calgary)


if __name__ == '__main__':
    report, total = timed(run, Path(sys.argv[1]), Path(sys.argv[2]))
    report.update(cpu_wall=total, rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                  reader_bytes=Path(r.decode.__code__.co_filename).stat().st_size,
                  python=platform.python_version(), numpy=r.np.__version__, zlib=zlib.ZLIB_RUNTIME_VERSION)
    print(json.dumps(report, indent=1))
