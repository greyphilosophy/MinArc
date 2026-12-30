# Synchronized predictor bank

Build with `bash core/build.sh`. Use new destination names.

```sh
python3 minarc.py compress input archive.min --bank --chunk-mib 1
python3 minarc.py test archive.min
python3 minarc.py decompress archive.min recovered
cmp input recovered
```

The default encoder stays unchanged. The bank includes the previous [residual](RESIDUAL.md) search. Every chunk compares its best prior member against six terminated arithmetic streams. One path byte replaces the existing member tag. Only a strict size improvement selects a bank member. The 48-byte header and 40-byte frames keep the same layout. Magic changes to MNA3 only when at least one bank member wins. Older readers need an upgrade.

| Tag | Forecast for the bit prediction error |
| --- | --- |
| 128 | Carry the calibrated base predictor, a fixed 2²³-entry table and up to 16 history bytes |
| 129 | Correct 128 by confidence, bit position and the last three mistakes at depth zero |
| 130 | Correct 129 by confidence, active depth and the preceding layer's recent mistakes |
| 131 | Correct 130 using the discounted error tally and recent outcomes |
| 132 | Correct 131 using the last four completed gaps per outcome |
| 133 | Correct 131 using lifetime gap extrema per outcome |

The tally and gaps are keyed by preceding byte and partial byte, with a separate start key. Outcomes are original prediction misses and hits. The signed tally discounts by 1/32 with truncation toward zero, adds 1024 for a miss and subtracts the depth-two predicted miss count in the same units. For each outcome the gap feature compares elapsed bytes with minimum and maximum distances after two completed gaps. These comparisons influence estimates without excluding unseen events. Every table updates after each bit even if its packet loses.

The decoder starts fresh at the file boundary. After decoding a legacy packet it feeds the recovered bytes through the same bank without consuming an arithmetic stream. Chunks therefore require sequential reconstruction. Changing chunk size can change choices. The encoder holds six candidate streams per chunk, and large chunks can require substantial memory. The implementation assumes trusted data.

The compression report lists framed totals in tag order under `bank.path_bytes`. The final entry of `bank.wins` counts prior-mode wins. See [the extension](OUTCOME.md) for the two additional paths and MNA4 framing. `bank.prior_bytes` prices the same input with the same chunk boundaries under the previous residual search. No histories, diagnostic counters or probability tables are transmitted.

## What is optimal?

[Bank.lean](Bank.lean) proves a global minimum over the offered prices for fixed partitions when future states are independent of the winning path. The proof includes a common header, assuming complete local prices. The round-trip theorem assumes lossless local codecs and the same state transition on recovered symbols. Extending the depth menu preserves the earlier minimum. Other proofs cover the precise discrepancy update and its bounds, online truncation of gap history, and selection among retention policies. These theorems do not verify the C++ or Python implementation, certify the forecasts, or optimize across arbitrary partitions, history lengths or programs.

Run `bash proofs/check-v1.sh` and `python3 selftest.py`. The latter checks every forced path, unselected packet replay, mixed frames, repeated input and malformed streams. These mechanisms build on the Calgary outcome-memory, counting and gap trials and the General prediction study of enwik9. They use a new bounded state model. See [research credits](../RESEARCH.md).

## Replaying the sample experiment

Run `python3 bank_bench.py /path/to/enwik9` with the unpacked corpus. The [sample ledger](../evidence/bank.csv) uses the six previous 256 KiB samples, each independently initialized, with the same fixed decoder convention and archive framing. These samples are development data. Each row includes the full 88 bytes of outer overhead per candidate. The prior sizes come from the [previous ledger](../evidence/residual.jsonl). The script checks each input digest, emitted sizes and exact decoding of each winning bank packet.

The previous 403,536 bytes fell to 398,899. The lifetime path won all six. The second correction alone cost 403,891 bytes, while adding the tally after that correction reached 399,714. The comparisons are cumulative. Single-chunk samples cannot measure persistence across boundaries.
