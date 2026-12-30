# Freestanding local switching on Calgary

General's `sfx` command builds the ordinary OCSW executable and a compact
one from the same packet. The new reader uses the native causal predictor
and interval restart logic, zero-filled Linux memory, and write and exit
system calls. It needs no dynamic loader, installed model or external
decoder. The smaller disk footprint still requires substantial memory.

## Complete byte accounting

This is one continuous 3,141,622-byte input, formed by concatenating all
14 Calgary files in [manifest](../research/calgary.sha256) order. The
executable outputs those bytes to stdout. Each file was checked against
the original at its known boundary. The following prices use GCC 14.2 and
GNU ld 2.44 on x86-64 Linux. The input was used in development.

| Component | Cost |
| --- | ---: |
| Arithmetic renormalizations | 4,983,009 bits |
| Predictor selectors including 34 switches | 261 bits |
| Two closing bits per region, 192 regions | 384 bits |
| Final lookahead guard | 32 bits |
| Final byte padding | 2 bits |
| Total coded stream | 622,961 bytes |
| Fitted gain and four adjustments | 10 bytes |
| Two-bit guidance actions, packed | 96 bytes |
| Grid identifier | 1 byte |
| Embedded payload | 623,068 bytes |
| ELF header and three program headers | 232 bytes |
| Remaining code, constants, static support and alignment | 9,036 bytes |
| **Complete executable** | **632,336 bytes** |

The original 623,084-byte packet includes 16 additional bytes. These
are the signature, decoded length, CRC32, two model identifiers, residual
rate and adaptive options. The builder checks the fixed mode fields and
specializes the length. It verifies exact recovery before publication.
The compact executable omits the CRC. Its padding checks cannot identify
all corruption. Only use trusted images and verify the delivered file.

| Standalone build | Embedded bytes | All other bytes | Total bytes |
| --- | ---: | ---: | ---: |
| Previous compact OCM1 | 654,257 | 2,372 | 656,629 |
| Original static OCSW | 623,084 | 1,428,084 | 2,051,168 |
| Compact OCSW | 623,068 | 9,268 | 632,336 |

Compared with OCM1, the packet saves 31,189 bytes and the reader adds
6,896 bytes. Net saving is 24,293 bytes. The optional JSON and Lean source
are audit materials. No certificate bytes are needed to extract.
The executable does not recreate a directory. If names and boundaries
must also travel, the existing MFD1 table adds 143 bytes, giving 632,479
bytes with a separate table. That price excludes any separate splitter.
It is not a contest submission.

## Verification scope

[CompactSwitch.lean](CompactSwitch.lean) proves the byte projection for
the fixed header shape, guidance rounding, selector cursor advance and
the transfer of the minimum over switching paths to executable prices.
Across grids the theorem assumes the chosen packet has minimum byte size
and the same reader cost applies to every grid. The reader stores the
grid ID in the payload and uses the same code for all five widths.

[CalgarySwitch.lean](CalgarySwitch.lean) records four measured interval
costs for each of the 192 regions on the 16 KiB grid. Lean's kernel checks
the cached recurrence against the general switching theorem. It proves
that no different predictor sequence on those rows gives an image below
632,336 bytes at the measured reader price. The independent forward
audit in `switch_audit.py` measured 635,099, 625,816, 623,655, 623,184 and
623,084 packet bytes on the five grids in increasing width order.
The [SFX proof](SFX.md) separately checks the whole executable menu.
These results depend on the measured prices and empirical reconstruction.
They do not certify the native implementation or all possible programs.

## Reproduce

Run from the repository root with a trusted Calgary folder, a new output
directory on an executable filesystem, the pinned Lean version and the
[SFX build prerequisites](SFX.md). The reader uses GCC's size optimization
and no standard runtime. The full comparison also builds static controls.

```sh
corpus=/path/to/calgary
work=$(mktemp -d)
manifest=$PWD/research/calgary.sha256
(cd "$corpus" && sha256sum -c "$manifest") || exit 1
while read -r hash file; do cat "$corpus/$file"; done < "$manifest" > "$work/raw"
bash core/build.sh
python3 minarc.py sfx "$work/raw" "$work/restore" --lean > "$work/report.json"
"$work/restore" > "$work/recovered"
cmp "$work/raw" "$work/recovered"
bash proofs/check-v1.sh
```

Input SHA-256 is `3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124`.
The compact ELF SHA-256 on this toolchain is
`589c6ecbe1e2d31825a4ea06d415b5a7656908fc236c168e9709e11e127bbf8a`.
