"""MAB1 whole-main 23. Search functions on the encoder, replay in Lean."""
from collections import Counter
import struct
import subprocess
import zlib

from .abstraction import ROOT, require

PREFIX = bytes([0, 1, 0, 23])
PAGE = 16384
LIMIT = 1 << 24
MAX_DEPTH = 32
DEFAULT_DEPTH = 8


def online(raw, mode, work):
    src = work/("functions-"+mode)
    src.write_bytes(raw)
    try:
        p = subprocess.run([ROOT/"core/online", mode, src], capture_output=True)
        require(p.returncode == 0, "OCM1 failed")
        return p.stdout
    finally:
        src.unlink(missing_ok=True)


def inflate(body, work):
    require(len(body) >= 10 and body.startswith(PREFIX), "short function archive")
    codec, size, count = struct.unpack_from("<BIB", body, 4)
    require(size <= LIMIT and codec <= 2, "invalid function header")
    pos = 10
    for _ in range(count):
        require(pos < len(body) and 1 <= body[pos] <= MAX_DEPTH, "invalid function depth")
        pos += 1+5*body[pos]
    if count:
        pos += (size+PAGE-1)//PAGE
    require(pos <= len(body), "short schedule")
    payload = body[pos:]
    if codec == 1:
        try:
            reader = zlib.decompressobj()
            payload = reader.decompress(payload, size+1)
            require(reader.eof and not reader.unused_data, "invalid zlib framing")
        except zlib.error as exc:
            raise ValueError("bad zlib data") from exc
    elif codec == 2:
        require(payload[:4] == b"OCM1" and int.from_bytes(payload[4:8], "little") == size,
                "invalid OCM1 header")
        payload = online(payload, "d", work)
    require(len(payload) == size, "wrong residual size")
    return body[9:pos]+payload


def mode_byte(np, values):
    return int(np.bincount(values, minlength=256).argmax())


def candidates(np, x):
    # Compare empirical equality frequencies to infer useful distances.
    lags = (1,2,3,4,5,6,8,12,16,24,32,40,64,80,128,160,216,256,512)
    choices = sorted((k for k in lags if 2*k < len(x)),
                     key=lambda k: -float(np.mean(x[k:] == x[:-k])))
    for k in sorted(set(choices[:3]) | {1}):
        if k >= len(x):
            continue
        a, b = x[k:], x[:-k]
        # A pair with odd input difference identifies a unique slope mod 256.
        dx, dy = b[1:]-b[:-1], a[1:]-a[:-1]
        mask = dx % 2 == 1
        slopes = {1, 255}
        if mask.any():
            inv = np.array([pow(i, -1, 256) if i%2 else 0 for i in range(256)], dtype=np.uint8)
            slopes.add(mode_byte(np, dy[mask]*inv[dx[mask]]))
        # Keep the grammar history-dependent. A zero slope degenerates
        # into a constant translation and can waste a beam slot on identity.
        slopes.discard(0)
        prev = np.zeros_like(x)
        prev[k:] = b
        older = np.zeros_like(x)
        if 2*k < len(x):
            older[2*k:] = x[:-2*k]
        # f = scale(previous), extrapolate, or a nonlinear Gray transform.
        functions = [(0, m, prev*m) for m in sorted(slopes)]
        functions.extend([(1, 0, prev+prev-older), (2, 0, prev ^ (prev >> 1))])
        for kind, m, values in functions:
            for xor in (0, 1):
                # compose f with a learned modular translation
                bias = mode_byte(np, x[k:]-values[k:])
                for c in sorted({0, bias}):
                    predicted = values+c
                    res = x ^ predicted if xor else x-predicted
                    yield struct.pack("<BHBB", 2*kind+xor, k, m, c), res


def explore(np, raw, depth_limit):
    # Numpy is only an encoder accelerator. Serialize five bytes per layer.
    src = np.frombuffer(raw, dtype=np.uint8)
    baseline = len(zlib.compress(raw, 1))
    best = (baseline, b"", raw)
    trials = 0
    frontier = [(b"", src)]
    history = []
    expanded = set()
    for depth in range(1, depth_limit+1):
        pool = []
        for parent, x in frontier:
            expanded.add(x.tobytes())
            for op, residual in candidates(np, x):
                trials += 1
                wire = parent+op
                cost = len(zlib.compress(residual, 1))
                offer = (cost, wire, residual.tobytes())
                if offer < best:
                    best = offer
                pool.append(offer)
        history.append((baseline-best[0], best[1], best[2], trials))
        # Search another layer on the best two distinct new residuals.
        frontier = []
        seen = set()
        for _, wire, data in sorted(pool):
            if data not in seen and data not in expanded:
                seen.add(data)
                frontier.append((wire, np.frombuffer(data, dtype=np.uint8)))
            if len(frontier) == 2:
                break
        if not frontier:
            history.extend([history[-1]]*(depth_limit-depth))
            break
    return history


