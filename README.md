# plankalkuel

An open interpreter for **Plankalkül**, the first high-level programming language,
designed by Konrad Zuse between 1942 and 1945.

Zuse wrote the language down but never ran it on a machine. The first compiler
appeared in 1975 (Joachim Hohmann's dissertation) and another at the Freie
Universität Berlin in 2000.

**This is not the first modern implementation.** Several exist and at least one
does much more than this one, including the original two-dimensional notation.
`PRIOR-ART.md` documents each of them, with what was run and what was read.
What this repository adds: Arabic documentation, a relay-level model of the
arithmetic, and a small readable core.

## Status

Working today:

- Parser and interpreter for the **linear notation** used in the modern
  Plankalkül literature (programs `P1 … Pn`, variables `V`/`Z`/`R`/`C`,
  the assignment arrow `→`, guarded statements, `W { … }` loops).
- Arithmetic, comparison, Boolean operators, function calls between programs.
- Comments: `#` runs to the end of the line, and Arabic is allowed inside a
  comment.
- A small **relay-logic model** (`plankalkuel.relay`) that adds two numbers
  through relay full adders, so a program can be traced down to switch level.
- Example programs: `max3` (the documented example), `gcd`, `factorial`,
  `countprimes`.
- 80 unit tests, all passing.

Not implemented (see "Scope" below):

- The original two-dimensional manuscript notation as *input*.
- Fixed-width integer overflow. Values are Python integers; a `[:8.0]`
  annotation is documentation, not a constraint.
- Floating point in the sense of Zuse's binary floating-point format.
- Arrays and records: an index such as `V0[i]` is refused with a clear message.

## Install and run

No dependencies beyond Python 3.10+.

```bash
git clone <repo> && cd plankalkuel
PYTHONPATH=src python3 -m plankalkuel.cli run examples/max3.pk --call max3 --args 3 7 5
# 7

PYTHONPATH=src python3 -m plankalkuel.cli run examples/gcd.pk --call gcd --args 270 192
# 6

PYTHONPATH=src python3 -m unittest discover -s tests
```

## The documented example

`examples/max3.pk` is the linear transcription of Zuse's maximum-of-three
example, as reproduced in the Plankalkül literature:

```
P1 max3 (V0[:8.0],V1[:8.0],V2[:8.0]) → R0[:8.0]
max(V0[:8.0],V1[:8.0]) → Z1[:8.0]
max(Z1[:8.0],V2[:8.0]) → R0[:8.0]
END
P2 max (V0[:8.0],V1[:8.0]) → R0[:8.0]
V0[:8.0] → Z1[:8.0]
(Z1[:8.0] < V1[:8.0]) → V1[:8.0] → Z1[:8.0]
Z1[:8.0] → R0[:8.0]
END
```

`max3(3, 7, 5)` returns `7`.

## Language notes

- **Variables.** `V` input, `Z` intermediate, `R` result, `C` constant.
- **Assignment.** `expr → target`. The value goes to the right of the arrow,
  as Zuse wrote it. The first assignment to a variable declares it.
- **Guards.** `guard → expr → target` executes the assignment only if the
  guard is true. Chained guards (`g1 → g2 → expr → target`) are conjoined.
- **Loops.** `W { … }` repeats its body until no guard in it fires. Statements
  inside a block are separated by `;` or newlines; the block may be written on
  one line or several.
- **Comments.** `#` starts a comment that runs to the end of the line. Anything
  may appear inside it, Arabic included; outside a comment the source is names,
  numbers and symbols only.
- **Division.** `/` is integer division when both sides are integers: it keeps
  the whole part and drops the fraction, truncating toward zero, and it is
  computed on integers, not through floating point.
- **Recursion.** A program may call itself. Every call gets its own variables,
  and the call depth is limited to 100. The original language has no recursion.
- **Error lines.** Parse and runtime errors name the line of the source they
  stopped on.
- **Programs are subroutines.** A call `max(a, b)` runs program `P2 max` with
  its arguments bound to `V0`, `V1`.

## Scope and sources

The syntax implemented here is the *linear notation* used in the Plankalkül
literature, not Zuse's original two-dimensional tables:

- K. Zuse, *Der Plankalkül* (manuscript, 1945; published 1972, GMD/BMBW-63).
- F. L. Bauer, H. Wössner, "The Plankalkül of Konrad Zuse: A Forerunner of
  Today's Programming Languages", *Communications of the ACM* 15(7), 1972,
  doi:10.1145/361454.361515.
- R. Rojas, C. Göktekin, G. Friedland, M. Krüger, O. Langmack, D. Kuniß,
  "Plankalkül: The First High-Level Programming Language and its
  Implementation", Report B 00-03, Freie Universität Berlin, 2000.

## Roadmap

1. Read a subset of the two-dimensional notation directly.
2. Model fixed-width words and Zuse's binary floating-point format.
3. A Z-machine (Z1–Z3) instruction-level emulator, so a compiled Plankalkül
   program can be traced through an actual relay instruction sequence.

## Licence

MIT. See `LICENSE`.

## Note on scope of the project

This is a computing-history and education project. It implements a programming
language. It has no connection to, and expresses no sympathy for, the regime
under which Zuse worked; the language's history is documented in the sources
listed above.
