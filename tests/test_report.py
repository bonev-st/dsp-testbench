"""Tests for the Markdown report generator."""

import sys
import subprocess

import pytest

from filter_testbench.report import generate_report
from filter_testbench.components.iir_bandpass import IIRBandpassFilter, IIRBandpassConfig
from filter_testbench.components.energy_detector import EnergyDetector, EnergyDetectorConfig


def _run(*args):
    return subprocess.run(
        [sys.executable, "-m", "filter_testbench.main"] + list(args),
        capture_output=True, text=True,
    )


# ---------------------------------------------------------------------------
# File creation
# ---------------------------------------------------------------------------

def test_report_creates_file(tmp_path, fir_lowpass):
    path = str(tmp_path / "report.md")
    generate_report(fir_lowpass, path)
    assert (tmp_path / "report.md").exists()


def test_report_prints_saved_message(tmp_path, fir_lowpass, capsys):
    path = str(tmp_path / "report.md")
    generate_report(fir_lowpass, path)
    assert "Report saved:" in capsys.readouterr().out


# ---------------------------------------------------------------------------
# Config section
# ---------------------------------------------------------------------------

def test_report_contains_config_section(tmp_path, fir_lowpass):
    path = str(tmp_path / "report.md")
    generate_report(fir_lowpass, path)
    text = (tmp_path / "report.md").read_text()
    assert "## Configuration" in text


@pytest.mark.parametrize("fixture_name", [
    "fir_lowpass", "iir_lowpass", "iir_bandpass", "dc_remover",
    "moving_average", "energy_detector",
])
def test_report_config_section_all_types(tmp_path, fixture_name, request):
    component = request.getfixturevalue(fixture_name)
    path = str(tmp_path / "report.md")
    generate_report(component, path)
    text = (tmp_path / "report.md").read_text()
    assert "## Configuration" in text
    assert "component_type" in text


# ---------------------------------------------------------------------------
# Coefficients section
# ---------------------------------------------------------------------------

def test_report_fir_all_coefficients(tmp_path, fir_lowpass):
    # 51-tap FIR — all 51 taps must appear (no truncation)
    path = str(tmp_path / "report.md")
    generate_report(fir_lowpass, path)
    text = (tmp_path / "report.md").read_text()
    assert "## Coefficients" in text
    assert "### Numerator coefficients (b)" in text
    assert "| ... | ... |" not in text
    # All 51 indices present: last index is 50
    assert "| 50 |" in text


def test_report_iir_butterworth_has_denominator(tmp_path, iir_lowpass):
    path = str(tmp_path / "report.md")
    generate_report(iir_lowpass, path)
    text = (tmp_path / "report.md").read_text()
    assert "### Denominator coefficients (a)" in text
    # Denominator must have more than 1 coefficient for an IIR filter
    lines = [l for l in text.splitlines() if "### Denominator" in l or "|" in l]
    denom_rows = []
    in_denom = False
    for line in text.splitlines():
        if "### Denominator" in line:
            in_denom = True
            continue
        if in_denom and line.startswith("|") and "---" not in line and "Index" not in line:
            denom_rows.append(line)
        elif in_denom and line.startswith("#"):
            break
    assert len(denom_rows) > 1


def test_report_iir_bandpass_sos_table(tmp_path, iir_bandpass):
    path = str(tmp_path / "report.md")
    generate_report(iir_bandpass, path)
    text = (tmp_path / "report.md").read_text()
    assert "### SOS Sections" in text
    assert "| Section |" in text
    assert "| 1 |" in text


def test_report_dc_remover_coeff_values(tmp_path, dc_remover):
    path = str(tmp_path / "report.md")
    generate_report(dc_remover, path)
    text = (tmp_path / "report.md").read_text()
    assert "1.000000" in text
    assert "-1.000000" in text


def test_report_energy_detector_no_coeff_table(tmp_path, energy_detector):
    path = str(tmp_path / "report.md")
    generate_report(energy_detector, path)
    text = (tmp_path / "report.md").read_text()
    assert "No filter coefficients" in text
    assert "### Numerator" not in text


# ---------------------------------------------------------------------------
# Mermaid section
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("fixture_name", [
    "fir_lowpass", "iir_lowpass", "iir_bandpass", "dc_remover",
    "moving_average", "energy_detector",
])
def test_report_mermaid_block_present(tmp_path, fixture_name, request):
    component = request.getfixturevalue(fixture_name)
    path = str(tmp_path / "report.md")
    generate_report(component, path)
    text = (tmp_path / "report.md").read_text()
    assert "```mermaid" in text
    assert "flowchart TD" in text


def test_report_iir_bandpass_mermaid_has_sections(tmp_path, iir_bandpass):
    path = str(tmp_path / "report.md")
    generate_report(iir_bandpass, path)
    text = (tmp_path / "report.md").read_text()
    assert "Section 1" in text


def test_report_dc_remover_R_in_mermaid(tmp_path, dc_remover):
    import math
    # dc_remover fixture: fs=1000, fc=10 → R = exp(-2π*10/1000)
    R = math.exp(-2.0 * math.pi * 10.0 / 1000.0)
    path = str(tmp_path / "report.md")
    generate_report(dc_remover, path)
    text = (tmp_path / "report.md").read_text()
    assert f"{R:.6f}" in text


def test_report_energy_detector_threshold_in_mermaid(tmp_path, energy_detector):
    # energy_detector fixture: threshold=0.1
    path = str(tmp_path / "report.md")
    generate_report(energy_detector, path)
    text = (tmp_path / "report.md").read_text()
    assert "0.100000" in text


# ---------------------------------------------------------------------------
# CLI integration
# ---------------------------------------------------------------------------

def test_cli_report_flag_creates_file(tmp_path):
    out_path = str(tmp_path / "report.md")
    result = _run(
        "design-filter", "--type", "fir",
        "--fs", "1000", "--cutoff", "100",
        "--report", out_path,
    )
    assert result.returncode == 0
    assert (tmp_path / "report.md").exists()


def test_cli_report_and_save_together(tmp_path):
    json_path = str(tmp_path / "fir.json")
    md_path = str(tmp_path / "fir.md")
    result = _run(
        "design-filter", "--type", "fir",
        "--fs", "1000", "--cutoff", "100",
        "--save", json_path,
        "--report", md_path,
    )
    assert result.returncode == 0
    assert (tmp_path / "fir.json").exists()
    assert (tmp_path / "fir.md").exists()


def test_cli_no_report_flag_no_md_stdout(tmp_path):
    result = _run("design-filter", "--type", "fir", "--fs", "1000", "--cutoff", "100")
    assert result.returncode == 0
    assert "Report saved:" not in result.stdout
