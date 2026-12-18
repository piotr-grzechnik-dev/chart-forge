import json
import subprocess
import sys

import pytest

from chartforge.cli import main
from chartforge.data import generate_demo, load_csv


def test_demo_csv(tmp_path, capsys):
    output = tmp_path / "demo.csv"
    assert main(["demo", "--bars", "20", "--seed", "13", "--out", str(output)]) == 0
    assert len(load_csv(output)) == 20
    assert "fictional" in capsys.readouterr().out


def test_render_levels_shorthand(tmp_path):
    data = tmp_path / "bars.csv"
    generate_demo(30).to_csv(data)
    levels = tmp_path / "levels.json"
    levels.write_text(json.dumps([{"price": 100, "label": "Reference"}]))
    out = tmp_path / "chart.png"
    assert (
        main(
            [
                "render",
                str(data),
                "--tf",
                "5m",
                "--theme",
                "light",
                "--levels",
                str(levels),
                "--out",
                str(out),
            ]
        )
        == 0
    )
    assert out.stat().st_size > 1000


def test_json_config_and_cli_precedence(tmp_path):
    data, config, output = (tmp_path / name for name in ("data.csv", "config.json", "chart.svg"))
    generate_demo(30).to_csv(data)
    config.write_text(
        json.dumps(
            {
                "title": "From JSON",
                "theme": "light",
                "width": 800,
                "height": 480,
                "timezone": "Europe/Warsaw",
            }
        )
    )
    assert (
        main(
            [
                "render",
                str(data),
                "--config",
                str(config),
                "--title",
                "From CLI",
                "--out",
                str(output),
            ]
        )
        == 0
    )
    assert "From CLI" in output.read_text()
    assert "From JSON" not in output.read_text()
    assert "Europe/Warsaw" in output.read_text()


def test_strict_gaps_refuse_output(tmp_path, capsys):
    data, output = tmp_path / "data.csv", tmp_path / "chart.png"
    source = generate_demo(10)
    source.drop(source.index[3]).to_csv(data)
    assert main(["render", str(data), "--strict-gaps", "--out", str(output)]) == 2
    assert not output.exists()
    assert "1 missing minutes" in capsys.readouterr().err


def test_gaps_warn_by_default(tmp_path, capsys):
    data = tmp_path / "data.csv"
    source = generate_demo(10)
    source.drop(source.index[3]).to_csv(data)
    assert main(["render", str(data), "--out", str(tmp_path / "chart.png")]) == 0
    assert "warning" in capsys.readouterr().err


def test_continuous_calendar_counts_weekend(tmp_path):
    data = tmp_path / "data.csv"
    generate_demo(2, start="2026-01-09T23:59:00Z").to_csv(data)
    assert (
        main(
            [
                "render",
                str(data),
                "--calendar",
                "continuous",
                "--strict-gaps",
                "--out",
                str(tmp_path / "chart.png"),
            ]
        )
        == 2
    )


@pytest.mark.parametrize("value", ["broken-json", "42", '{"mystery": true}'])
def test_bad_json_config(tmp_path, value):
    config, data = tmp_path / "config.json", tmp_path / "data.csv"
    config.write_text(value)
    generate_demo(3).to_csv(data)
    assert (
        main(["render", str(data), "--config", str(config), "--out", str(tmp_path / "chart.png")])
        == 2
    )


def test_missing_input_error(tmp_path, capsys):
    assert main(["render", str(tmp_path / "absent.csv"), "--out", str(tmp_path / "chart.png")]) == 2
    assert "error" in capsys.readouterr().err


def test_invalid_demo_extension(tmp_path):
    assert main(["demo", "--bars", "1", "--out", str(tmp_path / "data.txt")]) == 2


@pytest.mark.parametrize("kind", ["png", "svg"])
def test_deterministic_separate_process_exports(tmp_path, kind):
    source = tmp_path / "source.csv"
    generate_demo(30, seed=9).to_csv(source)
    outputs = [tmp_path / f"{name}.{kind}" for name in ("one", "two")]
    for output in outputs:
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "chartforge",
                "render",
                str(source),
                "--tf",
                "5m",
                "--out",
                str(output),
            ],
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert result.returncode == 0, result.stderr
    assert outputs[0].read_bytes() == outputs[1].read_bytes()


def test_module_help():
    result = subprocess.run(
        [sys.executable, "-m", "chartforge", "--help"], capture_output=True, text=True, timeout=30
    )
    assert result.returncode == 0
    assert "render" in result.stdout and "demo" in result.stdout
