"""Ephemeral execution phases, scoped to the task producing one answer."""
from contextlib import contextmanager
from contextvars import ContextVar

PHASES = {"reviewing_query", "local_search", "web_search", "reading_sources", "composing"}
_reporter = ContextVar("query_phase_reporter", default=None)


def report_phase(phase):
    if phase not in PHASES:
        raise ValueError("Unknown query phase")
    reporter = _reporter.get()
    if reporter is not None:
        reporter(phase)


@contextmanager
def progress_scope(reporter):
    token = _reporter.set(reporter)
    try:
        yield
    finally:
        _reporter.reset(token)
