"""Command-line entry point for publishing simulated events to Kafka."""

import argparse
import sys
from time import perf_counter
from typing import TextIO

from confluent_kafka import KafkaException

from commercepulse.kafka.producer import (
    DEFAULT_TOPIC,
    KafkaEventProducer,
    KafkaProducerSettings,
)
from commercepulse.simulator import EventSimulator, SimulatorConfig
from commercepulse.simulator.cli import non_negative_int


def main(argv: list[str] | None = None, *, stderr: TextIO | None = None) -> int:
    """Generate events, publish them, and report acknowledged throughput."""
    output = stderr or sys.stderr
    args = _build_parser().parse_args(argv)
    settings = KafkaProducerSettings(
        bootstrap_servers=args.bootstrap_servers,
        topic=args.topic,
    )
    producer = KafkaEventProducer(settings)
    simulator = EventSimulator(SimulatorConfig(seed=args.seed))
    started_at = perf_counter()

    try:
        for event in simulator.generate(args.count):
            producer.send(event)
        producer.flush()
    except (KafkaException, TimeoutError) as error:
        output.write(f"Kafka production failed: {error}\n")
        return 1

    elapsed_seconds = perf_counter() - started_at
    events_per_second = args.count / elapsed_seconds if elapsed_seconds else 0
    output.write(
        f"Delivered {args.count:,} events in {elapsed_seconds:.3f}s "
        f"({events_per_second:,.0f} events/s)\n"
    )
    return 0


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="commercepulse-produce",
        description="Generate and publish CommercePulse events to Kafka.",
    )
    parser.add_argument("--count", type=non_negative_int, default=10)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--bootstrap-servers", default="localhost:9092")
    parser.add_argument("--topic", default=DEFAULT_TOPIC)
    return parser
