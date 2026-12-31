# Delimiter contexts on the Calgary predictor

This extension to the architecture grammar starts with plan 10, the global
second-stage mixer, and holds raster unit 2 fixed. The decoder must infer
all state from the decoded prefix. It cannot consult the original text,
transmit delimiters separately, or read ahead in the tape.

The grammar crosses four delimiter rules with two destinations. At the
first bit of a byte, consume the previous byte from history. Angle brackets
and parentheses increment depth on open and decrement on close with a floor
of zero. Quotes and newlines toggle parity. The history route XORs parity
into bit 7 of the rolling eight-bit context, retaining its 256-row bound.
The correction route gives the final 16-input mixer separate rows for
even and odd parity. Both versions start from zero and carry state across
the whole transformed stream. This is a small test of one feature family
suggested by PAQ8PX and the General experiment. It does not isolate the
cause of General's improvement on synthetic nested text.

The transformed tape contains 6,027 opening and 3,337 closing angle brackets,
and 10,873 opening and 9,060 closing parentheses. The corresponding depths
reach 3,650 and 1,813. Raw delimiter counts drift far from syntactic nesting.
The next experiment should restrict updates to text and reset at document
boundaries before spending more code on richer stack state.

## Reproduce

Run structural.py in an empty work directory with three positional arguments
for the hidden 571320-byte control, the Calgary directory and the cache
directory. The latter contains signals, levels and picture2. The loader,
corpus, signal, level and picture hashes are checked against pinned values.
The generator emits the same header for cached forecasting and native linking.

Screen the first 262,144 decisions by inclusive arithmetic bits before
termination. Use the scores only to schedule work. All eight generated
readers receive full forecasts for 18,022,496 decisions, including checks
of 8,064 implied bits, interval readback and comparison of the loader's
actual handoff to the compiled inner image. This checks the arithmetic path
against the tape and the loader against the image. Only the unchanged control
has an existing full native replay against the 14 files (native.json).
The control's byte bill and native receipt are reused from the parent search.

The published run used concurrent workers, with the same operations as the
sequential CLI. In structural.json, each time array gives wall, user and
system seconds. Each full_cost already includes the nested build cost.
The warm price excludes prior training, cache capture, earlier control replay,
diagnostics, test and proof runs. Structural.lean checks bounds, balanced
updates and the measured lower bound within this finite set. The measurements
are external inputs. test_structural.py checks coverage, totals and selection.

## Results

Warm search CPU was 505.089 seconds. The fixed cost is 61,689 bytes
(1,082 loader, 37,781 prefix, 4,573 side stream, 18,253 raster).
The packed column includes the reader and compressed geometry.

| Delimiter | Route | Screen bits | Main | Packed | Total |
|---|---|---:|---:|---:|---:|
| Control | unchanged | 95718 | 496,335 | 13,241 | 571,265 |
| Angle | history | 95718 | 496,342 | 13,278 | 571,309 |
| Angle | correction | 95718 | 496,338 | 13,277 | 571,304 |
| Parenthesis | history | 95718 | 496,345 | 13,276 | 571,310 |
| Parenthesis | correction | 95718 | 496,341 | 13,277 | 571,307 |
| Quote | correction | 95720 | 496,341 | 13,257 | 571,287 |
| Line | history | 95720 | 496,344 | 13,256 | 571,289 |
| Line | correction | 95720 | 496,342 | 13,257 | 571,288 |
| Quote | history | 95722 | 496,345 | 13,252 | 571,286 |
