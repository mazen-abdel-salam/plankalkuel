"""Arithmetic checks: results compared against Python's own maths."""

import math
import pathlib
import random
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from plankalkuel.core import Interpreter, parse  # noqa: E402


def load(name):
    return Interpreter(parse((ROOT / "examples" / name).read_text(encoding="utf-8")))


def sieve(limit):
    if limit < 2:
        return 0
    flags = [True] * (limit + 1)
    flags[0] = flags[1] = False
    for n in range(2, int(limit ** 0.5) + 1):
        if flags[n]:
            for multiple in range(n * n, limit + 1, n):
                flags[multiple] = False
    return sum(flags)


class TestGcd(unittest.TestCase):
    def test_against_math_gcd(self):
        pk = load("gcd.pk")
        pairs = [(a, b) for a in range(0, 10) for b in range(0, 10)]
        random.seed(7)
        pairs += [(random.randint(1, 5000), random.randint(1, 5000)) for _ in range(40)]
        for a, b in pairs:
            self.assertEqual(pk.call("gcd", a, b), math.gcd(a, b), f"gcd({a},{b})")


class TestFactorial(unittest.TestCase):
    def test_against_math_factorial(self):
        pk = load("factorial.pk")
        for n in range(0, 13):
            self.assertEqual(pk.call("factorial", n), math.factorial(n), f"{n}!")


class TestMax(unittest.TestCase):
    def test_against_builtin_max(self):
        pk = load("max3.pk")
        random.seed(11)
        for _ in range(200):
            triple = [random.randint(-50, 50) for _ in range(3)]
            self.assertEqual(pk.call("max3", *triple), max(triple), str(triple))

    def test_two_argument_max(self):
        pk = load("max3.pk")
        for a, b in ((1, 2), (2, 1), (5, 5), (-3, -9)):
            self.assertEqual(pk.call("max", a, b), max(a, b), f"max({a},{b})")


class TestPrimes(unittest.TestCase):
    def test_against_sieve(self):
        pk = load("primes.pk")
        for limit in range(0, 201, 10):
            self.assertEqual(pk.call("countprimes", limit), sieve(limit), f"pi({limit})")


if __name__ == "__main__":
    unittest.main()
