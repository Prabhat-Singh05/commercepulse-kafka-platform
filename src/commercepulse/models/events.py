"""Contracts shared by CommercePulse event producers and consumers."""

from datetime import UTC, datetime
from enum import StrEnum
from uuid import UUID, uuid4

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)


class EventType(StrEnum):
    """Business event types supported during Phase 1."""

    PRODUCT_VIEWED = "ProductViewed"
    PRODUCT_ADDED_TO_CART = "ProductAddedToCart"
    CHECKOUT_STARTED = "CheckoutStarted"
    ORDER_CREATED = "OrderCreated"
    PAYMENT_AUTHORIZED = "PaymentAuthorized"
    PAYMENT_FAILED = "PaymentFailed"


class DataClassification(StrEnum):
    """Permitted sensitivity labels for an event payload."""

    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"


def utc_now() -> datetime:
    """Return the current time as an aware UTC datetime."""
    return datetime.now(UTC)


class EventEnvelope[PayloadT: BaseModel](BaseModel):
    """Metadata and a typed payload shared by every CommercePulse event."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    event_id: UUID = Field(default_factory=uuid4)
    event_type: EventType
    event_version: int = Field(default=1, ge=1)
    occurred_at: AwareDatetime
    ingested_at: AwareDatetime = Field(default_factory=utc_now)
    producer: str = Field(min_length=1, max_length=100)
    trace_id: str = Field(min_length=1, max_length=128)
    data_classification: DataClassification = DataClassification.INTERNAL
    payload: PayloadT

    @field_validator("occurred_at", "ingested_at")
    @classmethod
    def normalize_timestamp_to_utc(cls, value: datetime) -> datetime:
        """Normalize accepted aware timestamps to the UTC timezone."""
        return value.astimezone(UTC)
