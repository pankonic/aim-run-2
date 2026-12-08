import subprocess
import sys

from aim_run2_pdk.config import REPO_ROOT


def test_help_exits_zero():
    r = subprocess.run(
        check=False, args=[sys.executable, "main.py", "--help"], cwd=REPO_ROOT, capture_output=True
    )
    assert r.returncode == 0
