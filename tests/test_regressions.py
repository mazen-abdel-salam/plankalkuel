"""Regression tests for the defects found while writing the Arabic documentation.

Each class here covers one fix: integer division, one-line loops, empty loops,
line numbers in errors, arrays, recursion, comments, and the dead code.
"""

import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from plankalkuel.core import (  # noqa: E402
    Interpreter,
    ParseError,
    RuntimeErrorPK,
    Var,
    parse,
)


def run(source, name, *args):
    return Interpreter(parse(source)).call(name, *args)


DIV = "P1 f (V0[:16.0],V1[:16.0]) → R0[:16.0]\nV0[:16.0] / V1[:16.0] → R0[:16.0]\nEND\n"


class TestIntegerDivision(unittest.TestCase):
    """1. Division is integer division, not a float round trip."""

    def test_keeps_digits_above_2_to_the_53(self):
        # Through float this used to come back as ...996.
        self.assertEqual(run(DIV, "f", 10 ** 17 + 1, 3), 33333333333333333)
        self.assertEqual(run(DIV, "f", 2 ** 70 + 5, 7), (2 ** 70 + 5) // 7)

    def test_multiplication_after_division_is_exact(self):
        source = "P1 f (V0[:16.0]) → R0[:16.0]\nV0[:16.0] / 3 * 3 → R0[:16.0]\nEND\n"
        self.assertEqual(run(source, "f", 10 ** 17 + 1), 99999999999999999)

    def test_truncates_toward_zero(self):
        self.assertEqual(run(DIV, "f", 7, 2), 3)
        self.assertEqual(run(DIV, "f", -7, 2), -3)
        self.assertEqual(run(DIV, "f", 7, -2), -3)
        self.assertEqual(run(DIV, "f", -7, -2), 3)


class TestOneLineLoop(unittest.TestCase):
    """2. A W loop written on a single line is read correctly."""

    def test_one_line_loop_runs(self):
        source = (
            "P1 f (V0[:8.0]) → R0[:8.0]\n0 → Z1[:8.0]\n"
            "W { (Z1[:8.0] < V0[:8.0]) → Z1[:8.0] + 1 → Z1[:8.0] }\n"
            "Z1[:8.0] → R0[:8.0]\nEND\n"
        )
        self.assertEqual(run(source, "f", 4), 4)

    def test_one_line_loop_with_two_statements(self):
        source = (
            "P1 f (V0[:8.0]) → R0[:8.0]\n0 → Z1[:8.0]\n0 → Z2[:8.0]\n"
            "W { (Z1[:8.0] < 3) → Z1[:8.0] + 1 → Z1[:8.0] ; "
            "(Z2[:8.0] < 3) → Z2[:8.0] + 1 → Z2[:8.0] }\n"
            "Z2[:8.0] → R0[:8.0]\nEND\n"
        )
        self.assertEqual(run(source, "f", 1), 3)

    def test_multiline_loop_still_works(self):
        self.assertEqual(
            Interpreter(parse((ROOT / "examples" / "factorial.pk").read_text(encoding="utf-8"))).call(
                "factorial", 5
            ),
            120,
        )


class TestEmptyLoop(unittest.TestCase):
    """3. An empty loop is refused with a clear message."""

    def test_empty_loop_is_a_parse_error(self):
        with self.assertRaises(ParseError) as caught:
            parse("P1 f (V0[:8.0]) → R0[:8.0]\nW { }\nV0[:8.0] → R0[:8.0]\nEND\n")
        self.assertIn("at least one statement", str(caught.exception))

    def test_empty_loop_is_never_evaluated(self):
        with self.assertRaises(ParseError) as caught:
            parse("P1 f (V0[:8.0]) → R0[:8.0]\nW {\n}\nV0[:8.0] → R0[:8.0]\nEND\n")
        self.assertNotIn("cannot evaluate", str(caught.exception))


class TestErrorLines(unittest.TestCase):
    """4. Error messages carry the line the problem is on."""

    def test_parse_error_has_a_line(self):
        source = "P1 f (V0[:8.0]) → R0[:8.0]\n1 → R0[:8.0]\nQ2 g (V0[:8.0]) → R0[:8.0]\nEND\n"
        with self.assertRaises(ParseError) as caught:
            parse(source)
        self.assertIn("(line 3)", str(caught.exception))

    def test_missing_end_has_a_line(self):
        with self.assertRaises(ParseError) as caught:
            parse("P1 f (V0[:8.0]) → R0[:8.0]\n1 → R0[:8.0]\n")
        self.assertIn("(line 3)", str(caught.exception))

    def test_unexpected_character_has_a_line(self):
        with self.assertRaises(ParseError) as caught:
            parse("P1 f (V0[:8.0]) → R0[:8.0]\n1 → R0[:8.0]\n§\nEND\n")
        self.assertIn("line 3", str(caught.exception))

    def test_runtime_error_has_a_line(self):
        source = "P1 f (V0[:8.0]) → R0[:8.0]\nV0[:8.0] / 0 → R0[:8.0]\nEND\n"
        with self.assertRaises(RuntimeErrorPK) as caught:
            run(source, "f", 4)
        self.assertIn("(line 2)", str(caught.exception))

    def test_unbound_variable_has_a_line(self):
        source = "P1 f (V0[:8.0]) → R0[:8.0]\nZ9[:8.0] → R0[:8.0]\nEND\n"
        with self.assertRaises(RuntimeErrorPK) as caught:
            run(source, "f", 4)
        self.assertIn("(line 2)", str(caught.exception))

    def test_statements_carry_their_line(self):
        program = parse("P1 f (V0[:8.0]) → R0[:8.0]\n1 → R0[:8.0]\nV0[:8.0] → Z1[:8.0]\nEND\n")[0]
        self.assertEqual([stmt.line for stmt in program.body], [2, 3])

    def test_loop_statement_carries_its_line_and_flag(self):
        program = parse("P1 f (V0[:8.0]) → R0[:8.0]\nW {\n 1 → R0[:8.0]\n}\nEND\n")[0]
        loop = program.body[0]
        self.assertTrue(loop.is_loop)
        self.assertEqual(loop.line, 2)


class TestNoArrays(unittest.TestCase):
    """5. There is no array support, so no description claims one."""

    def test_index_is_refused_with_a_reason(self):
        with self.assertRaises(ParseError) as caught:
            parse("P1 f (V0[:8.0]) → R0[:8.0]\nR0[1] → R0[:8.0]\nEND\n")
        self.assertIn("no arrays", str(caught.exception))

    def test_plain_variable_still_assigns_and_reads(self):
        interpreter = Interpreter(parse("P1 f (V0[:8.0]) → R0[:8.0]\nV0[:8.0] → R0[:8.0]\nEND\n"))
        env = {}
        interpreter.assign(Var("R0"), 99, env)
        self.assertEqual(interpreter.eval(Var("R0"), env), 99)


class TestRecursion(unittest.TestCase):
    """6. Recursion works and the message about it is honest."""

    RECURSIVE = (
        "P1 fact (V0[:16.0]) → R0[:16.0]\n"
        "(V0[:16.0] ≤ 1) → 1 → R0[:16.0]\n"
        "(V0[:16.0] > 1) → fact(V0[:16.0] - 1) * V0[:16.0] → R0[:16.0]\nEND\n"
    )

    def test_recursion_returns_the_right_value(self):
        self.assertEqual(run(self.RECURSIVE, "fact", 6), 720)

    def test_depth_limit_is_named_in_the_message(self):
        endless = "P1 down (V0[:8.0]) → R0[:8.0]\ndown(V0[:8.0] + 1) → R0[:8.0]\nEND\n"
        with self.assertRaises(RuntimeErrorPK) as caught:
            run(endless, "down", 1)
        message = str(caught.exception)
        self.assertIn("limit 100", message)
        self.assertNotIn("has no recursion)", message)

    def test_depth_counter_is_released_after_the_error(self):
        endless = "P1 down (V0[:8.0]) → R0[:8.0]\ndown(V0[:8.0] + 1) → R0[:8.0]\nEND\n"
        interpreter = Interpreter(parse(endless))
        with self.assertRaises(RuntimeErrorPK):
            interpreter.call("down", 1)
        self.assertEqual(interpreter.call_depth, 0)


class TestComments(unittest.TestCase):
    """9. `#` comments, Arabic allowed inside them only."""

    def test_comment_to_end_of_line(self):
        source = (
            "P1 f (V0[:8.0]) → R0[:8.0]   # بياخد رقم ويرجّع اللي بعده\n"
            "V0[:8.0] + 1 → R0[:8.0]      # زوّد واحد\n"
            "END\n"
        )
        self.assertEqual(run(source, "f", 1), 2)

    def test_comment_after_a_statement_does_not_eat_the_next_line(self):
        source = "P1 f (V0[:8.0]) → R0[:8.0]\n1 → Z1[:8.0] # واحد\n2 → R0[:8.0]\nEND\n"
        self.assertEqual(run(source, "f", 1), 2)

    def test_arabic_outside_a_comment_is_still_refused(self):
        with self.assertRaises(ParseError):
            parse("P1 f (V0[:8.0]) → R0[:8.0]\nرقم → R0[:8.0]\nEND\n")

    def test_comment_only_body_is_still_an_empty_loop(self):
        with self.assertRaises(ParseError) as caught:
            parse("P1 f (V0[:8.0]) → R0[:8.0]\nW {\n # مفيش حاجة\n}\nV0[:8.0] → R0[:8.0]\nEND\n")
        self.assertIn("at least one statement", str(caught.exception))


class TestExamplesStillRun(unittest.TestCase):
    """The four shipped examples keep their published answers."""

    def test_all_examples(self):
        self.assertEqual(
            Interpreter(parse((ROOT / "examples" / "max3.pk").read_text(encoding="utf-8"))).call(
                "max3", 3, 7, 5
            ),
            7,
        )
        self.assertEqual(
            Interpreter(parse((ROOT / "examples" / "gcd.pk").read_text(encoding="utf-8"))).call(
                "gcd", 270, 192
            ),
            6,
        )
        self.assertEqual(
            Interpreter(parse((ROOT / "examples" / "primes.pk").read_text(encoding="utf-8"))).call(
                "countprimes", 100
            ),
            25,
        )


if __name__ == "__main__":
    unittest.main()
