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

## Standalone DEFLATE baseline

The second experiment compares complete Linux x86-64 executables.
It does not add a free decompression instruction to tiny64-v1.
The search is over compiled templates, separate from exhaustive tiny64
search. Source files here are original MIT code following
[RFC 1951](https://www.rfc-editor.org/rfc/rfc1951).

```sh
python3 standalone.py original restore
./restore > recovered
cmp original recovered
# Or embed an existing single raw DEFLATE stream, without recompressing it.
python3 standalone.py --raw stream.deflate inflate
./inflate > out
```

Build on Linux x86-64 with Python 3.11+, GCC supporting -Oz, GNU ld and
objcopy. Ordinary compression uses Python zlib level 9, one stream and
no preset dictionary. The generated ELF only needs the Linux kernel.
The entry point writes bytes to stdout and exits. Output names and file
boundaries are external. The raw mode expects exactly one stream with
no zlib/gzip container or trailing bytes. Invalid streams may produce a
partial output before the reader exits with an error. Raw DEFLATE has no
checksum. Use trusted inputs and check the result, since output size is
not capped by the reader.

The compiler produces a fixed freestanding decoder. The builder packages
its machine code, constant tables and input together. Stored blocks,
canonical fixed and dynamic Huffman codes, bit extraction, overlaps and
the rolling 32 KiB history are implemented in inflate.c. The program
does not need the source, a loader library, zlib or an input file.
The only syscalls are write and exit. The builder compares the literal
writer and DEFLATE executable, plus a repeating seed of up to 256 bytes
when applicable. The smallest complete executable wins. The literal
wins ties. The raw option bypasses selection. As with any executable,
only run files built from trusted code.

### Verification and measurement

```sh
python3 -m unittest
build=$(mktemp -d)
lean -o "$build/Bounds.olean" Bounds.lean
LEAN_PATH="$build" lean -DwarningAsError=true Standalone.lean
python3 bench_deflate.py /path/to/calgary
```

Standalone.lean proves the price ceiling for this selector assuming
correct candidates. The machine code is tested empirically. Tests include
the maximum distance and match length, an empty distance alphabet,
multiple blocks, repeated copies, invalid and truncated input.
The proof does not cover ELF execution or all possible compressed streams.

[Measurements](deflate.jsonl) record 20 inputs. Each selected executable
and each forced DEFLATE executable ran in an empty working directory
apart from the executable, with an empty environment, and recovered the
input exactly. The first five cases are development examples. The 14
manifest-verified Calgary files and their concatenation are comparisons.
Treat the solid run separately from individual runs.

| Input | Raw DEFLATE | DEFLATE ELF | Selected ELF |
|---|---:|---:|---:|
| Counting 0 to 31 | 34 | 1,821 | 273 |
| AB repeated 16 times | 6 | 1,793 | 273 |
| hello world plus newline, 32 times | 19 | 1,806 | 346 |
| Calgary concatenated | 1,020,745 | 1,022,532 | 1,022,532 |

The measured GCC 14 build costs 176 ELF bytes, 1,603 decoder and table
bytes and 8 bytes of stream length. The 14 separate executables total
1,042,769 bytes. The solid input is one 3,141,622-byte string in manifest
order. It has no directory and does not qualify as a Calgary submission.

The one-time build of all three templates took 0.201 CPU seconds.
Selection and encoding for the solid run used 0.393 CPU seconds and
recovery used 0.077 CPU seconds. The harness measures encoding in memory
including zlib replay, then times execution and output capture separately.
Peak memory fields are cumulative process high-water marks through each
stage, not incremental allocation. Timing and code sizes vary by system.
