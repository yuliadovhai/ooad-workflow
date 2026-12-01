"""Chain of Responsibility: each tray hands out what it can and passes the rest to the next tray."""

from __future__ import annotations


class AtmError(Exception):
    pass


class InsufficientFundsError(AtmError):
    """The ATM holds less money than requested."""


class CannotDispenseError(AtmError):
    """There is enough money, but the amount cannot be made from the notes left."""


class Tray:
    """One handler of the chain: notes of a single denomination."""

    def __init__(self, denomination: int, count: int):
        if denomination <= 0 or count < 0:
            raise ValueError("denomination must be positive and count non-negative")
        self.denomination = denomination
        self.count = count
        self.next: Tray | None = None

    def set_next(self, tray: Tray) -> Tray:
        """Link the next handler and return it (so that a.set_next(b).set_next(c) works)."""
        if not isinstance(tray, Tray):
            raise TypeError("the next handler must be a Tray")
        self.next = tray
        return tray

    def plan(self, amount: int) -> dict[int, int]:
        """Return {denomination: notes} for ``amount`` without touching the counts.

        Take as many notes as possible from this tray and pass the rest to ``self.next``. If the rest
        of the chain cannot make what is left, try again with one note fewer (backtracking), so that
        60 from {50: 1, 20: 3} is 20 + 20 + 20. Raise CannotDispenseError if nothing works.
        """
        if amount < 0:
            raise ValueError("amount must not be negative")
        if amount == 0:
            return {}
        most = min(self.count, amount // self.denomination)
        for take in range(most, -1, -1):
            rest = amount - take * self.denomination
            own = {self.denomination: take} if take else {}
            if rest == 0:
                return own
            if self.next is None:
                continue
            try:
                return own | self.next.plan(rest)
            except CannotDispenseError:
                continue
        raise CannotDispenseError(f"cannot make {amount} from {self.denomination} and smaller notes")


class ATM:
    """Builds the chain of trays, largest denomination first.

    withdraw() is all or nothing: it first plans (nothing changes), and only a full plan is dispensed.
    """

    def __init__(self, cash: dict[int, int]):
        if not cash:
            raise ValueError("an ATM needs at least one tray")
        self._trays = [Tray(denomination, count) for denomination, count in sorted(cash.items(), reverse=True)]
        for current, following in zip(self._trays, self._trays[1:]):
            current.set_next(following)
        self._head = self._trays[0]

    @property
    def balance(self) -> int:
        return sum(tray.denomination * tray.count for tray in self._trays)

    def notes(self) -> dict[int, int]:
        return {tray.denomination: tray.count for tray in self._trays}

    def withdraw(self, amount: int) -> dict[int, int]:
        if isinstance(amount, bool) or not isinstance(amount, int) or amount <= 0:
            raise ValueError(f"amount must be a positive whole number, got {amount!r}")
        if amount > self.balance:
            raise InsufficientFundsError(f"requested {amount}, but the ATM holds only {self.balance}")
        plan = self._head.plan(amount)  # raises CannotDispenseError; nothing has changed yet
        for tray in self._trays:
            tray.count -= plan.get(tray.denomination, 0)
        return plan
