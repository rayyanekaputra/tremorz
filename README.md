# tremorz

*[bahasa indonesia »](README.id.md)*

a proof-of-concept python obfuscator that **turns readable scripts into
unreadable ones while keeping them behaving exactly the same**.

it runs semantics-preserving ast transforms (think of a minifier) plus
literal-hiding and layering passes, so even a trivial `hello world` becomes
something a casual reader won't want to touch. runtime is **stdlib-only** —
no dependencies ship with the obfuscated file.

![tremorz overview demo](tapes/overview.gif)

> ⚠ this poc **only makes code hard to read**. it is not anti-tamper and not
> anti-debug — point a debugger at it and everything is revealed again. the
> only adversary it deters is a human skimming the file. same stdout, same exit
> code, just unpleasant to read.

## what it does

- strips docstrings and comments, renames local names
- byte-encodes string literals and routes builtin calls through `getattr`
- rewrites integers as arithmetic, booleans as comparisons, splits strings
- turns imports into `__import__`, injects dead code
- can fold the whole program into one opaque `exec(compile(...))` line

every transform is an independent pass over the ast, and the output is checked
to produce **identical stdout and exit code** to the original.

## install

needs python 3.12+ and [uv](https://docs.astral.sh/uv/).

```sh
git clone <repo url> tremorz
cd tremorz
uv sync
```

![install demo](tapes/install.gif)

## quickstart

```sh
uv run tremorz examples/demo.py -o out.py            # level 1
uv run python out.py                                 # still runs the same
```

![quickstart demo](tapes/quickstart.gif)

the input file is never touched; the obfuscated code goes to `-o`.

## levels

pick how hard to obfuscate with `--level 1..10`. each level adds one pass on
top of the ones below it; levels 1–3 keep the original poc semantics.

![levels demo](tapes/levels.gif)

| level | adds        | what the pass does                                    |
|-------|-------------|-------------------------------------------------------|
| `1`   | minify + mangle | strip docstrings/comments, rename local names     |
| `2`   | strings     | byte-encode string literals, indirect builtin calls   |
| `3`   | exec layer  | wrap the whole program in one `exec/compile` line     |
| `4`   | numbers     | rewrite int literals as `xor` arithmetic              |
| `5`   | booleans    | hide `True`/`False` as comparisons (`1==1` / `1!=1`)  |
| `6`   | junk        | inject one unused dead-store local per function       |
| `7`   | imports     | turn `import x` into `__import__` assignments          |
| `8`   | strsplit    | split string literals into char concatenations        |
| `9`   | branches    | inject one unreachable branch per function            |
| `10`  | double exec | wrap a second `exec/compile` layer around level 3     |

> note: exec-wrapping kicks in at every level ≥ 3, so levels 4–9 also come out
> as a single opaque line whose embedded source carries the extra passes.

## name themes

for fun, `--function-names` picks the vocabulary for mangled local names. the
default is boring (`_t1`, `_t2`); the themes are not.

![themes demo](tapes/themes.gif)

| theme     | mangled names look like   |
|-----------|---------------------------|
| `default` | `_t1`, `_t2`, `_t3`, ...   |
| `food`    | `apple`, `bagel`, `caper`, ... |
| `dogs`    | `corgi`, `pug`, `husky`, ... |

```sh
uv run tremorz examples/demo.py -o out.py --function-names dogs
# def greet(corgi, pug=3):
#     for beagle in range(pug): ...
```

it's purely cosmetic — the theme changes which *name* is generated, never which
names are eligible for renaming or any correctness rule.

## the help menu

`--help` is colorized (honoring `NO_COLOR` / `FORCE_COLOR` / `--no-color`) and
spells out every level and theme.

![help demo](tapes/help.gif)

## correctness

the whole point is that the output still works. `src/tremorz/verify.py` runs the
original and the obfuscated file side by side and diffs stdout + exit code.

![verify demo](tapes/verify.gif)

> it checks behavior, not structure — a green verify means "didn't obviously
> break", not "byte-for-byte faithful". tracebacks and line numbers can still
> shift at the exec-wrapped levels.

## flags

| flag                     | what it does                                          |
|--------------------------|------------------------------------------------------|
| `input`                  | source `.py` file to obfuscate                        |
| `-o`, `--output FILE`    | where to write the obfuscated `.py` (required)        |
| `--level 1..10`          | how hard to obfuscate (default `1`)                   |
| `--function-names THEME` | mangled-name vocabulary: `default`, `food`, `dogs`    |
| `--no-color`             | disable colored help/output                           |
| `-h`, `--help`           | show the help menu                                    |

## development

```sh
uv run pytest -q
```

the test matrix runs every sample script at every level, so a broken pass shows
up as a failed verification.

![development demo](tapes/development.gif)

project notes for contributors live in [agents.md](AGENTS.md) and
[claude.md](CLAUDE.md). the demo gifs are generated from the `.tape` files in
[tapes/](tapes) with [vhs](https://github.com/charmbracelet/vhs):

```sh
vhs tapes/overview.tape      # regenerate one
for t in tapes/*.tape; do vhs "$t"; done   # all of them
```

## out of scope

opaque predicates, control-flow flattening, anti-tamper, `.pyc`/binary output,
and obfuscated-code performance. this is a poc, not a product.
