# Shortest x86 program

This standalone MinArc experiment asks how few machine-code bytes can
produce a given byte string and return within a specified work budget.
It leaves all General encoders, readers and archive prices unchanged.

Run here with Python 3.11+ and the repository Lean toolchain.

```sh
python3 -c 'open("ramp.bin","xb").write(bytes(range(32)))'
python3 search.py ramp.bin --save ramp.x86
python3 search.py ramp.bin --champion ramp.x86
python3 -m unittest -v
lean -DwarningAsError=true Bounds.lean
```

The first search tries 69,431 candidates. The winner is
`aa fe c0 e2 fb c3` (STOSB, INC AL, LOOP back five bytes, RET).
It takes 97 modeled steps. The second search validates the incumbent
and checks only lengths 1 through 5, covering 68,903 shorter programs.
The proved-by-enumeration minimum is six bytes **in tiny64-v1**.
The literal baseline takes 35. The raw DEFLATE comparison depends on zlib.

## Machine contract

The format is a raw function body with a fixed calling convention.
The runner knows n, the required output length. AL starts at zero, RCX
at n, RDI at the output buffer, RSI at byte offset 3 in the program and
DF clear. The output buffer is disjoint from code and stack. RET signals
completion. Require exactly n stores in order, no overflow and exact
output equality. No other inputs, system calls or writable code.
The interpreter reads bytes as data. Never run a candidate natively.

The finite grammar admits exactly two alternatives.

* A sequence of zero or more instructions followed by C3 (RET).
  Instructions are AA (STOSB), B0 imm8 (MOV AL), FE C0 or FE C8
  (INC or DEC AL), and E2 rel8 (LOOP). Branches must target the start
  of a prior instruction or the LOOP itself. LOOP decrements RCX modulo
  2^64 and jumps for nonzero RCX. AL wraps modulo 256.
* F3 A4 C3 (REP MOVSB then RET) followed by n literal bytes. The
  target fixes the only successful literal, hence no other literal
  candidates need testing.

All bytes of the selected body count, including data and RET. A shared
runner supplies the output length and calling convention. This is a
conditional description length. It excludes an ELF loader, standalone
decoder, directory, checksums and any packaging. A Calgary ZPAQ file,
General archive or raw DEFLATE stream cannot become an incumbent simply
by supplying its byte count. A candidate must replay under this contract.

## Three bounds

1. Program size controls how many strings exist. The literal always
   gives an upper bound of n+3. A verified shorter champion replaces
   it. Only strict improvements are searched. Optional --ceiling K
   further limits lengths tested, inclusively. It cannot lower the
   reported upper bound without an actual witness.
2. Execution fuel controls when each trial ends. Every instruction
   consumes one step and REP consumes one additional step per byte.
   Default max(64,3n+2), minimum n+2 to preserve the literal fallback.
   This is neither hardware cycles nor an unrestricted halting test.
3. Search effort controls how much work to attempt now. --trials
   defaults to 100000 full candidates. A partial length stays open.
   A closed interval means optimal within this grammar and fuel.
   Increasing fuel can admit a new shorter winner, so start lower-bound
   accounting over whenever the machine contract changes.

Bounds.lean proves the general length-layer, incumbent and fuel rules.
Coverage of the x86 grammar and interpreter correctness are tested in
Python and are outside the Lean proof. Enumeration grows exponentially.
Use tiny inputs. Large inputs are suitable only for testing bounds or
individual witnesses. The code is original under MinArc's MIT license.
