# Add a result limit to the command-line search (milestone 3)

## Why
`mnv search` always shows at most 5 results. Sometimes a user wants only the best match, and sometimes more than 5. The search API already lets a client choose 1 to 20 results with `k`. The terminal should offer the same choice.

## What changes
- `mnv search "<query>"` takes an optional `--limit N` that sets the most results it shows.
- Without `--limit`, it shows at most 5 results, as today.
- `N` must be a whole number from 1 to 20, the same range as the API's `k`. Any other value gives a usage error and a non-zero exit.

## Non-goals
- No change to SRCH-001: the results, citations and the no-match message stay the same.
- No change to the search API (`k`) or to the search page.
- No setting or environment variable for the default limit.
