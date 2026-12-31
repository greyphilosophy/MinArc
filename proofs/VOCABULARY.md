# MAB1 functions and vocabulary search

Use Lean 4.19.0 on PATH. All commands are for trusted local inputs.

```sh
python3 minarc.py abstract examples/higher_order.json typed.mab
python3 minarc.py abstract input searched.mab --discover
python3 minarc.py decompress searched.mab result
cmp input result
# Run the normal General encoder too and keep the smaller stream.
python3 minarc.py compress input selected.min --discover -j 1
```

The original MAB1 reader cannot read a new stream with opcode 22.
The new reader accepts existing MAB1 programs. The default encoder is unchanged.

## Five extensions

1. A template accepts previously declared concrete blocks as arguments.
   In [the example](../examples/higher_order.json), prefixThen calls its
   block argument after pushing one byte. The result is 2, 8, 8.
2. Parameters are ordered pairs of a name and type (byte or block).
   Use $name for a reference and apply for a template invocation.
   [Specialization](../optimization/specialize.py) happens at assembly.
   Repeated bindings share a single emitted block. Three applications
   in the example produce two specializations. No runtime recursion or
   arbitrary function synthesis is assumed.
3. [Discovery](../optimization/vocabulary.py) partitions the input with
   a fixed byte regex. Repeated tokens become constant phrases or phrases
   with one byte argument at the beginning or end. Three greedy orders
   consider constants, mixed phrases and constants followed by residual
   templates. Reassigned occurrences are removed from later proposals.
4. For each candidate vocabulary size, the most frequent calls get the
   shortest indices. The direct call count minimizes index bytes, tag
   bytes and literal escapes for that vocabulary. Tags use the least
   frequent remaining literal values. The encoder serializes each offer
   before comparing it with the plain literal and optionally General.
   The menu can include ties and identical descriptions.
5. [Lean](Vocabulary.lean) proves typed block specialization preserves a
   V1 interpretation, capture, function substitution, hole reconstruction,
   pointwise map equivalence and selection of a least supplied price.
   The certificate theorem combines full equality with price minimality.
   [The runner](AbstractRun.lean) compares the chosen output byte for byte
   and checks its complete cost against the supplied menu. Only the winning
   search program must replay. Prices and menu coverage come from Python.
   There is no theorem of global optimality or proof of the Python compiler.

## Opcode 22

A whole main body consisting of opcode 22 with zero ordinary declarations
dispatches the tail through a table of parameterized emitters. This profile
keeps the existing 36-byte magic and output digest, then bytes 0, 1, 0, 22.
The next four bytes are a little-endian 16-bit entry count, one direct count
and one escape. The tag list contains one byte per direct entry and one
per remaining page of up to 256 entries. Each definition has a mode, a
one-byte length and a nonempty body. Mode 0 emits a constant. Mode 1 appends
an argument to the body and mode 2 prepends it. Direct calls use one byte.
Paged calls add one offset byte. Argument bytes are raw. Other bytes pass
through, with an escape prefix for reserved values. The decoded output
limit is 16 MiB. The original frame-count theorem applies to ordinary
compiled blocks. This stream profile has its own bounded reader.

## Full Calgary

[Recorded measurements](../evidence/mab-vocabulary.json) cover the 14
manifest files in alphabetical order. All totals below include a 143-byte
MFD1 directory. CPU seconds include child processes, including Lean builds
and MAB1 verification on encode. Decoding was measured again from a clean
temporary directory. Some jobs overlapped, so elapsed times are sensitive
to contention. These are single runs.

| Representation | Bytes | Encode CPU s | Decode CPU s |
|---|---:|---:|---:|
| Literal MAB1 | 3,141,804 | 17.26 | 16.83 |
| Typed reverse and prefix control | 3,141,814 | 17.10 | 16.65 |
| Discovered MAB1 | 1,695,884 | 44.41 | 21.40 |
| General default OCM1 | 654,500 | 55.30 | 19.83 |

With discovery enabled, General spent 113.64 CPU seconds on compression
and selected the identical OCM1 archive. The observed difference was
58.35 CPU seconds with no byte savings. Keep discovery opt-in for Calgary.

The typed control passes the final byte and reverse to prefixThen with
the rest reversed. It exercises both parameter kinds and costs ten extra
bytes. It is separate from the phrase search. The best constant-only
offer cost 1,699,823 before the directory. Applying templates to the
residual saved another 4,082. The mixed-first family lost.

The winner has 27,282 entries, 36 direct. Its stream contains 44 header
bytes, 254,312 definition and tag bytes, 443,075 call tags, 304,490 extra
index bytes, 15,788 argument bytes, 615,527 raw literals and 62,505 escape
bytes. [The measured arithmetic](VocabularyTests.lean) is kernel checked.

The ZIP comparison stores MFD1 unchanged and compresses the necessary
reader sources, build script and license. It assumes Python, unzip and
the relevant Lean or C++ toolchain are installed. Both packages restored
all 14 files in fresh directories. Package times below are separate runs.
Restoration includes compilation, decoding and splitting the directory.

| Source package | Bytes | Added bytes | Pack CPU s | Extract CPU s | Restore CPU s |
|---|---:|---:|---:|---:|---:|
| Discovered MAB1 | 1,723,043 | 27,159 | 0.0577 | 0.0171 | 20.4056 |
| General OCM1 | 671,077 | 16,577 | 0.0168 | 0.0039 | 29.7484 |

To repeat from the repository root with a fresh output directory, supply
the lowercase files listed in [the manifest](../research/calgary.sha256).

```sh
bash core/build.sh
python3 -m research.benchmark_vocabulary originals new-work > result.json
bash proofs/check-v1.sh
```
