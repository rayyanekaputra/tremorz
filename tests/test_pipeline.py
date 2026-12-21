"""Parametrized verification: every case must verify at every level."""

from __future__ import annotations

from pathlib import Path

import pytest

from tremorz import verify as verify_mod
from tremorz.pipeline import obfuscate_source

CASES = sorted((Path(__file__).parent / "cases").glob("*.py"))
LEVELS = list(range(1, 11))


@pytest.mark.parametrize("level", LEVELS)
@pytest.mark.parametrize("case", CASES, ids=lambda p: p.name)
def test_case_verifies(case: Path, level: int, tmp_path: Path) -> None:
    source = case.read_text()
    obfuscated = obfuscate_source(source, level)
    assert obfuscated.strip(), "output is empty"

    obf_file = tmp_path / case.name
    obf_file.write_text(obfuscated)

    result = verify_mod.compare(case, obf_file)
    assert result.ok, (
        f"{case.name} broke at level {level}:\n"
        f"  orig (rc={result.orig_rc}): {result.orig_stdout!r}\n"
        f"  obf  (rc={result.obf_rc}): {result.obf_stdout!r}"
    )


def test_hello_world_string_hidden() -> None:
    out = obfuscate_source('print("Hello, World!")\n', 2)
    assert "Hello" not in out
    assert "print" not in out


def test_level3_is_one_opaque_line() -> None:
    out = obfuscate_source('print("Hello, World!")\n', 3)
    assert "exec(compile(bytes(" in out
    assert "Hello" not in out
    assert out.count("\n") <= 2


def test_docstring_stripped() -> None:
    out = obfuscate_source(
        '"""Module doc."""\n\n\ndef f():\n    """Doc."""\n    return 1\n', 1
    )
    assert "Doc" not in out
    assert out.strip().endswith("return 1")


def test_invalid_level_rejected() -> None:
    import pytest as _pytest

    with _pytest.raises(ValueError):
        obfuscate_source("x = 1\n", 99)