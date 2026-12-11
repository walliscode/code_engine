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


def test_valid_spec_still_generates(tmp_path):
    result, out = generate(tmp_path, BASE)

    assert result.returncode == 0, result.stderr
    assert (out / "sensor_reader.hpp").exists()


def test_unknown_top_level_field_reports_its_location(tmp_path):
    result, out = generate(tmp_path, with_change(lambda s: s.update(colour="red")))

    assert result.returncode == 1
    assert "colour" in result.stderr and "unknown field" in result.stderr


def test_unknown_member_field_reports_its_location(tmp_path):
    result, _ = generate(tmp_path, with_change(lambda s: s["files"][0]["classes"][0]["members"][0].update(retrn="x")))

    assert result.returncode == 1
    assert "files[0].classes[0].members[0].retrn" in result.stderr


def test_missing_param_type_reports_its_location(tmp_path):
    def change(s):
        del s["files"][0]["classes"][0]["members"][0]["params"][0]["type"]

    result, _ = generate(tmp_path, with_change(change))

    assert result.returncode == 1
    assert "files[0].classes[0].members[0].params[0].type" in result.stderr and "required" in result.stderr


def test_missing_member_returns_reports_its_location(tmp_path):
    result, _ = generate(tmp_path, with_change(lambda s: s["files"][0]["classes"][0]["members"][0].pop("returns")))

    assert result.returncode == 1
    assert "files[0].classes[0].members[0].returns" in result.stderr


def test_duplicate_class_name_reports_both_locations(tmp_path):
    def change(s):
        s["files"][0]["classes"].append(copy.deepcopy(s["files"][0]["classes"][0]))

    result, _ = generate(tmp_path, with_change(change))

    assert result.returncode == 1
    assert "duplicate class name 'SensorReader'" in result.stderr
    assert "files[0].classes[1]" in result.stderr


def test_duplicate_file_name_fails(tmp_path):
    def change(s):
        s["files"].append(copy.deepcopy(s["files"][0]))

    result, _ = generate(tmp_path, with_change(change))

    assert result.returncode == 1
    assert "duplicate file name 'sensor_reader'" in result.stderr


def test_duplicate_member_name_fails(tmp_path):
    def change(s):
        s["files"][0]["classes"][0]["members"].append(copy.deepcopy(s["files"][0]["classes"][0]["members"][0]))

    result, _ = generate(tmp_path, with_change(change))

    assert result.returncode == 1
    assert "duplicate member name 'read'" in result.stderr


def test_duplicate_param_name_fails(tmp_path):
    def change(s):
        params = s["files"][0]["classes"][0]["members"][0]["params"]
        params.append(copy.deepcopy(params[0]))

    result, _ = generate(tmp_path, with_change(change))

    assert result.returncode == 1
    assert "duplicate parameter name 'timeout_ms'" in result.stderr


def test_unknown_spec_doc_style_reports_location(tmp_path):
    result, out = generate(tmp_path, with_change(lambda s: s.update(doc_style="fancy")))

    assert result.returncode == 1
    assert "doc_style" in result.stderr and "fancy" in result.stderr
    assert not out.exists()


def test_invalid_banner_in_spec_reports_location(tmp_path):
    result, _ = generate(tmp_path, with_change(lambda s: s.update(banner={"enabled": True, "width": 2})))

    assert result.returncode == 1
    assert "banner.width" in result.stderr


def test_unknown_project_doc_style_reports_config_location(tmp_path):
    (tmp_path / "code_engine.yaml").write_text("doc_style: fancy\n")

    result, _ = generate(tmp_path, BASE)

    assert result.returncode == 1
    assert "code_engine.yaml" in result.stderr and "doc_style" in result.stderr


def test_all_errors_are_reported_in_one_run(tmp_path):
    def change(s):
        s["colour"] = "red"
        del s["files"][0]["classes"][0]["members"][0]["returns"]

    result, out = generate(tmp_path, with_change(change))

    assert result.returncode == 1
    assert "colour" in result.stderr
    assert "files[0].classes[0].members[0].returns" in result.stderr
    assert not out.exists()


def test_boolean_banner_width_is_rejected(tmp_path):
    result, _ = generate(tmp_path, with_change(lambda s: s.update(banner={"enabled": True, "width": True})))

    assert result.returncode == 1
    assert "banner.width" in result.stderr


def test_null_spec_doc_style_means_unset(tmp_path):
    result, out = generate(tmp_path, with_change(lambda s: s.update(doc_style=None)))

    assert result.returncode == 0, result.stderr
    assert (out / "sensor_reader.hpp").exists()


def test_file_without_classes_is_valid(tmp_path):
    def change(s):
        s["files"][0] = {"name": "empty", "role": "private"}

    result, out = generate(tmp_path, with_change(change))

    assert result.returncode == 0, result.stderr
    assert (out / "empty.hpp").exists()


def test_class_without_members_is_valid(tmp_path):
    def change(s):
        s["files"][0]["classes"][0] = {"name": "Empty"}

    result, out = generate(tmp_path, with_change(change))

    assert result.returncode == 0, result.stderr
    assert (out / "sensor_reader.hpp").exists()


def test_unknown_key_in_project_config_fails_with_location(tmp_path):
    (tmp_path / "code_engine.yaml").write_text("colour: red\n")

    result, _ = generate(tmp_path, BASE)

    assert result.returncode == 1
    assert "code_engine.yaml: colour: unknown field" in result.stderr


def test_config_error_is_reported_alongside_spec_errors(tmp_path):
    (tmp_path / "code_engine.yaml").write_text("doc_style: fancy\n")

    result, _ = generate(tmp_path, with_change(lambda s: s.update(colour="red")))

    assert result.returncode == 1
    assert "doc_style" in result.stderr and "colour" in result.stderr
