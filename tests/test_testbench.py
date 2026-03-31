"""Tests for testbench metrics and run_test."""

import math
import os

import numpy as np
import numpy.testing as npt
import pytest

from filter_testbench.testbench import compute_metrics, run_test
from filter_testbench.components.fir_filter import FIRFilter, FIRConfig
from filter_testbench.components.energy_detector import EnergyDetector, EnergyDetectorConfig


# ---------------------------------------------------------------------------
# compute_metrics
# ---------------------------------------------------------------------------

def test_compute_metrics_keys():
    m = compute_metrics(np.ones(100), np.ones(100))
    assert set(m.keys()) == {"input_rms", "output_rms", "peak_output", "rms_gain_db"}


def test_compute_metrics_passthrough_identical_signals():
    x = np.ones(100)
    m = compute_metrics(x, x)
    assert m["input_rms"] == m["output_rms"]
    npt.assert_allclose(m["rms_gain_db"], 0.0, atol=1e-6)
    assert m["peak_output"] == 1.0


def test_compute_metrics_zero_input_is_neg_inf():
    m = compute_metrics(np.zeros(50), np.zeros(50))
    assert math.isinf(m["rms_gain_db"])
    assert m["rms_gain_db"] < 0


def test_compute_metrics_input_rms():
    # Sine wave RMS is amplitude / sqrt(2)
    n = 10000
    x = np.sin(2 * np.pi * np.arange(n) / n)  # full cycles at amplitude=1
    m = compute_metrics(x, x)
    npt.assert_allclose(m["input_rms"], 1.0 / np.sqrt(2), rtol=1e-3)


def test_compute_metrics_peak_output():
    x = np.array([0.5, -1.0, 0.3])
    m = compute_metrics(x, x)
    assert m["peak_output"] == 1.0


def test_compute_metrics_amplified():
    x = np.ones(100)
    y = 2.0 * np.ones(100)
    m = compute_metrics(x, y)
    npt.assert_allclose(m["rms_gain_db"], 20 * np.log10(2.0), atol=1e-4)


def test_compute_metrics_shorter_output():
    # Simulate EnergyDetector: x is 256 samples, y is 4 samples
    x = np.ones(256)
    y = np.ones(4)
    m = compute_metrics(x, y)
    assert m["output_rms"] == pytest.approx(1.0)
    assert m["peak_output"] == pytest.approx(1.0)


# ---------------------------------------------------------------------------
# run_test smoke tests
# ---------------------------------------------------------------------------

def test_run_test_creates_png(tmp_path):
    fir = FIRFilter(FIRConfig(fs=1000.0, cutoff=100.0, order=11, name="fir_test"))
    run_test(
        fir,
        signal_kind="sine",
        duration=0.1,
        fs=1000.0,
        amplitude=1.0,
        freq=50.0,
        output_dir=str(tmp_path),
        show=False,
    )
    assert (tmp_path / "fir_test_sine_test.png").exists()


def test_run_test_creates_output_dir(tmp_path):
    fir = FIRFilter(FIRConfig(fs=1000.0, cutoff=100.0, order=11, name="dir_test"))
    output_dir = str(tmp_path / "nonexistent")
    run_test(
        fir,
        signal_kind="impulse",
        duration=0.1,
        fs=1000.0,
        amplitude=1.0,
        freq=0.0,
        output_dir=output_dir,
        show=False,
    )
    assert os.path.isdir(output_dir)


def test_run_test_energy_detector(tmp_path):
    # Exercises the shorter-output branch (len(y) != len(x))
    ed = EnergyDetector(EnergyDetectorConfig(window_size=64, name="ed_run"))
    run_test(
        ed,
        signal_kind="noise",
        duration=0.5,
        fs=1000.0,
        amplitude=1.0,
        freq=0.0,
        output_dir=str(tmp_path),
        show=False,
    )
    assert (tmp_path / "ed_run_noise_test.png").exists()
