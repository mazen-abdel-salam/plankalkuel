"""Edge cases: zeros, equals, negatives, big values, empty loops."""

import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from plankalkuel.core import Interpreter, parse  # noqa: E402


def load(name):
    return Interpreter(parse((ROOT / "examples" / name).read_text(encoding="utf-8")))


def run(source, name, *args):
    return Interpreter(parse(source)).call(name, *args)


class TestZeros(unittest.TestCase):
    def test_gcd_with_zero(self):
        pk = load("gcd.pk")
        self.assertEqual(pk.call("gcd", 0, 5), 5)
        self.assertEqual(pk.call("gcd", 5, 0), 5)
        self.assertEqual(pk.call("gcd", 0, 0), 0)

    def test_factorial_of_zero(self):
        self.assertEqual(load("factorial.pk").call("factorial", 0), 1)

    def test_prime_count_small(self):
        pk = load("primes.pk")
        self.assertEqual(pk.call("countprimes", 0), 0)
        self.assertEqual(pk.call("countprimes", 1), 0)
        self.assertEqual(pk.call("countprimes", 2), 1)
        self.assertEqual(pk.call("countprimes", 3), 2)


class TestEquals(unittest.TestCase):
    def test_max_of_equals(self):
        pk = load("max3.pk")
        self.assertEqual(pk.call("max3", 4, 4, 4), 4)
        self.assertEqual(pk.call("max", 9, 9), 9)

    def test_max_at_boundaries(self):
        pk = load("max3.pk")
        self.assertEqual(pk.call("max3", 0, 0, 1), 1)
        self.assertEqual(pk.call("max3", 1, 0, 0), 1)


class TestNegatives(unittest.TestCase):
    def test_unary_minus(self):
        source = "P1 f (V0[:8.0]) → R0[:8.0]\n-1 * V0[:8.0] → R0[:8.0]\nEND\n"
        self.assertEqual(run(source, "f", 5), -5)

    def test_truncating_division(self):
        source = "P1 f (V0[:8.0],V1[:8.0]) → R0[:8.0]\nV0[:8.0] / V1[:8.0] → R0[:8.0]\nEND\n"
        self.assertEqual(run(source, "f", 7, 2), 3)
        self.assertEqual(run(source, "f", -7, 2), -3)


class TestLargeValues(unittest.TestCase):
    def test_factorial_twenty(self):
        self.assertEqual(load("factorial.pk").call("factorial", 20), 2432902008176640000)

    def test_prime_count_hundred(self):
        self.assertEqual(load("primes.pk").call("countprimes", 100), 25)


class TestLoops(unittest.TestCase):
    def test_loop_that_never_runs(self):
        source = (
            "P1 f (V0[:8.0]) → R0[:8.0]\n7 → R0[:8.0]\n"
            "W {\n  (V0[:8.0] > 100) → 1 → R0[:8.0]\n}\nEND\n"
        )
        self.assertEqual(run(source, "f", 5), 7)

    def test_nested_loop(self):
        source = (
            "P1 f (V0[:8.0]) → R0[:8.0]\n0 → R0[:8.0]\n0 → Z1[:8.0]\n"
            "W {\n  (Z1[:8.0] < V0[:8.0]) → 0 → Z2[:8.0] ;\n"
            "  W {\n    (Z2[:8.0] < V0[:8.0]) → R0[:8.0] + 1 → R0[:8.0] ;\n"
            "    (Z2[:8.0] < V0[:8.0]) → Z2[:8.0] + 1 → Z2[:8.0]\n  } ;\n"
            "  (Z1[:8.0] < V0[:8.0]) → Z1[:8.0] + 1 → Z1[:8.0]\n}\nEND\n"
        )
        self.assertEqual(run(source, "f", 4), 16)


class TestArrayEvaluation(unittest.TestCase):
    def test_index_read_and_write(self):
        interpreter = Interpreter(parse("P1 f (V0[:8.0]) → R0[:8.0]\nV0[:8.0] → R0[:8.0]\nEND\n"))
        env = {"R0": [10, 20, 30]}
        from plankalkuel.core import Num, Var

        self.assertEqual(interpreter.eval(Var("R0", Num(1)), env), 20)
        interpreter.assign(Var("R0", Num(2)), 99, env)
        self.assertEqual(env["R0"], [10, 20, 99])


if __name__ == "__main__":
    unittest.main()
