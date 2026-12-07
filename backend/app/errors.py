"""Domain errors that are safe to translate into HTTP responses."""

from __future__ import annotations


class ArtifactError(RuntimeError):
    """A required processed artifact is missing, unreadable or inconsistent.

    Messages name logical artifacts (for example ``customer_rfm.csv``), never absolute
    filesystem paths. The full underlying exception is logged server-side.
    """


class InvalidQueryError(ValueError):
    """A query cannot be served with the current data (for example an unknown segment)."""
