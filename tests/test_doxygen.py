import filecmp
import subprocess
import sys
from pathlib import Path

FIXTURES = Path(__file__).parent / "fixtures"
DOCUMENTED = FIXTURES / "documented" / "spec.yaml"


def run_generate(cwd: Path, spec: Path, out: Path):
    return subprocess.run(
        [sys.executable, "-m", "code_engine", "generate", str(spec), "--out", str(out)],
        capture_output=True,
        text=True,
        cwd=cwd,
    )


def test_default_style_matches_golden_header(tmp_path):
    out = tmp_path / "out"

    result = run_generate(tmp_path, DOCUMENTED, out)

    assert result.returncode == 0, result.stderr
    assert filecmp.cmp(out / "sensor_reader.hpp", FIXTURES / "documented" / "expected" / "sensor_reader.hpp", shallow=False)


def test_project_style_applies_when_spec_has_none(tmp_path):
    (tmp_path / "code_engine.yaml").write_text("doc_style: triple_slash\n")
    out = tmp_path / "out"

    result = run_generate(tmp_path, DOCUMENTED, out)

    assert result.returncode == 0, result.stderr
    header = (out / "sensor_reader.hpp").read_text()
    assert "/// @brief Reads calibrated samples from a sensor." in header
    assert "/**" not in header


def test_spec_style_overrides_project_style(tmp_path):
    (tmp_path / "code_engine.yaml").write_text("doc_style: triple_slash\n")
    spec = tmp_path / "spec.yaml"
    spec.write_text(DOCUMENTED.read_text().replace("feature: sensor_reader", "feature: sensor_reader\ndoc_style: qt"))
    out = tmp_path / "out"

    result = run_generate(tmp_path, spec, out)

    assert result.returncode == 0, result.stderr
    header = (out / "sensor_reader.hpp").read_text()
    assert "/*!" in header
    assert "/// @brief" not in header


def test_bang_style_uses_bang_comments(tmp_path):
    spec = tmp_path / "spec.yaml"
    spec.write_text(DOCUMENTED.read_text().replace("feature: sensor_reader", "feature: sensor_reader\ndoc_style: bang"))
    out = tmp_path / "out"

    result = run_generate(tmp_path, spec, out)

    assert result.returncode == 0, result.stderr
    assert "//! @brief Reads calibrated samples from a sensor." in (out / "sensor_reader.hpp").read_text()


def test_unknown_style_fails_listing_valid_styles(tmp_path):
    spec = tmp_path / "spec.yaml"
    spec.write_text(DOCUMENTED.read_text().replace("feature: sensor_reader", "feature: sensor_reader\ndoc_style: fancy"))

    result = run_generate(tmp_path, spec, tmp_path / "out")

    assert result.returncode == 1
    assert "fancy" in result.stderr
    for style in ("javadoc", "qt", "triple_slash", "bang"):
        assert style in result.stderr