def schedule(pages, fits, threshold):
    # Each function pays its definition once, and every page pays one index.
    use = Counter()
    for gain, wire, _, _ in fits:
        if gain > threshold:
            use[wire] += gain
    defs = sorted(w for w in use if w and use[w] > 1+len(w))
    defs = sorted(defs, key=lambda w: -use[w])[:255]
    slots = {w: i+1 for i,w in enumerate(defs)}
    ids, chunks = bytearray(), []
    for original, (gain, wire, data, _) in zip(pages, fits):
        slot = slots.get(wire, 0) if gain > threshold else 0
        ids.append(slot)
        chunks.append(data if slot else original)
    book = b"".join(bytes([len(w)//5])+w for w in defs)
    return bytes([len(defs)])+book+(bytes(ids) if defs else b""), b"".join(chunks), dict(
        definitions=len(defs), function_bytes=len(book), index_bytes=len(ids) if defs else 0,
        changed=sum(bool(i) for i in ids), composed=sum(i > 0 and len(defs[i-1]) >= 10 for i in ids),
        programs=[dict(code=w.hex(), calls=ids.count(i+1)) for i,w in enumerate(defs)])


def fold_chain(code):
    """Return the canonical repeated-XOR reduction of a MAB1 chain."""
    require(len(code) % 5 == 0, "expected five-byte function instructions")
    # Each rewrite removes one instruction. Recheck the newly
    # exposed pair, including pairs inside longer compositions.
    stack = []
    for i in range(0, len(code), 5):
        stack.append(code[i:i+5])
        while len(stack) >= 2 and stack[-1] == stack[-2]:
            tag, lag, slope, bias = struct.unpack("<BHBB", stack[-1])
            if tag != 1 or slope != 1 or bias or not 0 < lag <= 256:
                break
            stack[-2:] = [struct.pack("<BHBB", 1, 2*lag, 1, 0)]
    return b"".join(stack)


def fold_xor(wire, summary):
    """Cancel the middle history term without recoding any payload bytes."""
    book = bytearray()
    programs = []
    composed = 0
    for item in summary["programs"]:
        code = bytes.fromhex(item["code"])
        code = fold_chain(code)
        book.append(len(code)//5)
        book.extend(code)
        programs.append(dict(code=code.hex(), calls=item["calls"]))
        if len(code) >= 10:
            composed += item["calls"]
    if len(book) >= summary["function_bytes"]:
        return None
    compact = wire[:10] + book + wire[10+summary["function_bytes"]:]
    return compact, dict(summary, programs=programs, composed=composed, function_bytes=len(book))


def search(raw, work, keep=None, depth=DEFAULT_DEPTH):
    import numpy as np
    require(0 < len(raw) <= LIMIT, "function search needs 1..16777216 bytes")
    pages = [raw[i:i+PAGE] for i in range(0, len(raw), PAGE)]
    require(type(depth) is int and 1 <= depth <= MAX_DEPTH, "depth must be 1..32")
    checkpoints = sorted({min(depth, 2**i) for i in range(6)})
    levels = {d: [] for d in checkpoints}
    trials = [0]*depth
    for page in pages:
        trace = explore(np, page, depth)
        for d in checkpoints:
            levels[d].append(trace[d-1])
        for i, step in enumerate(trace):
            trials[i] += step[3]-(trace[i-1][3] if i else 0)
    rows = []
    best = b"\0\0\0"+raw
    winner = 0
    rows.append(dict(route="literal", total=36+len(best)))
    seen = set()
    summaries = {}
    routes = [("identity", 1, PAGE*2)]
    for d in checkpoints:
        routes.append(("single" if d == 1 else f"depth{d}", d, 0))
        if d == 2 or d == depth:
            routes.append((f"strong{d}", d, 128))
    for route, d, cutoff in routes:
        book, data, summary = schedule(pages, levels[d], cutoff)
        if book in seen:
            continue
        seen.add(book)
        summaries[route] = summary
        for codec, name in enumerate(("raw", "zlib", "OCM1")):
            if codec == 2 and (len(raw) < 4096 or not (ROOT/"core/online").is_file()):
                continue
            payload = (data if not codec else zlib.compress(data, 9) if codec == 1
                       else online(data, "c", work))
            wire = PREFIX + struct.pack("<BI", codec, len(raw)) + book + payload
            if keep is not None and codec == 2:
                (keep/route).write_bytes(wire)
            rows.append(dict(route=route, codec=name, header=46, payload=len(payload),
                             total=36+len(wire)))
            if len(wire) < len(best):
                winner, best = len(rows)-1, wire
            folded = fold_xor(wire, summary)
            if folded is not None:
                short, details = folded
                variant = route+"_folded"
                summaries[variant] = details
                rows.append(dict(route=variant, codec=name, header=46, payload=len(payload),
                                 total=36+len(short)))
                if keep is not None and codec == 2:
                    (keep/variant).write_bytes(short)
                if len(short) < len(best):
                    winner, best = len(rows)-1, short
    return best, dict(total=36+len(best), winner=winner, menu=rows, pages=len(pages),
                      functions_searched=sum(trials), by_depth=trials, depth=depth, schedules=summaries)


def run(body, output, work, checks):
    import os
    build = work/"function-build"
    (build/"proofs").mkdir(parents=True)
    path = build/"expanded"
    path.write_bytes(inflate(body, work))
    commands = [["-o", build/"proofs/Functions.olean", "proofs/Functions.lean"],
                ["--run", "proofs/FunctionRun.lean", path, output, *checks]]
    for args in commands:
        result = subprocess.run(["lean", *args], cwd=ROOT, capture_output=True,
                                env=dict(os.environ, LEAN_PATH=str(build)))
        require(result.returncode == 0, "MAB1 function reader failed " +
                (result.stdout+result.stderr)[-600:].decode(errors="replace"))


def verify(raw, data, report, work):
    import hashlib
    from .abstraction import execute
    target, restored = work/"target", work/"restored"
    target.write_bytes(raw)
    prices = [str(row["total"]) for row in report["menu"]]
    if data.startswith(PREFIX):
        checks = [target, str(len(data)+36), *prices]
    else:
        checks = [target, *prices]
    execute(data, restored, work, checks)
    require(restored.read_bytes() == raw, "function reconstruction mismatch")
    report["checked"] = True
    return b"MAB1" + hashlib.sha256(raw).digest() + data, report


def discover(raw, work, depth=DEFAULT_DEPTH):
    data, report = search(raw, work, depth=depth)
    return verify(raw, data, report, work)
