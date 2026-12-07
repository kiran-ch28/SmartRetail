"""Shared Pydantic configuration."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class StrictModel(BaseModel):
    """Reject unknown fields so drift from the frontend contract fails loudly in tests."""

    model_config = ConfigDict(extra="forbid")
