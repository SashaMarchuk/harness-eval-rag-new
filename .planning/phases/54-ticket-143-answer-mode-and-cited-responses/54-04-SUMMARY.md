---
phase: 54-ticket-143-answer-mode-and-cited-responses
plan: "04"
subsystem: http
tags: [python, access, answers]
requires:
  - phase: 54-03
    provides: HTTP answer route and permission matrix
provides: [HTTP command refusal and explicit startup opt-in]
---

# Ticket 147 (HTTP command isolation)

The HTTP worker could pass caller text to a command with the server's privileges. The route now checks the configured roles after collection filtering and before dispatch. The server startup flag permits commands only under the administrator's external isolation policy. README covers the sandbox, account and environment.

Before implementation, five focused cases failed. Three reached the answer builder, the request ordering test missed the refusal, and the CLI rejected the flag. The default startup case passed. The existing matrix and deadline fixtures now explicitly permit their fake commands. Their assertions remain intact.

See [phase verification](54-VERIFICATION.md) for the offline results.
