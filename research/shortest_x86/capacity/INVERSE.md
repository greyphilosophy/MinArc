# Inverse trajectory search

Run python -m research.shortest_x86.capacity.inverse BENCH with the three
private forecast directories used by residual.py and generated incumbent/fork.h.
Run lean research/shortest_x86/capacity/Inverse.lean separately.

At each coded decision the desired output is the teacher giving the observed
bit higher probability. Ties accept either. State 0 selects incumbent and
state 1 selects the challenger. Bit 2*s+e of a four-bit table gives the next
state after incumbent MAP error flag e. Skip implied events. The two frozen
teachers evolve independently. Only the training target sees the next bit.

For each table, propagate costs backward from two zero terminal costs.
A predecessor is feasible at budget k exactly when its local miss plus
the selected successor cost fits k. Zero budget tests exact imitation.
All 32 table/start combinations reduce to 26 by collapsing unreachable
states. Equal-output machines reduce to constants. This covers autonomous
binary Moore routers with this input alphabet. It does not synthesize
the teachers. Replay every survivor including poor imitators since miss
count is unsafe for arithmetic pruning.

On 18,014,432 coded decisions neither pair improved 493,023 bytes.
Shared4096 table 3 start 0 alternates teachers, reducing strict misses
from 6,021,197 to 5,980,292 while spending 493,316 bytes. Shared22000
never reduced misses. One state suffices for the best measured stream.
The existing single reader costs 14,781 packed bytes plus 61,369 fixed.
For any stream of M bytes the entire packed reader including both teachers,
routing and initialization must fit 507,803-M bytes to beat 569,173 with
that fixed cost. No dual reader was built or priced. Replay verifies
coded decisions against forecasts, not independent standalone recovery.

Lean proves the suffix recurrence, rejection and constant collapse, and
checks bounds on the recorded pairs. The C++ measurements and enumeration
are external evidence. No claim of global optimality or packed size lower
bound follows. Compare the printed sorted pairs with Inverse.lean on rerun.
