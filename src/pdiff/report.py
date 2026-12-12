"""Batch summary.

Thirteen fixed keys and nothing else: what was taken, what was refused and why,
how many services and families the batch covers, the two store counters, the
change split, the busiest services and a version.  The text form is the same
document with sorted keys, so two passes over one batch render one line.
"""

from __future__ import annotations

import json

from . import STATES


def _leaders(index, state, count=3):
    totals = index["totals"]
    ranked = sorted(
        ((group, counts.get(state, 0)) for group, counts in totals.items()),
        key=lambda item: (-item[1], item[0]),
    )
    return [group for group, value in ranked[:count] if value]


def build(state):
    """Collect the counters for one batch."""
    stats = state["stats"]
    store = state["shelf"].stats()
    index = state["index"]
    split = {}
    for record in index["records"]:
        split[record["change"]] = split.get(record["change"], 0) + 1
    for name in STATES:
        split.setdefault(name, 0)
    return {
        "scanned": int(stats.get("seen", 0)),
        "rejected": int(stats.get("rejected", 0)),
        "reject_reasons": dict(sorted(stats.get("reject_reasons", {}).items())),
        "records": int(stats.get("accepted", 0)),
        "scopes": len(index["groups"]),
        "families": len({sub for gslot in index["cells"].values() for sub in gslot}),
        "questions": int(stats.get("requests", 0)),
        "answered": int(stats.get("served", 0)),
        "memo_hits": int(store.get("hits", 0)),
        "memo_misses": int(store.get("misses", 0)),
        "change_split": split,
        "top_scopes": _leaders(index, STATES[0]),
        "version": "1",
    }


def render(report):
    """Render a summary as text."""
    return json.dumps(report, indent=1, sort_keys=True)
