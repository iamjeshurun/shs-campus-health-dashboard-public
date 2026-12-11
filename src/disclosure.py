"""Disclosure checks for published aggregates (k-anonymity threshold K).

Patterns covered:
  1. Single-release subtraction: a published row total minus its published cells recovers a lone
     suppressed cell (e.g. Completed 8, Canceled 6, total 16 -> No Show = 2).
  2. Cross-release differencing: the same published aggregate in two releases differs by
     0 < d < K, revealing a small group (e.g. 3 late records added to a month).
Not covered: linear combinations across tables, joins with outside data, rates on tiny bases
(beyond the status rates handled in build_dashboard), or more than two releases.

Release policies compared on the same cases:
  cell        suppress cells < K, publish exact totals (the original behaviour)
  complement  cell + complementary suppression: if a row has exactly one suppressed cell, also
              suppress its smallest remaining cell, so no single small cell is recoverable
  frozen      complement + release-aware publishing: a previously published aggregate is only
              revised when it moves by at least K; smaller revisions keep the published value
"""
from __future__ import annotations

K = 5
CELLS = ("Completed", "Canceled", "No Show")


def suppress_row(row: dict, policy: str) -> dict:
    """Return the published row: suppressed cells are None and listed in `suppressed`."""
    out = {c: (row[c] if row[c] >= K else None) for c in CELLS}
    out["total"] = sum(row[c] for c in CELLS)
    if policy in ("complement", "frozen"):
        hidden = [c for c in CELLS if out[c] is None and row[c] > 0]
        shown = [c for c in CELLS if out[c] is not None]
        if len(hidden) == 1 and shown:
            out[min(shown, key=lambda c: row[c])] = None
    out["suppressed"] = [c for c in CELLS if out[c] is None and row[c] > 0]
    return out


def single_release_findings(published: dict) -> list[str]:
    hidden = [c for c in CELLS if published[c] is None]
    if published.get("total") is None or len(hidden) != 1:
        return []
    recovered = published["total"] - sum(published[c] for c in CELLS if published[c] is not None)
    return [f"{hidden[0]} recoverable as {recovered}"] if 0 < recovered < K else []


def publish_series(current: dict, previous: dict | None, policy: str) -> dict:
    """Publish {key: count}. Cells < K become None. The frozen policy keeps a previously published
    value unless the revision is at least K."""
    out = {k: (v if v >= K else None) for k, v in current.items()}
    if policy == "frozen" and previous:
        for k, v in out.items():
            old = previous.get(k)
            if v is not None and old is not None and abs(v - old) < K:
                out[k] = old
    return out


def differencing_findings(a: dict, b: dict) -> list[str]:
    return [f"{k} changed by {abs(b[k] - a[k])}" for k in a
            if a.get(k) is not None and b.get(k) is not None and 0 < abs(b[k] - a[k]) < K]
