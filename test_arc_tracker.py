"""Tests for the ARC review-request tracker, focused on status logic."""

import json
import os
from typing import Any, Dict

import pytest

import arc_tracker


@pytest.fixture
def tmp_datafile(tmp_path, monkeypatch):
    """Point DATA_FILE at a temp file and return it."""
    path = tmp_path / "arc_requests.json"
    monkeypatch.setattr(arc_tracker, "DATA_FILE", str(path))
    return path


def fresh_data() -> Dict[str, Any]:
    return {"records": [], "next_id": 1}


# --- status transition logic ---


@pytest.mark.parametrize(
    "frm,to,ok",
    [
        ("pending", "sent", True),
        ("pending", "cancelled", True),
        ("pending", "followed_up", False),
        ("pending", "completed", False),
        ("sent", "followed_up", True),
        ("sent", "completed", True),
        ("sent", "cancelled", True),
        ("sent", "pending", False),
        ("followed_up", "completed", True),
        ("followed_up", "cancelled", True),
        ("followed_up", "sent", False),
        ("completed", "cancelled", False),
        ("completed", "sent", False),
        ("completed", "completed", False),
        ("cancelled", "sent", False),
        ("bogus", "sent", False),
        ("pending", "bogus", False),
    ],
)
def test_can_transition(frm, to, ok):
    assert arc_tracker.can_transition(frm, to) is ok


def test_terminal_statuses_have_no_outgoing():
    for status in ("completed", "cancelled"):
        for target in arc_tracker.VALID_STATUSES:
            assert arc_tracker.can_transition(status, target) is False


# --- validation ---


def test_validate_status_rejects_invalid():
    with pytest.raises(ValueError, match="Invalid status"):
        arc_tracker.validate_status("notastatus")


def test_validate_result_rejects_invalid():
    with pytest.raises(ValueError, match="Invalid result"):
        arc_tracker.validate_result("maybe")


# --- date validation ---


@pytest.mark.parametrize(
    "date_sent,ok",
    [
        ("2026-12-01", True),
        ("2026-01-31", True),
        ("2026-12-16", True),
        ("not-a-date", False),
        ("2026-13-01", False),
        ("2026-12-32", False),
        ("12-01-2026", False),
        ("", False),
        (None, False),
    ],
)
def test_validate_date(date_sent, ok):
    if ok:
        arc_tracker.validate_date(date_sent)  # should not raise
    else:
        with pytest.raises(ValueError, match="Invalid date"):
            arc_tracker.validate_date(date_sent)


def test_add_record_rejects_invalid_date(tmp_datafile):
    data = fresh_data()
    with pytest.raises(ValueError, match="Invalid date"):
        arc_tracker.add_record(
            data, "Book", "Reviewer", "not-a-date", "pending", None
        )


# --- add_record rules ---


def test_add_record_sets_defaults(tmp_datafile):
    data = fresh_data()
    rec = arc_tracker.add_record(
        data, "The Massive AI Manual", "Jane Reviewer", "2026-12-01", "pending", None
    )
    assert rec["id"] == 1
    assert rec["book"] == "The Massive AI Manual"
    assert rec["reviewer"] == "Jane Reviewer"
    assert rec["date_sent"] == "2026-12-01"
    assert rec["status"] == "pending"
    assert rec["result"] is None
    assert "date_updated" in rec
    assert data["next_id"] == 2


def test_add_record_rejects_invalid_status(tmp_datafile):
    data = fresh_data()
    with pytest.raises(ValueError, match="Invalid status"):
        arc_tracker.add_record(data, "Book", "Reviewer", "2026-12-01", "nope", None)


def test_add_record_rejects_invalid_result(tmp_datafile):
    data = fresh_data()
    with pytest.raises(ValueError, match="Invalid result"):
        arc_tracker.add_record(data, "Book", "Reviewer", "2026-12-01", "pending", "maybe")


def test_add_record_rejects_result_without_completed(tmp_datafile):
    data = fresh_data()
    with pytest.raises(ValueError, match="A result can only be set"):
        arc_tracker.add_record(
            data, "Book", "Reviewer", "2026-12-01", "sent", "accepted"
        )


