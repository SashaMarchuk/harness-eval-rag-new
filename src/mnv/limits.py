from dataclasses import dataclass


@dataclass(frozen=True)
class Limits:
    max_file_mb: int = 50
    max_unpacked_mb: int = 200
    max_json_depth: int = 64
    max_line_chars: int = 100000
    max_results: int = 50
    max_response_chars: int = 20000
    timeout_s: float = 10
    requests_per_minute: int | None = None


DEFAULT_LIMITS = Limits()
