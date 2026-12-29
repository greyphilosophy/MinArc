# Recursive alphabets in the universal predictor bank

The opt-in `--alphabets` mode runs all the `--bank` candidates plus OCRA.
The existing winner keeps ties. No flag is needed to read an archive.
The new MNA9 wrapper preserves MNA8's frame, bank flag and member readers,
and allows OCRA members. Older releases cannot read MNA9. A losing proposal
has no transmitted cost. The separate packed-rank `--splice` mode is unchanged.

## Coding rule

A region contains up to 16,384 bytes. Its predictor selector comes first,
using the existing [local switching](SWITCH.md) syntax. The alphabet
schedule comes next. Arithmetic coding then starts from a fresh interval.
The binary predictor receives every bit and continues across all region
boundaries. At a byte prefix with only one allowed child, the arithmetic
coder returns the forced bit without narrowing the interval. For two
children it uses the chosen forecast unchanged.

| Schedule code | Meaning |
| --- | --- |
| 0 | All bytes allowed |
| 10 | Split at floor(length/2), then recursively describe both halves. Requires length at least 128. |
| 110 + three bits | Installed alphabet ID |
| 111 + tree | Custom binary trie of depth at most eight |

The preset IDs in ascending order denote seven-bit bytes, printable ASCII
plus tab/LF/CR, printable ASCII, basic alphanumerics plus selected punctuation
and whitespace, bytes 32 through 122, that interval plus tab/LF/CR, the pair
0 and 255, and bytes 0 through 15. See `core/outcome/alphabet.h` for the
exact definitions. There are no corpus offsets, file names or learned
dictionaries in these definitions.

A custom node uses two bits. 00 allows all continuations, 01 allows only
zero followed by a child, 10 allows only one followed by a child, and 11
introduces both children in order. After eight bits a leaf is implicit.
The temporal recursion and trie recursion have independent bounds.

The encoder sums predicted self-information under the first forecast.
It subtracts descriptor bits while comparing free, preset, custom and
split choices. This is a search heuristic. For each of four forecasts,
the encoder compares actual terminated interval lengths with and without
the proposed schedule including its syntax. It then solves the predictor
switching problem using those measured costs, and compares the entire
new member against all enabled incumbents. Optimality of the joint search
over all possible alphabets, cuts and predictors is not claimed.

## Proof and implementation boundary

[Alphabet.lean](Alphabet.lean) proves suffix-preserving parsing for both
grammars, equivalence between accepted paths and encodable bits, and
synchronization for arbitrary deterministic predictor updates. It also
checks the accounting below and applies the witness theorem conditional
on valid reconstruction. [AlphabetReplay.lean](AlphabetReplay.lean) parses
and re-encodes the actual region descriptors using boundaries reported by
the native decoder. These proofs do not certify the C++ implementation,
the Python wrapper or the floating-point search heuristic.

## Full Calgary

Same alphabetical 14-file manifest, four threads, single 8 MiB-capacity
member, GCC 14.2 on x86-64 Linux. Every transmitted bit is charged.
The decoder is installed on both sides. The score excludes its distribution
and the benchmark logs. The baseline matches the previous bank archive
byte for byte.

| Component in bits | OCSW | OCRA |
| --- | ---: | ---: |
| File table with CRC | 1144 | 1144 |
| Archive header and frame with hashes | 704 | 704 |
| Native header, CRC and fitted parameters | 984 | 984 |
| Predictor selectors | 261 | 259 |
| Alphabet descriptions | 0 | 839 |
| Arithmetic renormalization | 4983009 | 4981875 |
| Interval termination | 384 | 384 |
| Final guard | 32 | 32 |
| Byte padding | 2 | 3 |
| **Total bytes** | **623315** | **623278** |

There were 26 active regions out of 192. The parser found 57 temporal
splits, 17 custom leaves, 20 preset leaves and 212 free leaves. The
decoder inferred 479,510 decisions. Their aggregate value was small
because the original model already predicted many with high confidence.
The net gain is 37 bytes. See [the wire audit](../evidence/alphabet.json).

## Reproduction

Run from the repository root with trusted inputs. Use new output paths.
The source directory must contain only the 14 Calgary files. The harness
checks the canonical input hashes and unpacks the full MFD1 archive to
compare every file name and byte.

    bash core/build.sh
    bash proofs/check-v1.sh
    python3 selftest.py
    python3 research/alphabet_benchmark.py . /path/to/calgary control --bank
    MINARC_VERBOSE=1 python3 research/alphabet_benchmark.py . /path/to/calgary recursive --bank --alphabets 2>encoder.log
    tail -c +232 recursive/Calgary.mfd >packet
    MINARC_ALPHABET_TRACE=1 core/outcomes decode packet >solid 2>trace
    python3 research/alphabet_audit.py recursive/Calgary.mfd trace encoder.log schedules
    mkdir -p build/proofs
    export LEAN_PATH="$PWD/build"
    for name in Witness Splice Alphabet; do lean -o build/proofs/$name.olean proofs/$name.lean; done
    lean --run proofs/AlphabetReplay.lean schedules
