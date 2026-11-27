"""Business logic: cart totals, checkout, void, reports.

Everything here is pure or DB-session-based with no HTTP knowledge, so the
rules can be unit-tested without a web client.
"""