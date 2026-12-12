import copy
import subprocess
import sys
from pathlib import Path

import yaml

from test_free_functions import BASE


def generate(tmp_path: Path, spec: dict, out: Path, answers: str):
    if (out / "CMakeLists.txt").exists():
        spec = {**spec, "mode": "update"}
    path = tmp_path / "spec.yaml"
    path.write_text(yaml.safe_dump(spec, sort_keys=False))
    return subprocess.run(
        [sys.executable, "-m", "code_engine", "generate", str(path)],
        input=answers,
        capture_output=True,
        text=True,
        cwd=tmp_path,
    )


def changed_spec() -> dict:
    spec = copy.deepcopy(BASE)
    spec["files"][0]["classes"][0]["members"].append({"name": "reset", "returns": "void"})
    return spec


def test_first_run_previews_each_file_as_create_and_writes_on_yes(tmp_path):
    out = tmp_path / "out" / "sensor_reader"

    result = generate(tmp_path, BASE, out, "y\ny\ny\n")

    assert result.returncode == 0, result.stderr
    assert "create    sensor_reader.hpp" in result.stdout
    assert "create    sensor_reader.cpp" in result.stdout
    assert (out / "sensor_reader.hpp").exists() and (out / "sensor_reader.cpp").exists()


def test_no_answers_writes_nothing(tmp_path):
    out = tmp_path / "out" / "sensor_reader"

    result = generate(tmp_path, BASE, out, "")

    assert result.returncode == 0, result.stderr
    assert not (out / "sensor_reader.hpp").exists()
    assert not (out / "sensor_reader.cpp").exists()


def test_declining_an_overwrite_leaves_that_file_untouched(tmp_path):
    out = tmp_path / "out" / "sensor_reader"
    assert generate(tmp_path, BASE, out, "y\ny\ny\n").returncode == 0
    cpp_before = (out / "sensor_reader.cpp").read_bytes()

    result = generate(tmp_path, changed_spec(), out, "y\nn\n")

    assert result.returncode == 0, result.stderr
    assert "overwrite sensor_reader.hpp" in result.stdout
    assert "reset" in (out / "sensor_reader.hpp").read_text()
    assert (out / "sensor_reader.cpp").read_bytes() == cpp_before


def test_unchanged_files_are_not_prompted(tmp_path):
    out = tmp_path / "out" / "sensor_reader"
    assert generate(tmp_path, BASE, out, "y\ny\ny\n").returncode == 0

    result = generate(tmp_path, BASE, out, "")

    assert result.returncode == 0, result.stderr
    assert "unchanged sensor_reader.hpp" in result.stdout
    assert "? [y/N]" not in result.stdout


def test_preview_lists_every_overwrite_before_any_prompt(tmp_path):
    out = tmp_path / "out" / "sensor_reader"
    assert generate(tmp_path, BASE, out, "y\ny\ny\n").returncode == 0

    result = generate(tmp_path, changed_spec(), out, "n\nn\n")

    preview = result.stdout.index("overwrite sensor_reader.hpp")
    prompt = result.stdout.index("[y/N]")
    assert preview < prompt


def test_declined_run_creates_no_directory(tmp_path):
    out = tmp_path / "out" / "sensor_reader"

    result = generate(tmp_path, BASE, out, "n\nn\n")

    assert result.returncode == 0, result.stderr
    assert not out.exists()


def test_only_y_confirms_not_yes(tmp_path):
    out = tmp_path / "out" / "sensor_reader"

    result = generate(tmp_path, BASE, out, "yes\nyes\n")

    assert result.returncode == 0, result.stderr
    assert not (out / "sensor_reader.hpp").exists()
