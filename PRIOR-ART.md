# Prior art: what already exists for Plankalkül

Checked 30 December 2026 by cloning each repository and running it.

## Summary

**We are not first, and our interpreter is not the most complete.** Four
implementations exist besides the 2000 FU Berlin compiler, and at least one of
them (PlankaC) does more than ours, including the original two-dimensional
notation.

## The five, one by one

### 1. Rojas et al., Freie Universität Berlin (2000)

- Report B 00-03, "Plankalkül: The First High-Level Programming Language and
  its Implementation".
- First known implementation. Written in C, not published as a repository.
- Notation: the paper's own linear transcription, not the 1945 two-dimensional
  tables. **Caveat: I could not download the PDF from here** (refubium and the
  FU Berlin server both timed out). This claim rests on the secondary
  description that says a linear notation was developed for the later
  implementation. Marked unverified-from-primary.
- Not installable today; no package, no repository, no maintenance.

### 2. Zaneham/Plankalkuel (Python, MIT, PyPI `plankalkul` 0.2.0)

- Explicitly built on Rojas et al.
- 1,076-line `interpreter.py`; examples for factorial, gcd, fibonacci, max,
  sort, statistics, loan calculator.
- **Runs.** `run(open('examples/max.plan').read(), 3, 7)` returned `{'R0': 7}`.
- Notation: linear with `=>`; loops written `W [ … ] (condition)`.
- Not two-dimensional.

### 3. Olegie/PlankaC (C89, MIT, 2026) — **the strongest one**

- Full toolchain: parser, interpreter, typed IR, bytecode, C backend, x86-64
  and 8086 assembly backends, DOS runner, embedding API.
- **Runs.** `make` built it in under 3 seconds on this machine.
- **46 conformance checks pass**; 1 fails, and that failure is a missing build
  artifact (`build/plankamath.pbc`), not a language failure.
- **It executes the original two-dimensional notation.** `./build/plankac run
  two_dimensional_original_session` returned `R0=5` from a plan written with
  `|` statement rows and aligned `V|` / `S|` type rows. It also has negative
  tests for malformed 2D rows ("V/S rows do not cover every symbol").
- Coverage: arrays, records, lists, pairs, sets, relations, complex numbers,
  assertions, multiple results, chess examples, fixed-point values.
- Limits: no recursion (as in the original), and the 2D support is its own
  profile of the notation rather than a byte-for-byte reading of the manuscript.

### 4. kubamarc/plankalkul (Python, BSc thesis, University of Wrocław, 2024)

- Thesis: "Plankalkül, czyli pierwszy wysokopoziomowy język programowania".
- **Says so itself in the README:** "It is not interpreting Plankalkül in its
  original form, because of its strange two-dimensional syntax, but a
  flattened, plaintext version".
- Could not run here: needs the `ply` package (`ModuleNotFoundError: ply`).
- Examples: fibonacci (iterative and recursive), mutual recursion, sudoku
  solver with backtracking, type parameters. That is a broader language than
  ours in some directions (recursion, backtracking).

### 5. Hovestar/Plankalkul (Python, 2017, coursework)

- **Says so itself:** "I got rid of the 2d notation because of how awful
  indexing with variables was".
- **Runs.** `python3 src/run.py Tests/01.plan "[5]"` returned `120`.
- Own syntax: `Factorial(V0[:i])=>R0[:i]{ … }`, loops `W1(...) => var`.
- Code is admittedly "fairly hacked together" (the author's words).

## Comparison

| | Rojas 2000 | Zaneham | PlankaC | kubamarc | Hovestar | ours |
|---|---|---|---|---|---|---|
| runs today | no | yes | yes | needs `ply` | yes | yes |
| original 2D notation | no | no | **yes** | no (by design) | no (by design) | no |
| arrays / records | partial | no | yes | yes | partial | no |
| multiple results | no | no | yes | yes | no | no |
| recursion | no | no | no | yes | no | yes, depth 100 |
| tests | unknown | none visible | 46 conformance | thesis examples | 3 cases | 80 |
| licence | n/a | MIT | MIT | none stated | none stated | MIT |
| Arabic documentation | no | no | no | no | no | **yes** |
| relay-level model | no | no | no | no | no | **yes** |

## What we actually have that they do not

1. **Arabic documentation** (`README.ar.md`). None of the five has any.
2. **A relay-level model** (`src/plankalkuel/relay.py`): the interpreter's
   arithmetic traced down to relay contacts and full adders. None of the five
   has one; it is the part of our repo that is ours alone.
3. **A small readable core**: about 700 lines of plain Python for the parser,
   interpreter and CLI, against a C toolchain. It is a teaching artifact, not a
   competitor to PlankaC.

## What we do not have

Types beyond a documentation annotation, arrays, records, multiple result
values, assertions, bytecode or any backend, and the 2D notation. PlankaC has
all of these except recursion, which none of the five has either.

## The honest sentence

We did not build the first modern Plankalkül interpreter, and ours is not the
most capable. What is ours: an Arabic-documented, relay-traceable teaching
interpreter of about 700 lines. Any claim stronger than that is false.

## Corrections after the Arabic documentation (30 December 2026)

Three defects were found in our interpreter while `plankalkuel-arabic.md` was
written, and fixed. Two judgments in this document changed with them:

1. **Arrays: removed, not "index only".** Indexing (`V0[i]`) was parsed, but
   nothing in the language could create an array, so every index failed at run
   time. It is now refused when the program is read, with a message that says
   so. The comparison row is `no`.
2. **Recursion: it works.** A program may call itself; every call gets its own
   variables, and the depth is capped at 100. The row is `yes, depth 100`, and
   the error message names the limit instead of only saying the original
   language has no recursion.
3. **The test count is 80**, not 7, and parse and runtime errors now name the
   source line they stopped on.

Nothing in this document about the other five implementations changed.
