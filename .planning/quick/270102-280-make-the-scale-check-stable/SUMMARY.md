---
status: complete
---
# Ticket 280 · Stable scale check

The `find` limit in seconds depended on the processor of the hosted runner. CI now checks the ratio of `find` to fixed standard library imports timed in the same job.

| Measurement on hosted runners | Result |
|---|---|
| `find` p95 in 21 measurements from 29 December to 1 January, after the last rise in latency | 0.79 to 1.31 s, 4 above the limit of 1.134 s |
| Median ratio, ten jobs of run 53186690130 (recorded in `docs/audit/scale-find.json`) | 10.28 to 10.70 |
| Median ratio, same jobs with 20 % more time per `find` | 12.37 to 12.97 |
| Median ratio, ten jobs of run 53188719510 on six processor models | 10.29 to 10.83, all passed |
| Limit | 11.61 (1.1 times the recorded median) |

- Ingest time in the same runs groups by processor: about 65 to 80, 100, 125 and 140 s.
- The p95 keeps its factor of 1.5, now on the ratio. Ingest, memory and store limits did not change.
- The 50 reference runs add about 5 s to the job.
- `test_slower_find_fails_on_every_recorded_machine` adds 20 % to the find time on a simulated clock. The check passes without it and fails with it.
- `find` became about 40 % slower on 29 December (first main run with it: 52474120573) and the old limit did not report it. The new baseline records the present speed.
