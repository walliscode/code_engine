import copy
import subprocess
import sys
from pathlib import Path

import yaml

from cli_helpers import library, library_bytes

BASE = {
    "library": {"name": "sensors", "parent": "out"},
    "namespace": "engine::sensors",
    "files": [
        {
            "name": "sensor_reader",
            "role": "public",
            "classes": [
                {
                    "name": "SensorReader",
                    "members": [
                        {
                            "name": "read",
                            "returns": "Sample",
                            "params": [{"name": "timeout_ms", "type": "std::uint32_t"}],
                        }
                    ],
                }
            ],
        }
    ],
}
READ_SIGNATURE = "Sample SensorReader::read(std::uint32_t timeout_ms) {"
READ_BODY = "\n    return Sample{timeout_ms};\n"


def with_read_type(type_name: str) -> dict:
    spec = copy.deepcopy(BASE)
    spec["files"][0]["classes"][0]["members"][0]["params"][0]["type"] = type_name
    return spec


def generate(tmp_path: Path, spec: dict, answers: str = "", flags: tuple[str, ...] = (), name: str = "spec.yaml"):
    if library(tmp_path).exists():
        spec = {**spec, "mode": "update"}
    path = tmp_path / name
    path.write_text(yaml.safe_dump(spec, sort_keys=False))
    return subprocess.run(
        [sys.executable, "-m", "code_engine", "generate", *flags, str(path)],
        input=answers,
        capture_output=True,
        text=True,
        cwd=tmp_path,
    )


def write_read_body(tmp_path: Path):
    cpp = library(tmp_path) / "sensor_reader.cpp"
    text = cpp.read_text()
    start = text.index(READ_SIGNATURE) + len(READ_SIGNATURE)
    end = text.index("\n}", start) + 2
    cpp.write_text(text[:start] + READ_BODY + text[end:])


def create_with_body(tmp_path: Path):
    assert generate(tmp_path, BASE, answers="y\n" * 10, flags=("--force",)).returncode == 0
    write_read_body(tmp_path)


def test_force_applies_every_change_without_prompting(tmp_path):
    result = generate(tmp_path, BASE, flags=("--force",))

    assert result.returncode == 0, result.stderr
    assert "[y/N]" not in result.stdout
    assert (library(tmp_path) / "sensor_reader.cpp").exists()
    assert (library(tmp_path) / "include" / "sensor_reader.hpp").exists()


def test_force_deletes_a_body_whose_signature_changed_without_prompting(tmp_path):
    create_with_body(tmp_path)

    result = generate(tmp_path, with_read_type("std::uint16_t"), flags=("--force",))

    assert result.returncode == 0, result.stderr
    assert "[y/N]" not in result.stdout
    assert "return Sample{timeout_ms};" not in (library(tmp_path) / "sensor_reader.cpp").read_text()


def test_signature_change_deletes_the_body_and_its_header_without_prompting(tmp_path):
    create_with_body(tmp_path)

    result = generate(tmp_path, with_read_type("std::uint16_t"), flags=("--signature-change",))

    assert result.returncode == 0, result.stderr
    assert "[y/N]" not in result.stdout
    assert "return Sample{timeout_ms};" not in (library(tmp_path) / "sensor_reader.cpp").read_text()
    assert "std::uint16_t timeout_ms" in (library(tmp_path) / "include" / "sensor_reader.hpp").read_text()


def test_normal_mode_shows_the_body_before_it_asks(tmp_path):
    create_with_body(tmp_path)

    result = generate(tmp_path, with_read_type("std::uint16_t"), answers="n\n" * 5)

    assert result.returncode == 0, result.stderr
    assert "body to delete: SensorReader::read(std::uint32_t)" in result.stdout
    assert "return Sample{timeout_ms};" in result.stdout
    assert result.stdout.index("return Sample{timeout_ms};") < result.stdout.index("[y/N]")


def test_normal_mode_keeps_the_body_when_declined(tmp_path):
    create_with_body(tmp_path)
    before = library_bytes(tmp_path)

    result = generate(tmp_path, with_read_type("std::uint16_t"), answers="n\n" * 5)

    assert result.returncode == 0, result.stderr
    assert library_bytes(tmp_path) == before


def test_normal_mode_deletes_the_body_when_confirmed(tmp_path):
    create_with_body(tmp_path)

    result = generate(tmp_path, with_read_type("std::uint16_t"), answers="y\n" * 5)

    assert result.returncode == 0, result.stderr
    assert "return Sample{timeout_ms};" not in (library(tmp_path) / "sensor_reader.cpp").read_text()


def test_signature_change_still_refuses_an_orphan_with_no_matching_declaration(tmp_path):
    create_with_body(tmp_path)
    before = library_bytes(tmp_path)
    spec = copy.deepcopy(BASE)
    spec["files"][0]["classes"][0]["members"][0]["name"] = "write"

    result = generate(tmp_path, spec, flags=("--signature-change",))

    assert result.returncode == 1
    assert "has no matching declaration" in result.stderr
    assert library_bytes(tmp_path) == before
