import filecmp
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

FIXTURE = Path(__file__).parent / "fixtures" / "cmake"
CMAKE = shutil.which("cmake")
needs_cmake = pytest.mark.skipif(CMAKE is None, reason="cmake is not installed")


def generate(tmp_path: Path, spec_path: Path):
    return subprocess.run(
        [sys.executable, "-m", "code_engine", "generate", str(spec_path)],
        input="y\n" * 10,
        capture_output=True,
        text=True,
        cwd=tmp_path,
    )


def generate_dict(tmp_path: Path, spec: dict):
    path = tmp_path / "spec.yaml"
    path.write_text(yaml.safe_dump(spec, sort_keys=False))
    return generate(tmp_path, path)


def library_dir(tmp_path: Path) -> Path:
    return tmp_path / "out" / "sensors"


def configure(tmp_path: Path):
    harness = tmp_path / "harness"
    harness.mkdir(exist_ok=True)
    (harness / "CMakeLists.txt").write_text(
        f"cmake_minimum_required(VERSION 4.4)\nproject(harness CXX)\nadd_subdirectory({library_dir(tmp_path)} sensors)\n"
    )
    return subprocess.run([CMAKE, "-S", str(harness), "-B", str(tmp_path / "build")], capture_output=True, text=True)


def test_cmakelists_matches_golden_file_byte_for_byte(tmp_path):
    result = generate(tmp_path, FIXTURE / "spec.yaml")

    assert result.returncode == 0, result.stderr
    assert filecmp.cmp(library_dir(tmp_path) / "CMakeLists.txt", FIXTURE / "expected" / "CMakeLists.txt", shallow=False)


def test_standard_is_omitted_when_the_spec_does_not_set_it(tmp_path):
    spec = yaml.safe_load((FIXTURE / "spec.yaml").read_text())
    del spec["standard"]

    result = generate_dict(tmp_path, spec)

    assert result.returncode == 0, result.stderr
    text = (library_dir(tmp_path) / "CMakeLists.txt").read_text()
    assert "CXX_STANDARD" not in text
    assert "cmake_minimum_required" not in text


def test_library_without_public_headers_has_no_public_file_set(tmp_path):
    spec = yaml.safe_load((FIXTURE / "spec.yaml").read_text())
    for file in spec["files"]:
        file["role"] = "private"

    result = generate_dict(tmp_path, spec)

    assert result.returncode == 0, result.stderr
    text = (library_dir(tmp_path) / "CMakeLists.txt").read_text()
    assert "FILE_SET library_public_headers" not in text
    assert "BASE_DIRS" not in text
    assert "target_include_directories(sensors PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/include)" in text
    assert "FILE_SET SOURCES" in text


@needs_cmake
def test_generated_cmakelists_configures_with_cmake(tmp_path):
    result = generate(tmp_path, FIXTURE / "spec.yaml")
    assert result.returncode == 0, result.stderr

    result = configure(tmp_path)

    assert result.returncode == 0, result.stderr + result.stdout


@needs_cmake
def test_bare_name_include_builds_with_cmake(tmp_path):
    spec = yaml.safe_load((FIXTURE / "spec.yaml").read_text())
    spec["files"][0]["classes"][0]["members"][0]["returns"] = "int"
    result = generate_dict(tmp_path, spec)
    assert result.returncode == 0, result.stderr
    lib = library_dir(tmp_path)
    (lib / "zeta.cpp").write_text(
        '#include "zeta.hpp"\n#include "alpha.hpp"\nnamespace engine::sensors {\nint Zeta::run() { return 0; }\n}\n'
    )
    (lib / "alpha.cpp").write_text('#include "alpha.hpp"\n')
    (lib / "mid.cpp").write_text('#include "mid.hpp"\n')

    assert configure(tmp_path).returncode == 0
    build = subprocess.run([CMAKE, "--build", str(tmp_path / "build")], capture_output=True, text=True)

    assert build.returncode == 0, build.stderr + build.stdout
