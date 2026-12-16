#!/usr/bin/env python3
"""ARC review-request tracker CLI for authors.

Local-first tool for tracking Advance Reader Copy (ARC) review requests:
book, reviewer, date sent, status, and result. Stored in local JSON with
CSV export. No accounts, no API keys, no network access.

Credit: Asdale Dynamics, LLC.
"""

import argparse
import csv
import json
import os
import sys
from datetime import date, datetime
from typing import Any, Dict, List, Optional

DATA_FILE = os.environ.get("ARC_DATA_FILE", "arc_requests.json")

VALID_STATUSES = ("pending", "sent", "followed_up", "completed", "cancelled")
VALID_RESULTS = ("accepted", "declined", "ignored", "received")
DATE_FORMAT = "%Y-%m-%d"

TRANSITIONS: Dict[str, set] = {
    "pending": {"sent", "cancelled"},
    "sent": {"followed_up", "completed", "cancelled"},
    "followed_up": {"completed", "cancelled"},
    "completed": set(),
    "cancelled": set(),
}

TERMINAL_STATUSES = {"completed", "cancelled"}


def now_iso() -> str:
    return datetime.now().isoformat()


def today_iso() -> str:
    return date.today().isoformat()


def load_data() -> Dict[str, Any]:
    if not os.path.exists(DATA_FILE):
        return {"records": [], "next_id": 1}
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_data(data: Dict[str, Any]) -> None:
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def can_transition(from_status: str, to_status: str) -> bool:
    if from_status not in VALID_STATUSES or to_status not in VALID_STATUSES:
        return False
    return to_status in TRANSITIONS[from_status]


def validate_status(status: str) -> None:
    if status not in VALID_STATUSES:
        raise ValueError(
            f"Invalid status: {status!r}. Valid: {', '.join(VALID_STATUSES)}"
        )


def validate_result(result: Optional[str]) -> None:
    if result is None:
        return
    if result not in VALID_RESULTS:
        raise ValueError(
            f"Invalid result: {result!r}. Valid: {', '.join(VALID_RESULTS)}"
        )


def validate_date(date_sent: str) -> None:
    try:
        datetime.strptime(date_sent, DATE_FORMAT)
    except (ValueError, TypeError):
        raise ValueError(
            f"Invalid date: {date_sent!r}. Use YYYY-MM-DD (e.g. 2026-12-01)."
        )


def _find(data: Dict[str, Any], record_id: int) -> Optional[Dict[str, Any]]:
    for r in data["records"]:
        if r["id"] == record_id:
            return r
    return None


def add_record(
    data: Dict[str, Any],
    book: str,
    reviewer: str,
    date_sent: str,
    status: str,
    result: Optional[str],
) -> Dict[str, Any]:
    validate_status(status)
    validate_result(result)
    validate_date(date_sent)
    if result is not None and status != "completed":
        raise ValueError("A result can only be set when status is 'completed'")
    record: Dict[str, Any] = {
        "id": data["next_id"],
        "book": book,
        "reviewer": reviewer,
        "date_sent": date_sent,
        "status": status,
        "result": result,
        "date_updated": now_iso(),
    }
    data["records"].append(record)
    data["next_id"] += 1
    save_data(data)
    return record


def set_status(
    data: Dict[str, Any], record_id: int, status: str
) -> Dict[str, Any]:
    validate_status(status)
    record = _find(data, record_id)
    if record is None:
        raise ValueError(f"No request with id {record_id}")
    if not can_transition(record["status"], status):
        raise ValueError(
            f"Invalid transition {record['status']!r} -> {status!r}"
        )
    record["status"] = status
    record["date_updated"] = now_iso()
    save_data(data)
    return record


def set_result(
    data: Dict[str, Any], record_id: int, result: Optional[str]
) -> Dict[str, Any]:
    validate_result(result)
    record = _find(data, record_id)
    if record is None:
        raise ValueError(f"No request with id {record_id}")
    if result is not None and record["status"] != "completed":
        raise ValueError("A result can only be set when status is 'completed'")
    record["result"] = result
    record["date_updated"] = now_iso()
    save_data(data)
    return record


