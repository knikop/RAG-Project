"""Langfuse helpers shared by the RAG pipeline, API and evaluation.

Langfuse reads its settings from the environment (.env):
    LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY, LANGFUSE_BASE_URL

If the keys are missing, tracing is switched off and everything here becomes a
no-op, so the app still runs (handy for a quick local test). Other files import
`observe` and `propagate_attributes` from here instead of from langfuse.
"""
import contextlib
import os

import src.config  # noqa: F401  (loads .env before Langfuse reads the environment)

ENABLED = bool(os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY"))

if ENABLED:
    from langfuse import get_client, observe, propagate_attributes  # noqa: F401
    langfuse = get_client()
else:
    print("ℹ Langfuse keys not set: tracing is OFF (set LANGFUSE_PUBLIC_KEY and "
          "LANGFUSE_SECRET_KEY in .env to turn it on).")
    langfuse = None

    def observe(func=None, **_kwargs):
        """No-op stand-in for langfuse.observe (works as @observe and @observe(...))."""
        return func if func is not None else (lambda f: f)

    def propagate_attributes(**_kwargs):
        return contextlib.nullcontext()


class _NoopObservation:
    def update(self, **_kwargs):
        pass


@contextlib.contextmanager
def observation(name: str, as_type: str = "span", **kwargs):
    """`with observation("x", as_type="embedding", model=..., input=...) as obs:`
    creates a child observation (no-op when tracing is off); call obs.update(...)."""
    if not ENABLED:
        yield _NoopObservation()
        return
    with langfuse.start_as_current_observation(name=name, as_type=as_type, **kwargs) as obs:
        yield obs


def update_span(**kwargs):
    """Set input/output/metadata on the current span (no-op when tracing is off)."""
    if ENABLED:
        langfuse.update_current_span(**kwargs)


def update_generation(**kwargs):
    """Set model/usage/input/output on the current generation (no-op when off)."""
    if ENABLED:
        langfuse.update_current_generation(**kwargs)


def current_trace_id() -> str | None:
    return langfuse.get_current_trace_id() if ENABLED else None


def trace_url(trace_id: str | None) -> str | None:
    if not (ENABLED and trace_id):
        return None
    try:
        return langfuse.get_trace_url(trace_id=trace_id)
    except Exception:
        return None


def score(trace_id: str, name: str, value, comment: str | None = None, data_type=None):
    """Attach a score (e.g. user feedback) to an existing trace."""
    if ENABLED and trace_id:
        langfuse.create_score(trace_id=trace_id, name=name, value=value,
                              comment=comment, data_type=data_type)


def flush():
    if ENABLED:
        langfuse.flush()
