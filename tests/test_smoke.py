import subprocess
import sys


def test_cli_help():
    result = subprocess.run(
        [sys.executable, "-m", "photo_analyzer.cli", "--help"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
