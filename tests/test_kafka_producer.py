from collections.abc import Callable
from typing import cast

import pytest
from confluent_kafka import KafkaError, KafkaException, Message

from commercepulse.kafka import KafkaEventProducer, KafkaProducerSettings
from commercepulse.simulator import EventSimulator, SimulatorConfig


class FakeProducerClient:
    def __init__(self) -> None:
        self.records: list[tuple[str, bytes, bytes]] = []
        self.poll_calls = 0
        self.remaining_on_flush = 0
        self.buffer_once = False
        self.delivery_error: KafkaError | None = None
        self._callback: Callable[[KafkaError | None, Message], None] | None = None

    def produce(
        self,
        topic: str,
        value: str | bytes | None = None,
        key: str | bytes | None = None,
        *,
        on_delivery: Callable[[KafkaError | None, Message], None] | None = None,
    ) -> None:
        if self.buffer_once:
            self.buffer_once = False
            raise BufferError
        assert isinstance(key, bytes)
        assert isinstance(value, bytes)
        self.records.append((topic, key, value))
        self._callback = on_delivery

    def poll(self, timeout: float = -1) -> int:
        self.poll_calls += 1
        return 0

    def flush(self, timeout: float = -1) -> int:
        if self._callback is not None:
            self._callback(self.delivery_error, cast(Message, object()))
        return self.remaining_on_flush


def test_producer_settings_enable_safe_batched_delivery() -> None:
    config = KafkaProducerSettings().client_config()

    assert config["enable.idempotence"] is True
    assert config["acks"] == "all"
    assert config["compression.type"] == "lz4"
    assert config["linger.ms"] == 10


def test_producer_uses_session_as_key_and_serializes_event() -> None:
    client = FakeProducerClient()
    producer = KafkaEventProducer(KafkaProducerSettings(), client=client)
    event = next(EventSimulator(SimulatorConfig()).generate(1))

    producer.send(event)

    topic, key, value = client.records[0]
    assert topic == "commercepulse.events.v1"
    assert key == event.payload.session_id.bytes
    assert value == event.model_dump_json().encode()

    producer.flush()


def test_producer_applies_backpressure_when_queue_is_full() -> None:
    client = FakeProducerClient()
    client.buffer_once = True
    producer = KafkaEventProducer(KafkaProducerSettings(), client=client)
    event = next(EventSimulator(SimulatorConfig()).generate(1))

    producer.send(event)

    assert len(client.records) == 1
    assert client.poll_calls == 2


def test_flush_rejects_undelivered_messages() -> None:
    client = FakeProducerClient()
    client.remaining_on_flush = 2
    producer = KafkaEventProducer(KafkaProducerSettings(), client=client)

    with pytest.raises(TimeoutError, match="2 Kafka messages"):
        producer.flush()


def test_flush_surfaces_asynchronous_delivery_failure() -> None:
    client = FakeProducerClient()
    client.delivery_error = KafkaError(KafkaError._MSG_TIMED_OUT)
    producer = KafkaEventProducer(KafkaProducerSettings(), client=client)
    event = next(EventSimulator(SimulatorConfig()).generate(1))
    producer.send(event)

    with pytest.raises(KafkaException):
        producer.flush()
