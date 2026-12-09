import shutil
import socket
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "start-local.ps1"
POWERSHELL = shutil.which("powershell")

needs_ps = pytest.mark.skipif(POWERSHELL is None, reason="powershell not found")


def run_script(*args):
    return subprocess.run(
        [POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
         str(SCRIPT), *args],
        capture_output=True, text=True, timeout=120, cwd=ROOT,
    )


@needs_ps
def test_dry_run_hybrid():
    r = run_script("-DryRun", "-Port", "8123", "-Retriever", "hybrid", "-NoBrowser")
    assert r.returncode == 0, r.stdout + r.stderr
    out = r.stdout
    assert "--corpora fastapi,docker,ustawa,highway" in out
    assert "--uploads-dir" in out
    assert "--port 8123" in out
    assert "--with fastembed" in out
    assert "--no-model" not in out


@needs_ps
def test_dry_run_no_model():
    r = run_script("-DryRun", "-NoBrowser", "-NoModel")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "--no-model" in r.stdout


@needs_ps
def test_dry_run_default_retriever_has_no_fastembed():
    r = run_script("-DryRun", "-NoBrowser")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "fastembed" not in r.stdout


@needs_ps
def test_dry_run_creates_no_folder(tmp_path):
    target = tmp_path / "uploads"
    r = run_script("-DryRun", "-NoBrowser", "-UploadsDir", str(target))
    assert r.returncode == 0, r.stdout + r.stderr
    assert not target.exists()


@needs_ps
def test_busy_port_is_reported():
    probe = subprocess.run(
        [POWERSHELL, "-NoProfile", "-Command",
         "if (Get-Command Get-NetTCPConnection -ErrorAction SilentlyContinue) "
         "{ 'yes' } else { 'no' }"],
        capture_output=True, text=True, timeout=60,
    )
    if "yes" not in probe.stdout:
        pytest.skip("Get-NetTCPConnection is unavailable")
    if shutil.which("uv") is None:
        pytest.skip("uv not on the PATH (the uv check runs first)")
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        s.listen(1)
        port = s.getsockname()[1]
        r = run_script("-NoBrowser", "-Port", str(port))
    assert r.returncode == 1, r.stdout + r.stderr
    assert "in use" in r.stdout


def test_script_is_ascii():
    data = SCRIPT.read_bytes()
    data.decode("ascii")
