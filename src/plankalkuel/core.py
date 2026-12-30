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
    (?P<COMMENT>\#[^\n]*)
  | (?P<WS>\s+)
  | (?P<NUMBER>\d+(?:\.\d+)?)
  | (?P<IDENT>[A-Za-z_][A-Za-z_0-9]*)
  | (?P<OP>->|=>|→|[()\[\]{},;:.+\-*/×÷=≠<>≤≥∧∨¬])
  | (?P<UNKNOWN>.)
    """,
    re.VERBOSE,
)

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
        if kind == "COMMENT":
            # `#` starts a comment that runs to the end of the line. Anything may
            # appear inside it, Arabic included, because it never reaches the code.
            continue
        if kind == "WS":
            if "\n" in value and (not tokens or tokens[-1].kind != "NEWLINE"):
                tokens.append(Token("NEWLINE", "\n", m.start()))
            continue
        if kind == "UNKNOWN":
            line = source.count("\n", 0, m.start()) + 1
            raise ParseError(f"unexpected character {value!r} at line {line}, offset {m.start()}")
        tokens.append(Token(kind, value, m.start()))
    tokens.append(Token("EOF", "", len(source)))
    return tokens


# --------------------------------------------------------------------------
# AST
# --------------------------------------------------------------------------


@dataclass
class Var:
    """A reference such as V0, Z1 or R0."""

    name: str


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
    is_loop: bool = False        # True for `W { ... }`
    line: int = 0                # source line the statement starts on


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
    def __init__(self, tokens: list[Token], source: str = ""):
        self.tokens = tokens
        self.i = 0
        self.source = source

    # -- source positions ------------------------------------------------
    def line_at(self, token: Token) -> int:
        """The line number of a token, counted in the original source text."""
        return self.source.count("\n", 0, token.pos) + 1 if self.source else 1

    def fail(self, message: str, token: Token) -> ParseError:
        """A ParseError that says which line the problem is on."""
        return ParseError(f"{message} (line {self.line_at(token)})")

    # -- helpers ---------------------------------------------------------
    def peek(self, offset: int = 0) -> Token:
        return self.tokens[min(self.i + offset, len(self.tokens) - 1)]

    def next(self) -> Token:
        tok = self.tokens[self.i]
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
            raise self.fail(f"expected {value!r}, found {tok.value!r}", tok)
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
            raise self.fail(f"expected a program header starting with P, found {tok.value!r}", tok)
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
            raise self.fail(f"expected a variable name, found {tok.value!r}", tok)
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
                raise self.fail("unexpected end of input: missing END", tok)
            if tok.value in stop:
                return statements
            if tok.value == ";" or tok.kind == "NEWLINE":
                self.next()
                continue
            if tok.value == "W":
                start = self.next()
                self.expect("{")
                body = self.parse_statements(stop={"}"})
                self.expect("}")
                if not body:
                    raise self.fail(
                        "a W loop needs at least one statement between { and }", start
                    )
                statements.append(
                    Statement(
                        guard=None,
                        expr=None,
                        target=None,
                        body=body,
                        is_loop=True,
                        line=self.line_at(start),
                    )
                )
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
            if depth == 0 and tok.value in {"→", "->", "=>"}:
                self.next()
                parts.append([])
                continue
            if depth == 0 and (tok.value in {";", "}"} or tok.kind == "NEWLINE"):
                break
            if depth == 0 and tok.kind == "IDENT" and tok.value == "END":
                break
            if tok.value in {"(", "[", "{"}:
                depth += 1
            elif tok.value in {")", "]", "}"} and depth > 0:
                depth -= 1
            parts[-1].append(self.next())

        segments = [seg for seg in parts if seg]
        if len(segments) < 2:
            raise self.fail(
                f"statement must have the form 'expr → target' or 'guard → expr → target' (near token {start.value!r})",
                start,
            )
        target = self.as_target(self.sub_parse(segments[-1]), start)
        expr = self.sub_parse(segments[-2])
        guard: Node | None = None
        for segment in segments[:-2]:
            node = self.sub_parse(segment)
            guard = node if guard is None else BinOp(op="∧", left=guard, right=node)
        return Statement(guard=guard, expr=expr, target=target, line=self.line_at(start))

    def as_target(self, node: Node, at: Token) -> Var:
        if isinstance(node, Var):
            return node
        raise self.fail("left-hand side of an assignment must be a variable", at)

    def sub_parse(self, tokens: list[Token]) -> Node:
        end = tokens[-1].pos if tokens else 0
        sub = Parser(tokens + [Token("EOF", "", end)], self.source)
        node = sub.parse_expr(0)
        if not sub.at_end():
            raise sub.fail(f"trailing tokens in expression: {sub.peek().value!r}", sub.peek())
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
                raise self.fail(
                    "indexing is not supported: this interpreter has no arrays", tok
                )
            return Var(name=tok.value)
        raise self.fail(f"unexpected token {tok.value!r} in expression", tok)


def parse(source: str) -> list[Program]:
    return Parser(tokenize(source), source).parse_file()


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
        self.line = 0  # line of the statement being executed, 0 when unknown

    def rterr(self, message: str) -> RuntimeErrorPK:
        """A RuntimeErrorPK that says which line the program stopped on."""
        return RuntimeErrorPK(f"{message} (line {self.line})" if self.line else message)

    # -- public API ------------------------------------------------------
    def call(self, name: str, *args: int) -> int:
        if name not in self.programs:
            raise self.rterr(f"unknown program {name!r}")
        program = self.programs[name]
        if len(args) != len(program.params):
            raise self.rterr(
                f"{name} takes {len(program.params)} argument(s), got {len(args)}"
            )
        self.call_depth += 1
        if self.call_depth > self.max_depth:
            self.call_depth -= 1
            raise self.rterr(
                f"call depth exceeded (limit {self.max_depth}); the original language has no recursion"
            )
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
            self.line = stmt.line
            if stmt.is_loop:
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
                self.line = stmt.line
                if stmt.is_loop:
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
        raise self.rterr("loop did not terminate (iteration limit reached)")

    # -- evaluation ------------------------------------------------------
    def eval(self, node: Node, env: dict[str, Any]) -> Any:
        if isinstance(node, Num):
            return int(node.value) if float(node.value).is_integer() else node.value
        if isinstance(node, Var):
            if node.name not in env:
                raise self.rterr(f"variable {node.name} used before assignment")
            return env[node.name]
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
        raise self.rterr(f"cannot evaluate {node!r}")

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
                raise self.rterr("division by zero")
            if isinstance(left, int) and isinstance(right, int):
                # Integer division truncating toward zero, done on integers only:
                # routing through float would lose digits above 2**53.
                quotient = abs(left) // abs(right)
                return -quotient if (left < 0) != (right < 0) else quotient
            return left / right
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
        raise self.rterr(f"unknown operator {op!r}")

    def assign(self, target: Var, value: Any, env: dict[str, Any]) -> None:
        env[target.name] = value

    @staticmethod
    def truth(value: Any) -> bool:
        return bool(value)
