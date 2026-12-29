# Phase 95 — local reranker

Status: complete. Implementation commit 0f2428d covers ANS-003 and ONB-003. Revert that commit to roll back.

The offline suite passed with 4,160 passes, one expected failure and five deselected model tests. Ruff, the lock check and all 27 strict OpenSpec checks passed.

## Packaging review

Review pyproject.toml and uv.lock before installing the extra. The default dependency list and all 62 reachable lock entries matched the baseline. The pinned model revision contains an ONNX graph and tokenizer. The loader uses the CPU provider and local tokenizer without executing remote code.

The incremental wheel contents total 85,035,149 bytes on macOS ARM64 with Python 3.13. The audit's MiniLM stack reports 381,769,749 bytes for direct packages alone. The existing install supplies NumPy, packaging, tokenizers and the Hugging Face client.

- [ONNX Runtime 1.32.0](https://pypi.org/project/onnxruntime/1.32.0/) — 83,199,567 bytes, SHA-256 27bf5dad46355a8a435c9c4e1556464d99ca834ea44e0f452909712068b8821b
- [FlatBuffers 26.12.11](https://pypi.org/project/flatbuffers/26.12.11/) — 99,856 bytes, SHA-256 d66fbef33012bcb895eed8254f91ced8c3d5ef4ed6019ae3fe96195edd53e6b3
- [Protobuf 7.37.0](https://pypi.org/project/protobuf/7.37.0/) — 1,735,726 bytes, SHA-256 707d3e47a92fa0756dba406fef964afd19b43983dbeb95fda408c9915b78cd18

The wheel hashes match the lock. The two new packages' wheel entries match PyPI. The operator approved pyproject.toml and uv.lock at 0f2428d. Both files match the approved revision. The operator populated the run cache during the first-use check.

## Offline CPU check

The operator and worker independently ran the pinned revision 233902d25c440f23af6f7d6e94d2946bac0bee0a with ONNX Runtime 1.32.0 and CPUExecutionProvider. The worker used HF_HUB_OFFLINE=1 and an isolated, locked offline installation.

Question: When was the release?

1. The team discussed the roadmap.
2. The release was on May 12, 2026.
3. The meeting covered staffing.

Both runs returned [-11.00515365600586, 8.491653442382812, -11.08843994140625] twice. All scores were finite. The second passage ranked first. The loader recorded one miss and two hits including the provider check.
