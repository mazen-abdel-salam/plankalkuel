"""Command line front end for the Plankalkül interpreter."""

from __future__ import annotations

import argparse
import sys

from .core import Interpreter, ParseError, RuntimeErrorPK, parse


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="plankalkuel",
        description="Run Plankalkül programs written in the linear notation.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="run a program")
    run.add_argument("file", help="path to a .pk source file")
    run.add_argument("--call", help="name of the program to call")
    run.add_argument("--args", nargs="*", type=int, default=[], help="integer arguments passed to the program")

    lst = sub.add_parser("list", help="list the programs defined in a file")
    lst.add_argument("file")

    ns = parser.parse_args(argv)
    try:
        with open(ns.file, encoding="utf-8") as handle:
            programs = parse(handle.read())
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except ParseError as exc:
        print(f"parse error: {exc}", file=sys.stderr)
        return 2

    if ns.command == "list":
        for program in programs:
            params = ", ".join(p.name for p in program.params)
            print(f"P{program.number} {program.name}({params}) → {program.result.name}")
        return 0

    name = ns.call or (programs[0].name if programs else None)
    if name is None:
        print("error: the file defines no program", file=sys.stderr)
        return 2
    interpreter = Interpreter(programs)
    try:
        result = interpreter.call(name, *ns.args)
    except RuntimeErrorPK as exc:
        print(f"runtime error: {exc}", file=sys.stderr)
        return 1
    print(result)
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
