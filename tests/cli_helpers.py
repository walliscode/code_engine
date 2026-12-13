import subprocess
import sys
from pathlib import Path

FIXTURES = Path(__file__).parent / "fixtures"
BASE_SPEC = FIXTURES / "cmake" / "spec.yaml"


def generate(tmp_path: Path, spec: Path, answers: str = "y\n" * 10, flags: tuple[str, ...] = ()):
    return subprocess.run(
        [sys.executable, "-m", "code_engine", "generate", *flags, str(spec)],
        input=answers,
        capture_output=True,
        text=True,
        cwd=tmp_path,
    )


def library(tmp_path: Path) -> Path:
    return tmp_path / "out" / "sensors"


def library_bytes(tmp_path: Path) -> dict:
    if not library(tmp_path).exists():
        return {}
    return {path: path.read_bytes() for path in library(tmp_path).rglob("*") if path.is_file()}


def create_base(tmp_path: Path):
    result = generate(tmp_path, BASE_SPEC)
    assert result.returncode == 0, result.stderr
