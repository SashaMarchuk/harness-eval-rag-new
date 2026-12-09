---
phase: 23-meeting-layer
plan: "02"
status: complete
requirements: [LAY-003]
---

# Meeting summary ranking repair

Commit `34ec3a9` converts float32 components to integer multiples of the smallest positive float32 before summing and scoring. Python integers preserve the exact dot products. The stable sort takes the first three highest scores and the final join follows transcript time.

The public-builder hash regression reproduced selection of seconds 0, 2 and 3 before the fix. Afterward it selected 0, 1 and 2. A fourth turn with a subnormal component also moved ahead of a genuine tie, while opposite vectors summing to zero retained the first three turns.

All 19 meeting-layer tests passed, including both existing sample tests. The full suite passed 491 tests with two opt-in model tests deselected. Locked dependency sync, Ruff and the diff whitespace check passed. The independent verdict awaits revalidation.
