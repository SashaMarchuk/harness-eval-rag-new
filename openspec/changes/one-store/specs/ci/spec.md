## ADDED Requirements

### Requirement: CI-002 Clean install on three systems
CI SHALL build the wheel and, on GitHub-hosted Linux, macOS and Windows, install it as a tool into an empty environment, then run the demo, ingest a folder and find a phrase from another folder with the `hash` embedder and no network after the install. The job SHALL fail when a command fails or when the time from the start of the install to the first hit is over 180 seconds.

#### Scenario: A path that works on one system only
- **WHEN** a change writes a file name that Windows does not accept
- **THEN** the Windows job fails
