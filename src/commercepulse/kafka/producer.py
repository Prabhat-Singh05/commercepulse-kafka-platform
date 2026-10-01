"""Reliable asynchronous production of simulated events to Kafka."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol, cast

from confluent_kafka import KafkaError, KafkaException, Message, Producer

from commercepulse.simulator import SimulatedEvent

DEFAULT_TOPIC = "commercepulse.events.v1"

type DeliveryCallback = Callable[[KafkaError | None, Message], None]


class _ProducerClient(Protocol):
    def produce(
        self,
        topic: str,
        value: str | bytes | None = None,
        key: str | bytes | None = None,
        *,
        on_delivery: DeliveryCallback | None = None,
    ) -> None: ...

    def poll(self, timeout: float = -1) -> int: ...

    def flush(self, timeout: float = -1) -> int: ...


@dataclass(frozen=True, slots=True)
class KafkaProducerSettings:
    """Connection and delivery settings for the event producer."""

    bootstrap_servers: str = "localhost:9092"
    topic: str = DEFAULT_TOPIC
    client_id: str = "commercepulse-simulator"
    flush_timeout_seconds: float = 30

    def client_config(self) -> dict[str, Any]:
        """Translate application settings into librdkafka configuration."""
        return {
            "bootstrap.servers": self.bootstrap_servers,
            "client.id": self.client_id,
            "enable.idempotence": True,
            "acks": "all",
            "compression.type": "lz4",
            "linger.ms": 10,
        }


class KafkaEventProducer:
    """Send events asynchronously while surfacing delivery failures."""

    def __init__(
        self,
        settings: KafkaProducerSettings,
        *,
        client: _ProducerClient | None = None,
    ) -> None:
        self._settings = settings
        self._client = (
            client
            if client is not None
            else cast(_ProducerClient, Producer(settings.client_config()))
        )
        self._delivery_error: KafkaError | None = None

    def send(self, event: SimulatedEvent) -> None:
        """Queue one event, waiting briefly if the local buffer is full."""
        key = event.payload.session_id.bytes
        value = event.model_dump_json().encode()

        while True:
            self._raise_delivery_error()
            try:
                self._client.produce(
                    self._settings.topic,
                    key=key,
                    value=value,
                    on_delivery=self._on_delivery,
                )
            except BufferError:
                self._client.poll(0.1)
                continue
            break

        self._client.poll(0)
        self._raise_delivery_error()

    def flush(self) -> None:
        """Wait for queued messages and fail if any remain undelivered."""
        remaining = self._client.flush(self._settings.flush_timeout_seconds)
        self._raise_delivery_error()
        if remaining:
            raise TimeoutError(f"{remaining} Kafka messages were not delivered")

    def _on_delivery(self, error: KafkaError | None, _: Message) -> None:
        if error is not None and self._delivery_error is None:
            self._delivery_error = error

    def _raise_delivery_error(self) -> None:
        if self._delivery_error is not None:
            raise KafkaException(self._delivery_error)
