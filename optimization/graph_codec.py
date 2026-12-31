"""G member for MinArc General. Independent 64 KiB pages, up to 8 blocks.

Records are executed in stream order, then placed by target id. Never read
an as-yet unrecovered block. The outer MNA6 frame supplies lengths and
integrity checks; no optimization table or training data is needed to decode.
"""
import itertools
import struct
import zlib

from . import segments
from .reconstruction import Action, arborescence, bounded

PAGE = struct.Struct("<BH")  # page mode, stored bytes minus one
RECORD = struct.Struct("<BBBH")  # target index, parent mask, mode, stored bytes
RAW, SEGMENTS, GRAPH, STEINER, GENERATED = range(5)
LITERAL, DEFLATE, LOCAL, COPY, REVERSE, PATCH, BACKPATCH = range(7)


def _blocks(n):
    # Next power of two above ceil(n/8), with a floor for short pages.
    width = max(128, 1 << max(0, (n - 1).bit_length() - 3))
    return [min(width, n - start) for start in range(0, n, width)]


def _xor(x, y):
    return (int.from_bytes(x, 'little') ^ int.from_bytes(y, 'little')).to_bytes(len(x), 'little')


def _predict(blocks, mask, n, reverse):
    parents = [b for j, b in enumerate(blocks) if mask & (1 << j)]
    if not 1 <= len(parents) <= 2 or None in parents:
        raise ValueError("unavailable graph parent")
    if reverse and len(parents) != 1:
        raise ValueError("reverse needs one parent")
    first = parents[0][::-1] if reverse else parents[0]
    pred = first[:n].ljust(n, b'\0')
    if len(parents) == 2:
        pred = _xor(pred, parents[1][:n].ljust(n, b'\0'))
    return pred


def records(blocks):
    """Return one cheapest record for each (target, dependency set).

    Equal dependencies give identical available bytes after recovery, so
    replacing a more expensive variant has no impact on any other action.
    """
    if not 1 <= len(blocks) <= 8 or any(not 1 <= len(b) <= 8192 for b in blocks):
        raise ValueError("bad block layout")
    menu, bodies = [], []

    def offer(i, mask, variants):
        mode, body = min(variants, key=lambda item: len(item[1]))
        record = RECORD.pack(i, mask, mode, len(body)) + body
        menu.append(Action(1 << i, mask, len(record)))
        bodies.append(record)

    for i, raw in enumerate(blocks):
        offer(i, 0, [(LITERAL, raw), (DEFLATE, zlib.compress(raw, 6, -15)),
                     (LOCAL, segments.encode(raw))])
    for count in (1, 2):
        for i, raw in enumerate(blocks):
            sources = [1 << j for j in range(len(blocks)) if j != i]
            for parents in itertools.combinations(sources, count):
                mask = sum(parents)
                variants = []
                for reverse in range(2 if count == 1 else 1):
                    pred = _predict(blocks, mask, len(raw), reverse)
                    if pred == raw:
                        variants.append((COPY + reverse, b''))
                        break
                    variants.append((PATCH + reverse, zlib.compress(_xor(raw, pred), 6, -15)))
                offer(i, mask, variants)
    return menu, bodies


def optimize(blocks):
    menu, bodies = records(blocks)
    # One independent action per block and one per ordered pair.
    single = menu[:len(blocks)**2]
    tree = arborescence(len(blocks), single)
    # The prefix of the menu is exactly the single-parent subproblem.
    # Extend its cut bound if the two-parent actions also respect it.
    for a in menu[len(single):]:
        if sum(t for s, t in tree.cuts if s & a.target and not s & a.needs) > a.price:
            plan = bounded(len(blocks), menu)
            break
    else:
        plan = tree
    return menu, bodies, tree, plan


