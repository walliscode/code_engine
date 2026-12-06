import copy
import subprocess
import sys
from pathlib import Path

import yaml

from test_free_functions import BASE


def generate(tmp_path: Path, spec: dict):
    path = tmp_path / "spec.yaml"
    path.write_text(yaml.safe_dump(spec, sort_keys=False))
    return subprocess.run(
        [sys.executable, "-m", "code_engine", "generate", str(path), "--out", str(tmp_path / "out")],
        input="y\n" * 10,
        capture_output=True,
        text=True,
        cwd=tmp_path,
    )


def test_free_function_cannot_share_a_class_name(tmp_path):
    spec = copy.deepcopy(BASE)
    spec["files"][0]["functions"][0]["name"] = "SensorReader"

    result = generate(tmp_path, spec)

    assert result.returncode == 1
    assert "duplicate function name 'SensorReader'" in result.stderr
    assert "files[0].classes[0]" in result.stderr
