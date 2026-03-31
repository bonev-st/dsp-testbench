"""Tests for filter_testbench.embed — coefficient file generation."""

import json
import re
import tempfile
from pathlib import Path

import pytest

from filter_testbench.embed import generate, _extract, _safe


# ---------------------------------------------------------------------------
# Name sanitizer
# ---------------------------------------------------------------------------

def test_safe_basic():
    assert _safe("lp100") == "lp100"

def test_safe_spaces_and_hyphens():
    assert _safe("my filter") == "my_filter"
    assert _safe("thunder-bp") == "thunder_bp"

def test_safe_empty_fallback():
    assert _safe("") == "filter"
    assert _safe("   ") == "filter"


# ---------------------------------------------------------------------------
# Coefficient extraction
# ---------------------------------------------------------------------------

CFGS = {
    "fir": {
        "component_type": "fir", "name": "lp100",
        "filter_type": "lowpass", "fs": 1000.0,
        "cutoff": 100.0, "order": 51, "window": "hamming",
    },
    "iir_butterworth": {
        "component_type": "iir_butterworth", "name": "lp4",
        "filter_type": "lowpass", "fs": 1000.0,
        "cutoff": 100.0, "order": 4,
    },
    "iir_bandpass": {
        "component_type": "iir_bandpass", "name": "bp_20_300",
        "fs": 2000.0, "lowcut": 20.0, "highcut": 300.0, "order": 3,
    },
    "dc_remover": {
        "component_type": "dc_remover", "name": "dc_block",
        "fs": 1000.0, "fc": 10.0,
    },
    "moving_average": {
        "component_type": "moving_average", "name": "ma16",
        "window_size": 16,
    },
    "energy_detector": {
        "component_type": "energy_detector", "name": "ed64",
        "window_size": 64, "threshold": 0.1,
    },
}


@pytest.mark.parametrize("comp_type", list(CFGS))
def test_extract_runs(comp_type):
    fd = _extract(CFGS[comp_type], block_size=64)
    assert fd.name == _safe(CFGS[comp_type]["name"])
    assert fd.comp_type == comp_type


def test_fir_num_taps():
    fd = _extract(CFGS["fir"], 64)
    assert fd.num_taps == 51
    assert len(fd.coeffs) == 51


def test_fir_coeffs_reversed():
    """For a symmetric FIR the reversed coefficients match the forward order."""
    import numpy as np
    from scipy.signal import firwin
    cfg = CFGS["fir"]
    h = firwin(51, cfg["cutoff"] / (cfg["fs"] / 2), window=cfg["window"])
    fd = _extract(cfg, 64)
    assert np.allclose(fd.coeffs, h[::-1], atol=1e-9)


def test_iir_biquad_stage_count():
    fd = _extract(CFGS["iir_butterworth"], 64)
    assert fd.num_stages == 2   # order-4 → 2 SOS stages
    assert len(fd.sos_cmsis) == 2 * 5


def test_iir_bandpass_stage_count():
    fd = _extract(CFGS["iir_bandpass"], 64)
    # butter(N=3, bandpass) → total order 6 → 3 SOS stages
    assert fd.num_stages == 3
    assert len(fd.sos_cmsis) == 3 * 5


def test_cmsis_sign_convention():
    """CMSIS a_cmsis must equal -a_scipy for feedback stages."""
    from scipy.signal import butter
    cfg = CFGS["iir_butterworth"]
    sos = butter(cfg["order"], cfg["cutoff"] / (cfg["fs"] / 2),
                 btype="lowpass", output="sos")
    fd = _extract(cfg, 64)
    for i in range(fd.num_stages):
        a1_scipy = sos[i, 4]
        a2_scipy = sos[i, 5]
        a1_cmsis = fd.sos_cmsis[i * 5 + 3]
        a2_cmsis = fd.sos_cmsis[i * 5 + 4]
        assert abs(a1_cmsis - (-a1_scipy)) < 1e-9
        assert abs(a2_cmsis - (-a2_scipy)) < 1e-9


def test_dc_remover_R():
    import math
    cfg = CFGS["dc_remover"]
    R_expected = math.exp(-2.0 * math.pi * cfg["fc"] / cfg["fs"])
    fd = _extract(cfg, 64)
    assert fd.num_stages == 1
    # CMSIS coeffs: [1, -1, 0, R, 0]
    assert abs(fd.sos_cmsis[3] - R_expected) < 1e-9


def test_moving_average_uniform():
    fd = _extract(CFGS["moving_average"], 64)
    assert fd.num_taps == 16
    expected = 1.0 / 16
    assert all(abs(c - expected) < 1e-12 for c in fd.coeffs)


