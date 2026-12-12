import subprocess
import sys
from pathlib import Path

from cli_helpers import BASE_SPEC, FIXTURES, create_base, generate

EXTEND_SPEC = FIXTURES / "extend" / "spec.yaml"
GOLDEN = FIXTURES / "preview" / "expected_extend.txt"


def test_extend_preview_matches_golden_and_writes_nothing_when_declined(tmp_path):
    create_base(tmp_path)
    before = (tmp_path / "out" / "sensors" / "CMakeLists.txt").read_bytes()

    result = generate(tmp_path, EXTEND_SPEC, answers="n\n" * 5)

    assert result.returncode == 0, result.stderr
    assert result.stdout == GOLDEN.read_text(encoding="utf-8")
    assert (tmp_path / "out" / "sensors" / "CMakeLists.txt").read_bytes() == before
