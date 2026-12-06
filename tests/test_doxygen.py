import filecmp
import subprocess
import sys
from pathlib import Path

FIXTURES = Path(__file__).parent / "fixtures"
DOCUMENTED = FIXTURES / "documented" / "spec.yaml"


def run_generate(cwd: Path, spec: Path, out: Path):
    return subprocess.run(
        [sys.executable, "-m", "code_engine", "generate", str(spec)],
        input="y\n" * 10,
        capture_output=True,
        text=True,
        cwd=cwd,
    )


def test_default_style_matches_golden_header(tmp_path):
    out = tmp_path / "out" / "sensor_reader"

    result = run_generate(tmp_path, DOCUMENTED, out)

    assert result.returncode == 0, result.stderr
    assert filecmp.cmp(out / "sensor_reader.hpp", FIXTURES / "documented" / "expected" / "sensor_reader.hpp", shallow=False)


def test_project_style_applies_when_spec_has_none(tmp_path):
    (tmp_path / "code_engine.yaml").write_text("doc_style: triple_slash\n")
    out = tmp_path / "out" / "sensor_reader"

    result = run_generate(tmp_path, DOCUMENTED, out)

    assert result.returncode == 0, result.stderr
    header = (out / "sensor_reader.hpp").read_text()
    assert "/// @brief Reads calibrated samples from a sensor." in header
    assert "/**" not in header


def test_spec_style_overrides_project_style(tmp_path):
    (tmp_path / "code_engine.yaml").write_text("doc_style: triple_slash\n")
    out = tmp_path / "out" / "sensor_reader"

    result = run_generate(tmp_path, _spec_with_style(tmp_path, "qt"), out)

    assert result.returncode == 0, result.stderr
    header = (out / "sensor_reader.hpp").read_text()
    assert "/*!" in header
    assert "/// @brief" not in header


def test_bang_style_uses_bang_comments(tmp_path):
    out = tmp_path / "out" / "sensor_reader"

    result = run_generate(tmp_path, _spec_with_style(tmp_path, "bang"), out)

    assert result.returncode == 0, result.stderr
    assert "//! @brief Reads calibrated samples from a sensor." in (out / "sensor_reader.hpp").read_text()


def test_unknown_style_fails_listing_valid_styles(tmp_path):
    result = run_generate(tmp_path, _spec_with_style(tmp_path, "fancy"), tmp_path / "out" / "sensor_reader")

    assert result.returncode == 1
    assert "fancy" in result.stderr
    for style in ("javadoc", "qt", "triple_slash", "bang"):
        assert style in result.stderr


def _spec_with_style(tmp_path: Path, style: str) -> Path:
    spec = tmp_path / "spec.yaml"
    spec.write_text(DOCUMENTED.read_text().replace("namespace:", f"doc_style: {style}\nnamespace:"))
    return spec


def test_every_style_renders_the_same_tags(tmp_path):
    prefixes = {"javadoc": " * ", "qt": " * ", "triple_slash": "/// ", "bang": "//! "}
    for style, prefix in prefixes.items():
        project = tmp_path / style
        project.mkdir()
        out = project / "out" / "sensor_reader"
        result = run_generate(project, _spec_with_style(project, style), out)

        assert result.returncode == 0, result.stderr
        header = (out / "sensor_reader.hpp").read_text()
        for tag in ("@brief Reads calibrated", "@brief Blocks up to", "@param timeout_ms", "@return The sample"):
            assert f"{prefix}{tag}" in header, (style, tag)


def test_unknown_project_style_fails_listing_valid_styles(tmp_path):
    (tmp_path / "code_engine.yaml").write_text("doc_style: fancy\n")

    result = run_generate(tmp_path, DOCUMENTED, tmp_path / "out" / "sensor_reader")

    assert result.returncode == 1
    assert "fancy" in result.stderr
    assert "javadoc" in result.stderr
