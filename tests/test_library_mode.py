import copy
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

BASE = {
    "library": {"name": "sensors", "parent": "src"},
    "namespace": "engine::sensors",
    "files": [
        {
            "name": "sensor_reader",
            "role": "public",
            "classes": [{"name": "SensorReader", "members": [{"name": "read", "returns": "Sample"}]}],
        }
    ],
}
CMAKE = shutil.which("cmake")


def generate(tmp_path: Path, spec: dict, name: str = "spec.yaml"):
    path = tmp_path / name
    path.write_text(yaml.safe_dump(spec, sort_keys=False))
    return subprocess.run(
        [sys.executable, "-m", "code_engine", "generate", str(path)],
        input="y\n" * 10,
        capture_output=True,
        text=True,
        cwd=tmp_path,
    )


def with_mode(mode: str | None, **library) -> dict:
    spec = copy.deepcopy(BASE)
    spec["library"].update(library)
    if mode is not None:
        spec["mode"] = mode
    return spec


def library_bytes(tmp_path: Path) -> dict:
    library = tmp_path / "src" / "sensors"
    return {path: path.read_bytes() for path in library.rglob("*") if path.is_file()}


def test_create_is_the_default_and_makes_a_new_library(tmp_path):
    result = generate(tmp_path, BASE)

    assert result.returncode == 0, result.stderr
    assert (tmp_path / "src" / "sensors" / "CMakeLists.txt").exists()


def test_create_refuses_an_existing_library_and_writes_nothing(tmp_path):
    assert generate(tmp_path, with_mode("create")).returncode == 0
    before = library_bytes(tmp_path)

    result = generate(tmp_path, with_mode("create", name="sensors"), name="second.yaml")

    assert result.returncode == 1
    assert "src/sensors" in result.stderr
    assert "mode: update" in result.stderr
    assert library_bytes(tmp_path) == before


def test_a_second_spec_for_the_same_library_is_refused_without_mode(tmp_path):
    assert generate(tmp_path, BASE).returncode == 0

    result = generate(tmp_path, with_mode(None), name="other.yaml")

    assert result.returncode == 1
    assert "already exists" in result.stderr


def test_update_regenerates_an_existing_library(tmp_path):
    assert generate(tmp_path, BASE).returncode == 0

    result = generate(tmp_path, with_mode("update"))

    assert result.returncode == 0, result.stderr


def test_update_refuses_a_missing_library_and_writes_nothing(tmp_path):
    result = generate(tmp_path, with_mode("update"))

    assert result.returncode == 1
    assert "does not exist" in result.stderr
    assert not (tmp_path / "src").exists()


@pytest.mark.parametrize("mode", ["update", "extend", "delete"])
def test_modes_that_need_a_library_refuse_a_missing_one_and_write_nothing(tmp_path, mode):
    result = generate(tmp_path, with_mode(mode))

    assert result.returncode == 1
    assert "does not exist" in result.stderr
    assert not (tmp_path / "src").exists()


def test_create_ignores_a_directory_without_a_cmake_file(tmp_path):
    (tmp_path / "src" / "sensors").mkdir(parents=True)
    (tmp_path / "src" / "sensors" / "notes.txt").write_text("not a library\n")

    result = generate(tmp_path, BASE)

    assert result.returncode == 0, result.stderr
    assert (tmp_path / "src" / "sensors" / "CMakeLists.txt").exists()


def test_update_refuses_a_directory_without_a_cmake_file_and_writes_nothing(tmp_path):
    (tmp_path / "src" / "sensors").mkdir(parents=True)
    (tmp_path / "src" / "sensors" / "notes.txt").write_text("not a library\n")
    before = library_bytes(tmp_path)

    result = generate(tmp_path, with_mode("update"))

    assert result.returncode == 1
    assert "does not exist" in result.stderr
    assert library_bytes(tmp_path) == before


def test_extend_refuses_when_a_file_it_would_add_already_exists(tmp_path):
    assert generate(tmp_path, BASE).returncode == 0
    extra = with_mode("extend")
    extra["files"][0]["name"] = "sensor_bus"
    (tmp_path / "src" / "sensors" / "include").mkdir(exist_ok=True)
    (tmp_path / "src" / "sensors" / "include" / "sensor_bus.hpp").write_text("// hand-written\n")
    before = library_bytes(tmp_path)

    result = generate(tmp_path, extra, name="extend.yaml")

    assert result.returncode == 1
    assert "include/sensor_bus.hpp" in result.stderr
    assert "already exists" in result.stderr
    assert library_bytes(tmp_path) == before


def test_extend_on_a_library_with_no_clashing_files_is_not_built_yet(tmp_path):
    assert generate(tmp_path, BASE).returncode == 0
    extra = with_mode("extend")
    extra["files"][0]["name"] = "sensor_bus"

    result = generate(tmp_path, extra, name="extend.yaml")

    assert result.returncode == 1
    assert "mode 'extend' is not built yet" in result.stderr


def test_delete_on_an_existing_library_is_not_built_yet(tmp_path):
    assert generate(tmp_path, BASE).returncode == 0

    result = generate(tmp_path, with_mode("delete"), name="delete.yaml")

    assert result.returncode == 1
    assert "mode 'delete' is not built yet" in result.stderr


def test_unknown_mode_reports_its_location(tmp_path):
    result = generate(tmp_path, with_mode("replace"))

    assert result.returncode == 1
    assert "mode: must be one of" in result.stderr
    assert "replace" in result.stderr


@pytest.mark.skipif(CMAKE is None, reason="cmake is not installed")
def test_cmake_rejects_two_libraries_with_the_same_name(tmp_path):
    for parent in ("src", "other"):
        lib = tmp_path / parent / "sensors"
        lib.mkdir(parents=True)
        (lib / "CMakeLists.txt").write_text("add_library(sensors)\n")
    harness = tmp_path / "harness"
    harness.mkdir()
    (harness / "CMakeLists.txt").write_text(
        "cmake_minimum_required(VERSION 4.4)\nproject(harness CXX)\n"
        f"add_subdirectory({tmp_path / 'src' / 'sensors'} first)\n"
        f"add_subdirectory({tmp_path / 'other' / 'sensors'} second)\n"
    )

    configure = subprocess.run([CMAKE, "-S", str(harness), "-B", str(tmp_path / "build")], capture_output=True, text=True)

    assert configure.returncode != 0
    assert "already exists" in configure.stderr
