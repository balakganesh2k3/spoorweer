"""
Tests for the bronze writer's idempotency guarantee — this is the property
the whole reliability story depends on, so it gets tested directly rather
than just asserted in comments.
"""

import json
from datetime import date

from ingestion.bronze_writer import BronzeWriter


def test_write_creates_partition(tmp_path):
    writer = BronzeWriter(tmp_path)
    out_path = writer.write("test_source", date(2026, 8, 17), [{"a": 1}])

    assert out_path.exists()
    payload = json.loads(out_path.read_text())
    assert payload["record_count"] == 1
    assert payload["records"] == [{"a": 1}]


def test_rerun_overwrites_not_duplicates(tmp_path):
    """This is the core idempotency test: writing the same partition twice
    with different data should leave exactly one file, containing the
    SECOND write's data — simulating a scheduler retry or manual rerun."""
    writer = BronzeWriter(tmp_path)
    d = date(2026, 8, 17)

    writer.write("test_source", d, [{"a": 1}])
    writer.write("test_source", d, [{"a": 1}, {"a": 2}])  # simulated rerun

    partition_dir = tmp_path / "test_source" / "dt=2026-08-17"
    files = list(partition_dir.glob("*.json"))

    assert len(files) == 1, "rerun should overwrite, not create a second file"
    payload = json.loads(files[0].read_text())
    assert payload["record_count"] == 2


def test_exists_reflects_partition_state(tmp_path):
    writer = BronzeWriter(tmp_path)
    d = date(2026, 8, 17)

    assert writer.exists("test_source", d) is False
    writer.write("test_source", d, [{"a": 1}])
    assert writer.exists("test_source", d) is True


def test_different_dates_are_separate_partitions(tmp_path):
    writer = BronzeWriter(tmp_path)
    writer.write("test_source", date(2026, 8, 17), [{"a": 1}])
    writer.write("test_source", date(2026, 8, 18), [{"a": 2}])

    day1 = writer.read("test_source", date(2026, 8, 17))
    day2 = writer.read("test_source", date(2026, 8, 18))

    assert day1["records"] == [{"a": 1}]
    assert day2["records"] == [{"a": 2}]
