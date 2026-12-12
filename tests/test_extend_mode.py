import filecmp
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

FIXTURES = Path(__file__).parent / "fixtures"
BASE_SPEC = FIXTURES / "cmake" / "spec.yaml"
EXTEND_SPEC = FIXTURES / "extend" / "spec.yaml"
CMAKE = shutil.which("cmake")


def generate(tmp_path: Path, spec: Path):
    return subprocess.run(
        [sys.executable, "-m", "code_engine", "generate", str(spec)],
        input="y\n" * 10,
        capture_output=True,
        text=True,
        cwd=tmp_path,
    )


def library(tmp_path: Path) -> Path:
    return tmp_path / "out" / "sensors"


def library_bytes(tmp_path: Path) -> dict:
    return {path: path.read_bytes() for path in library(tmp_path).rglob("*") if path.is_file()}


def create_base(tmp_path: Path):
    result = generate(tmp_path, BASE_SPEC)
    assert result.returncode == 0, result.stderr


def test_extend_merges_new_files_into_cmakelists_and_matches_golden(tmp_path):
    create_base(tmp_path)

    result = generate(tmp_path, EXTEND_SPEC)

    assert result.returncode == 0, result.stderr
    assert filecmp.cmp(library(tmp_path) / "CMakeLists.txt", FIXTURES / "extend" / "expected" / "CMakeLists.txt", shallow=False)


def test_extend_writes_new_files_at_their_role_locations(tmp_path):
    create_base(tmp_path)

    assert generate(tmp_path, EXTEND_SPEC).returncode == 0

    assert (library(tmp_path) / "bravo.hpp").exists()
    assert (library(tmp_path) / "bravo.cpp").exists()
    assert (library(tmp_path) / "include" / "omega.hpp").exists()
    assert (library(tmp_path) / "omega.cpp").exists()


def test_extend_leaves_existing_files_unchanged(tmp_path):
    create_base(tmp_path)
    before = library_bytes(tmp_path)

    assert generate(tmp_path, EXTEND_SPEC).returncode == 0

    after = library_bytes(tmp_path)
    for path, content in before.items():
        if path.name == "CMakeLists.txt":
            continue
        assert after[path] == content, path


def test_extend_into_a_private_only_library_adds_the_public_set(tmp_path):
    spec = yaml.safe_load(BASE_SPEC.read_text())
    for file in spec["files"]:
        file["role"] = "private"
    (tmp_path / "base.yaml").write_text(yaml.safe_dump(spec, sort_keys=False))
    assert generate(tmp_path, tmp_path / "base.yaml").returncode == 0

    assert generate(tmp_path, EXTEND_SPEC).returncode == 0

    text = (library(tmp_path) / "CMakeLists.txt").read_text()
    assert "FILE_SET library_public_headers" in text
    assert "      include/omega.hpp" in text


@pytest.mark.skipif(CMAKE is None, reason="cmake is not installed")
def test_extended_library_configures_with_cmake(tmp_path):
    create_base(tmp_path)
    assert generate(tmp_path, EXTEND_SPEC).returncode == 0
    harness = tmp_path / "harness"
    harness.mkdir()
    (harness / "CMakeLists.txt").write_text(
        f"cmake_minimum_required(VERSION 4.4)\nproject(harness CXX)\nadd_subdirectory({library(tmp_path)} sensors)\n"
    )

    configure = subprocess.run([CMAKE, "-S", str(harness), "-B", str(tmp_path / "build")], capture_output=True, text=True)

    assert configure.returncode == 0, configure.stderr + configure.stdout


def test_extend_keeps_hand_written_lines_and_adds_its_entries(tmp_path):
    create_base(tmp_path)
    cmake = library(tmp_path) / "CMakeLists.txt"
    text = cmake.read_text()
    text = text.replace("target_include_directories", "# hand-written note\ntarget_include_directories")
    text += "target_link_libraries(sensors PRIVATE m)\n"
    cmake.write_text(text)

    result = generate(tmp_path, EXTEND_SPEC)

    assert result.returncode == 0, result.stderr
    after = cmake.read_text()
    assert "# hand-written note\n" in after
    assert "target_link_libraries(sensors PRIVATE m)\n" in after
    assert "      include/omega.hpp\n" in after
    assert "      bravo.cpp\n" in after


def test_extend_refuses_a_cmakelists_without_target_sources_and_writes_nothing(tmp_path):
    create_base(tmp_path)
    cmake = library(tmp_path) / "CMakeLists.txt"
    cmake.write_text(cmake.read_text().replace("target_sources(", "# target_sources("))
    before = library_bytes(tmp_path)

    result = generate(tmp_path, EXTEND_SPEC)

    assert result.returncode == 1
    assert "target_sources" in result.stderr
    assert library_bytes(tmp_path) == before


def test_extend_refuses_a_spec_standard_that_differs_from_the_file_and_writes_nothing(tmp_path):
    create_base(tmp_path)
    spec = yaml.safe_load(EXTEND_SPEC.read_text())
    spec["standard"] = "c++17"
    (tmp_path / "extend.yaml").write_text(yaml.safe_dump(spec, sort_keys=False))
    before = library_bytes(tmp_path)

    result = generate(tmp_path, tmp_path / "extend.yaml")

    assert result.returncode == 1
    assert "CXX_STANDARD" in result.stderr
    assert library_bytes(tmp_path) == before
