import copy
import subprocess
import sys
from pathlib import Path

import yaml

BASE = {
    "library": {"name": "sensor_reader", "parent": "out"},
    "namespace": "engine::sensors",
    "files": [
        {
            "name": "sensor_reader",
            "role": "private",
            "classes": [{"name": "SensorReader", "members": [{"name": "read", "returns": "Sample"}]}],
            "functions": [
                {
                    "name": "make_sample",
                    "doc": "Builds a sample from a seed.",
                    "returns": "Sample",
                    "return_doc": "The new sample.",
                    "params": [{"name": "seed", "type": "std::uint32_t", "doc": "Random seed."}],
                }
            ],
        }
    ],
}


def generate(tmp_path: Path, spec: dict):
    path = tmp_path / "spec.yaml"
    path.write_text(yaml.safe_dump(spec, sort_keys=False))
    out = tmp_path / "out" / "sensor_reader"
    result = subprocess.run(
        [sys.executable, "-m", "code_engine", "generate", str(path)],
        input="y\n" * 10,
        capture_output=True,
        text=True,
        cwd=tmp_path,
    )
    return result, out


def with_change(change) -> dict:
    spec = copy.deepcopy(BASE)
    change(spec)
    return spec


def test_declarations_are_inside_the_namespace(tmp_path):
    result, out = generate(tmp_path, BASE)

    assert result.returncode == 0, result.stderr
    header = (out / "sensor_reader.hpp").read_text()
    namespace_open = header.index("namespace engine::sensors {")
    namespace_close = header.index("}  // namespace engine::sensors")
    assert namespace_open < header.index("Sample make_sample(std::uint32_t seed);") < namespace_close


def test_free_function_is_declared_in_header_and_defined_in_source(tmp_path):
    result, out = generate(tmp_path, BASE)

    assert result.returncode == 0, result.stderr
    assert "Sample make_sample(std::uint32_t seed);" in (out / "sensor_reader.hpp").read_text()
    assert "Sample make_sample(std::uint32_t seed) {" in (out / "sensor_reader.cpp").read_text()


def test_free_function_doc_becomes_a_doxygen_block(tmp_path):
    result, out = generate(tmp_path, BASE)

    assert result.returncode == 0, result.stderr
    header = (out / "sensor_reader.hpp").read_text()
    assert "/**\n * @brief Builds a sample from a seed.\n * @param seed Random seed.\n * @return The new sample.\n */\nSample make_sample" in header


def test_standard_is_accepted_when_listed(tmp_path):
    result, _ = generate(tmp_path, with_change(lambda s: s.update(standard="c++20")))

    assert result.returncode == 0, result.stderr


def test_unlisted_standard_fails_with_location(tmp_path):
    result, out = generate(tmp_path, with_change(lambda s: s.update(standard="c++99")))

    assert result.returncode == 1
    assert "standard" in result.stderr and "c++99" in result.stderr
    assert not out.exists()


def test_duplicate_free_function_name_fails(tmp_path):
    def change(s):
        fn = s["files"][0]["functions"]
        fn.append(copy.deepcopy(fn[0]))

    result, _ = generate(tmp_path, with_change(change))

    assert result.returncode == 1
    assert "duplicate function name 'make_sample'" in result.stderr


def test_free_function_missing_returns_fails_with_location(tmp_path):
    def change(s):
        del s["files"][0]["functions"][0]["returns"]

    result, _ = generate(tmp_path, with_change(change))

    assert result.returncode == 1
    assert "files[0].functions[0].returns" in result.stderr
