import subprocess
import sys
from pathlib import Path

FIXTURE_SPEC = Path(__file__).parent / "fixtures" / "sensor_reader" / "spec.yaml"


def run_generate(project: Path, out: Path):
    return subprocess.run(
        [sys.executable, "-m", "code_engine", "generate", str(FIXTURE_SPEC)],
        input="y\n" * 10,
        capture_output=True,
        text=True,
        cwd=project,
    )


def test_template_override_from_project_config_replaces_default(tmp_path):
    (tmp_path / "templates").mkdir()
    (tmp_path / "templates" / "header.hpp.j2").write_text("// overridden {{ namespace }}\n")
    (tmp_path / "code_engine.yaml").write_text(
        "templates:\n  header.hpp.j2: templates/header.hpp.j2\n"
    )
    out = tmp_path / "out" / "sensor_reader"

    result = run_generate(tmp_path, out)

    assert result.returncode == 0, result.stderr
    assert (out / "sensor_reader.hpp").read_text() == "// overridden engine::sensors\n"
    assert "SensorReader::read" in (out / "sensor_reader.cpp").read_text()


def test_missing_template_override_fails_naming_the_path(tmp_path):
    (tmp_path / "code_engine.yaml").write_text(
        "templates:\n  header.hpp.j2: templates/missing.hpp.j2\n"
    )

    result = run_generate(tmp_path, tmp_path / "out" / "sensor_reader")

    assert result.returncode != 0
    assert "templates/missing.hpp.j2" in result.stderr


def test_config_is_found_from_a_subdirectory_of_the_repo(tmp_path):
    (tmp_path / ".git").mkdir()
    (tmp_path / "code_engine.yaml").write_text(
        "templates:\n  header.hpp.j2: missing.hpp.j2\n"
    )
    subdir = tmp_path / "src" / "deep"
    subdir.mkdir(parents=True)

    result = run_generate(subdir, tmp_path / "out" / "sensor_reader")

    assert result.returncode == 1
    assert "missing.hpp.j2" in result.stderr


def test_malformed_project_config_fails_without_traceback(tmp_path):
    (tmp_path / "code_engine.yaml").write_text("templates: [unclosed\n")

    result = run_generate(tmp_path, tmp_path / "out" / "sensor_reader")

    assert result.returncode == 1
    assert "code_engine.yaml" in result.stderr
    assert "Traceback" not in result.stderr