def _read_graph(body, n):
    lengths = _blocks(n)
    blocks = [None] * len(lengths)
    pos = 0
    for _ in lengths:
        if pos + RECORD.size > len(body):
            raise ValueError("short graph record")
        i, mask, mode, m = RECORD.unpack_from(body, pos)
        pos += RECORD.size
        if (i >= len(blocks) or blocks[i] is not None or mask >= 1 << len(blocks)
                or pos + m > len(body)):
            raise ValueError("bad graph record")
        payload = body[pos:pos+m]
        pos += m
        size = lengths[i]
        if not mask:
            if mode == LITERAL and m == size:
                raw = payload
            elif mode == DEFLATE:
                raw = segments._inflate(payload, size)
            elif mode == LOCAL:
                raw = segments.decode(payload, size)
            else:
                raise ValueError("invalid seed")
        else:
            pred = _predict(blocks, mask, size, mode in (REVERSE, BACKPATCH))
            if mode in (COPY, REVERSE) and m == 0:
                raw = pred
            elif mode in (PATCH, BACKPATCH):
                raw = _xor(pred, segments._inflate(payload, size))
            else:
                raise ValueError("invalid graph correction")
        blocks[i] = raw
    if pos != len(body):
        raise ValueError("extra graph bytes")
    return b''.join(blocks)


def encode(data, stats=None, *, shared=False):
    if not data:
        raise ValueError("empty reconstruction member")
    out = bytearray(b'G')
    for off in range(0, len(data), segments.LIMIT):
        page = data[off:off+segments.LIMIT]
        mode, body = RAW, page
        local = segments.encode(page)
        if len(local) < len(body):
            mode, body = SEGMENTS, local
        lengths = _blocks(len(page))
        if len(lengths) > 1 and len(body) > RECORD.size * len(lengths):
            width = lengths[0]
            blocks = [page[i:i+width] for i in range(0, len(page), width)]
            menu, records_, tree, plan = optimize(blocks)
            if stats is not None:
                stats['trees'] += 1
                stats['subset_dp'] += int(bool(plan.potentials))
                stats['pair_savings_in_graph'] += tree.cost - plan.cost
            if plan.cost < len(body):
                mode = GRAPH
                body = b''.join(records_[i] for i in plan.order)
                if stats is not None:
                    stats['graph_seeds'] += sum(not menu[i].needs for i in plan.order)
        if shared:
            from . import steiner
            packet, row = steiner.solve(page)
            if steiner.read(packet,len(page))!=page:
                raise ValueError('Steiner page replay')
            row.update(legacy=len(body),legacy_mode=mode)
            if len(packet)<len(body):
                mode, body = STEINER, packet
            if stats is not None:
                stats['plans'].append(row)
        if stats is not None:
            stats['pages'][mode] += 1
        out.extend(PAGE.pack(mode, len(body)-1))
        out.extend(body)
    return bytes(out)


def decode(packet, expected):
    if expected <= 0 or packet[:1] != b'G':
        raise ValueError("bad reconstruction member")
    pos = 1
    out = bytearray()
    while len(out) < expected:
        if pos + PAGE.size > len(packet):
            raise ValueError("short reconstruction page")
        mode, m = PAGE.unpack_from(packet, pos)
        pos += PAGE.size
        m += 1
        n = min(segments.LIMIT, expected - len(out))
        if m > n or pos+m > len(packet):
            raise ValueError("invalid page size")
        body = packet[pos:pos+m]
        pos += m
        if mode == RAW and m == n:
            out.extend(body)
        elif mode == SEGMENTS:
            out.extend(segments.decode(body, n))
        elif mode == GENERATED:
            from .generators import decode_page
            out.extend(decode_page(bytes(out[-32768:]),body,n))
        elif mode == STEINER:
            from .steiner import read
            out.extend(read(body,n))
        elif mode == GRAPH:
            out.extend(_read_graph(body, n))
        else:
            raise ValueError("invalid page mode")
    if pos != len(packet):
        raise ValueError("extra reconstruction data")
    return bytes(out)
