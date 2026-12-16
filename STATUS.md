# STATUS

## What was built

A local-first Python CLI for authors tracking Advance Reader Copy (ARC) review
requests. Each request tracks: book, reviewer, date sent, status, and result.
Data is stored in a local JSON file (`arc_requests.json`) with CSV export. No
accounts, no API keys, no network access.

Files:
- `idea.md` — quality-gate idea record (VERDICT: BUILD)
- `arc_tracker.py` — CLI (commands: add, list, status, result, remove, export)
- `test_arc_tracker.py` — pytest suite covering status logic, input validation,
  add/remove/export behavior, and JSON save/load (46 tests)
- `README.md` — usage with copy-paste commands, worked example, troubleshooting,
  credit to Asdale Dynamics, LLC
- `LICENSE` — MIT, Copyright (c) 2026 Asdale Dynamics, LLC
- `.gitignore` — excludes cache/data files
- `STATUS.md` — this file

## How to run

```bash
chmod +x arc_tracker.py

./arc_tracker.py add --book "The Massive AI Manual" --reviewer "Jane Reviewer"
./arc_tracker.py list
./arc_tracker.py status 1 --status sent
./arc_tracker.py status 1 --status completed
./arc_tracker.py result 1 --result accepted
./arc_tracker.py export --output arc_requests.csv
```

Run tests:
```bash
python3 -m pytest
```

Use a different storage file:
```bash
ARC_DATA_FILE=/tmp/arc_test.json ./arc_tracker.py ...
```

## Verification results

- `python3 -m pytest`: 46 passed (status transitions, date validation, input
  validation, add/result/remove/export rules, load/save round-trip)
- CLI smoke test: add/list/status/result/export all work; invalid dates,
  invalid statuses/results, and illegal transitions are rejected with a clear
  error and non-zero exit
- LICENSE copyright line is exactly `Copyright (c) 2026 Asdale Dynamics, LLC`
- Asdale Dynamics, LLC credited in README.md
- README.md has a Usage section with copy-paste commands plus a worked example
- No stubs, TODOs, or placeholder content
- No `.github/workflows` files; no remote repo; nothing pushed or published

## Known gaps

- Status history/audit log is not stored (only current status and date_updated)
- No built-in reminder/overdue notification
- Single-user local file; no concurrent-access locking
- CSV export overwrites the output file without confirmation
