import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from plankalkuel.core import Interpreter, parse  # noqa: E402


def load(name: str) -> Interpreter:
    source = (ROOT / "examples" / name).read_text(encoding="utf-8")
    return Interpreter(parse(source))


class TestDocumentedExample(unittest.TestCase):
    def test_max3(self):
        pk = load("max3.pk")
        self.assertEqual(pk.call("max3", 3, 7, 5), 7)
        self.assertEqual(pk.call("max3", 9, 7, 5), 9)
        self.assertEqual(pk.call("max3", 1, 2, 42), 42)

    def test_max(self):
        pk = load("max3.pk")
        self.assertEqual(pk.call("max", 4, 11), 11)
        self.assertEqual(pk.call("max", 11, 4), 11)


class TestLoops(unittest.TestCase):
    def test_gcd(self):
        pk = load("gcd.pk")
        self.assertEqual(pk.call("gcd", 48, 18), 6)
        self.assertEqual(pk.call("gcd", 17, 5), 1)
        self.assertEqual(pk.call("gcd", 270, 192), 6)

    def test_factorial(self):
        pk = load("factorial.pk")
        self.assertEqual(pk.call("factorial", 0), 1)
        self.assertEqual(pk.call("factorial", 1), 1)
        self.assertEqual(pk.call("factorial", 5), 120)
        self.assertEqual(pk.call("factorial", 10), 3628800)

    def test_primes(self):
        pk = load("primes.pk")
        self.assertEqual(pk.call("countprimes", 10), 4)
        self.assertEqual(pk.call("countprimes", 30), 10)
        self.assertEqual(pk.call("countprimes", 100), 25)


if __name__ == "__main__":
    unittest.main()


class TestRelayModel(unittest.TestCase):
    def test_ripple_add(self):
        from plankalkuel.relay import ripple_add

        self.assertEqual(ripple_add(3, 7), 10)
        self.assertEqual(ripple_add(12, 30), 42)
        self.assertEqual(ripple_add(0, 0), 0)

    def test_ripple_add_wraps_at_word_size(self):
        from plankalkuel.relay import ripple_add

        self.assertEqual(ripple_add(255, 1), 0)
