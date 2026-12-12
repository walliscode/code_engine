import filecmp
import subprocess
import sys
from pathlib import Path

import yaml

FIXTURES = Path(__file__).parent / "fixtures"
BASE_SPEC = FIXTURES / "cmake" / "spec.yaml"
DELETE_SPEC = FIXTURES / "delete" / "spec.yaml"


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


def test_delete_removes_listed_files_and_matches_golden_cmake(tmp_path):
    create_base(tmp_path)

    result = generate(tmp_path, DELETE_SPEC)

    assert result.returncode == 0, result.stderr
    assert filecmp.cmp(library(tmp_path) / "CMakeLists.txt", FIXTURES / "delete" / "expected" / "CMakeLists.txt", shallow=False)
    for name in ("include/mid.hpp", "mid.cpp", "alpha.hpp", "alpha.cpp"):
        assert not (library(tmp_path) / name).exists(), name


def test_delete_leaves_unlisted_files_untouched(tmp_path):
    create_base(tmp_path)
    before = library_bytes(tmp_path)

    assert generate(tmp_path, DELETE_SPEC).returncode == 0

    after = library_bytes(tmp_path)
    removed = {library(tmp_path) / p for p in ("include/mid.hpp", "mid.cpp", "alpha.hpp", "alpha.cpp")}
    assert set(after) == set(before) - removed
    for path, content in after.items():
        if path.name != "CMakeLists.txt":
            assert content == before[path], path


def test_delete_previews_each_removal_and_writes_nothing_when_declined(tmp_path):
    create_base(tmp_path)
    before = library_bytes(tmp_path)

    result = generate(tmp_path, DELETE_SPEC, answers="n\n" * 10)

    assert result.returncode == 0, result.stderr
    assert "delete    include/mid.hpp" in result.stdout
    assert "delete    alpha.cpp" in result.stdout
    assert library_bytes(tmp_path) == before


def test_delete_refuses_a_missing_library_and_writes_nothing(tmp_path):
    result = generate(tmp_path, DELETE_SPEC)

    assert result.returncode == 1
    assert "does not exist" in result.stderr
    assert not (tmp_path / "out").exists()


def test_delete_refuses_a_cmakelists_without_target_sources_and_writes_nothing(tmp_path):
    create_base(tmp_path)
    cmake = library(tmp_path) / "CMakeLists.txt"
    cmake.write_text(cmake.read_text().replace("target_sources(", "# target_sources("))
    before = library_bytes(tmp_path)

    result = generate(tmp_path, DELETE_SPEC)

    assert result.returncode == 1
    assert "target_sources" in result.stderr
    assert library_bytes(tmp_path) == before


def test_delete_does_not_need_a_namespace(tmp_path):
    create_base(tmp_path)
    spec = yaml.safe_load(DELETE_SPEC.read_text())
    del spec["namespace"]
    (tmp_path / "delete.yaml").write_text(yaml.safe_dump(spec, sort_keys=False))

    result = generate(tmp_path, tmp_path / "delete.yaml")

    assert result.returncode == 0, result.stderr
    assert not (library(tmp_path) / "mid.cpp").exists()
