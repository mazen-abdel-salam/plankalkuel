"""Independent-source checks.

Three separate references, none of them our own code:

1. Golden values recorded by running other people's implementations on this
   machine (Zaneham/Plankalkuel from PyPI, Hovestar/Plankalkul on GitHub).
2. The published documented example (max3).
3. Re-implementations of the same algorithms written differently in this file.
"""

import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from plankalkuel.core import Interpreter, parse  # noqa: E402


def load(name):
    return Interpreter(parse((ROOT / "examples" / name).read_text(encoding="utf-8")))


class TestAgainstOtherImplementations(unittest.TestCase):
    def test_max_matches_zaneham(self):
        # Zaneham/Plankalkuel: run(open('examples/max.plan').read(), 3, 7) -> {'R0': 7}
        self.assertEqual(load("max3.pk").call("max", 3, 7), 7)

    def test_factorial_matches_hovestar(self):
        # Hovestar/Plankalkul: python3 src/run.py Tests/01.plan "[5]" -> 120
        self.assertEqual(load("factorial.pk").call("factorial", 5), 120)

    def test_gcd_matches_documented_euclid(self):
        self.assertEqual(load("gcd.pk").call("gcd", 270, 192), 6)


class TestAgainstPublishedExample(unittest.TestCase):
    def test_documented_max3(self):
        # The linear transcription of Zuse's example, as published.
        self.assertEqual(load("max3.pk").call("max3", 3, 7, 5), 7)


class TestAgainstReimplementation(unittest.TestCase):
    @staticmethod
    def gcd_by_subtraction(a, b):
        while b:
            a, b = b, a % b
        return a

    @staticmethod
    def factorial_by_product(n):
        total = 1
        for k in range(2, n + 1):
            total *= k
        return total

    @staticmethod
    def primes_by_trial_division(limit):
        count = 0
        for n in range(2, limit + 1):
            if all(n % d for d in range(2, int(n ** 0.5) + 1)):
                count += 1
        return count

    def test_gcd_against_own_reimplementation(self):
        pk = load("gcd.pk")
        for a, b in ((12, 18), (100, 75), (7, 13), (1000, 250), (17, 17)):
            self.assertEqual(pk.call("gcd", a, b), self.gcd_by_subtraction(a, b))

    def test_factorial_against_own_reimplementation(self):
        pk = load("factorial.pk")
        for n in (1, 3, 6, 9):
            self.assertEqual(pk.call("factorial", n), self.factorial_by_product(n))

    def test_primes_against_own_reimplementation(self):
        pk = load("primes.pk")
        for limit in (10, 25, 50, 97):
            self.assertEqual(pk.call("countprimes", limit), self.primes_by_trials(limit))

    @staticmethod
    def primes_by_trials(limit):
        return TestAgainstReimplementation.primes_by_trial_division(limit)


if __name__ == "__main__":
    unittest.main()
