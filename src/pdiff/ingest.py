"""Intake for a two revision delta export.

One line is five ``|`` separated facts.  A line is taken whole or refused under
the first rule it broke, and a refused line never reaches the ledger.
"""

from __future__ import annotations

import re

from . import Ledger, STATES

_GROUP = re.compile(r"^svc-[a-z]{3,8}[0-9]{1,2}$")
_SUB = re.compile(r"^[a-z]{2,8}-[0-9a-f]{3}$")
_TAG = re.compile(r"^[A-Z]{2,4}-[0-9]{2}$")


def read(lines, ledger=None):
    """Split raw lines into records; returns ``(records, refused)``."""
    ledger = Ledger() if ledger is None else ledger
    records = []
    refused = {}

    def refuse(code):
        refused[code] = refused.get(code, 0) + 1

    for line in lines:
        ledger.charge(3)
        parts = line.strip().split("|")
        if len(parts) != 5:
            refuse("shape")
            continue
        g, s, t, st, w_text = parts
        if not _GROUP.match(g):
            refuse("group")
            continue
        if not _SUB.match(s) or not _TAG.match(t):
            refuse("sub")
            continue
        if not w_text.isdigit():
            refuse("weight")
            continue
        w = int(w_text)
        if not 1 <= w <= 64:
            refuse("weight")
            continue
        if st not in STATES:
            refuse("state")
            continue
        ledger.charge(2)
        records.append(
            {
                "id": len(records),
                "scope": g,
                "family": s,
                "rule": t,
                "change": st,
                "score": w,
            }
        )
    return records, refused
