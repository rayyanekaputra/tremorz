# CLAUDE.md — tremorz

**Read `AGENTS.md` first.** It is the source of truth for what this project is,
its design principles, levels, layout, commands, and scope. This file only adds
how to work in the repo; it does not repeat AGENTS.md.

## Working agreement
- **Verify before claiming done.** `uv run pytest` must be green, and any script
  you touch must round-trip through the obfuscator with identical stdout + exit
  code. Don't report success you haven't run.
- **Correctness beats obfuscation.** If a pass can't preserve behavior for some
  construct, skip that construct rather than mangle it. A green `verify.py` is
  "didn't obviously break", not "correct" — see the Opus notes in AGENTS.md.
- **Stay in scope.** Runtime stays stdlib-only; dev deps go through `uv add
  --dev`. The items under "Out of scope" in AGENTS.md are deliberate — flag
  requests that cross that line instead of quietly expanding the project.

## Conventions not already in AGENTS.md
- Temporary/obfuscated-output files go in the scratchpad, never the repo. Only
  `tests/cases/*.py` and real source belong under version control.
- When adding a pass, put it in `src/tremorz/passes/` as a pure
  `ast.Module -> ast.Module` function and register its order in `pipeline.py`.
- Keep test cases deterministic (no `input()`, no clocks/RNG) so verify can diff
  stdout. If a case must test a failure path, make the failure itself the output.

## Quick map
- `src/tremorz/passes/` — minify, mangle, strings, exec_wrap (L1-3); numbers,
  booleans, junk, imports, strsplit, branches (L4-9); `_namewords.py` (themes),
  `_util.py` (helpers)
- `src/tremorz/pipeline.py` — fixed pass order + level/theme gating
- `src/tremorz/cli.py` — colored CLI (`--level 1..10`, `--function-names`)
- `src/tremorz/verify.py` — before/after execution check
- `tests/cases/` — sample scripts, one per feature/edge case
- `examples/demo.py` — README demo input; `tapes/` — VHS tapes + gifs
- `README.md` / `README.id.md` — English / Bahasa Indonesia
