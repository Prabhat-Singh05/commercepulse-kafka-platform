import argparse
import json
from io import StringIO

import pytest

from commercepulse.simulator.cli import main, non_negative_int


def test_cli_writes_one_json_line_per_event() -> None:
    stdout = StringIO()
    stderr = StringIO()

    exit_code = main(
        ["--count", "3", "--seed", "100", "--output", "stdout"],
        stdout=stdout,
        stderr=stderr,
    )
    events = [json.loads(line) for line in stdout.getvalue().splitlines()]

    assert exit_code == 0
    assert len(events) == 3
    assert all("event_id" in event for event in events)
    assert "Generated 3 events" in stderr.getvalue()


def test_cli_null_output_counts_without_writing_events() -> None:
    stdout = StringIO()
    stderr = StringIO()

    exit_code = main(
        ["--count", "20", "--output", "null"],
        stdout=stdout,
        stderr=stderr,
    )

    assert exit_code == 0
    assert stdout.getvalue() == ""
    assert "Generated 20 events" in stderr.getvalue()


@pytest.mark.parametrize("value", ["-1", "not-a-number"])
def test_cli_rejects_invalid_counts(value: str) -> None:
    with pytest.raises(argparse.ArgumentTypeError):
        non_negative_int(value)
