# Demo fallbacks (recorded output)

All runs: one box, emulated RTT, so relative comparison only. Not committed.

| Demo | File | Command |
|---|---|---|
| 1 single node | demo1_single_correctness.txt | local `vitaledge -inmem -bootstrap-topology -partitions 1 -replication-factor 1`, `python -m benchmarks.harness.movie_correctness --fixture ratings-1000 --engine veg` |
| 1 three nodes | demo1_cluster3_correctness.txt | Compose `veg-cluster`, same module via `--entrypoint python3 client-cluster` (28 `[OK]`, identical to single node) |
| 1 sample rows | demo1_cluster3_sample_recommendations.txt | `user_recommendations.cypher`, user 1, limit 5 |
| 2 | demo2_barrier_breakdown.txt, demo2_excerpt_rtt5ms.txt | `VEG_BARRIER_BREAKDOWN=1 VEG_BARRIER_RTTS_US=0,500,2000,5000 go test ./cmd/vitaledge -run TestBarrierBreakdown -v -count=1` |
| 3a | demo3a_causal_protocol_property.txt | `go test ./internal/distribution -run TestCausalProtocolProperties -count=1 -v` |
| 3b | demo3b_chain_oracle.txt | `go test ./cmd/vitaledge -run TestChainExpansionMatchesHopByHop -race -count=1 -v` |

Demo 2 note: baseline slopes here (~3.3/4.3/4.7 RTTs for 2/3/4 hops) are about
half the 7.2/9.2/9.8 of the mid-implementation campaign, which the analysis doc
carried before its 2026-12-19 re-measurement. Trace columns (fanout_ms,
local_ms, strag_ms, adj_KB) are averaged over the same origins as wall_ms, and
chain modes include a `chain` trace span, so at 5 ms local_ms is 0.1-1.5 ms
except where the coordinator really computes (4-hop 5.4 ms, *1..4 7.4 ms).

Baseline check: `demo2_baseline_at_f8807b9_parent.txt` is the same harness
(baseline mode only, Trace-based columns stubbed: `fanouts` there is the sum of
request counters, strag/trace unavailable) run in a worktree at f8807b9^
(0cfcd94). Slopes 3.2/4.2/4.7 RTTs for 2/3/4 hops, equal to HEAD, so the
mismatch with the analysis (7.2/9.2/9.8) is not a code change.

`demo2_degree20_rtt20ms.txt` (first run, source of the deck numbers) and
`demo2_degree20_rtt20ms_rerun.txt` (rerun with the corrected trace averaging;
walls within 2 percent): degree 20 (VEG_BARRIER_ROUTES=40000, ORIGINS=6),
20 ms RTT, 3 nodes. Source of the right-hand panel on the Demo 2 slides.
Deck numbers were updated to these measurements on 2026-12-19; the analysis
doc still carries the earlier campaign numbers.
