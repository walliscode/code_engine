import copy
import subprocess
import sys
from pathlib import Path

import yaml

BASE = {
    "library": {"name": "sensors", "parent": "out"},
    "namespace": "engine::sensors",
    "files": [
        {"name": "include/sensor_reader", "classes": [{"name": "SensorReader"}]},
        {"name": "sensor_reader", "classes": [{"name": "Parser"}]},
    ],
}


def generate(tmp_path: Path, spec: dict):
    path = tmp_path / "spec.yaml"
    path.write_text(yaml.safe_dump(spec, sort_keys=False))
    result = subprocess.run(
        [sys.executable, "-m", "code_engine", "generate", str(path)],
        input="y\n" * 10,
        capture_output=True,
        text=True,
        cwd=tmp_path,
    )
    return result, tmp_path / "out" / "sensors"


def with_change(change) -> dict:
    spec = copy.deepcopy(BASE)
    change(spec)
    return spec


def test_file_under_include_defaults_to_public(tmp_path):
    result, lib = generate(tmp_path, BASE)

    assert result.returncode == 0, result.stderr
    assert "@role public" in (lib / "include" / "sensor_reader.hpp").read_text()


def test_file_elsewhere_defaults_to_private(tmp_path):
    result, lib = generate(tmp_path, BASE)

    assert result.returncode == 0, result.stderr
    assert "@role private" in (lib / "sensor_reader.cpp").read_text()


def test_explicit_role_overrides_the_default(tmp_path):
    spec = with_change(lambda s: s["files"][0].update(role="internal"))

    result, lib = generate(tmp_path, spec)

    assert result.returncode == 0, result.stderr
    assert "@role internal" in (lib / "include" / "sensor_reader.hpp").read_text()


def test_each_role_is_written_for_its_file(tmp_path):
    spec = with_change(lambda s: (s["files"][0].update(role="public"), s["files"][1].update(role="internal")))

    result, lib = generate(tmp_path, spec)

    assert result.returncode == 0, result.stderr
    assert "@role public" in (lib / "include" / "sensor_reader.hpp").read_text()
    assert "@role internal" in (lib / "sensor_reader.cpp").read_text()


def test_unknown_role_is_reported_with_its_location(tmp_path):
    spec = with_change(lambda s: s["files"][0].update(role="secret"))

    result, lib = generate(tmp_path, spec)

    assert result.returncode == 1
    assert "files[0].role" in result.stderr
    assert not lib.exists()
