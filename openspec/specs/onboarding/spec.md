# onboarding Specification

## Purpose
Help new users find their first meeting excerpt and resolve setup problems. The demo, health checks, command help and error messages guide them through the first search.

## Requirements

### Requirement: ONB-001 Demo
`mnv demo` SHALL index synthetic sample meetings that ship inside the package into a temporary folder, run one sample question and print the top hits with meeting title, speaker and time, then the next three commands to try. It SHALL need no configuration file and SHALL download nothing unless `--download` is given.

#### Scenario: Fresh machine without network
- **GIVEN** no configuration file, no cached model weights and no network
- **WHEN** `mnv demo` runs
- **THEN** it exits 0, prints one line saying it uses keyword search only, prints at least one hit with a meeting title, a speaker and a `mm:ss` time, and leaves no file outside the temporary folder

#### Scenario: Cached weights
- **GIVEN** the default embedder's weights are cached
- **WHEN** `mnv demo` runs
- **THEN** it uses hybrid search and prints no keyword-only line

#### Scenario: Synthetic data only
- **WHEN** the package's demo meetings are listed
- **THEN** there are at least 3 meetings in at least 2 transcript formats, and a README beside them states they are synthetic

### Requirement: ONB-002 Doctor
`mnv doctor` SHALL check the configuration, the data folder, the store, the cached weights of the configured embedder, each configured provider and the MCP server, print one line per check as `ok`, `warn` or `fail` with the check name, and for every `warn` or `fail` one line starting with `fix:`. It SHALL exit 0 when no check fails and 1 otherwise. Provider checks SHALL send at most one request per provider and SHALL be skipped with `--offline`.

#### Scenario: Unknown key
- **GIVEN** a config file with the key `models.embed.typo`
- **WHEN** `mnv doctor` runs
- **THEN** the configuration check is `fail`, a `fix:` line names `models.embed.typo`, and the exit code is 1

#### Scenario: Unreachable provider
- **GIVEN** a `summarize` role whose `base_url` points at a closed local port
- **WHEN** `mnv doctor` runs
- **THEN** the provider check is `fail` with a `fix:` line naming the URL, and no secret value appears in the output

#### Scenario: Healthy setup
- **GIVEN** the default configuration and an indexed folder
- **WHEN** `mnv doctor --offline` runs
- **THEN** every check line is `ok` or `warn`, only `fix:` and `info` lines may stand beside them, and the exit code is 0

### Requirement: ONB-003 Error contract
Every command SHALL report a user error as exactly one stderr line starting with `mnv: error:` that says what is wrong and what to do, and SHALL exit with a non-zero code. No stderr SHALL contain `Traceback` unless `--debug` is given, which prints the traceback as well.

#### Scenario: Error table
- **GIVEN** the test table of bad inputs, at least one row per top-level command (missing file, unreadable file, bad option value, unknown collection, missing store)
- **WHEN** each row runs
- **THEN** stderr is one line starting with `mnv: error:`, holds no `Traceback`, and the exit code matches the row

#### Scenario: Debug
- **GIVEN** one row of the table
- **WHEN** it runs with `--debug`
- **THEN** stderr also holds the traceback

### Requirement: ONB-004 Short help
`mnv --help` SHALL list only the everyday commands: `demo`, `doctor`, `ingest`, `find`, `ask`, `show`, `mcp`, `serve`, and one line saying `mnv help --all` lists the rest. Every other command SHALL keep working unchanged.

#### Scenario: Help
- **WHEN** `mnv --help` runs
- **THEN** it lists exactly the eight everyday commands and the `mnv help --all` line

#### Scenario: Hidden commands still work
- **WHEN** `mnv help --all` runs
- **THEN** it lists every command, and each hidden command's `--help` exits 0
