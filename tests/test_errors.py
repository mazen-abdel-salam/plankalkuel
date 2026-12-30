"""Error handling: bad programs and bad runs must fail loudly, not silently."""

import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from plankalkuel.core import Interpreter, ParseError, RuntimeErrorPK, parse  # noqa: E402


class TestParseErrors(unittest.TestCase):
    def test_missing_end(self):
        with self.assertRaises(ParseError):
            parse("P1 f (V0[:8.0]) → R0[:8.0]\n1 → R0[:8.0]\n")

    def test_statement_without_arrow(self):
        with self.assertRaises(ParseError):
            parse("P1 f (V0[:8.0]) → R0[:8.0]\n1 + 1\nEND\n")

    def test_unclosed_loop(self):
        with self.assertRaises(ParseError):
            parse("P1 f (V0[:8.0]) → R0[:8.0]\nW {\n  (V0[:8.0] > 0) → 1 → R0[:8.0]\nEND\n")

    def test_bad_header(self):
        with self.assertRaises(ParseError):
            parse("Q1 f (V0[:8.0]) → R0[:8.0]\n1 → R0[:8.0]\nEND\n")


class TestRuntimeErrors(unittest.TestCase):
    def setUp(self):
        self.pk = Interpreter(parse((ROOT / "examples" / "max3.pk").read_text(encoding="utf-8")))

    def test_unknown_program(self):
        with self.assertRaises(RuntimeErrorPK):
            self.pk.call("nope", 1)

    def test_wrong_argument_count(self):
        with self.assertRaises(RuntimeErrorPK):
            self.pk.call("max", 1)

    def test_division_by_zero(self):
        pk = Interpreter(parse("P1 f (V0[:8.0]) → R0[:8.0]\nV0[:8.0] / 0 → R0[:8.0]\nEND\n"))
        with self.assertRaises(RuntimeErrorPK):
            pk.call("f", 4)

    def test_unbound_variable(self):
        pk = Interpreter(parse("P1 f (V0[:8.0]) → R0[:8.0]\nZ9[:8.0] → R0[:8.0]\nEND\n"))
        with self.assertRaises(RuntimeErrorPK):
            pk.call("f", 4)

    def test_index_is_rejected(self):
        # No arrays: an index is refused while reading the program, not at run time.
        with self.assertRaises(ParseError) as caught:
            parse("P1 f (V0[:8.0]) → R0[:8.0]\nR0[1] → R0[:8.0]\nEND\n")
        self.assertIn("no arrays", str(caught.exception))

    def test_runaway_loop_is_stopped(self):
        pk = Interpreter(parse("P1 f (V0[:8.0]) → R0[:8.0]\nW {\n  (1 = 1) → 1 → R0[:8.0]\n}\nEND\n"))
        pk.MAX_ITERATIONS = 50
        with self.assertRaises(RuntimeErrorPK):
            pk.call("f", 1)


if __name__ == "__main__":
    unittest.main()
