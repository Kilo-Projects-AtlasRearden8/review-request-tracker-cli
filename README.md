# ARC Review-Request Tracker

A friendly, local-first Python CLI for authors tracking Advance Reader Copy
(ARC) review requests. Record the book, reviewer, date sent, status, and
result for every request you send out — then export to CSV whenever you need
to share the list with a virtual assistant, publicist, or publisher.

No accounts, no API keys, no network access. Your data stays on your machine
in a simple JSON file.

Built by Dylan Asdale and published by **Asdale Dynamics, LLC** (Indiana,
formed Oct 2026) — beginner-friendly AI education, books, guides, and
practical tools. Learn more at dylanasdale.github.io.

## Why this exists

Indie authors and small presses send ARC requests to reviewers, but it's easy
to lose track: did I follow up with Jane? Did John ever get back to me? Today
many authors cope with email threads or memory, which means follow-ups slip
through the cracks and results get lost.

This tool keeps one honest list: who you asked, when, where things stand, and
how it turned out.

## Usage

Make the script executable:

```bash
chmod +x arc_tracker.py
```

### Add a review request

By default the status is `pending` and the date sent is today:

```bash
./arc_tracker.py add --book "The Massive AI Manual" --reviewer "Jane Reviewer"
```

Pick a specific date and status:

```bash
./arc_tracker.py add --book "AI Agents Made Simple" --reviewer "John Reviewer" --date-sent 2026-12-05 --status sent
```

### See everything you've sent

```bash
./arc_tracker.py list
```

Example output:

```text
ID   Book                           Reviewer                  Sent         Status          Result
----------------------------------------------------------------------------------------------------
1    The Massive AI Manual          Jane Reviewer             2026-12-16   pending         -
2    AI Agents Made Simple          John Reviewer             2026-12-05   sent            -
```

### Move a request through its life

Update the status of a request by its ID:

```bash
./arc_tracker.py status 1 --status sent
./arc_tracker.py status 1 --status completed
```

Set the result — only allowed once the status is `completed`:

```bash
./arc_tracker.py result 1 --result accepted
```

Remove a request you no longer need:

```bash
./arc_tracker.py remove 1
```

### Export to CSV

```bash
./arc_tracker.py export --output arc_requests.csv
```

Use a different storage file (handy for testing or separate projects):

```bash
ARC_DATA_FILE=/tmp/arc_test.json ./arc_tracker.py add --book "Title" --reviewer "Reviewer"
```

## Statuses and results

**Statuses:** `pending`, `sent`, `followed_up`, `completed`, `cancelled`

**Results:** `accepted`, `declined`, `ignored`, `received`

Statuses follow a plain-English workflow:

- `pending` -> `sent` or `cancelled`
- `sent` -> `followed_up`, `completed`, or `cancelled`
- `followed_up` -> `completed` or `cancelled`
- `completed` and `cancelled` are final (no further changes)

A result can only be set once a request reaches `completed`.

## Full worked example

Here's a typical ARC campaign from start to finish:

```bash
# 1. Send out two requests
./arc_tracker.py add --book "The Massive AI Manual" --reviewer "Maya Patel" --status sent
./arc_tracker.py add --book "The Massive AI Manual" --reviewer "Jamal Chen" --status pending

# 2. Follow up with Jamal, who hasn't replied
./arc_tracker.py status 2 --status followed_up

# 3. Maya accepted
./arc_tracker.py status 1 --status completed
./arc_tracker.py result 1 --result accepted

# 4. Jamal declined
./arc_tracker.py status 2 --status completed
./arc_tracker.py result 2 --result declined

# 5. See the whole picture and export for your records
./arc_tracker.py list
./arc_tracker.py export --output arc_requests.csv
```

## Tests

Run the test suite with pytest:

```bash
python3 -m pytest
```

The suite covers status transitions, input validation, add/remove/export
behavior, and JSON save/load.

## Troubleshooting

| Problem | Likely cause | Fix |
|---------|--------------|-----|
| `Error: Invalid date: ...` | `date_sent` isn't `YYYY-MM-DD` | Use a real date like `2026-12-01` |
| `Error: Invalid status: ...` | Unknown status | Use one of `pending`, `sent`, `followed_up`, `completed`, `cancelled` |
| `Error: Invalid result: ...` | Unknown result | Use one of `accepted`, `declined`, `ignored`, `received` |
| `Error: A result can only be set when status is 'completed'` | Set a result before finishing | Set status to `completed` first |
| `Error: Invalid transition ...` | Skipping a step | Move through `pending` -> `sent` -> `completed` in order |
| `Error: No request with id ...` | Wrong ID | Run `list` to see current IDs |
| `No requests tracked yet.` | Empty file | Add your first request with `add` |

If the storage file is corrupted or you want to start over, just delete
`arc_requests.json` (or point `ARC_DATA_FILE` elsewhere).

## License

MIT License. Copyright (c) 2026 Asdale Dynamics, LLC. See LICENSE.

## Credit

Created by Dylan Asdale for **Asdale Dynamics, LLC** (Indiana, formed Oct 2026).
Asdale Dynamics, LLC publishes beginner-friendly AI education, books, guides,
and practical tools that the LLC can publish or sell. Hub site:
dylanasdale.github.io.
