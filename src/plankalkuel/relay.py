"""A small relay-logic simulator.

Zuse's Z1–Z3 machines computed with electromechanical relays, not transistors.
This module models the *logic* of such a machine — relay contacts as boolean
gates and a ripple-carry adder built from them — so that a Plankalkül program
can be traced down to switch-level operations.

It is a didactic model. It is **not** a replica of the Z3: the Z3 had 2,000
relays, 22-bit words and a specific instruction set that this module does not
implement.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Relay:
    """A relay with one changeover contact (normally-open and normally-closed)."""

    coil: str
    closed_when: bool = True  # True: normally-open contact, False: normally-closed

    def conduct(self, energised: set[str]) -> bool:
        state = self.coil in energised
        return state if self.closed_when else not state


class RelayMachine:
    """Evaluates combinational networks built from relay contacts."""

    def __init__(self) -> None:
        self.energised: set[str] = set()

    # -- gates built from contacts --------------------------------------
    def AND(self, a: str, b: str) -> str:
        """Series contacts: conduct only when both coils are energised."""
        return f"AND({a},{b})"

    def OR(self, a: str, b: str) -> str:
        """Parallel contacts."""
        return f"OR({a},{b})"

    def NOT(self, a: str) -> str:
        return f"NOT({a})"

    def evaluate(self, node: str) -> bool:
        node = node.strip()
        for gate, fn in (
            ("AND(", lambda x, y: x and y),
            ("OR(", lambda x, y: x or y),
        ):
            if node.startswith(gate):
                left, right = self._split_args(node[len(gate):-1])
                return fn(self.evaluate(left), self.evaluate(right))
        if node.startswith("NOT("):
            return not self.evaluate(node[4:-1])
        return node in self.energised

    @staticmethod
    def _split_args(body: str) -> tuple[str, str]:
        depth = 0
        for i, ch in enumerate(body):
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
            elif ch == "," and depth == 0:
                return body[:i], body[i + 1:]
        raise ValueError(f"malformed gate arguments: {body!r}")


def full_adder(a: str, b: str, carry_in: str) -> tuple[str, str]:
    """Return (sum, carry_out) as relay network expressions."""
    xor_ab = f"OR(AND({a},NOT({b})),AND(NOT({a}),{b}))"
    total = f"OR(AND({xor_ab},NOT({carry_in})),AND(NOT({xor_ab}),{carry_in}))"
    carry = f"OR(AND({a},{b}),AND({xor_ab},{carry_in}))"
    return total, carry


def ripple_add(a: int, b: int, bits: int = 8) -> int:
    """Add two integers through a chain of relay full adders.

    Every input bit is a coil. Each carry is materialised as its own coil
    (``c1``, ``c2``, ...) because a carry is the output of one stage and the
    input of the next.
    """
    machine = RelayMachine()
    machine.energised = {
        f"{name}{i}"
        for i in range(bits)
        for name, value in (("a", a), ("b", b))
        if (value >> i) & 1
    }

    carry_expr = "FALSE"
    result = 0
    for i in range(bits):
        carry_in = "FALSE"
        if i > 0:
            carry_in = f"c{i}"
            if carry_expr != "FALSE" and machine.evaluate(carry_expr):
                machine.energised.add(carry_in)
        total, carry_expr = full_adder(f"a{i}", f"b{i}", carry_in)
        if machine.evaluate(total):
            result |= 1 << i
    return result


if __name__ == "__main__":  # pragma: no cover
    for a, b in ((3, 7), (12, 30), (255, 1)):
        print(f"{a} + {b} = {ripple_add(a, b)}")
