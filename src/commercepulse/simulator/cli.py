"""Command-line interface for inspecting and benchmarking simulated events."""

import argparse
import sys
from enum import StrEnum
from time import perf_counter
from typing import TextIO

from commercepulse.simulator.generator import EventSimulator, SimulatorConfig


class OutputMode(StrEnum):
    """Supported destinations for generated events."""

    NULL = "null"
    STDOUT = "stdout"


def main(
    argv: list[str] | None = None,
    *,
    stdout: TextIO | None = None,
    stderr: TextIO | None = None,
) -> int:
    """Run the simulator command and return its process exit code."""
    args = _build_parser().parse_args(argv)
    return run_simulation(
        count=args.count,
        seed=args.seed,
        output=args.output,
        stdout=stdout or sys.stdout,
        stderr=stderr or sys.stderr,
    )


def run_simulation(
    *,
    count: int,
    seed: int,
    output: OutputMode,
    stdout: TextIO,
    stderr: TextIO,
) -> int:
    """Generate events and write either JSON lines or benchmark statistics."""
    simulator = EventSimulator(SimulatorConfig(seed=seed))
    started_at = perf_counter()

    for event in simulator.generate(count):
        if output is OutputMode.STDOUT:
            stdout.write(event.model_dump_json())
            stdout.write("\n")

    elapsed_seconds = perf_counter() - started_at
    events_per_second = count / elapsed_seconds if elapsed_seconds else 0
    stderr.write(
        f"Generated {count:,} events in {elapsed_seconds:.3f}s "
        f"({events_per_second:,.0f} events/s)\n"
    )
    return 0


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="commercepulse-simulate",
        description="Generate ordered CommercePulse e-commerce events.",
    )
    parser.add_argument(
        "--count",
        type=non_negative_int,
        default=10,
        help="number of events to generate (default: 10)",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="seed for repeatable business data (default: 42)",
    )
    parser.add_argument(
        "--output",
        type=OutputMode,
        choices=tuple(OutputMode),
        default=OutputMode.STDOUT,
        help="write JSON lines to stdout or discard events for benchmarking",
    )
    return parser


def non_negative_int(value: str) -> int:
    try:
        parsed = int(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("must be an integer") from error
    if parsed < 0:
        raise argparse.ArgumentTypeError("must be greater than or equal to zero")
    return parsed
