"""Small exact corpus-order oracle. Use 1..5 atoms, never an unbounded factorial run."""
import argparse
import json
from pathlib import Path
import struct
import subprocess
import tempfile
import zlib

MODEL = Path(__file__).with_name("CorpusOrder.lean")


def lean(extra):
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "Order.lean"
        src.write_text(MODEL.read_text() + "\nopen MinArc.CorpusOrder\n" + extra)
        return subprocess.check_output(["lean", str(src)], text=True, timeout=180)


def menu(n):
    if not 1 <= n <= 5:
        raise ValueError("reference search supports 1..5 atoms")
    return json.loads(lean(f"#eval candidates (List.range {n})\n"))


def encode(files, plan, n):
    # Canonical input bytes are divided evenly. Original lengths are separate
    # from atom lengths, so cuts can fall inside or across files.
    data = b''.join(files)
    header = struct.pack("<BBB", len(files), n, len(plan))
    header += b''.join(struct.pack("<I", len(f)) for f in files)
    header += bytes((r[0] << 4) | len(r) for r in plan)
    codec = zlib.compressobj(6)
    out = bytearray(header)
    for i, r in enumerate(plan):
        start = len(data) * r[0] // n
        stop = len(data) * (r[-1] + 1) // n
        out.extend(codec.compress(data[start:stop]))
        # Preserve the moving dictionary across region changes.
        out.extend(codec.flush(zlib.Z_FINISH if i+1 == len(plan) else zlib.Z_SYNC_FLUSH))
    return bytes(out)


def decode(blob):
    if len(blob) < 3:
        raise ValueError("short frame")
    count, n, groups = blob[:3]
    end = 3 + 4*count + groups
    if not count or not 1 <= groups <= n <= 5 or end >= len(blob):
        raise ValueError("invalid frame")
    sizes = struct.unpack_from(f"<{count}I", blob, 3)
    size = sum(sizes)
    order = []
    for code in blob[end-groups:end]:
        start, length = divmod(code, 16)
        if not length or start + length > n:
            raise ValueError("invalid run")
        order.extend(range(start, start+length))
    if sorted(order) != list(range(n)) or size < n:
        raise ValueError("invalid partition")
    reader = zlib.decompressobj()
    raw = reader.decompress(blob[end:], size+1)
    if not reader.eof or reader.unused_data or len(raw) != size:
        raise ValueError("bad payload")
    parts = [None]*n
    offset = 0
    for i in order:
        length = size*(i+1)//n - size*i//n
        parts[i] = raw[offset:offset+length]
        offset += length
    data = b''.join(parts)
    files, offset = [], 0
    for length in sizes:
        files.append(data[offset:offset+length])
        offset += length
    return files


def certify(n, ledger, plan, total):
    # Only integer literals enter Lean.
    def nat(x):
        if type(x) is not int or x < 0:
            raise ValueError("expected natural number")
        return str(x)

    def literal(p):
        return '[' + ','.join('[' + ','.join(map(nat, r)) + ']' for r in p) + ']'

    rows = ',\n'.join(f"({literal(p)},{nat(k)})" for p,k in ledger)
    lean(f"""
set_option maxRecDepth 16000
set_option maxHeartbeats 12000000
def evidence : List (Plan × Nat) := [{rows}]
theorem selected : checked (List.range {nat(n)}) evidence {literal(plan)} {nat(total)} := by
  unfold checked
  decide
""")


def optimize(files, n=4):
    if not 1 <= len(files) <= 255 or sum(map(len, files)) < n:
        raise ValueError("expected 1..255 files with at least one byte per atom")
    plans = menu(n)
    ledger = []
    winner = None
    for p in plans:
        blob = encode(files, p, n)
        if decode(blob) != files:
            raise ValueError("reconstruction failed")
        ledger.append((p,len(blob)))
        if winner is None or len(blob) < len(winner):
            winner, plan = blob, p
    certify(n, ledger, plan, len(winner))
    return winner, dict(atoms=n, files=list(map(len, files)), zlib=zlib.ZLIB_RUNTIME_VERSION,
                        original=len(encode(files,[list(range(n))],n)),
                        plan=plan, total=len(winner), ledger=ledger)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs="+", type=Path)
    parser.add_argument("--atoms", type=int, default=4)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result, report = optimize([p.read_bytes() for p in args.inputs], args.atoms)
    with args.output.open("xb") as dst:
        dst.write(result)
    print(json.dumps(report))
