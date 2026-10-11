"""Generate causal e-commerce journeys without retaining the event stream."""

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from random import Random
from uuid import NAMESPACE_URL, UUID, uuid5

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from commercepulse.models import (
    CheckoutStartedPayload,
    CurrencyCode,
    EventEnvelope,
    ProductAddedToCartPayload,
    ProductViewedPayload,
    ShoppingChannel,
    create_checkout_started_event,
    create_product_added_to_cart_event,
    create_product_viewed_event,
)

type SimulatedEvent = (
    EventEnvelope[ProductViewedPayload]
    | EventEnvelope[ProductAddedToCartPayload]
    | EventEnvelope[CheckoutStartedPayload]
)

_CATEGORIES = ("books", "electronics", "fashion", "home", "sports")
_MARKETS = (
    (CurrencyCode.EUR, ("DE", "FR")),
    (CurrencyCode.GBP, ("GB",)),
    (CurrencyCode.INR, ("IN",)),
    (CurrencyCode.USD, ("US",)),
)


class SimulatorConfig(BaseModel):
    """Controls distribution and reproducibility of simulated journeys."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    seed: int = 42
    start_time: AwareDatetime = datetime(2026, 1, 1, tzinfo=UTC)
    producer: str = Field(default="event-simulator", min_length=1, max_length=100)
    anonymous_customer_rate: float = Field(default=0.20, ge=0, le=1)
    add_to_cart_rate: float = Field(default=0.30, ge=0, le=1)
    checkout_rate: float = Field(default=0.55, ge=0, le=1)
    max_views_per_session: int = Field(default=5, ge=1, le=100)


class EventSimulator:
    """Produce a bounded-memory iterator of ordered customer-journey events."""

    def __init__(self, config: SimulatorConfig) -> None:
        self._config = config

    def generate(self, count: int) -> Iterator[SimulatedEvent]:
        """Return exactly ``count`` events, generated lazily."""
        if count < 0:
            raise ValueError("count must be greater than or equal to zero")
        return self._generate(count)

    def _generate(self, count: int) -> Iterator[SimulatedEvent]:
        rng = Random(self._config.seed)
        occurred_at = self._config.start_time.astimezone(UTC)
        emitted = 0

        while emitted < count:
            session_id = _random_uuid(rng)
            cart_id = _random_uuid(rng)
            customer_id = (
                None
                if rng.random() < self._config.anonymous_customer_rate
                else _random_uuid(rng)
            )
            channel = rng.choice(tuple(ShoppingChannel))
            currency, countries = rng.choice(_MARKETS)
            shipping_country = rng.choice(countries)
            trace_id = session_id.hex
            cart_item_count = 0
            cart_subtotal = Decimal(0)

            for _ in range(rng.randint(1, self._config.max_views_per_session)):
                product = _create_product(rng)
                viewed_payload = ProductViewedPayload(
                    product_id=product.product_id,
                    sku=product.sku,
                    category=product.category,
                    customer_id=customer_id,
                    session_id=session_id,
                    unit_price=product.unit_price,
                    currency=currency,
                    channel=channel,
                )
                yield create_product_viewed_event(
                    occurred_at=occurred_at,
                    producer=self._config.producer,
                    trace_id=trace_id,
                    payload=viewed_payload,
                )
                emitted += 1
                if emitted == count:
                    return
                occurred_at = _advance_time(rng, occurred_at)

                if rng.random() >= self._config.add_to_cart_rate:
                    continue

                quantity = rng.randint(1, 3)
                cart_payload = ProductAddedToCartPayload(
                    cart_id=cart_id,
                    product_id=product.product_id,
                    sku=product.sku,
                    customer_id=customer_id,
                    session_id=session_id,
                    quantity=quantity,
                    unit_price=product.unit_price,
                    currency=currency,
                    channel=channel,
                )
                yield create_product_added_to_cart_event(
                    occurred_at=occurred_at,
                    producer=self._config.producer,
                    trace_id=trace_id,
                    payload=cart_payload,
                )
                emitted += 1
                cart_item_count += quantity
                cart_subtotal += product.unit_price * quantity
                if emitted == count:
                    return
                occurred_at = _advance_time(rng, occurred_at)

            if cart_item_count == 0 or rng.random() >= self._config.checkout_rate:
                continue

            checkout_payload = CheckoutStartedPayload(
                checkout_id=_random_uuid(rng),
                cart_id=cart_id,
                customer_id=customer_id,
                session_id=session_id,
                item_count=cart_item_count,
                subtotal_amount=cart_subtotal,
                currency=currency,
                channel=channel,
                shipping_country=shipping_country,
            )
            yield create_checkout_started_event(
                occurred_at=occurred_at,
                producer=self._config.producer,
                trace_id=trace_id,
                payload=checkout_payload,
            )
            emitted += 1
            occurred_at = _advance_time(rng, occurred_at)


class _Product(BaseModel):
    model_config = ConfigDict(frozen=True)

    product_id: UUID
    sku: str
    category: str
    unit_price: Decimal


def _create_product(rng: Random) -> _Product:
    product_number = rng.randint(1, 1_000_000)
    sku = f"SKU-{product_number:07d}"
    return _Product(
        product_id=uuid5(NAMESPACE_URL, f"commercepulse:{sku}"),
        sku=sku,
        category=rng.choice(_CATEGORIES),
        unit_price=Decimal(rng.randint(199, 99_999)) / 100,
    )


def _random_uuid(rng: Random) -> UUID:
    return UUID(int=rng.getrandbits(128), version=4)


def _advance_time(rng: Random, current: datetime) -> datetime:
    return current + timedelta(milliseconds=rng.randint(50, 3_000))
