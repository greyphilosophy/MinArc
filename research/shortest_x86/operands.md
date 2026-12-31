# Calgary obj2 operand experiments

Run python3 operands.py NEW_DIR FORK_CACHE B0 CALGARY with the fork experiment
prerequisites. Use the original fork directory with forecast, wrap and
jump/packed3/packed. The corpus argument follows the fork CLI. The search
uses the previously captured full Calgary trace and existing side streams.
Run lean Operands.lean and python3 -m unittest test_operands to audit.

Masks 1, 2, 4, 8 and 16 predict stack references, symbolic jump slots,
PC-relative destinations, branch displacements and previous same-opcode
operands. Mask 31 combines them in that priority order. Aligned words
are heuristic matches. No parsing correctness assumption is needed.
Shift k moves the probability toward the guessed bit by a fraction
1/2^k with integer rounding. The base predictor receives the actual bit.

Eleven stream trials checked every label by interval decoding. Six
payload winners were linked and charged with the unchanged 61,786
fixed bytes plus packed reader and main. Only those six and the prior
winner enter the Lean minimum. Lean proves abstract properties and
compares supplied prices. It does not verify the compiler or trace.
The unchanged winner passed another full cached replay. No new standalone
execution was timed. See operands.json for timings in seconds, excluding
historical cache and incumbent generation and auxiliary proof/test work.
