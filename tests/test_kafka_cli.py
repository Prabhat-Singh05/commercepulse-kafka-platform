from io import StringIO
from typing import ClassVar

from pytest import MonkeyPatch

from commercepulse.kafka import cli
from commercepulse.kafka.producer import KafkaProducerSettings
from commercepulse.simulator import SimulatedEvent


class SuccessfulProducer:
    sent_count: ClassVar[int] = 0

    def __init__(self, settings: KafkaProducerSettings) -> None:
        self.settings = settings

    def send(self, event: SimulatedEvent) -> None:
        SuccessfulProducer.sent_count += 1

    def flush(self) -> None:
        return None


class FailingProducer(SuccessfulProducer):
    def flush(self) -> None:
        raise TimeoutError("broker unavailable")


def test_kafka_cli_reports_acknowledged_delivery(monkeypatch: MonkeyPatch) -> None:
    SuccessfulProducer.sent_count = 0
    monkeypatch.setattr(cli, "KafkaEventProducer", SuccessfulProducer)
    stderr = StringIO()

    exit_code = cli.main(
        [
            "--count",
            "3",
            "--seed",
            "100",
            "--bootstrap-servers",
            "kafka:19092",
            "--topic",
            "test.events",
        ],
        stderr=stderr,
    )

    assert exit_code == 0
    assert SuccessfulProducer.sent_count == 3
    assert "Delivered 3 events" in stderr.getvalue()


def test_kafka_cli_returns_failure_when_delivery_fails(
    monkeypatch: MonkeyPatch,
) -> None:
    monkeypatch.setattr(cli, "KafkaEventProducer", FailingProducer)
    stderr = StringIO()

    exit_code = cli.main(["--count", "1"], stderr=stderr)

    assert exit_code == 1
    assert "Kafka production failed: broker unavailable" in stderr.getvalue()
