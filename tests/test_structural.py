"""Structural checks: lexer, parser, program model. Nothing is executed."""

import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from plankalkuel.core import (  # noqa: E402
    BinOp,
    Call,
    Interpreter,
    ParseError,
    Statement,
    Var,
    parse,
    tokenize,
)

MAX3 = (ROOT / "examples" / "max3.pk").read_text(encoding="utf-8")


class TestLexer(unittest.TestCase):
    def test_token_kinds(self):
        tokens = [t.value for t in tokenize("P1 max (V0[:8.0]) → R0[:8.0]") if t.kind not in {"NEWLINE", "EOF"}]
        self.assertEqual(
            tokens,
            ["P1", "max", "(", "V0", "[", ":", "8.0", "]", ")", "→", "R0", "[", ":", "8.0", "]"],
        )

    def test_newlines_are_tokens(self):
        kinds = [t.kind for t in tokenize("1 → Z1\n2 → Z2\n")]
        self.assertIn("NEWLINE", kinds)

    def test_unknown_character_rejected(self):
        with self.assertRaises(ParseError):
            tokenize("1 → Z1 § 2")


class TestParser(unittest.TestCase):
    def setUp(self):
        self.programs = parse(MAX3)

    def test_two_programs(self):
        self.assertEqual([p.name for p in self.programs], ["max3", "max"])
        self.assertEqual([p.number for p in self.programs], ["1", "2"])

    def test_parameters(self):
        max3 = self.programs[0]
        self.assertEqual([p.name for p in max3.params], ["V0", "V1", "V2"])
        self.assertEqual(max3.result.name, "R0")
        self.assertEqual(max3.params[0].bits, 8)

    def test_statement_count(self):
        self.assertEqual(len(self.programs[0].body), 2)
        self.assertEqual(len(self.programs[1].body), 3)

    def test_guard_is_parsed(self):
        guarded = [s for s in self.programs[1].body if s.guard is not None]
        self.assertEqual(len(guarded), 1)
        self.assertIsInstance(guarded[0].guard, BinOp)
        self.assertEqual(guarded[0].guard.op, "<")

    def test_call_expression(self):
        first = self.programs[0].body[0]
        self.assertIsInstance(first.expr, Call)
        self.assertEqual(first.expr.name, "max")
        self.assertEqual(len(first.expr.args), 2)

    def test_target_is_variable(self):
        first = self.programs[0].body[0]
        self.assertIsInstance(first.target, Var)
        self.assertEqual(first.target.name, "Z1")

    def test_missing_end_rejected(self):
        with self.assertRaises(ParseError):
            parse("P1 f (V0[:8.0]) → R0[:8.0]\n1 → R0[:8.0]\n")

    def test_single_segment_statement_rejected(self):
        with self.assertRaises(ParseError):
            parse("P1 f (V0[:8.0]) → R0[:8.0]\n1 + 2\nEND\n")

    def test_missing_program_header_rejected(self):
        with self.assertRaises(ParseError):
            parse("hello\nEND\n")

    def test_program_count_of_empty_source(self):
        self.assertEqual(parse(""), [])

    def test_loop_is_a_statement_with_a_body(self):
        programs = parse("P9 f (V0[:8.0]) → R0[:8.0]\nW {\n  (V0[:8.0] > 0) → 1 → R0[:8.0]\n}\nEND\n")
        body = programs[0].body
        self.assertEqual(len(body), 1)
        self.assertIsInstance(body[0], Statement)
        self.assertTrue(body[0].body)


if __name__ == "__main__":
    unittest.main()
