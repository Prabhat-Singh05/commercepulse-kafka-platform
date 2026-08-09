"""Factories that pair each Phase 1 event type with its payload contract."""

from datetime import datetime

from commercepulse.models.events import EventEnvelope, EventType
from commercepulse.models.payloads import (
    CheckoutStartedPayload,
    ProductAddedToCartPayload,
    ProductViewedPayload,
)


def create_product_viewed_event(
    *,
    occurred_at: datetime,
    producer: str,
    trace_id: str,
    payload: ProductViewedPayload,
) -> EventEnvelope[ProductViewedPayload]:
    """Create a correctly labelled product-view event."""
    return EventEnvelope[ProductViewedPayload](
        event_type=EventType.PRODUCT_VIEWED,
        occurred_at=occurred_at,
        producer=producer,
        trace_id=trace_id,
        payload=payload,
    )


def create_product_added_to_cart_event(
    *,
    occurred_at: datetime,
    producer: str,
    trace_id: str,
    payload: ProductAddedToCartPayload,
) -> EventEnvelope[ProductAddedToCartPayload]:
    """Create a correctly labelled add-to-cart event."""
    return EventEnvelope[ProductAddedToCartPayload](
        event_type=EventType.PRODUCT_ADDED_TO_CART,
        occurred_at=occurred_at,
        producer=producer,
        trace_id=trace_id,
        payload=payload,
    )


def create_checkout_started_event(
    *,
    occurred_at: datetime,
    producer: str,
    trace_id: str,
    payload: CheckoutStartedPayload,
) -> EventEnvelope[CheckoutStartedPayload]:
    """Create a correctly labelled checkout-start event."""
    return EventEnvelope[CheckoutStartedPayload](
        event_type=EventType.CHECKOUT_STARTED,
        occurred_at=occurred_at,
        producer=producer,
        trace_id=trace_id,
        payload=payload,
    )
