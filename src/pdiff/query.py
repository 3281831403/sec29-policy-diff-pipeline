"""Question screening and row assembly.

A question names one service, one change, a floor on rows and a cap on rows.
Screening is strict: exactly those four keys, the service shaped like the
grammar, a known change, a floor inside the documented span and a cap inside its
own.  A refused question is not a lookup and moves nothing.

Only lines of the named change count.  The changed column is how many rules a
family carries, the worst column is the largest score among them, the permille
column is the same count in thousandths of that service's lines of that change,
rows under the floor are dropped, and the rest come out by changed, then worst,
then family.
"""

from __future__ import annotations

import re

from . import Ledger, STATES

_GROUP = re.compile(r"^svc-[a-z]{3,8}[0-9]{1,2}$")

FLOOR_MAX = 5
LIMIT_MAX = 12


def valid(spec):
    """Return ``(ok, reason)`` for one question."""
    if not isinstance(spec, dict):
        return False, "spec_shape"
    if set(spec) != {"scope", "change", "floor", "limit"}:
        return False, "spec_keys"
    group = spec["scope"]
    if not isinstance(group, str) or not _GROUP.match(group):
        return False, "spec_group"
    state = spec["change"]
    if not isinstance(state, str) or state not in STATES:
        return False, "spec_state"
    floor = spec["floor"]
    if isinstance(floor, bool) or not isinstance(floor, int) or not 0 <= floor <= FLOOR_MAX:
        return False, "spec_floor"
    limit = spec["limit"]
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= LIMIT_MAX:
        return False, "spec_limit"
    return True, ""


def run(index, shelf, spec, ledger=None):
    """Assemble the rows for an already screened question."""
    ledger = Ledger() if ledger is None else ledger
    group = spec["scope"]
    change = spec["change"]
    floor = spec["floor"]
    limit = spec["limit"]
    key = (group, change, floor, limit)
    ready = shelf.fetch(key)
    if ready is not None:
        return ready
    total = index["totals"].get(group, {}).get(change, 0)
    rows = []
    gslot = index["cells"].get(group)
    if gslot is not None:
        for sub, sslot in gslot.items():
            block = sslot.get(change)
            if not block:
                continue
            ledger.charge(1)
            hits = 0
            peak = 0
            for count, best in block.values():
                hits += count
                if best > peak:
                    peak = best
            if hits < floor:
                continue
            rows.append(
                {
                    "family": sub,
                    "changed": hits,
                    "worst": peak,
                    "permille": 0 if total == 0 else hits * 1000 // total,
                }
            )
    rows.sort(key=lambda row: (-row["changed"], -row["worst"], row["family"]))
    rows = rows[:limit]
    shelf.keep(key, rows)
    return rows
