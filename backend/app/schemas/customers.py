"""Customer explorer response models."""

from __future__ import annotations

from .base import StrictModel
from .domain import ClusterId


class Customer(StrictModel):
    customerId: int
    recencyDays: int
    frequency: int
    monetary: float
    lineItems: int
    firstPurchaseDate: str
    lastPurchaseDate: str
    cluster: ClusterId
    segment: str


class CustomerPage(StrictModel):
    items: list[Customer]
    total: int
    page: int
    pageSize: int
    pageCount: int
