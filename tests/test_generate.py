import filecmp
import subprocess
import sys
from pathlib import Path

FIXTURE = Path(__file__).parent / "fixtures" / "sensor_reader"


def test_generate_walking_skeleton_matches_golden_files(tmp_path):
    out = tmp_path / "out"

    result = subprocess.run(
        [sys.executable, "-m", "code_engine", "generate", str(FIXTURE / "spec.yaml"), "--out", str(out)],
        input="y\n" * 10,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr
    for name in ("sensor_reader.hpp", "sensor_reader.cpp"):
        assert filecmp.cmp(out / name, FIXTURE / "expected" / name, shallow=False), name
