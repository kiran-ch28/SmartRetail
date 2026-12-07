"""Paginated customer explorer endpoints."""

from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Path, Query

from ...schemas import Customer, CustomerPage
from ..dependencies import ServiceDep

SortKey = Literal["customerId", "recency", "frequency", "monetary"]
SortDirection = Literal["asc", "desc"]

router = APIRouter(tags=["customers"])


@router.get("/customers", response_model=CustomerPage)
def get_customers(
    service: ServiceDep,
    search: Annotated[
        str, Query(max_length=120, description="Customer ID or segment name.")
    ] = "",
    cluster: Annotated[
        int | None, Query(ge=0, le=2, description="Cluster 0, 1 or 2.")
    ] = None,
    sort_by: Annotated[SortKey, Query(alias="sortBy")] = "customerId",
    sort_dir: Annotated[SortDirection, Query(alias="sortDir")] = "asc",
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200, alias="pageSize")] = 25,
) -> CustomerPage:
    """Filter, sort and paginate the original customer-level RFM records."""

    return service.customer_page(
        search=search,
        cluster=cluster,
        sort_by=sort_by,
        sort_dir=sort_dir,
        page=page,
        page_size=page_size,
    )


@router.get("/customers/{customer_id}", response_model=Customer)
def get_customer(
    customer_id: Annotated[int, Path(ge=1, description="Numeric CustomerID.")],
    service: ServiceDep,
) -> Customer:
    """One customer's original RFM values and Phase 6 assignment."""

    customer = service.customer(customer_id)
    if customer is None:
        raise HTTPException(
            status_code=404, detail=f"Customer {customer_id} was not found."
        )
    return customer
