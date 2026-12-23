from subprocess import CalledProcessError, CompletedProcess, TimeoutExpired
from unittest.mock import patch

import pytest

from scripts import check_images as images


@pytest.mark.parametrize("tool", images.IMAGES)
def test_offline(tool):
    with patch.object(
        images.subprocess, "run", return_value=CompletedProcess([], 0, "ok")
    ) as run:
        assert images.version(tool) == "ok"
    args = run.call_args.args[0]
    assert {
        "--network=none",
        "--pull=never",
        "--read-only",
        "--user=65534:65534",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        images.IMAGES[tool],
    } <= set(args)
    assert "@sha256:" in images.IMAGES[tool]
    assert args[-1] == "--version"
    assert not run.call_args.kwargs.get("shell")


def test_unknown_tool():
    with patch.object(images.subprocess, "run") as run, pytest.raises(KeyError):
        images.version("other")
    run.assert_not_called()


def test_timeout():
    with (
        patch.object(
            images.subprocess, "run", side_effect=[TimeoutExpired([], 45), None]
        ) as run,
        pytest.raises(TimeoutExpired),
    ):
        images.version("semgrep")
    args = run.call_args_list[0].args[0]
    assert run.call_args.args[0] == [
        *images.DOCKER,
        "rm",
        "-f",
        args[args.index("--name") + 1],
    ]


@pytest.mark.parametrize("bad", ["unexpected", "", CalledProcessError(1, [])])
def test_failure_independent(bad):
    with (
        patch.object(
            images, "version", side_effect=[bad, images.EXPECTED["osv"]]
        ) as version,
        pytest.raises(SystemExit),
    ):
        images.main()
    assert version.call_count == 2
