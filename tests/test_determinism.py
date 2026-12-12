import subprocess
import sys
from pathlib import Path

import yaml

FIXTURE = Path(__file__).parent / "fixtures" / "sensor_reader" / "spec.yaml"


def run_generate(cwd: Path, spec: Path, out: Path):
    if (out / "CMakeLists.txt").exists():
        data = yaml.safe_load(spec.read_text())
        data["mode"] = "update"
        spec = cwd / "regenerate.yaml"
        spec.write_text(yaml.safe_dump(data, sort_keys=False))
    return subprocess.run(
        [sys.executable, "-m", "code_engine", "generate", str(spec)],
        input="y\n" * 10,
        capture_output=True,
        text=True,
        cwd=cwd,
    )


def test_repeated_runs_produce_identical_bytes(tmp_path):
    out = tmp_path / "out" / "sensor_reader"
    names = ("sensor_reader.hpp", "sensor_reader.cpp")

    assert run_generate(tmp_path, FIXTURE, out).returncode == 0
    first = {name: (out / name).read_bytes() for name in names}
    assert run_generate(tmp_path, FIXTURE, out).returncode == 0

    for name in names:
        assert (out / name).read_bytes() == first[name]


def test_output_is_written_as_utf8(tmp_path):
    spec = tmp_path / "spec.yaml"
    text = FIXTURE.read_text().replace("        members:", "        doc: Caf\u00e9 reader.\n        members:")
    spec.write_bytes(text.encode("utf-8"))
    out = tmp_path / "out" / "sensor_reader"

    result = run_generate(tmp_path, spec, out)

    assert result.returncode == 0, result.stderr
    assert "Caf\u00e9 reader.".encode("utf-8") in (out / "sensor_reader.hpp").read_bytes()


def test_non_utf8_spec_fails_with_its_path(tmp_path):
    spec = tmp_path / "spec.yaml"
    spec.write_bytes(FIXTURE.read_bytes().replace(b"sensor_reader", b"sensor_r\xe9ader", 1))

    result = run_generate(tmp_path, spec, tmp_path / "out" / "sensor_reader")

    assert result.returncode == 1
    assert "spec.yaml" in result.stderr and "not valid YAML" in result.stderr


def test_non_utf8_project_config_fails_with_its_path(tmp_path):
    (tmp_path / "code_engine.yaml").write_bytes(b"doc_style: javadoc\n# caf\xe9\n")

    result = run_generate(tmp_path, FIXTURE, tmp_path / "out" / "sensor_reader")

    assert result.returncode == 1
    assert "code_engine.yaml" in result.stderr
    assert "Traceback" not in result.stderr
