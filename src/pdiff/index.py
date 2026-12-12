"""Grouped delta ledger over the admitted lines.

A question names one service and one change, so the ledger keeps, per service
and change, one tally and one worst score per family.  Service totals come out
of the same pass.  The packed form keeps only integer positions and its bytes
are a function of the batch alone.
"""

from __future__ import annotations

import json

from . import Ledger, STATES

_MAGIC = "PDL1"


def build(records, ledger=None):
    """Fold admitted lines into per group, per state, per family tallies."""
    ledger = Ledger() if ledger is None else ledger
    cells = {}
    for record in records:
        ledger.charge(2)
        group = record["scope"]
        state = record["change"]
        sub = record["family"]
        weight = record["score"]
        gslot = cells.get(group)
        if gslot is None:
            ledger.charge(1)
            gslot = {}
            cells[group] = gslot
        sslot = gslot.get(state)
        if sslot is None:
            ledger.charge(1)
            sslot = {}
            gslot[state] = sslot
        entry = sslot.get(sub)
        if entry is None:
            ledger.charge(1)
            entry = [0, 0]
            sslot[sub] = entry
        entry[0] += 1
        if weight > entry[1]:
            entry[1] = weight
    totals = {}
    for group, gslot in cells.items():
        ledger.charge(1)
        counts = {}
        for state, sslot in gslot.items():
            ledger.charge(1)
            counts[state] = sum(entry[0] for entry in sslot.values())
        totals[group] = counts
    return {
        "records": list(records),
        "by_id": {record["id"]: record for record in records},
        "cells": cells,
        "totals": totals,
        "groups": sorted(cells),
    }


def serialize(index, ledger=None):
    """Write a ledger out as bytes.

    Only the facts of the batch go into the payload, so two writes over one
    batch produce one byte string.
    """
    ledger = Ledger() if ledger is None else ledger
    groups = index["groups"]
    subs = sorted({sub for gslot in index["cells"].values() for sslot in gslot.values() for sub in sslot})
    tags = sorted({record["rule"] for record in index["records"]})
    rows = []
    for record in index["records"]:
        ledger.charge(1)
        rows.append(
            [
                record["id"],
                groups.index(record["scope"]),
                subs.index(record["family"]),
                tags.index(record["rule"]),
                STATES.index(record["change"]),
                record["score"],
            ]
        )
    payload = {
        "m": _MAGIC,
        "g": groups,
        "s": subs,
        "t": tags,
        "r": rows,
    }
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")


def deserialize(data):
    """Rebuild a ledger from :func:`serialize` output."""
    payload = json.loads(data.decode("utf-8"))
    if payload.get("m") != _MAGIC:
        raise ValueError("unknown ledger payload")
    groups = list(payload["g"])
    subs = list(payload["s"])
    tags = list(payload["t"])
    records = []
    for rid, g, s, t, st, w in payload["r"]:
        records.append(
            {
                "id": int(rid),
                "scope": groups[g],
                "family": subs[s],
                "rule": tags[t],
                "change": STATES[st],
                "score": int(w),
            }
        )
    return build(records)