def test_energy_detector_no_coeffs():
    fd = _extract(CFGS["energy_detector"], 64)
    assert fd.api == "rms"
    assert fd.window_size == 64
    assert abs(fd.threshold - 0.1) < 1e-9
    assert fd.coeffs is None
    assert fd.sos_cmsis is None


# ---------------------------------------------------------------------------
# File generation
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("comp_type", list(CFGS))
def test_generate_c_creates_files(comp_type, tmp_path):
    cfg = CFGS[comp_type]
    written = generate(cfg, tmp_path, lang="c", source_json="test.json")
    paths = {p.name for p in written}
    name = _safe(cfg["name"])
    assert f"{name}_coeffs.h" in paths
    assert f"{name}.h" in paths
    assert f"{name}.c" in paths


@pytest.mark.parametrize("comp_type", list(CFGS))
def test_generate_cpp_creates_files(comp_type, tmp_path):
    cfg = CFGS[comp_type]
    written = generate(cfg, tmp_path, lang="cpp", source_json="test.json")
    paths = {p.name for p in written}
    name = _safe(cfg["name"])
    assert f"{name}_coeffs.hpp" in paths
    assert f"{name}.hpp" in paths


def test_generate_both_creates_subdirs(tmp_path):
    cfg = CFGS["fir"]
    written = generate(cfg, tmp_path, lang="both", source_json="test.json")
    names = {p.name for p in written}
    assert "lp100_coeffs.h" in names
    assert "lp100_coeffs.hpp" in names


def test_coeffs_always_overwritten(tmp_path):
    """*_coeffs.h is always rewritten; stable .h/.c only on first run."""
    cfg = CFGS["fir"]
    generate(cfg, tmp_path, lang="c")
    # Corrupt the coeffs file
    coeffs_path = tmp_path / "lp100_coeffs.h"
    coeffs_path.write_text("CORRUPTED")
    # Stable files should NOT be rewritten
    header = tmp_path / "lp100.h"
    orig_header = header.read_text()
    generate(cfg, tmp_path, lang="c")
    assert coeffs_path.read_text() != "CORRUPTED"   # coeffs overwritten
    assert header.read_text() == orig_header          # stable header preserved


def test_force_overwrites_stable(tmp_path):
    cfg = CFGS["fir"]
    generate(cfg, tmp_path, lang="c")
    header = tmp_path / "lp100.h"
    header.write_text("CUSTOM")
    generate(cfg, tmp_path, lang="c", force=True)
    assert header.read_text() != "CUSTOM"


def test_autogen_banner_in_coeffs(tmp_path):
    cfg = CFGS["iir_bandpass"]
    generate(cfg, tmp_path, lang="c", source_json="my_bp.json")
    content = (tmp_path / "bp_20_300_coeffs.h").read_text()
    assert "AUTO-GENERATED" in content
    assert "my_bp.json" in content
    assert "ftb embed" in content


def test_fir_guard_macro(tmp_path):
    cfg = CFGS["fir"]
    generate(cfg, tmp_path, lang="c")
    content = (tmp_path / "lp100_coeffs.h").read_text()
    assert "#ifndef LP100_COEFFS_H" in content
    assert "#define LP100_COEFFS_H" in content


def test_biquad_stage_comment_in_coeffs(tmp_path):
    cfg = CFGS["iir_bandpass"]
    generate(cfg, tmp_path, lang="c")
    content = (tmp_path / "bp_20_300_coeffs.h").read_text()
    assert "Stage 1" in content
    assert "Stage 2" in content
    assert "Stage 3" in content


def test_energy_detector_no_array_in_coeffs(tmp_path):
    cfg = CFGS["energy_detector"]
    generate(cfg, tmp_path, lang="c")
    content = (tmp_path / "ed64_coeffs.h").read_text()
    assert "float32_t" not in content   # no coefficient array
    assert "WINDOW_SIZE" in content
    assert "THRESHOLD" in content


# ---------------------------------------------------------------------------
# CLI round-trip via subprocess
# ---------------------------------------------------------------------------

def test_cli_embed_subcommand(tmp_path):
    import subprocess, sys
    cfg = {"component_type": "fir", "name": "test_fir",
           "filter_type": "lowpass", "fs": 1000.0,
           "cutoff": 100.0, "order": 21, "window": "hamming"}
    json_path = tmp_path / "test_fir.json"
    json_path.write_text(json.dumps(cfg))
    result = subprocess.run(
        [sys.executable, "-m", "filter_testbench.main",
         "embed", "--component", str(json_path),
         "--lang", "c", "--output-dir", str(tmp_path)],
        capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
    assert (tmp_path / "test_fir_coeffs.h").exists()
