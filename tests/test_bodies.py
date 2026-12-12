import copy
import subprocess
import sys
from pathlib import Path

import yaml

from test_free_functions import BASE as FREE_FUNCTION_BASE

BASE = copy.deepcopy(FREE_FUNCTION_BASE)
BASE["files"][0]["classes"][0]["members"][0]["params"] = [{"name": "timeout_ms", "type": "std::uint32_t"}]
HEADER_ONLY_CHANGE = "Sample SensorReader::read(std::uint32_t timeout_ms) {"


def generate(cwd: Path, spec: dict, out: Path):
    if (out / "CMakeLists.txt").exists():
        spec = {**spec, "mode": "update"}
    path = cwd / "spec.yaml"
    path.write_text(yaml.safe_dump(spec, sort_keys=False))
    return subprocess.run(
        [sys.executable, "-m", "code_engine", "generate", str(path)],
        input="y\n" * 10,
        capture_output=True,
        text=True,
        cwd=cwd,
    )


def write_body(cpp: Path, signature: str, body: str):
    text = cpp.read_text()
    start = text.index(signature) + len(signature)
    end = text.index("\n}", start) + 2
    cpp.write_text(text[:start] + body + text[end:])


def test_regeneration_preserves_a_member_body(tmp_path):
    out = tmp_path / "out" / "sensor_reader"
    assert generate(tmp_path, BASE, out).returncode == 0
    write_body(out / "sensor_reader.cpp", HEADER_ONLY_CHANGE, "\n    return Sample{timeout_ms};\n")

    spec = copy.deepcopy(BASE)
    spec["files"][0]["classes"][0]["members"].append({"name": "reset", "returns": "void"})
    result = generate(tmp_path, spec, out)

    assert result.returncode == 0, result.stderr
    cpp = (out / "sensor_reader.cpp").read_text()
    assert "return Sample{timeout_ms};" in cpp
    assert "void SensorReader::reset() {\n}" in cpp


def test_regeneration_preserves_a_free_function_body(tmp_path):
    out = tmp_path / "out" / "sensor_reader"
    generate(tmp_path, BASE, out)
    write_body(out / "sensor_reader.cpp", "Sample make_sample(std::uint32_t seed) {", "\n    return Sample{seed};\n")

    assert generate(tmp_path, BASE, out).returncode == 0

    assert "return Sample{seed};" in (out / "sensor_reader.cpp").read_text()


def test_bodies_with_braces_and_strings_are_preserved(tmp_path):
    out = tmp_path / "out" / "sensor_reader"
    generate(tmp_path, BASE, out)
    body = '\n    if (timeout_ms == 0) { return Sample{"}"}; }\n    return Sample{};\n'
    write_body(out / "sensor_reader.cpp", HEADER_ONLY_CHANGE, body)

    assert generate(tmp_path, BASE, out).returncode == 0

    assert body in (out / "sensor_reader.cpp").read_text()


def test_renaming_a_parameter_keeps_the_body(tmp_path):
    out = tmp_path / "out" / "sensor_reader"
    generate(tmp_path, BASE, out)
    write_body(out / "sensor_reader.cpp", HEADER_ONLY_CHANGE, "\n    return Sample{timeout_ms};\n")

    spec = copy.deepcopy(BASE)
    spec["files"][0]["classes"][0]["members"][0]["params"] = [{"name": "wait_ms", "type": "std::uint32_t"}]
    result = generate(tmp_path, spec, out)

    assert result.returncode == 0, result.stderr
    assert "return Sample{timeout_ms};" in (out / "sensor_reader.cpp").read_text()


def test_orphaned_body_refuses_and_writes_nothing(tmp_path):
    out = tmp_path / "out" / "sensor_reader"
    generate(tmp_path, BASE, out)
    write_body(out / "sensor_reader.cpp", HEADER_ONLY_CHANGE, "\n    return Sample{timeout_ms};\n")
    before = {p.name: p.read_bytes() for p in out.iterdir()}

    spec = copy.deepcopy(BASE)
    spec["files"][0]["classes"][0]["members"][0]["name"] = "fetch"
    result = generate(tmp_path, spec, out)

    assert result.returncode == 1
    assert "SensorReader::read(std::uint32_t)" in result.stderr
    assert {p.name: p.read_bytes() for p in out.iterdir()} == before


def test_removing_a_declaration_with_an_empty_body_is_allowed(tmp_path):
    out = tmp_path / "out" / "sensor_reader"
    generate(tmp_path, BASE, out)

    spec = copy.deepcopy(BASE)
    spec["files"][0]["functions"] = []
    result = generate(tmp_path, spec, out)

    assert result.returncode == 0, result.stderr


def test_repeated_runs_with_bodies_are_byte_identical(tmp_path):
    out = tmp_path / "out" / "sensor_reader"
    generate(tmp_path, BASE, out)
    write_body(out / "sensor_reader.cpp", HEADER_ONLY_CHANGE, "\n    return Sample{timeout_ms};\n")

    first = generate(tmp_path, BASE, out)
    snapshot = (out / "sensor_reader.cpp").read_bytes()
    second = generate(tmp_path, BASE, out)

    assert first.returncode == 0 and second.returncode == 0
    assert (out / "sensor_reader.cpp").read_bytes() == snapshot


def test_lambda_with_inner_if_does_not_create_a_false_orphan(tmp_path):
    out = tmp_path / "out" / "sensor_reader"
    generate(tmp_path, BASE, out)
    cpp = out / "sensor_reader.cpp"
    cpp.write_text(cpp.read_text().replace("}  // namespace", "auto f = [](int a) { if (a) { g(); } };\n\n}  // namespace"))

    result = generate(tmp_path, BASE, out)

    assert result.returncode == 0, result.stderr


def test_const_method_body_is_refused_not_overwritten(tmp_path):
    out = tmp_path / "out" / "sensor_reader"
    generate(tmp_path, BASE, out)
    cpp = out / "sensor_reader.cpp"
    text = cpp.read_text().replace(HEADER_ONLY_CHANGE, "Sample SensorReader::read(std::uint32_t timeout_ms) const {")
    cpp.write_text(text.replace("{\n}", "{\n    return Sample{timeout_ms};\n}", 1))

    result = generate(tmp_path, BASE, out)

    assert result.returncode == 1
    assert "return Sample{timeout_ms};" in cpp.read_text()


def test_duplicate_key_keeps_the_non_empty_body(tmp_path):
    out = tmp_path / "out" / "sensor_reader"
    generate(tmp_path, BASE, out)
    cpp = out / "sensor_reader.cpp"
    cpp.write_text(cpp.read_text().replace("}  // namespace", "Sample make_sample(std::uint32_t seed) {\n    return Sample{seed};\n}\n\n}  // namespace"))

    result = generate(tmp_path, BASE, out)

    assert result.returncode == 0, result.stderr
    assert "return Sample{seed};" in cpp.read_text()


def test_crlf_body_is_written_with_lf_line_endings(tmp_path):
    out = tmp_path / "out" / "sensor_reader"
    generate(tmp_path, BASE, out)
    cpp = out / "sensor_reader.cpp"
    cpp.write_bytes(cpp.read_bytes().replace(b"\n", b"\r\n").replace(b"{\r\n}", b"{\r\n    return Sample{timeout_ms};\r\n}", 1))

    result = generate(tmp_path, BASE, out)

    assert result.returncode == 0, result.stderr
    assert b"\r" not in cpp.read_bytes()
    assert b"return Sample{timeout_ms};" in cpp.read_bytes()
