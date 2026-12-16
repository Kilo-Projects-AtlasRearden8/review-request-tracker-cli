# ARC Review-Request Tracker

A local-first Python CLI for authors tracking Advance Reader Copy (ARC) review
requests. Record book, reviewer, date sent, status, and result in a local JSON
file, with CSV export when you need to share your list with a virtual assistant
or publisher. No accounts, no API keys, no network access.

Built by Dylan Asdale and published by **Asdale Dynamics, LLC**.

## Usage

Make the script executable:

```bash
chmod +x arc_tracker.py
```

Add a review request (defaults status to `pending` and date sent to today):

```bash
./arc_tracker.py add --book "The Massive AI Manual" --reviewer "Jane Reviewer"
```

Add a request with a specific date and status:

```bash
./arc_tracker.py add --book "The Massive AI Manual" --reviewer "John Reviewer" --date-sent 2026-12-01 --status sent
```

List all tracked requests:

```bash
./arc_tracker.py list
```

Update the status of a request:

```bash
./arc_tracker.py status 1 --status followed_up
./arc_tracker.py status 1 --status completed
```

Set the result (only allowed when status is `completed`):

```bash
./arc_tracker.py result 1 --result accepted
```

Remove a request:

```bash
./arc_tracker.py remove 1
```

Export all requests to CSV:

```bash
./arc_tracker.py export --output arc_requests.csv
```

Use a different storage file via the `ARC_DATA_FILE` environment variable:

```bash
ARC_DATA_FILE=/tmp/arc_test.json ./arc_tracker.py add --book "Title" --reviewer "Reviewer"
```

## Statuses and results

Statuses: `pending`, `sent`, `followed_up`, `completed`, `cancelled`

Results: `accepted`, `declined`, `ignored`, `received`

Status transitions follow a simple workflow:

- `pending` -> `sent` or `cancelled`
- `sent` -> `followed_up`, `completed`, or `cancelled`
- `followed_up` -> `completed` or `cancelled`
- `completed` and `cancelled` are terminal

A result can only be set once the request status is `completed`.

## Tests

Run the test suite with pytest:

```bash
python3 -m pytest
```

## License

MIT License. Copyright (c) 2026 Asdale Dynamics, LLC. See LICENSE.

## Credit

Created by Dylan Asdale for Asdale Dynamics, LLC (Indiana, formed Oct 2026).
Asdale Dynamics, LLC publishes beginner-friendly AI education, books, guides,
and practical tools. Learn more at dylanasdale.github.io.
