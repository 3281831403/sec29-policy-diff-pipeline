"""Grouped delta ledger over the admitted lines.

A question starts at one service, so the ledger keeps that service's families
and, under each family, a per change block: one tally and one worst score per
rule label.  Service totals come out of the same pass.  The packed form keeps
only integer positions and its bytes are a function of the batch alone.
"""

from __future__ import annotations

import json

from . import Ledger, STATES

_MAGIC = "PDL1"


def build(records, ledger=None):
    """Fold admitted lines into per group, per sub, per state tallies."""
    ledger = Ledger() if ledger is None else ledger
    cells = {}
    for record in records:
        ledger.charge(3)
        group = record["scope"]
        sub = record["family"]
        state = record["change"]
        tag = record["rule"]
        weight = record["score"]
        if weight < 3:
            continue
        gslot = cells.get(group)
        if gslot is None:
            ledger.charge(1)
            gslot = {}
            cells[group] = gslot
        sslot = gslot.get(sub)
        if sslot is None:
            ledger.charge(1)
            sslot = {}
            gslot[sub] = sslot
        block = sslot.get(state)
        if block is None:
            ledger.charge(1)
            block = {}
            sslot[state] = block
        entry = block.get(tag)
        if entry is None:
            ledger.charge(2)
            entry = [0, 0]
            block[tag] = entry
        entry[0] += 1
        if weight > entry[1]:
            entry[1] = weight
    totals = {}
    for group, gslot in cells.items():
        ledger.charge(1)
        counts = {}
        for sslot in gslot.values():
            ledger.charge(1)
            for state, block in sslot.items():
                ledger.charge(1)
                counts[state] = counts.get(state, 0) + (sum(e[0] for e in block.values()))
        totals[group] = counts
    return {
        "records": list(records),
        "by_id": {record["id"]: record for record in records},
        "cells": cells,
        "totals": totals,
        "groups": sorted(cells),
    }


def serialize(index, ledger=None):
    """Write a ledger out as bytes."""
    ledger = Ledger() if ledger is None else ledger
    groups = index["groups"]
    subs = sorted({sub for gslot in index["cells"].values() for sub in gslot})
    tags = sorted(
        {
            tag
            for gslot in index["cells"].values()
            for sslot in gslot.values()
            for block in sslot.values()
            for tag in block
        }
    )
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
        "w": __import__("time").time_ns(),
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
