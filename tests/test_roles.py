import subprocess
import sys
from pathlib import Path

import yaml

from code_engine.roles import role_for

SPEC = {
    "library": {"name": "sensors", "parent": "out"},
    "namespace": "engine::sensors",
    "files": [{"name": "include/sensor_reader", "classes": [{"name": "SensorReader"}]}],
}


def test_file_under_include_defaults_to_public():
    assert role_for("include/sensor_reader", None) == "public"


def test_file_elsewhere_defaults_to_private():
    assert role_for("sensor_reader", None) == "private"
    assert role_for("detail/sensor_detail", None) == "private"


def test_explicit_role_overrides_the_default():
    assert role_for("include/sensor_reader", "private") == "private"
    assert role_for("sensor_reader", "public") == "public"


def test_spec_with_roles_generates(tmp_path):
    spec = {**SPEC, "files": [{"name": "include/sensor_reader", "role": "public"}, {"name": "sensor_reader", "role": "private"}]}
    path = tmp_path / "spec.yaml"
    path.write_text(yaml.safe_dump(spec, sort_keys=False))

    result = subprocess.run(
        [sys.executable, "-m", "code_engine", "generate", str(path)],
        input="y\n" * 10,
        capture_output=True,
        text=True,
        cwd=tmp_path,
    )

    assert result.returncode == 0, result.stderr
    assert (tmp_path / "out" / "sensors" / "sensor_reader.cpp").exists()


def test_unknown_role_is_reported_with_its_location(tmp_path):
    spec = {**SPEC, "files": [{"name": "include/sensor_reader", "role": "internal"}]}
    path = tmp_path / "spec.yaml"
    path.write_text(yaml.safe_dump(spec, sort_keys=False))

    result = subprocess.run(
        [sys.executable, "-m", "code_engine", "generate", str(path)],
        input="y\n" * 10,
        capture_output=True,
        text=True,
        cwd=tmp_path,
    )

    assert result.returncode == 1
    assert "files[0].role" in result.stderr and "'internal'" in result.stderr
    assert not (tmp_path / "out").exists()
