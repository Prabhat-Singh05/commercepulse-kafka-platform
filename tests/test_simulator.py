from collections.abc import Iterator

import pytest
from pydantic import ValidationError

from commercepulse.models import (
    CheckoutStartedPayload,
    ProductAddedToCartPayload,
    ProductViewedPayload,
)
from commercepulse.simulator import EventSimulator, SimulatedEvent, SimulatorConfig


def test_simulator_returns_lazy_iterator_with_exact_count() -> None:
    events = EventSimulator(SimulatorConfig()).generate(25)

    assert isinstance(events, Iterator)
    assert len(list(events)) == 25


def test_simulator_seed_reproduces_business_data() -> None:
    config = SimulatorConfig(seed=100)

    first = [_business_data(event) for event in EventSimulator(config).generate(50)]
    second = [_business_data(event) for event in EventSimulator(config).generate(50)]

    assert first == second


def test_simulator_preserves_journey_order() -> None:
    events = EventSimulator(
        SimulatorConfig(seed=7, add_to_cart_rate=1, checkout_rate=1)
    ).generate(100)
    viewed_products: set[tuple[object, object]] = set()
    carts: set[object] = set()
    checkout_count = 0

    for event in events:
        payload = event.payload
        if isinstance(payload, ProductViewedPayload):
            viewed_products.add((payload.session_id, payload.product_id))
        elif isinstance(payload, ProductAddedToCartPayload):
            assert (payload.session_id, payload.product_id) in viewed_products
            carts.add(payload.cart_id)
        elif isinstance(payload, CheckoutStartedPayload):
            assert payload.cart_id in carts
            checkout_count += 1

    assert checkout_count > 0


def test_simulator_supports_zero_events() -> None:
    assert list(EventSimulator(SimulatorConfig()).generate(0)) == []


def test_simulator_rejects_negative_count() -> None:
    with pytest.raises(ValueError, match="greater than or equal to zero"):
        EventSimulator(SimulatorConfig()).generate(-1)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("anonymous_customer_rate", -0.1),
        ("add_to_cart_rate", 1.1),
        ("checkout_rate", -0.1),
        ("max_views_per_session", 0),
    ],
)
def test_simulator_config_rejects_invalid_distributions(
    field: str, value: float
) -> None:
    with pytest.raises(ValidationError):
        SimulatorConfig.model_validate({field: value})


def _business_data(event: SimulatedEvent) -> dict[str, object]:
    return event.model_dump(
        mode="json",
        exclude={"event_id", "ingested_at"},
    )
