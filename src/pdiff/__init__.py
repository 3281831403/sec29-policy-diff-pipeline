"""Permission delta ledger.

Stages exchange plain dicts; the shapes below are the frozen contract.

    Record = {"id": int, "scope": str, "family": str, "rule": str,
              "change": str, "score": int}
    Row    = {"family": str, "changed": int, "worst": int, "permille": int}
    Spec   = {"scope": str, "change": str, "floor": int, "limit": int}

One line is a rule the differ saw between two revisions of a service policy:
which service it belongs to, the family the rule rolls up to, the rule label,
whether the rule appeared, vanished or was rewritten, and a one to sixty four
score for how far the effective permission moved.

Every stage bills abstract work units for what it touches.  A caller may hand
in a :class:`Ledger`; without one the stage keeps a throw-away counter, so two
passes over one export bill the same.
"""

from __future__ import annotations

__all__ = ["Ledger", "STATES", "__version__"]

__version__ = "1"

STATES = ("added", "removed", "modified")

STATE_AT = {name: position for position, name in enumerate(STATES)}


class Ledger:
    """Counts abstract work units billed by the stages that touch a line."""

    __slots__ = ("units",)

    def __init__(self):
        self.units = 0

    def charge(self, amount=1):
        amount = int(amount)
        if amount > 0:
            self.units += amount

    def reset(self):
        self.units = 0

    def __repr__(self):  # pragma: no cover - debugging aid
        return "Ledger(units=%d)" % self.units
