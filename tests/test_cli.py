"""CLI integration tests using subprocess."""

import json
import sys
import subprocess

import pytest

from filter_testbench.export import save_component_json
from filter_testbench.components.fir_filter import FIRFilter, FIRConfig
from filter_testbench.components.energy_detector import EnergyDetector, EnergyDetectorConfig


def _run(*args, **kwargs):
    """Run filter_testbench CLI with given args. Returns CompletedProcess."""
    return subprocess.run(
        [sys.executable, "-m", "filter_testbench.main"] + list(args),
        capture_output=True,
        text=True,
        **kwargs,
    )


# ---------------------------------------------------------------------------
# design-filter
# ---------------------------------------------------------------------------

def test_design_filter_fir_exits_zero():
    result = _run("design-filter", "--type", "fir", "--fs", "1000", "--cutoff", "100")
    assert result.returncode == 0


def test_design_filter_fir_prints_component_type():
    result = _run("design-filter", "--type", "fir", "--fs", "1000", "--cutoff", "100")
    assert "component_type" in result.stdout


def test_design_filter_saves_json(tmp_path):
    out_path = str(tmp_path / "out.json")
    result = _run(
        "design-filter", "--type", "fir",
        "--fs", "1000", "--cutoff", "100",
        "--save", out_path,
    )
    assert result.returncode == 0
    assert (tmp_path / "out.json").exists()
    with open(out_path) as f:
        d = json.load(f)
    assert d["component_type"] == "fir"


def test_design_filter_dc_remover(tmp_path):
    result = _run("design-filter", "--type", "dc_remover", "--fs", "1000", "--fc", "10")
    assert result.returncode == 0


# ---------------------------------------------------------------------------
# export-json
# ---------------------------------------------------------------------------

def test_export_json_creates_file(tmp_path):
    out_path = str(tmp_path / "iir.json")
    result = _run(
        "export-json",
        "--type", "iir_butterworth",
        "--subtype", "lowpass",
        "--fs", "1000",
        "--cutoff", "200",
        "--order", "4",
        "--output", out_path,
    )
    assert result.returncode == 0
    assert (tmp_path / "iir.json").exists()
    with open(out_path) as f:
        d = json.load(f)
    assert d["component_type"] == "iir_butterworth"


# ---------------------------------------------------------------------------
# analyze
# ---------------------------------------------------------------------------

def test_analyze_runs_without_error(tmp_path):
    # Save a component first, then analyze it
    fir = FIRFilter(FIRConfig(fs=1000.0, cutoff=100.0, order=11, name="cli_fir"))
    comp_path = str(tmp_path / "fir.json")
    save_component_json(fir, comp_path)

    result = _run(
        "analyze",
        "--component", comp_path,
        "--plots", "freq",
        "--no-show",
        "--output", str(tmp_path),
    )
    assert result.returncode == 0
    assert (tmp_path / "cli_fir_freq.png").exists()


# ---------------------------------------------------------------------------
# run-test
# ---------------------------------------------------------------------------

def test_run_test_runs_without_error(tmp_path):
    fir = FIRFilter(FIRConfig(fs=1000.0, cutoff=100.0, order=11, name="cli_run"))
    comp_path = str(tmp_path / "fir.json")
    save_component_json(fir, comp_path)

    result = _run(
        "run-test",
        "--component", comp_path,
        "--signal", "sine",
        "--duration", "0.1",
        "--no-show",
        "--output", str(tmp_path),
    )
    assert result.returncode == 0
    assert (tmp_path / "cli_run_sine_test.png").exists()


def test_run_test_energy_detector(tmp_path):
    ed = EnergyDetector(EnergyDetectorConfig(window_size=64, name="cli_ed"))
    comp_path = str(tmp_path / "ed.json")
    save_component_json(ed, comp_path)

    result = _run(
        "run-test",
        "--component", comp_path,
        "--signal", "noise",
        "--duration", "0.5",
        "--no-show",
        "--output", str(tmp_path),
    )
    assert result.returncode == 0
    assert (tmp_path / "cli_ed_noise_test.png").exists()


# ---------------------------------------------------------------------------
# Error cases
# ---------------------------------------------------------------------------

def test_unknown_subcommand_exits_nonzero():
    result = _run("this-subcommand-does-not-exist")
    assert result.returncode != 0