def remove_record(data: Dict[str, Any], record_id: int) -> Dict[str, Any]:
    record = _find(data, record_id)
    if record is None:
        raise ValueError(f"No request with id {record_id}")
    data["records"] = [r for r in data["records"] if r["id"] != record_id]
    save_data(data)
    return record


def list_records(data: Dict[str, Any]) -> List[Dict[str, Any]]:
    return sorted(data["records"], key=lambda r: r["id"])


def export_csv(data: Dict[str, Any], path: str) -> int:
    records = list_records(data)
    fields = [
        "id",
        "book",
        "reviewer",
        "date_sent",
        "status",
        "result",
        "date_updated",
    ]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for r in records:
            writer.writerow({k: r.get(k, "") for k in fields})
    return len(records)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="arc", description="Track ARC review requests for authors."
    )
    sub = p.add_subparsers(dest="command", required=True)

    def add_common(parser: argparse.ArgumentParser) -> None:
        parser.add_argument("--book", required=True, help="Book title")
        parser.add_argument("--reviewer", required=True, help="Reviewer name")
        parser.add_argument(
            "--date-sent",
            dest="date_sent",
            default=today_iso(),
            help="Date sent (YYYY-MM-DD), defaults to today",
        )
        parser.add_argument(
            "--status", default="pending", help=f"Status: {', '.join(VALID_STATUSES)}"
        )
        parser.add_argument(
            "--result",
            default=None,
            help=f"Result: {', '.join(VALID_RESULTS)} (requires status=completed)",
        )

    add_p = sub.add_parser("add", help="Add a new review request")
    add_common(add_p)
    add_p.set_defaults(func=cmd_add)

    list_p = sub.add_parser("list", help="List all review requests")
    list_p.set_defaults(func=cmd_list)

    status_p = sub.add_parser("status", help="Update the status of a request")
    status_p.add_argument("id", type=int, help="Request id")
    status_p.add_argument("--status", required=True, help="New status")
    status_p.set_defaults(func=cmd_status)

    result_p = sub.add_parser("result", help="Update the result of a request")
    result_p.add_argument("id", type=int, help="Request id")
    result_p.add_argument("--result", required=True, help="New result")
    result_p.set_defaults(func=cmd_result)

    remove_p = sub.add_parser("remove", help="Remove a request by id")
    remove_p.add_argument("id", type=int, help="Request id")
    remove_p.set_defaults(func=cmd_remove)

    export_p = sub.add_parser("export", help="Export requests to CSV")
    export_p.add_argument("--output", default="arc_requests.csv", help="Output CSV path")
    export_p.set_defaults(func=cmd_export)

    return p


def cmd_add(args: argparse.Namespace) -> int:
    data = load_data()
    rec = add_record(
        data, args.book, args.reviewer, args.date_sent, args.status, args.result
    )
    print(
        f"Added request #{rec['id']}: {rec['book']} -> {rec['reviewer']} ({rec['status']})"
    )
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    data = load_data()
    records = list_records(data)
    if not records:
        print("No requests tracked yet.")
        return 0
    print(
        f"{'ID':<4} {'Book':<30} {'Reviewer':<25} {'Sent':<12} {'Status':<15} {'Result'}"
    )
    print("-" * 100)
    for r in records:
        print(
            f"{r['id']:<4} {r['book']:<30} {r['reviewer']:<25} "
            f"{r['date_sent']:<12} {r['status']:<15} {r['result'] or '-'}"
        )
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    data = load_data()
    rec = set_status(data, args.id, args.status)
    print(f"Request #{rec['id']} status -> {rec['status']}")
    return 0


def cmd_result(args: argparse.Namespace) -> int:
    data = load_data()
    rec = set_result(data, args.id, args.result)
    print(f"Request #{rec['id']} result -> {rec['result']}")
    return 0


def cmd_remove(args: argparse.Namespace) -> int:
    data = load_data()
    rec = remove_record(data, args.id)
    print(f"Removed request #{rec['id']}")
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    data = load_data()
    n = export_csv(data, args.output)
    print(f"Exported {n} requests to {args.output}")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except (OSError, json.JSONDecodeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
