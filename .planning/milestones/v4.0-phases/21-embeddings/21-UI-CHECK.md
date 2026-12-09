pass
no UI change — The only application source change is the new embeddings module. No screen or CLI command uses it.

`git diff --name-status ho/20261208-210303-43dedd...HEAD` listed the embeddings module, tests, dependency and test configuration, lockfile, documentation and planning records.
`rg -n 'embeddings|get_embedder' src/mnv` matched only the factory definition in src/mnv/embeddings.py.