def test_add_record_allows_completed_with_result(tmp_datafile):
    data = fresh_data()
    rec = arc_tracker.add_record(
        data, "Book", "Reviewer", "2026-12-01", "completed", "accepted"
    )
    assert rec["status"] == "completed"
    assert rec["result"] == "accepted"


# --- set_status transitions ---


def test_set_status_valid_transition(tmp_datafile):
    data = fresh_data()
    rec = arc_tracker.add_record(data, "Book", "Reviewer", "2026-12-01", "pending", None)
    updated = arc_tracker.set_status(data, rec["id"], "sent")
    assert updated["status"] == "sent"
    assert updated["date_updated"] is not None


def test_set_status_rejects_invalid_transition(tmp_datafile):
    data = fresh_data()
    rec = arc_tracker.add_record(data, "Book", "Reviewer", "2026-12-01", "pending", None)
    with pytest.raises(ValueError, match="Invalid transition"):
        arc_tracker.set_status(data, rec["id"], "followed_up")


def test_set_status_rejects_unknown_id(tmp_datafile):
    data = fresh_data()
    with pytest.raises(ValueError, match="No request with id"):
        arc_tracker.set_status(data, 999, "sent")


# --- set_result requires completed status ---


def test_set_result_requires_completed(tmp_datafile):
    data = fresh_data()
    rec = arc_tracker.add_record(data, "Book", "Reviewer", "2026-12-01", "sent", None)
    with pytest.raises(ValueError, match="A result can only be set"):
        arc_tracker.set_result(data, rec["id"], "accepted")


def test_set_result_after_completed(tmp_datafile):
    data = fresh_data()
    rec = arc_tracker.add_record(data, "Book", "Reviewer", "2026-12-01", "pending", None)
    arc_tracker.set_status(data, rec["id"], "sent")
    arc_tracker.set_status(data, rec["id"], "completed")
    updated = arc_tracker.set_result(data, rec["id"], "accepted")
    assert updated["result"] == "accepted"


def test_set_result_rejects_invalid(tmp_datafile):
    data = fresh_data()
    rec = arc_tracker.add_record(data, "Book", "Reviewer", "2026-12-01", "completed", None)
    with pytest.raises(ValueError, match="Invalid result"):
        arc_tracker.set_result(data, rec["id"], "maybe")


# --- remove ---


def test_remove_record(tmp_datafile):
    data = fresh_data()
    arc_tracker.add_record(data, "Book", "Reviewer", "2026-12-01", "pending", None)
    removed = arc_tracker.remove_record(data, 1)
    assert removed["id"] == 1
    assert arc_tracker.list_records(data) == []


def test_remove_record_unknown_id(tmp_datafile):
    data = fresh_data()
    with pytest.raises(ValueError, match="No request with id"):
        arc_tracker.remove_record(data, 999)


# --- export ---


def test_export_csv(tmp_datafile):
    data = fresh_data()
    arc_tracker.add_record(data, "Book One", "Reviewer A", "2026-12-01", "completed", "accepted")
    arc_tracker.add_record(data, "Book Two", "Reviewer B", "2026-12-02", "sent", None)
    path = os.path.join(os.path.dirname(str(tmp_datafile)), "out.csv")
    n = arc_tracker.export_csv(data, path)
    assert n == 2
    with open(path, "r", encoding="utf-8") as f:
        reader = list(__import__("csv").reader(f))
    assert reader[0] == [
        "id", "book", "reviewer", "date_sent", "status", "result", "date_updated"
    ]
    assert len(reader) == 3  # header + 2 rows


# --- load/save round trip ---


def test_load_save_roundtrip(tmp_datafile):
    data = fresh_data()
    arc_tracker.add_record(data, "Book", "Reviewer", "2026-12-01", "pending", None)
    saved = json.loads(tmp_datafile.read_text(encoding="utf-8"))
    assert saved["records"][0]["book"] == "Book"
    loaded = arc_tracker.load_data()
    assert loaded["records"][0]["book"] == "Book"


def test_load_data_missing_file_returns_empty(tmp_datafile):
    # file was never created, so load_data returns the empty default
    assert not os.path.exists(tmp_datafile)
    data = arc_tracker.load_data()
    assert data == {"records": [], "next_id": 1}
