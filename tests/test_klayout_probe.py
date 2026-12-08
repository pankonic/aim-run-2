import subprocess
from pathlib import Path

import pytest

from aim_run2_pdk.config import load_config

EXE = load_config().get("KLAYOUT_EXE")
pytestmark = pytest.mark.skipif(not EXE, reason="KLAYOUT_EXE not set (config.local.toml or env)")


def test_version():
    r = subprocess.run(check=False, args=[EXE, "-v"], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0
    assert r.stdout.startswith("KLayout 0.30"), r.stdout


def test_batch_script(tmp_path: Path):
    script = tmp_path / "probe.py"
    script.write_text("import pya\nprint('PROBE', pya.Layout().dbu)\n")
    r = subprocess.run(
        check=False, args=[EXE, "-b", "-r", str(script)], capture_output=True, text=True, timeout=60
    )
    assert r.returncode == 0, r.stderr
    assert "PROBE" in r.stdout
