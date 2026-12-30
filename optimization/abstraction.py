"""MAB1 assembler. The Lean implementation is the only execution engine."""
import hashlib
import os
from pathlib import Path
import struct
import subprocess

ROOT = Path(__file__).resolve().parents[1]
OPS = dict(zip("dup concat add xor reverse delta scan rotate gray mul select gather "
               "xorScan swap sub save unrank".split(), range(3, 20)))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def octet(x):
    require(type(x) is int and 0 <= x < 256, "expected byte")
    return x


def instruction(item, names):
    if isinstance(item, str) and item in OPS:
        return bytes([OPS[item]])
    match item:
        case ["byte", x]:
            return bytes([1, octet(x)])
        case ["run", n, x]:
            return bytes([2, octet(n), octet(x)])
        case ["call", str(name)] if name in names:
            return bytes([20, names[name]])
        case ["repeat", str(name), count] if name in names:
            require(type(count) is int and 1 <= count <= 2**24, "bad repeat count")
            return struct.pack("<BBI", 21, names[name], count)
    raise ValueError(f"unknown instruction or forward reference {item!r}")


def frame(body):
    require(len(body) <= 1024, "MAB1 body exceeds 1024 bytes")
    return struct.pack("<H", len(body)) + body


def factor(code, defs):
    """Factor adjacent repeated phrases at instruction boundaries, if cheaper."""
    result = bytearray()
    i = 0
    while i < len(code):
        best = None
        for width in range(1, min(16, (len(code)-i)//2)+1):
            phrase = code[i:i+width]
            j = i+width
            while code[j:j+width] == phrase:
                j += width
            if j == i+width:
                continue
            body = b"".join(phrase)
            n = (j-i)//width
            if body in defs:
                index, extra = defs.index(body), 0
            elif len(phrase) == 1 and body[0] == 20:
                index, extra = body[1], 0
            elif len(defs) < 255:
                index, extra = len(defs), len(body)+2
            else:
                continue
            calls = bytes([20, index])*n if n < 3 else struct.pack("<BBI", 21, index, n)
            gain = n*len(body)-extra-len(calls)
            if gain > 0 and (best is None or gain > best[0]):
                best = gain, j, body if extra else None, calls
        if best:
            _, i, body, calls = best
            if body is not None:
                defs.append(body)
            result.extend(calls)
        else:
            result.extend(code[i])
            i += 1
    return bytes(result)


def assemble(plan):
    require(isinstance(plan, dict) and set(plan) <= {"declare", "main", "seed"},
            "expected declare, main and seed")
    declarations = plan.get("declare", [])
    instances = 0
    if isinstance(declarations, list) and any(isinstance(d, dict) and "params" in d
                                               for d in declarations):
        from .specialize import specialize
        plan, instances = specialize(plan)
        declarations = plan["declare"]
    seed = plan.get("seed", [])
    require(isinstance(declarations, list) and len(declarations) <= 255, "bad declarations")
    require(isinstance(seed, list), "seed must be a byte list")
    seed = bytes(map(octet, seed))
    names, defs = {}, []
    for entry in declarations:
        require(isinstance(entry, dict) and set(entry) == {"name", "body"}, "bad declaration")
        name, body = entry["name"], entry["body"]
        require(isinstance(name, str) and name and name not in names, "bad or duplicate name")
        require(isinstance(body, list) and body, "empty declaration")
        defs.append(b"".join(instruction(op, names) for op in body))
        names[name] = len(defs)-1
    require(isinstance(plan.get("main"), list), "expected main list")
    code = [instruction(op, names) for op in plan["main"]]
    require(len(code) <= 65536, "too many source instructions")
    main = factor(code, defs)
    table = b"".join(map(frame, defs))
    data = bytes([len(defs)]) + table + frame(main) + seed
    return data, dict(header=37, declarations=len(table), main=2+len(main),
                      seed=len(seed), specializations=instances, blocks=len(defs), inferred=len(defs)-len(names),
                      total=36+len(data))


def execute(data, output, work, checks=()):
    if data.startswith(bytes([0, 1, 0, 23])):
        from .functions import run
        return run(data, output, work, checks)
    # Compile only repository code. Program bytes are data, never Lean source.
    build = work/"abstraction"
    (build/"proofs").mkdir(parents=True)
    body = build/"body"
    body.write_bytes(data)
    env = dict(os.environ, LEAN_PATH=str(build))
    commands = [["-o", build/"proofs"/(unit+".olean"), "proofs/"+unit+".lean"]
                for unit in ("Primitives", "Abstraction", "Vocabulary")]
    commands.append(["--run", "proofs/AbstractRun.lean", body, output, *checks])
    for args in commands:
        proc = subprocess.run(["lean", *args], cwd=ROOT, env=env, capture_output=True)
        if proc.returncode:
            raise ValueError("MAB1 reader failed " +
                             (proc.stdout+proc.stderr)[-600:].decode(errors="replace"))


def encode(plan, work, expected=None):
    data, report = assemble(plan)
    restored = work/"abstract-output"
    execute(data, restored, work)
    raw = restored.read_bytes()
    require(expected is None or expected == raw, "MAB1 output differs from source")
    return b"MAB1" + hashlib.sha256(raw).digest() + data, report


def recover(src, out, work):
    blob = src.read_bytes()
    require(blob[:4] == b"MAB1" and len(blob) >= 39, "short MAB1 archive")
    execute(blob[36:], out, work)
    require(hashlib.sha256(out.read_bytes()).digest() == blob[4:36], "MAB1 checksum failed")
    return "MAB1"


def discover(raw, work):
    from .vocabulary import search
    data, report = search(raw)
    target, restored = work/"target", work/"restored"
    target.write_bytes(raw)
    execute(data, restored, work, [target, *(str(r["total"]) for r in report["menu"])])
    require(restored.read_bytes() == raw, "vocabulary reconstruction failed")
    report["checked"] = True
    return b"MAB1" + hashlib.sha256(raw).digest() + data, report
