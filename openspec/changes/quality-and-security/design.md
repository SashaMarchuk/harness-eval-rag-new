# Design: quality at scale and security

## D1. Limits fail as user errors
A file over a limit is refused with one ONB-003 error that names the limit key, and sync records it as `refused`; nothing else in the run stops.

## D2. Fuzzing that CI can afford
Property-based tests (`hypothesis`) start from the reader fixtures and mutate them. CI runs a fixed number of examples per reader with a fixed seed, so a failure reproduces; a longer manual profile runs more.

## D3. Floors come from measurements
Scale numbers are measured first on the GitHub-hosted runner, then each floor is set with slack: times at 1.5 times the measured value, sizes and memory at 1.2 times. The 10,000-meeting run is manual and recorded, not gated.

## D4. Public data stays outside the repository
QMSum is MIT-licensed; its AMI and ICSI transcripts are CC BY 4.0. A script downloads the files at a pinned commit, checks SHA-256, converts them to the gold format in a temporary folder and prints the attribution. Spans in QMSum are coarse (often more than 10 turns), so it measures segment-level retrieval and complements, not replaces, the BEN-001 set.
