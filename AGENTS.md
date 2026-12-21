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
- **Levels, not flags**: CLI exposes `--level 1..10` (each level adds one pass
  to the levels below it; 1–3 keep their original semantics):
  - 1 = minify + name mangling (the minifier heritage)
  - 2 = + string literal encoding + call indirection
  - 3 = + exec/compile layering (one opaque line of output)
  - 4 = + integer literal obfuscation (XOR arithmetic)
  - 5 = + boolean literal hiding (`True`/`False` -> comparisons)
  - 6 = + dead-store injection (one unused local per function)
  - 7 = + import indirection (`import x` -> `__import__`)
  - 8 = + string splitting (literals -> char concatenations)
  - 9 = + unreachable-branch injection (one dead `if` per function)
  - 10 = + a second exec/compile layer (double-wrapped)
  - Note: exec/compile wrapping applies at every level >= 3, so levels 4–9 are
    emitted as one opaque line whose embedded source carries the extra passes.
- **Cosmetic mangling vocab**: `--function-names food|dogs` renames locals from
  a themed word list (`corgi`, `pug`, ...) instead of `_t1, _t2`; default is
  `_t`. Purely cosmetic — it changes which *name* is generated, never which
  names are eligible for renaming or any correctness rule.
- **Stdlib only at runtime.** Do not add runtime dependencies without asking.
- The adversary is a **human reading the file**, not a determined reverse
  engineer. Deters casual reading; does not attempt anti-tamper or anti-debug.

## Project layout
```
src/tremorz/
  cli.py           # argparse CLI (colored help, --level, --function-names)
  pipeline.py      # pass orchestration + level/theme gating (fixed pass order)
  verify.py        # before/after execution check (stdout + exit code diff)
  passes/          # one module per transform:
                   #   minify, mangle, strings, exec_wrap  (levels 1-3)
                   #   numbers, booleans, junk, imports, strsplit, branches (4-9)
                   #   _namewords.py  (themed vocab for --function-names)
                   #   _util.py       (shared helpers: bound_names/_identifiers)
examples/
  demo.py          # small input used by the README demo gifs
tests/
  cases/           # sample scripts, one per feature/edge case (verify blind spots
                   # included: traceback_case.py, file_case.py)
tapes/             # one VHS .tape per README section + its rendered .gif
README.md          # English; README.id.md is the Bahasa Indonesia version
```

## Commands
- Run tests: `uv run pytest`
- Run the tool: `uv run tremorz <in.py> -o <out.py> --level <1..10> [--function-names food|dogs]`
- Add dev deps: `uv add --dev <pkg>`
- Sync env: `uv sync`
- Regenerate a demo gif: `vhs tapes/<name>.tape` (needs charmbracelet/vhs)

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
- Keep passes composable: `pipeline.obfuscate(tree, level, function_names)`
  applies passes in a fixed order; document that order in `pipeline.py`.
- Every new README section gets a VHS tape in `tapes/` capped at ~15s.

## Abliterated
Notes from building the POC end-to-end. Complements the Opus section above
with what actually broke in practice, and the habits that caught it.

- **The three bugs the Opus notes predicted were the only three bugs.** All
  failures during the build were: (1) guard collection that never descended
  into function bodies (a `NodeVisitor` method that forgot `generic_visit`),
  (2) string-bound names — `arg`, `except ... as`, nested `def`/`class`
  names — renamed at Name occurrences but not at their bindings, and (3)
  `__`-prefixed generated names getting private-mangled in class bodies. Every
  one surfaced as a verify failure on the test cases, not by inspection.
  Keep it that way: when a test fails, fix the pass, don't weaken the case.

- **`NodeVisitor` methods that forget `generic_visit` fail silently.** A
  visitor that records something but doesn't recurse truncates the whole walk,
  and the symptom is unrelated-looking (empty guard sets, names renamed that
  shouldn't be). When a guard set is unexpectedly empty, check this first.
  `visit_FunctionDef`/`visit_ClassDef` in `_Guards` must call
  `generic_visit(node)`.

- **Generated names: single leading underscore only.** `_t1`, never `__t1`
  — double underscores are private-mangled inside class bodies and blow up as
  `NameError: _SomeClass__t1`. Also check candidates against every
  identifier in the file (see `_mapped` in `mangle.py`).

- **String-bound names are a category, not an edge case.** Anything bound via
  a bare `.name`/`.arg` string field (`ast.arg`, `ast.ExceptHandler.name`,
  `FunctionDef.name`, `ClassDef.name`) must be renamed in lockstep with its
  Name occurrences, or not at all. If a new binding kind is added (e.g.
  match-statement captures — already handled in `_bindings`), check how its
  occurrences resolve before renaming.

- **The same-basename trick is what makes verify honest.** `verify.py` runs
  both scripts from their own temp dirs under the *same basename*, so
  `__file__` and `sys.argv[0]` compare equal. Without it, the `__file__`
  test case can never pass and gets deleted — and then level 3 has no
  structural coverage at all. Don't "simplify" this away.

- **Level 3's `globals()` and `__file__` are load-bearing.**
  `exec(compile(src, __file__, 'exec'), globals())` keeps
  `__name__ == '__main__'`, `__file__` reads, and traceback filenames
  working when run as a script. Line numbers inside tracebacks still shift —
  accepted, documented in `exec_wrap.py`. Traceback test cases print only
  `type(e).__name__` and `co_name`, never line numbers, for exactly this
  reason.

- **f-string `=` debug output pins the *source text* of the expression.**
  The guard in `_Guards.visit_FormattedValue` adds the value's name to the
  skip set whenever any format-spec constant contains `=`. Python's exact
  AST shape for `f"{x=}"` varies by minor version, so the guard is
  deliberately over-broad (regex `\w+=` over all spec constants). Overly
  cautious guards are cheap; a renamed `x` printing as `_t1=` is not.

- **Strings pass: shadow detection must use *bindings*, not references.**
  The builtin-call rewrite (`print` → `getattr(builtins, ...)`) is only
  safe if the name is never *bound* anywhere. Collecting all Name
  references instead (first attempt) makes the rewrite never fire, because
  `print` is referenced wherever it's called. `bound_names` vs
  `bound_identifiers` in `_util.py` exist separately for this reason.

- **Known, documented tradeoff:** f-string literal parts (Constant chunks
  inside `JoinedStr`) are not string-encoded at level 2 — only the
  interpolated expressions are transformed. Fixing it means walking
  `FormattedValue` internals without touching `=` debug specs; doable, just
  not needed for the POC. It's the first real improvement if this grows up.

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

- **Keep passes honestly pure.** `pipeline.obfuscate` depends on each pass not mutating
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
