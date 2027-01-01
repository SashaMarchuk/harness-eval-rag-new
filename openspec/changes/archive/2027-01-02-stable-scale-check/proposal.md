# Stable scale check

## Why
The `mnv find` limit in seconds lies inside the spread of the hosted runners, which use different processors. The same code passes on one runner and fails on another, and a real slowdown can pass on a fast one.

## What changes
- The scale check divides find times by the time of a fixed reference work in the same job and compares the ratios with recorded ones (QLT-002).
- Ingest time, memory and store size keep their floors.

## Impact
- `bench/scale.py`, `docs/audit/scale-find.json`, the Scale workflow and the README.

## Non-goals
- No change to `mnv find` or to the recorded audit in `docs/audit/scale.json`.
