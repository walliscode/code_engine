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


def write_spec(tmp_path: Path, extra: str = "", file_doc: str | None = None) -> Path:
    spec = tmp_path / "spec.yaml"
    file_line = "  - name: sensor_reader\n    role: private\n" + (f"    doc: {file_doc}\n" if file_doc else "")
    spec.write_text(
        f"library:\n  name: sensor_reader\n  parent: out\n{extra}namespace: engine::sensors\nfiles:\n{file_line}"
        "    classes:\n      - name: SensorReader\n        members:\n"
        "          - name: read\n            returns: Sample\n"
    )
    return spec


def test_default_file_block_names_header_and_source(tmp_path):
    out = tmp_path / "out" / "sensor_reader"

    result = run_generate(tmp_path, FIXTURE, out)

    assert result.returncode == 0, result.stderr
    assert (out / "sensor_reader.hpp").read_text().startswith("/**\n * @file sensor_reader.hpp\n */\n#pragma once")
    assert (out / "sensor_reader.cpp").read_text().startswith("/**\n * @file sensor_reader.cpp\n */\n#include")


def test_file_doc_becomes_brief(tmp_path):
    out = tmp_path / "out" / "sensor_reader"

    result = run_generate(tmp_path, write_spec(tmp_path, file_doc="Sensor reader API."), out)

    assert result.returncode == 0, result.stderr
    assert " * @brief Sensor reader API." in (out / "sensor_reader.hpp").read_text()


def test_project_banner_wraps_file_block(tmp_path):
    (tmp_path / "code_engine.yaml").write_text("banner:\n  enabled: true\n  char: \"/\"\n  width: 40\n")
    out = tmp_path / "out" / "sensor_reader"

    result = run_generate(tmp_path, FIXTURE, out)

    assert result.returncode == 0, result.stderr
    banner = "/" * 40
    assert (out / "sensor_reader.hpp").read_text().startswith(
        f"{banner}\n/**\n * @file sensor_reader.hpp\n */\n{banner}\n#pragma once"
    )


def test_spec_banner_overrides_project_banner(tmp_path):
    (tmp_path / "code_engine.yaml").write_text("banner:\n  enabled: true\n  char: \"/\"\n  width: 40\n")
    spec = write_spec(tmp_path, extra="banner:\n  width: 20\n")
    out = tmp_path / "out" / "sensor_reader"

    result = run_generate(tmp_path, spec, out)

    assert result.returncode == 0, result.stderr
    header = (out / "sensor_reader.hpp").read_text()
    assert header.startswith("/" * 20 + "\n")
    assert "/" * 21 not in header


def test_banner_char_other_than_slash_fails(tmp_path):
    spec = write_spec(tmp_path, extra="banner:\n  enabled: true\n  char: \"=\"\n")

    result = run_generate(tmp_path, spec, tmp_path / "out" / "sensor_reader")

    assert result.returncode == 1
    assert "'/'" in result.stderr


def test_banner_width_below_three_fails(tmp_path):
    spec = write_spec(tmp_path, extra="banner:\n  enabled: true\n  width: 2\n")

    result = run_generate(tmp_path, spec, tmp_path / "out" / "sensor_reader")

    assert result.returncode == 1
    assert "width" in result.stderr


def test_repeated_runs_are_byte_identical(tmp_path):
    out = tmp_path / "out" / "sensor_reader"
    names = ("sensor_reader.hpp", "sensor_reader.cpp")
    (tmp_path / "code_engine.yaml").write_text("banner:\n  enabled: true\n")

    assert run_generate(tmp_path, FIXTURE, out).returncode == 0
    first = {name: (out / name).read_bytes() for name in names}
    assert run_generate(tmp_path, FIXTURE, out).returncode == 0

    for name in names:
        assert (out / name).read_bytes() == first[name]


def test_file_block_uses_the_active_doc_style(tmp_path):
    spec = write_spec(tmp_path, extra="doc_style: triple_slash\n", file_doc="Sensor reader API.")
    out = tmp_path / "out" / "sensor_reader"

    result = run_generate(tmp_path, spec, out)

    assert result.returncode == 0, result.stderr
    assert (out / "sensor_reader.hpp").read_text().startswith("/// @file sensor_reader.hpp\n/// @brief Sensor reader API.\n#pragma once")
