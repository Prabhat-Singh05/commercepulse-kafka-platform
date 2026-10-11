from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

from commercepulse.models import (
    CheckoutStartedPayload,
    CurrencyCode,
    EventType,
    ProductAddedToCartPayload,
    ProductViewedPayload,
    ShoppingChannel,
    create_checkout_started_event,
    create_product_added_to_cart_event,
    create_product_viewed_event,
)

OCCURRED_AT = datetime(2026, 8, 10, 12, 0, tzinfo=UTC)


def test_product_viewed_factory_sets_event_type() -> None:
    payload = ProductViewedPayload(
        product_id=uuid4(),
        sku="SKU-100",
        category="electronics",
        session_id=uuid4(),
        unit_price=Decimal("49.99"),
        currency=CurrencyCode.EUR,
        channel=ShoppingChannel.WEB,
    )

    event = create_product_viewed_event(
        occurred_at=OCCURRED_AT,
        producer="event-simulator",
        trace_id="trace-view",
        payload=payload,
    )

    assert event.event_type is EventType.PRODUCT_VIEWED
    assert event.payload is payload


def test_add_to_cart_factory_sets_event_type() -> None:
    payload = ProductAddedToCartPayload(
        cart_id=uuid4(),
        product_id=uuid4(),
        sku="SKU-200",
        session_id=uuid4(),
        quantity=2,
        unit_price=Decimal("25.00"),
        currency=CurrencyCode.USD,
        channel=ShoppingChannel.ANDROID,
    )

    event = create_product_added_to_cart_event(
        occurred_at=OCCURRED_AT,
        producer="event-simulator",
        trace_id="trace-cart",
        payload=payload,
    )

    assert event.event_type is EventType.PRODUCT_ADDED_TO_CART
    assert event.payload is payload


def test_checkout_started_factory_sets_event_type() -> None:
    payload = CheckoutStartedPayload(
        checkout_id=uuid4(),
        cart_id=uuid4(),
        session_id=uuid4(),
        item_count=2,
        subtotal_amount=Decimal("50.00"),
        currency=CurrencyCode.GBP,
        channel=ShoppingChannel.IOS,
        shipping_country="GB",
    )

    event = create_checkout_started_event(
        occurred_at=OCCURRED_AT,
        producer="event-simulator",
        trace_id="trace-checkout",
        payload=payload,
    )

    assert event.event_type is EventType.CHECKOUT_STARTED
    assert event.payload is payload
