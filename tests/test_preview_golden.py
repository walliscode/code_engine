from cli_helpers import FIXTURES, create_base, generate, library, library_bytes

EXTEND_SPEC = FIXTURES / "extend" / "spec.yaml"
DELETE_SPEC = FIXTURES / "delete" / "spec.yaml"
EXTEND_GOLDEN = FIXTURES / "preview" / "expected_extend.txt"
DELETE_GOLDEN = FIXTURES / "preview" / "expected_delete.txt"


def test_extend_preview_matches_golden_and_writes_nothing_when_declined(tmp_path):
    create_base(tmp_path)
    before = library_bytes(tmp_path)

    result = generate(tmp_path, EXTEND_SPEC, answers="n\n" * 5)

    assert result.returncode == 0, result.stderr
    assert result.stdout == EXTEND_GOLDEN.read_text(encoding="utf-8")
    assert library_bytes(tmp_path) == before


def test_delete_preview_matches_golden_and_writes_nothing_when_declined(tmp_path):
    create_base(tmp_path)
    before = library_bytes(tmp_path)

    result = generate(tmp_path, DELETE_SPEC, answers="n\n" * 5)

    assert result.returncode == 0, result.stderr
    assert result.stdout == DELETE_GOLDEN.read_text(encoding="utf-8")
    assert library_bytes(tmp_path) == before


def test_force_applies_a_delete_run_without_prompting(tmp_path):
    create_base(tmp_path)

    result = generate(tmp_path, DELETE_SPEC, flags=("--force",))

    assert result.returncode == 0, result.stderr
    assert "[y/N]" not in result.stdout
    assert not (library(tmp_path) / "mid.cpp").exists()
