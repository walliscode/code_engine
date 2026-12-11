import copy
import filecmp
import subprocess
import sys
from pathlib import Path

import yaml

BASE = {
    "library": {"name": "sensors", "parent": "src"},
    "namespace": "engine::sensors",
    "files": [
        {
            "name": "include/sensor_reader",
            "classes": [{"name": "SensorReader", "members": [{"name": "read", "returns": "Sample"}]}],
        }
    ],
}


def generate(tmp_path: Path, spec: dict, extra_args: tuple[str, ...] = ()):
    path = tmp_path / "spec.yaml"
    path.write_text(yaml.safe_dump(spec, sort_keys=False))
    return subprocess.run(
        [sys.executable, "-m", "code_engine", "generate", str(path), *extra_args],
        input="y\n" * 10,
        capture_output=True,
        text=True,
        cwd=tmp_path,
    )


def with_change(change) -> dict:
    spec = copy.deepcopy(BASE)
    change(spec)
    return spec


def test_library_is_written_under_parent_and_name(tmp_path):
    result = generate(tmp_path, BASE)

    assert result.returncode == 0, result.stderr
    assert (tmp_path / "src" / "sensors" / "include" / "sensor_reader.hpp").exists()
    assert (tmp_path / "src" / "sensors" / "include" / "sensor_reader.cpp").exists()


def test_nested_parent_is_created(tmp_path):
    result = generate(tmp_path, with_change(lambda s: s["library"].update(parent="libs/deep")))

    assert result.returncode == 0, result.stderr
    assert (tmp_path / "libs" / "deep" / "sensors" / "include" / "sensor_reader.hpp").exists()


def test_out_flag_is_no_longer_accepted(tmp_path):
    result = generate(tmp_path, BASE, ("--out", "elsewhere"))

    assert result.returncode == 2
    assert "--out" in result.stderr


def test_old_feature_field_is_rejected(tmp_path):
    spec = copy.deepcopy(BASE)
    spec.pop("library")
    spec["feature"] = "sensors"

    result = generate(tmp_path, spec)

    assert result.returncode == 1
    assert "feature: unknown field" in result.stderr


def test_missing_library_parent_reports_its_location(tmp_path):
    result = generate(tmp_path, with_change(lambda s: s["library"].pop("parent")))

    assert result.returncode == 1
    assert "library.parent: required field is missing" in result.stderr


def test_library_name_must_be_one_directory_name(tmp_path):
    result = generate(tmp_path, with_change(lambda s: s["library"].update(name="a/b")))

    assert result.returncode == 1
    assert "library.name" in result.stderr


def test_parent_must_stay_inside_the_repo(tmp_path):
    for parent in ("/etc", "../outside"):
        result = generate(tmp_path, with_change(lambda s: s["library"].update(parent=parent)))

        assert result.returncode == 1, parent
        assert "library.parent" in result.stderr, parent
    assert not (tmp_path.parent / "outside").exists()


def test_file_name_must_stay_inside_the_library(tmp_path):
    result = generate(tmp_path, with_change(lambda s: s["files"][0].update(name="../escape")))

    assert result.returncode == 1
    assert "files[0].name" in result.stderr
    assert not (tmp_path / "src" / "sensors" / "escape.hpp").exists()
    assert not (tmp_path / "src" / "escape.hpp").exists()


def test_refused_spec_writes_nothing(tmp_path):
    generate(tmp_path, with_change(lambda s: s["library"].update(parent="../outside")))

    assert not (tmp_path / "src").exists()


def test_nested_file_matches_golden_output(tmp_path):
    spec = Path(__file__).parent / "fixtures" / "nested" / "spec.yaml"
    result = subprocess.run(
        [sys.executable, "-m", "code_engine", "generate", str(spec)],
        input="y\n" * 10,
        capture_output=True,
        text=True,
        cwd=tmp_path,
    )

    assert result.returncode == 0, result.stderr
    expected = Path(__file__).parent / "fixtures" / "nested" / "expected"
    produced = tmp_path / "out" / "sensors"
    files = sorted(p.relative_to(expected) for p in expected.rglob("*") if p.is_file())
    assert files, "golden fixture is empty"
    for rel in files:
        assert filecmp.cmp(produced / rel, expected / rel, shallow=False), str(rel)


def test_missing_library_name_reports_its_location(tmp_path):
    result = generate(tmp_path, with_change(lambda s: s["library"].pop("name")))

    assert result.returncode == 1
    assert "library.name: required field is missing" in result.stderr
