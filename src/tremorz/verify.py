"""Behavioral verification: run original and obfuscated side by side.

Necessary, not sufficient (see AGENTS.md): this diffs stdout + exit code
only. Both scripts are run from their own temp directory under the *same
basename*, so ``__file__``/``sys.argv[0]`` values match. Structural breakage
that does not reach stdout (traceback line numbers, ``inspect`` ...) is not
caught here — the test cases are responsible for exercising those surfaces.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Result:
    ok: bool
    orig_stdout: str
    orig_rc: int
    obf_stdout: str
    obf_rc: int


def _run(script: Path) -> tuple[str, int]:
    with tempfile.TemporaryDirectory(prefix="tremorz-verify-") as td:
        dest = Path(td) / script.name
        shutil.copy(script, dest)
        proc = subprocess.run(
            [sys.executable, dest.name],
            cwd=td,
            capture_output=True,
            text=True,
            timeout=30,
        )
    return proc.stdout, proc.returncode


def compare(original: Path, obfuscated: Path) -> Result:
    orig_stdout, orig_rc = _run(original)
    obf_stdout, obf_rc = _run(obfuscated)
    return Result(
        ok=(orig_stdout == obf_stdout and orig_rc == obf_rc),
        orig_stdout=orig_stdout,
        orig_rc=orig_rc,
        obf_stdout=obf_stdout,
        obf_rc=obf_rc,
    )


def verify(original: Path, obfuscated: Path) -> bool:
    return compare(original, obfuscated).ok