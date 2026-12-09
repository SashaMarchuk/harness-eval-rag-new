pass
no UI change — `mnv eval` writes its results to the terminal. No browser screen changed.

Compared the ticket branch with its base using `git diff --name-status ho/20261209-144956-d380f3...HEAD`. The only production files in the diff were `src/mnv/cli.py` and `src/mnv/eval.py`. Inspected the CLI diff and evaluator imports. The CLI adds the eval parser, dispatch and terminal output. The evaluator calls semantic search. The existing serve command, web routes and page rendering are unchanged.
