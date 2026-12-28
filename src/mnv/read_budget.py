"""Propagate an HTTP call's deadline into the SDK's synchronous worker thread."""

from contextlib import contextmanager, suppress
from contextvars import ContextVar
from threading import Event
from time import monotonic

import duckdb


class ReadBudget:
    def __init__(self, seconds: float, *, allow_isolated_commands: bool = False):
        self.allow_isolated_commands = allow_isolated_commands
        self.deadline = monotonic() + seconds
        self.cancelled = Event()
        self.readers = []

    def remaining(self) -> float:
        seconds = self.deadline - monotonic()
        if seconds <= 0 or self.cancelled.is_set():
            raise TimeoutError
        return seconds


current_budget: ContextVar[ReadBudget | None] = ContextVar("read_budget", default=None)


@contextmanager
def read_budget(seconds: float, *, allow_isolated_commands: bool = False):
    budget = ReadBudget(seconds, allow_isolated_commands=allow_isolated_commands)
    token = current_budget.set(budget)
    try:
        yield budget
    except BaseException:
        budget.cancelled.set()
        for reader in tuple(budget.readers):
            # A completed collection can already have closed its connection.
            with suppress(duckdb.Error):
                reader.interrupt()
        raise
    finally:
        current_budget.reset(token)
