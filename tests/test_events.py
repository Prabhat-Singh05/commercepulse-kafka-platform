from datetime import UTC, datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError

from commercepulse.models import (
    CurrencyCode,
    DataClassification,
    EventEnvelope,
    EventType,
    ProductViewedPayload,
    ShoppingChannel,
)


def build_product_viewed_event() -> EventEnvelope[ProductViewedPayload]:
    return EventEnvelope[ProductViewedPayload](
        event_type=EventType.PRODUCT_VIEWED,
        occurred_at=datetime(
            2026,
            8,
            9,
            14,
            30,
            tzinfo=timezone(timedelta(hours=2)),
        ),
        producer="event-generator",
        trace_id="trace-123",
        payload=ProductViewedPayload(
            product_id=uuid4(),
            sku="SKU-123",
            category="electronics",
            customer_id=uuid4(),
            session_id=uuid4(),
            unit_price=Decimal("129.99"),
            currency=CurrencyCode.EUR,
            channel=ShoppingChannel.WEB,
        ),
    )


def test_event_envelope_creates_defaults_and_normalizes_time() -> None:
    event = build_product_viewed_event()

    assert event.event_version == 1
    assert event.data_classification is DataClassification.INTERNAL
    assert event.occurred_at == datetime(2026, 8, 9, 12, 30, tzinfo=UTC)
    assert event.ingested_at.tzinfo is UTC
    assert event.event_id.version == 4


def test_event_envelope_serializes_as_json_compatible_data() -> None:
    event = build_product_viewed_event()

    serialized = event.model_dump(mode="json")

    assert serialized["event_type"] == "ProductViewed"
    assert serialized["data_classification"] == "internal"
    assert serialized["occurred_at"] == "2026-08-09T12:30:00Z"
    assert serialized["payload"]["product_id"] == str(event.payload.product_id)


def test_event_envelope_rejects_naive_event_time() -> None:
    with pytest.raises(ValidationError, match="timezone"):
        EventEnvelope[ProductViewedPayload].model_validate(
            {
                "event_type": "ProductViewed",
                "occurred_at": datetime(2026, 8, 9, 12, 30),
                "producer": "event-generator",
                "trace_id": "trace-123",
                "payload": {
                    "product_id": uuid4(),
                    "sku": "SKU-123",
                    "category": "electronics",
                    "customer_id": uuid4(),
                    "session_id": uuid4(),
                    "unit_price": "129.99",
                    "currency": "EUR",
                    "channel": "web",
                },
            }
        )


def test_event_envelope_rejects_unknown_fields() -> None:
    event = build_product_viewed_event()
    data = event.model_dump()
    data["unexpected"] = True

    with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
        EventEnvelope[ProductViewedPayload].model_validate(data)


def test_event_envelope_is_immutable() -> None:
    event = build_product_viewed_event()
    producer_field = "producer"

    with pytest.raises(ValidationError, match="Instance is frozen"):
        setattr(event, producer_field, "different-producer")


@pytest.mark.parametrize("field", ["producer", "trace_id"])
def test_event_envelope_rejects_empty_identifiers(field: str) -> None:
    event = build_product_viewed_event()
    data = event.model_dump()
    data[field] = ""

    with pytest.raises(ValidationError, match="at least 1 character"):
        EventEnvelope[ProductViewedPayload].model_validate(data)
