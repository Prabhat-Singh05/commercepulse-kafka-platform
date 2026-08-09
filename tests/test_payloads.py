from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError

from commercepulse.models import (
    CheckoutStartedPayload,
    CurrencyCode,
    ProductAddedToCartPayload,
    ProductViewedPayload,
    ShoppingChannel,
)


def test_product_view_supports_anonymous_customer_and_normalizes_text() -> None:
    payload = ProductViewedPayload(
        product_id=uuid4(),
        sku="  SKU-100  ",
        category="  home-office  ",
        session_id=uuid4(),
        unit_price=Decimal("249.90"),
        currency=CurrencyCode.EUR,
        channel=ShoppingChannel.WEB,
    )

    assert payload.customer_id is None
    assert payload.sku == "SKU-100"
    assert payload.category == "home-office"


def test_cart_payload_serializes_money_without_float_rounding() -> None:
    payload = ProductAddedToCartPayload(
        cart_id=uuid4(),
        product_id=uuid4(),
        sku="SKU-200",
        session_id=uuid4(),
        quantity=2,
        unit_price=Decimal("19.99"),
        currency=CurrencyCode.USD,
        channel=ShoppingChannel.ANDROID,
    )

    serialized = payload.model_dump(mode="json")

    assert serialized["unit_price"] == "19.99"
    assert serialized["currency"] == "USD"


def test_checkout_normalizes_shipping_country() -> None:
    payload = CheckoutStartedPayload(
        checkout_id=uuid4(),
        cart_id=uuid4(),
        customer_id=uuid4(),
        session_id=uuid4(),
        item_count=3,
        subtotal_amount=Decimal("89.97"),
        currency=CurrencyCode.GBP,
        channel=ShoppingChannel.IOS,
        shipping_country=" gb ",
    )

    assert payload.shipping_country == "GB"


@pytest.mark.parametrize("quantity", [0, 101])
def test_cart_rejects_quantity_outside_business_limits(quantity: int) -> None:
    with pytest.raises(ValidationError):
        ProductAddedToCartPayload(
            cart_id=uuid4(),
            product_id=uuid4(),
            sku="SKU-200",
            session_id=uuid4(),
            quantity=quantity,
            unit_price=Decimal("19.99"),
            currency=CurrencyCode.INR,
            channel=ShoppingChannel.MOBILE_WEB,
        )


def test_payload_rejects_money_with_more_than_two_decimal_places() -> None:
    with pytest.raises(ValidationError, match="decimal places"):
        ProductViewedPayload(
            product_id=uuid4(),
            sku="SKU-100",
            category="home-office",
            session_id=uuid4(),
            unit_price=Decimal("10.999"),
            currency=CurrencyCode.EUR,
            channel=ShoppingChannel.WEB,
        )


def test_payload_rejects_unknown_fields() -> None:
    with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
        ProductViewedPayload.model_validate(
            {
                "product_id": uuid4(),
                "sku": "SKU-100",
                "category": "home-office",
                "session_id": uuid4(),
                "unit_price": "10.99",
                "currency": "EUR",
                "channel": "web",
                "unplanned_field": "silently accepting this would be dangerous",
            }
        )


def test_checkout_rejects_invalid_country_code() -> None:
    with pytest.raises(ValidationError, match="string_pattern_mismatch"):
        CheckoutStartedPayload(
            checkout_id=uuid4(),
            cart_id=uuid4(),
            session_id=uuid4(),
            item_count=1,
            subtotal_amount=Decimal("10.00"),
            currency=CurrencyCode.USD,
            channel=ShoppingChannel.WEB,
            shipping_country="USA",
        )
