# Phase 72 | CLI findings

- ONB-003, D3. The 18 registrations in cli.py and four in admin_cli.py give the baseline. Use the actual parser choices to detect additions. Check MCP-012 at integration.
- D-02, CFG-003. main delegates usage failures to argparse and reduces dispatch exceptions to strings. The evaluation guard runs before comparison credentials are known. Traceback chains and source excerpts need the same scrutiny as messages.
- D-01, SRC-003. SyncResult.failed checks both errors and tab-delimited error statuses. The command prints lines via _print_output. Build, enrich and route also return diagnostics. Count failures before formatting.
- The serve guard and Uvicorn startup follow different paths. Inspect test_cli_serve.py for bind and access redaction. The find notice can accompany success.
- test_cli_route_review.py distinguishes SystemExit from returned status. Use controlled permission failures for portability. Check exact output independently of the formatter.
