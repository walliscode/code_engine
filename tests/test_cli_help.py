import subprocess
import sys
from pathlib import Path


def run(*args: str):
    return subprocess.run([sys.executable, "-m", "code_engine", *args], capture_output=True, text=True, cwd=Path(__file__).parent)


def test_top_level_help_lists_commands_and_examples():
    result = run("--help")

    assert result.returncode == 0
    assert "generate" in result.stdout
    assert "Examples:" in result.stdout


def test_generate_help_explains_arguments():
    result = run("generate", "--help")

    assert result.returncode == 0
    assert "spec" in result.stdout
    assert "--out" in result.stdout
    assert "code_engine.yaml" in result.stdout
