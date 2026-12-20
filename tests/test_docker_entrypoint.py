"""Test the container adapter locally; these are not Docker-image tests."""

import importlib.util
import struct
from pathlib import Path

import pytest

SPEC = importlib.util.spec_from_file_location(
    "chartforge_container", Path(__file__).resolve().parents[1] / "docker/entrypoint.py"
)
ADAPTER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ADAPTER)


def test_container_demo_creates_png_and_removes_temporary_data(tmp_path, monkeypatch):
    calls = []
    cli = ADAPTER.main

    def observe(args):
        calls.append(args)
        return cli(args)

    monkeypatch.setattr(ADAPTER, "main", observe)
    out = tmp_path / "chart with spaces.png"
    assert ADAPTER.container_main(["render", "--demo", "--tf", "4h", "--out", str(out)]) == 0
    payload = out.read_bytes()
    assert payload[:8] == b"\x89PNG\r\n\x1a\n"
    assert struct.unpack(">II", payload[16:24]) == (1600, 960)
    assert not Path(calls[0][-1]).exists()


def test_container_normal_cli_still_accepts_csv(tmp_path):
    source = tmp_path / "input.csv"
    out = tmp_path / "chart.svg"
    assert ADAPTER.container_main(["demo", "--bars", "60", "--out", str(source)]) == 0
    assert ADAPTER.container_main(["render", str(source), "--out", str(out)]) == 0
    assert "<svg" in out.read_text()


def test_container_demo_returns_input_error(tmp_path):
    assert ADAPTER.container_main(["render", "--demo", "--out", str(tmp_path / "bad.txt")]) == 2
    assert not (tmp_path / "bad.txt").exists()


def test_container_duplicate_demo_rejected(tmp_path):
    assert (
        ADAPTER.container_main(["render", "--demo", "--demo", "--out", str(tmp_path / "chart.png")])
        == 2
    )


def test_container_preserves_cli_help():
    with pytest.raises(SystemExit) as result:
        ADAPTER.container_main(["--help"])
    assert result.value.code == 0


def test_container_propagates_generator_failure(monkeypatch, tmp_path):
    monkeypatch.setattr(ADAPTER, "main", lambda _args: 2)
    assert ADAPTER.container_main(["render", "--demo", "--out", str(tmp_path / "x.png")]) == 2
