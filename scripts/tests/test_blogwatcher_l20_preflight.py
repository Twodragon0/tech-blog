"""Exercise the exact lightweight workflow step without invoking publication."""

import os
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]


def step():
    path = ROOT / ".github/workflows/ai-blogwatcher.yml"
    steps = yaml.safe_load(path.read_text())["jobs"]["auto-publish"]["steps"]
    names = [s.get("name") for s in steps]
    index = names.index("L20 render pre-flight")
    assert (
        names.index("Check for new post")
        < index
        < names.index("Verify L20 cover (QR block present)")
    )
    assert names.index("Corpus gate pre-flight (block)") < names.index(
        "Commit and publish"
    )
    check = steps[index]
    assert "post_created == 'true'" in check["if"]
    assert "env.RUN_CHECKS == 'true'" in check["if"]
    assert "env.DRY_RUN != 'true'" in check["if"]
    assert not check.get("continue-on-error")
    return check["run"]


@pytest.mark.parametrize("scenario", ["clean", "missing", "wrong_version", "drift"])
def test_render_preflight(tmp_path, scenario):
    specs = tmp_path / "_data/l20_covers"
    specs.mkdir(parents=True)
    if scenario != "missing":
        (specs / "example.yml").touch()
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts/l20_drift_baseline.txt").touch()
    (tmp_path / "requirements-blogwatcher.txt").write_text("qrcode[pil]==8.2\n")
    stub = tmp_path / "python3"
    stub.write_text(
        "#!/bin/bash\n"
        'if [[ "$1" == "-c" ]]; then echo "$VERSION"; exit 0; fi\n'
        'echo "$@" > invocation\n'
        'exit "$DRIFT"\n'
    )
    stub.chmod(0o700)
    env = dict(
        os.environ,
        PATH=f"{tmp_path}:{os.environ['PATH']}",
        VERSION="8.3.1" if scenario == "wrong_version" else "8.2",
        DRIFT="1" if scenario == "drift" else "0",
    )
    result = subprocess.run(
        ["bash", "-eo", "pipefail", "-c", step()], cwd=tmp_path, env=env, check=False
    )
    assert (result.returncode == 0) == (scenario == "clean")
    call = tmp_path / "invocation"
    if scenario in ("clean", "drift"):
        assert call.read_text().split() == [
            "scripts/upgrade_l20_cover.py",
            "--all",
            "--check",
            "--baseline",
            "scripts/l20_drift_baseline.txt",
        ]
    else:
        assert not call.exists()
