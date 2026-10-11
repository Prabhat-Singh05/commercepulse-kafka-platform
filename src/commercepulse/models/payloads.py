"""Business payload contracts for Phase 1 e-commerce events."""

from decimal import Decimal
from enum import StrEnum
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

NonBlankText = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=200),
]


class CurrencyCode(StrEnum):
    """Currencies supported by the Phase 1 event simulator."""

    EUR = "EUR"
    GBP = "GBP"
    INR = "INR"
    USD = "USD"


class ShoppingChannel(StrEnum):
    """Customer-facing channels that can produce commerce events."""

    ANDROID = "android"
    IOS = "ios"
    MOBILE_WEB = "mobile_web"
    WEB = "web"


class EventPayload(BaseModel):
    """Strict and immutable base configuration for business payloads."""

    model_config = ConfigDict(extra="forbid", frozen=True)


class ProductViewedPayload(EventPayload):
    """Snapshot of the product and customer context at view time."""

    product_id: UUID
    sku: NonBlankText
    category: NonBlankText
    customer_id: UUID | None = None
    session_id: UUID
    unit_price: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    currency: CurrencyCode
    channel: ShoppingChannel


class ProductAddedToCartPayload(EventPayload):
    """Snapshot of an item added to a customer's cart."""

    cart_id: UUID
    product_id: UUID
    sku: NonBlankText
    customer_id: UUID | None = None
    session_id: UUID
    quantity: int = Field(ge=1, le=100)
    unit_price: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    currency: CurrencyCode
    channel: ShoppingChannel


class CheckoutStartedPayload(EventPayload):
    """Cart totals captured when a customer begins checkout."""

    checkout_id: UUID
    cart_id: UUID
    customer_id: UUID | None = None
    session_id: UUID
    item_count: int = Field(ge=1, le=1_000)
    subtotal_amount: Decimal = Field(ge=0, max_digits=14, decimal_places=2)
    currency: CurrencyCode
    channel: ShoppingChannel
    shipping_country: Annotated[
        str,
        StringConstraints(pattern=r"^[A-Z]{2}$"),
    ]

    @field_validator("shipping_country", mode="before")
    @classmethod
    def normalize_shipping_country(cls, value: object) -> object:
        """Normalize string country codes before validating their ISO-like shape."""
        return value.strip().upper() if isinstance(value, str) else value
