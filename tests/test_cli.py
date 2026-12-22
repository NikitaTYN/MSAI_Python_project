import subprocess
import sys
from pathlib import Path

import pytest

from blackjack.cli import main


@pytest.fixture(autouse=True)
def environment(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BLACKJACK_DB", str(tmp_path / "cli.db"))
    monkeypatch.setenv("BLACKJACK_LOG_FILE", str(tmp_path / "cli.log"))


def test_full_workflow(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["game", "new", "--login", "nik"]) == 0
    assert main(["game", "act", "--login", "nik", "bet", "100"]) == 0
    if "Your turn" in capsys.readouterr().out:
        assert main(["game", "act", "--login", "nik", "stand"]) == 0
    assert main(["game", "status", "--login", "nik"]) == 0
    assert "Place a bet" in capsys.readouterr().out
    assert main(["game", "history", "--login", "nik"]) == 0
    assert "bet 100" in capsys.readouterr().out


@pytest.mark.parametrize(
    "argv",
    [
        ["game", "status", "--login", "ghost"],
        ["game", "new", "--login", "a b"],
        ["game", "history", "--login", "ghost", "--limit", "0"],
    ],
)
def test_expected_errors_exit_with_one(argv: list[str], capsys: pytest.CaptureFixture[str]) -> None:
    assert main(argv) == 1
    assert capsys.readouterr().err.startswith("error: ")


@pytest.mark.parametrize("argv", [["game"], ["game", "act", "--login", "nik", "split"]])
def test_usage_errors_exit_with_two(argv: list[str]) -> None:
    with pytest.raises(SystemExit) as exit_info:
        main(argv)
    assert exit_info.value.code == 2


def test_state_survives_a_new_process() -> None:
    def run(*args: str) -> str:
        command = [sys.executable, "-m", "blackjack", *args]
        return subprocess.run(
            command, capture_output=True, text=True, check=True, timeout=30
        ).stdout

    assert run("demo") == run("game", "status", "--login", "demo")
    assert "--login" in run("game", "act", "--help")
