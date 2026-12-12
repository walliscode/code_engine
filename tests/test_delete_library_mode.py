import subprocess
import sys
from pathlib import Path

FIXTURES = Path(__file__).parent / "fixtures"
BASE_SPEC = FIXTURES / "cmake" / "spec.yaml"
DELETE_LIBRARY_SPEC = FIXTURES / "delete_library" / "spec.yaml"


def generate(tmp_path: Path, spec: Path, answers: str = "y\n" * 10):
    return subprocess.run(
        [sys.executable, "-m", "code_engine", "generate", str(spec)],
        input=answers,
        capture_output=True,
        text=True,
        cwd=tmp_path,
    )


def library(tmp_path: Path) -> Path:
    return tmp_path / "out" / "sensors"


def library_bytes(tmp_path: Path) -> dict:
    if not library(tmp_path).exists():
        return {}
    return {path: path.read_bytes() for path in library(tmp_path).rglob("*") if path.is_file()}


def create_base(tmp_path: Path):
    result = generate(tmp_path, BASE_SPEC)
    assert result.returncode == 0, result.stderr


def test_delete_library_removes_the_whole_library_directory(tmp_path):
    create_base(tmp_path)

    result = generate(tmp_path, DELETE_LIBRARY_SPEC)

    assert result.returncode == 0, result.stderr
    assert not library(tmp_path).exists()


def test_delete_library_removes_hand_written_files_too(tmp_path):
    create_base(tmp_path)
    (library(tmp_path) / "notes.txt").write_text("hand-written\n")

    assert generate(tmp_path, DELETE_LIBRARY_SPEC).returncode == 0

    assert not library(tmp_path).exists()


def test_delete_library_previews_every_file_and_directory(tmp_path):
    create_base(tmp_path)

    result = generate(tmp_path, DELETE_LIBRARY_SPEC, answers="n\n" * 10)

    assert result.returncode == 0, result.stderr
    assert "delete    CMakeLists.txt" in result.stdout
    assert "delete    include/zeta.hpp" in result.stdout
    assert "delete    include" in result.stdout


def test_delete_library_keeps_everything_when_declined(tmp_path):
    create_base(tmp_path)
    before = library_bytes(tmp_path)

    result = generate(tmp_path, DELETE_LIBRARY_SPEC, answers="n\n" * 10)

    assert result.returncode == 0, result.stderr
    assert library_bytes(tmp_path) == before
    assert "skipped   include" in result.stdout


def test_delete_library_keeps_a_directory_that_still_holds_a_declined_file(tmp_path):
    create_base(tmp_path)
    answers = "y\n" * 4 + "n\n" + "y\n" * 4

    result = generate(tmp_path, DELETE_LIBRARY_SPEC, answers=answers)

    assert result.returncode == 0, result.stderr
    assert "kept      include" in result.stdout
    assert (library(tmp_path) / "include" / "zeta.hpp").exists()


def test_delete_library_refuses_a_missing_library_and_writes_nothing(tmp_path):
    result = generate(tmp_path, DELETE_LIBRARY_SPEC)

    assert result.returncode == 1
    assert "does not exist" in result.stderr
    assert not (tmp_path / "out").exists()
