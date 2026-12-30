"""Plankalkül (linear notation) — lexer, parser and interpreter.

Scope: this module implements the *linear transcription* of Plankalkül that
appears in the modern Plankalkül literature (see README, "Scope and sources").
It is a documented subset, not a re-implementation of Zuse's 1945 two-dimensional
manuscript notation.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any


# --------------------------------------------------------------------------
# Lexer
# --------------------------------------------------------------------------

TOKEN_RE = re.compile(
    r"""
    (?P<WS>\s+)
  | (?P<NUMBER>\d+(?:\.\d+)?)
  | (?P<IDENT>[A-Za-z_][A-Za-z_0-9]*)
  | (?P<OP>->|=>|→|[()\[\]{},;:.+\-*/×÷=≠<>≤≥∧∨¬])
  | (?P<UNKNOWN>.)
    """,
    re.VERBOSE,
)

RESERVED = {"END", "W", "P"}


@dataclass
class Token:
    kind: str
    value: str
    pos: int

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return f"Token({self.kind},{self.value!r})"


class ParseError(Exception):
    pass


def tokenize(source: str) -> list[Token]:
    tokens: list[Token] = []
    for m in TOKEN_RE.finditer(source):
        kind = m.lastgroup
        value = m.group()
        if kind == "WS":
            if "\n" in value and (not tokens or tokens[-1].kind != "NEWLINE"):
                tokens.append(Token("NEWLINE", "\n", m.start()))
            continue
        if kind == "UNKNOWN":
            raise ParseError(f"unexpected character {value!r} at offset {m.start()}")
        tokens.append(Token(kind, value, m.start()))
    tokens.append(Token("EOF", "", len(source)))
    return tokens


# --------------------------------------------------------------------------
# AST
# --------------------------------------------------------------------------


@dataclass
class Var:
    """A reference such as V0, Z1, R0 or V3[i]."""

    name: str
    index: "Node | None" = None


@dataclass
class Num:
    value: float


@dataclass
class BinOp:
    op: str
    left: "Node"
    right: "Node"


@dataclass
class UnOp:
    op: str
    operand: "Node"


@dataclass
class Call:
    name: str
    args: list["Node"]


Node = Any


@dataclass
class Statement:
    guard: "Node | None"
    expr: "Node | None"          # None for a loop statement
    target: "Var | None"
    body: list["Statement"] = field(default_factory=list)  # for W loops
    line: int = 0


@dataclass
class Param:
    name: str
    bits: int | None = None
    decimals: int | None = None


@dataclass
class Program:
    number: str
    name: str
    params: list[Param]
    result: Param
    body: list[Statement]


# --------------------------------------------------------------------------
# Parser
# --------------------------------------------------------------------------

PRECEDENCE = [
    ("∨",),
    ("∧",),
    ("=", "≠", "<", ">", "≤", "≥"),
    ("+", "-"),
    ("*", "/", "×", "÷"),
]

COMPARISONS = {"=", "≠", "<", ">", "≤", "≥"}


class Parser:
    def __init__(self, tokens: list[Token]):
        self.tokens = tokens
        self.i = 0
        self.line = 1

    # -- helpers ---------------------------------------------------------
    def peek(self, offset: int = 0) -> Token:
        return self.tokens[min(self.i + offset, len(self.tokens) - 1)]

    def next(self) -> Token:
        tok = self.tokens[self.i]
        if tok.value == "\n":
            self.line += 1
        self.i += 1
        return tok

    def accept(self, value: str) -> bool:
        if self.peek().value == value:
            self.next()
            return True
        return False

    def expect(self, value: str) -> Token:
        tok = self.peek()
        if tok.value != value:
            raise ParseError(f"expected {value!r}, found {tok.value!r} (token {self.i})")
        return self.next()

    def at_end(self) -> bool:
        return self.peek().kind == "EOF"

    # -- programs --------------------------------------------------------
    def parse_file(self) -> list[Program]:
        programs = []
        while not self.at_end():
            if self.peek().kind == "NEWLINE":
                self.next()
                continue
            programs.append(self.parse_program())
        return programs

    def parse_program(self) -> Program:
        tok = self.next()
        if re.fullmatch(r"P\d+", tok.value):
            number = tok.value[1:]
        elif tok.value == "P":
            number = self.next().value
        else:
            raise ParseError(f"expected a program header starting with P, found {tok.value!r}")
        name = self.next().value
        self.expect("(")
        params = []
        if not self.accept(")"):
            while True:
                params.append(self.parse_param())
                if self.accept(")"):
                    break
                self.expect(",")
        self.expect("→")
        result = self.parse_param()
        body = self.parse_statements(stop={"END"})
        self.expect("END")
        return Program(number=number, name=name, params=params, result=result, body=body)

    def parse_param(self) -> Param:
        tok = self.next()
        if tok.kind != "IDENT":
            raise ParseError(f"expected a variable name, found {tok.value!r}")
        name = tok.value
        bits = decimals = None
        if self.accept("["):
            # type annotation of the form [:8.0]
            if self.accept(":"):
                bits_tok = self.next()
                bits = int(float(bits_tok.value))
                if self.accept("."):
                    decimals = int(float(self.next().value))
            self.expect("]")
        return Param(name=name, bits=bits, decimals=decimals)

    def parse_statements(self, stop: set[str]) -> list[Statement]:
        statements: list[Statement] = []
        while True:
            tok = self.peek()
            if tok.kind == "EOF":
                raise ParseError("unexpected end of input: missing END")
            if tok.value in stop:
                return statements
            if tok.value == ";" or tok.kind == "NEWLINE":
                self.next()
                continue
            if tok.value == "W":
                self.next()
                self.expect("{")
                body = self.parse_statements(stop={"}"})
                self.expect("}")
                statements.append(Statement(guard=None, expr=None, target=None, body=body))
                continue
            statements.append(self.parse_statement())

    def parse_statement(self) -> Statement:
        start = self.peek()
        parts: list[list[Token]] = [[]]
        depth = 0
        while True:
            tok = self.peek()
            if tok.kind == "EOF":
                break
            if tok.value in {"(", "[", "{"}:
                depth += 1
            elif tok.value in {")", "]", "}"}:
                depth -= 1
            if depth == 0 and tok.value in {"→", "->", "=>"}:
                self.next()
                parts.append([])
                continue
            if depth == 0 and (tok.value in {";", "}"} or tok.kind == "NEWLINE"):
                break
            if depth == 0 and tok.kind == "IDENT" and tok.value == "END":
                break
            parts[-1].append(self.next())

        segments = [seg for seg in parts if seg]
        if len(segments) < 2:
            raise ParseError(
                f"statement must have the form 'expr → target' or 'guard → expr → target' (near token {start.value!r})"
            )
        target = self.as_target(self.sub_parse(segments[-1]))
        expr = self.sub_parse(segments[-2])
        guard: Node | None = None
        for segment in segments[:-2]:
            node = self.sub_parse(segment)
            guard = node if guard is None else BinOp(op="∧", left=guard, right=node)
        return Statement(guard=guard, expr=expr, target=target)

    def as_target(self, node: Node) -> Var:
        if isinstance(node, Var):
            return node
        raise ParseError("left-hand side of an assignment must be a variable")

    def sub_parse(self, tokens: list[Token]) -> Node:
        sub = Parser(tokens + [Token("EOF", "", 0)])
        node = sub.parse_expr(0)
        if not sub.at_end():
            raise ParseError(f"trailing tokens in expression: {sub.peek().value!r}")
        return node

    # -- expressions -----------------------------------------------------
    def parse_expr(self, level: int) -> Node:
        if level >= len(PRECEDENCE):
            return self.parse_unary()
        node = self.parse_expr(level + 1)
        while self.peek().value in PRECEDENCE[level]:
            op = self.next().value
            right = self.parse_expr(level + 1)
            node = BinOp(op=op, left=node, right=right)
        return node

    def parse_unary(self) -> Node:
        tok = self.peek()
        if tok.value == "¬":
            self.next()
            return UnOp(op="¬", operand=self.parse_unary())
        if tok.value == "-":
            self.next()
            return UnOp(op="-", operand=self.parse_unary())
        return self.parse_atom()

    def parse_atom(self) -> Node:
        tok = self.next()
        if tok.value == "(":
            node = self.parse_expr(0)
            self.expect(")")
            return node
        if tok.kind == "NUMBER":
            return Num(value=float(tok.value))
        if tok.kind == "IDENT":
            if self.peek().value == "(":
                self.next()
                args = []
                if not self.accept(")"):
                    while True:
                        args.append(self.parse_expr(0))
                        if self.accept(")"):
                            break
                        self.expect(",")
                return Call(name=tok.value, args=args)
            if self.peek().value == "[":
                self.next()
                if self.accept(":"):
                    # type annotation such as [:8.0] — parsed and ignored at run time
                    while self.peek().value not in {"]", ""}:
                        self.next()
                    self.expect("]")
                    return Var(name=tok.value)
                index = self.parse_expr(0)
                self.expect("]")
                return Var(name=tok.value, index=index)
            return Var(name=tok.value)
        raise ParseError(f"unexpected token {tok.value!r} in expression")


def parse(source: str) -> list[Program]:
    return Parser(tokenize(source)).parse_file()


# --------------------------------------------------------------------------
# Interpreter
# --------------------------------------------------------------------------


class RuntimeErrorPK(Exception):
    pass


class Interpreter:
    """Executes Plankalkül programs written in the linear notation."""

    MAX_ITERATIONS = 1_000_000

    def __init__(self, programs: list[Program]):
        self.programs = {p.name: p for p in programs}
        self.call_depth = 0
        self.max_depth = 100

    # -- public API ------------------------------------------------------
    def call(self, name: str, *args: int) -> int:
        if name not in self.programs:
            raise RuntimeErrorPK(f"unknown program {name!r}")
        program = self.programs[name]
        if len(args) != len(program.params):
            raise RuntimeErrorPK(
                f"{name} takes {len(program.params)} argument(s), got {len(args)}"
            )
        self.call_depth += 1
        if self.call_depth > self.max_depth:
            raise RuntimeErrorPK("call depth exceeded (Plankalkül has no recursion)")
        try:
            env: dict[str, Any] = {}
            for param, value in zip(program.params, args):
                env[param.name] = value
            env.setdefault(program.result.name, 0)
            self.exec_block(program.body, env)
            return env.get(program.result.name, 0)
        finally:
            self.call_depth -= 1

    # -- execution -------------------------------------------------------
    def exec_block(self, statements: list[Statement], env: dict[str, Any]) -> None:
        for stmt in statements:
            if stmt.body:
                self.exec_loop(stmt.body, env)
                continue
            if stmt.guard is not None and not self.truth(self.eval(stmt.guard, env)):
                continue
            value = self.eval(stmt.expr, env)
            self.assign(stmt.target, value, env)

    def exec_loop(self, body: list[Statement], env: dict[str, Any]) -> bool:
        """Run a W block. Returns True if at least one iteration did any work."""
        did_work = False
        for _ in range(self.MAX_ITERATIONS):
            fired = False
            for stmt in body:
                if stmt.body:
                    if self.exec_loop(stmt.body, env):
                        fired = True
                    continue
                if stmt.guard is not None and not self.truth(self.eval(stmt.guard, env)):
                    continue
                value = self.eval(stmt.expr, env)
                self.assign(stmt.target, value, env)
                fired = True
            if not fired:
                return did_work
            did_work = True
        raise RuntimeErrorPK("loop did not terminate (iteration limit reached)")

    # -- evaluation ------------------------------------------------------
    def eval(self, node: Node, env: dict[str, Any]) -> Any:
        if isinstance(node, Num):
            return int(node.value) if float(node.value).is_integer() else node.value
        if isinstance(node, Var):
            if node.name not in env:
                raise RuntimeErrorPK(f"variable {node.name} used before assignment")
            value = env[node.name]
            if node.index is not None:
                idx = self.eval(node.index, env)
                if not isinstance(value, list):
                    raise RuntimeErrorPK(f"{node.name} is not an array")
                if not 0 <= idx < len(value):
                    raise RuntimeErrorPK(f"index {idx} out of range for {node.name}")
                return value[idx]
            return value
        if isinstance(node, UnOp):
            operand = self.eval(node.operand, env)
            if node.op == "¬":
                return 0 if self.truth(operand) else 1
            return -operand
        if isinstance(node, BinOp):
            return self.eval_binop(node, env)
        if isinstance(node, Call):
            args = [self.eval(a, env) for a in node.args]
            return self.call(node.name, *args)
        raise RuntimeErrorPK(f"cannot evaluate {node!r}")

    def eval_binop(self, node: BinOp, env: dict[str, Any]) -> Any:
        op = node.op
        if op == "∧":
            return 1 if (self.truth(self.eval(node.left, env)) and self.truth(self.eval(node.right, env))) else 0
        if op == "∨":
            return 1 if (self.truth(self.eval(node.left, env)) or self.truth(self.eval(node.right, env))) else 0
        left = self.eval(node.left, env)
        right = self.eval(node.right, env)
        if op == "+":
            return left + right
        if op == "-":
            return left - right
        if op in {"*", "×"}:
            return left * right
        if op in {"/", "÷"}:
            if right == 0:
                raise RuntimeErrorPK("division by zero")
            return int(left / right) if isinstance(left, int) and isinstance(right, int) else left / right
        if op == "=":
            return 1 if left == right else 0
        if op == "≠":
            return 1 if left != right else 0
        if op == "<":
            return 1 if left < right else 0
        if op == ">":
            return 1 if left > right else 0
        if op == "≤":
            return 1 if left <= right else 0
        if op == "≥":
            return 1 if left >= right else 0
        raise RuntimeErrorPK(f"unknown operator {op!r}")

    def assign(self, target: Var, value: Any, env: dict[str, Any]) -> None:
        if target.index is None:
            env[target.name] = value
            return
        idx = self.eval(target.index, env)
        if target.name not in env:
            raise RuntimeErrorPK(f"array {target.name} used before assignment")
        array = env[target.name]
        if not isinstance(array, list):
            raise RuntimeErrorPK(f"{target.name} is not an array")
        if not 0 <= idx < len(array):
            raise RuntimeErrorPK(f"index {idx} out of range for {target.name}")
        array[idx] = value

    @staticmethod
    def truth(value: Any) -> bool:
        if isinstance(value, str):
            return value not in {"", "0", "L"}
        return bool(value)
