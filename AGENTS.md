# AGENTS.md — tremorz

## What this is
A proof-of-concept Python obfuscator, conceptually adapted from JS minification.
Core idea: run semantics-preserving AST transforms (like a minifier) plus
literal-hiding passes, so that even a trivial script like hello world becomes
unreadable to a casual reader.

Runtime dependencies are intentionally **stdlib-only** (built on the `ast`
module). Dev dependencies (pytest, etc.) are managed with **uv**.

## Design principles
- **Correctness first**: an obfuscated script MUST produce identical stdout and
  exit code to the original. `src/tremorz/verify.py` is the source of truth;
  every pass must keep verification green. Run it early and often.
- **Pass architecture**: all transforms are independent passes over the AST,
  orchestrated by `pipeline.py`. A pass receives an `ast.Module` and returns
  an `ast.Module`. Passes never depend on each other's internals.
- **Levels, not flags**: CLI exposes `--level 1|2|3`:
  - 1 = minify + name mangling (the minifier heritage)
  - 2 = + string literal encoding + call indirection
  - 3 = + exec/compile layering (one opaque line of output)
- **Stdlib only at runtime.** Do not add runtime dependencies without asking.
- The adversary is a **human reading the file**, not a determined reverse
  engineer. Deters casual reading; does not attempt anti-tamper or anti-debug.

## Project layout
```
src/tremorz/
  passes/          # one module per transform (minify, mangle, strings, exec_wrap)
  pipeline.py      # pass orchestration + levels
  verify.py        # before/after execution check (stdout + exit code diff)
tests/
  cases/           # sample scripts (hello_world.py, functions, classes, f-strings, imports, __main__ guard)
```

## Commands
- Run tests: `uv run pytest`
- Run the tool: `uv run tremorz <in.py> -o <out.py> --level <1|2|3>`
- Add dev deps: `uv add --dev <pkg>`
- Sync env: `uv sync`

## Conventions
- Python ≥ 3.12. Type hints everywhere; passes are pure functions.
- Every new pass needs at least one test case in `tests/cases/` that passes
  verification at the level that enables it.
- Test cases must *exercise* verify's blind spots, not just normal output:
  include (from day one) a script that catches an exception and prints the
  traceback, and one that prints `__file__` — so structural breakage by any
  pass (especially level 3) surfaces as a stdout diff instead of passing green.
- Never mangle builtins or module-level names at level 1 (locals only);
  globals/builtins are handled via call-indirection at level 2.
- Keep passes composable: `pipeline.run(ast, level)` applies passes in a
  fixed order; document that order in `pipeline.py`.

## Opus
Engineering notes for whoever (or whatever) works on this next. These are the
things most likely to bite, in rough order of how often they do.

- **`verify.py` checks behavior, not integrity.** It diffs stdout + exit code,
  nothing else. A pass can collapse the file to garbage and still verify green
  as long as the program *prints* the same thing. So verify is necessary, not
  sufficient: it will not catch a broken `__file__`, mangled tracebacks, wrong
  line numbers, or anything observed through `inspect`/`logging`. Treat a green
  verify as "didn't obviously break", not "correct".

- **Level 3 is the one that lies to you.** exec/compile layering routinely wrecks
  tracebacks, `__name__ == "__main__"` detection, `__file__`, and line numbers,
  yet sails through verify because stdout is unchanged. If you touch level 3,
  add test cases that *exercise* those surfaces (a script that raises and prints
  the traceback, a script that reads `__file__`) so the breakage shows up as a
  stdout diff.

- **Name mangling is where real correctness bugs live.** The "locals only at
  level 1" rule is right, but the hard cases are: `nonlocal`/`global`
  declarations, closure capture, comprehension/generator scopes (each has its
  own scope in py3), the walrus operator, and names reached by *string* rather
  than binding — `getattr(obj, "field")`, `**kwargs` keys, `vars()`, f-string
  `=` debugging (`f"{x=}"`). If a name can be referenced as a string, renaming
  the binding silently desyncs it. When in doubt, don't rename it.

- **`ast.unparse` is not a perfect round-trip.** It is faithful for most code but
  loses or normalizes some constructs, and behavior shifts across Python minor
  versions. Pinning ≥3.12 narrows this. Any new syntax (match statements, PEP
  695 type params, new f-string internals in 3.12+) deserves its own test case
  before you trust a pass over it.

- **Keep passes honestly pure.** `pipeline.run` depends on each pass not mutating
  shared state or relying on a prior pass's internals. If you need `ast.fix_
  missing_locations` or a fresh `ast.parse(ast.unparse(tree))` to stabilize
  positions, do it *inside* the pass and return a clean module — don't leave
  half-fixed nodes for the next pass to trip on.

- **Scope discipline.** Everything under "Out of scope" below is out of scope on
  purpose, not by oversight. Opaque predicates and control-flow flattening in
  particular are a different project with a different threat model; adding them
  quietly changes what this tool claims to be. If a request points that way,
  flag it rather than silently expanding scope.

## Out of scope (for the POC)
Opaque predicates, control-flow flattening, anti-tamper, .pyc/binary output,
obfuscated-code performance.
