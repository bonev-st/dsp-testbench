"""Tests for analysis computation functions and run_analysis smoke tests."""

import os

import numpy as np
import numpy.testing as npt
import pytest

from filter_testbench.analysis import (
    compute_frequency_response,
    compute_phase_response,
    compute_impulse_response,
    compute_step_response,
    check_stability,
    compute_pole_zero,
    run_analysis,
)
from filter_testbench.components.fir_filter import FIRFilter, FIRConfig
from filter_testbench.components.energy_detector import EnergyDetector, EnergyDetectorConfig


# ---------------------------------------------------------------------------
# Frequency response
# ---------------------------------------------------------------------------

def test_frequency_response_shapes(fir_lowpass):
    b, a = fir_lowpass.get_tf()
    freqs, mag = compute_frequency_response(b, a, fs=1000.0, n_points=512)
    assert freqs.shape == (512,)
    assert mag.shape == (512,)


def test_frequency_response_freq_axis_range(fir_lowpass):
    b, a = fir_lowpass.get_tf()
    freqs, _ = compute_frequency_response(b, a, fs=1000.0, n_points=512)
    assert freqs[0] == 0.0
    # Last point approaches Nyquist (fs/2 = 500 Hz), but freqz stops just below it
    assert freqs[-1] == pytest.approx(500.0, abs=1.0)


def test_frequency_response_custom_n_points(fir_lowpass):
    b, a = fir_lowpass.get_tf()
    freqs, mag = compute_frequency_response(b, a, fs=1000.0, n_points=256)
    assert freqs.shape == (256,)
    assert mag.shape == (256,)


def test_frequency_response_fir_dc_passband(fir_lowpass):
    b, a = fir_lowpass.get_tf()
    _, mag = compute_frequency_response(b, a, fs=1000.0)
    # DC gain of a normalized lowpass FIR is 0 dB
    npt.assert_allclose(mag[0], 0.0, atol=1e-4)


def test_frequency_response_fir_stopband(fir_lowpass):
    b, a = fir_lowpass.get_tf()
    _, mag = compute_frequency_response(b, a, fs=1000.0)
    # Hamming-windowed FIR stopband attenuation > 40 dB; Nyquist should be well below -20 dB
    assert mag[-1] < -20.0


# ---------------------------------------------------------------------------
# Phase response
# ---------------------------------------------------------------------------

def test_phase_response_shapes(fir_lowpass):
    b, a = fir_lowpass.get_tf()
    freqs, phase = compute_phase_response(b, a, fs=1000.0, n_points=256)
    assert freqs.shape == (256,)
    assert phase.shape == (256,)


def test_phase_response_returns_finite_values(fir_lowpass):
    b, a = fir_lowpass.get_tf()
    _, phase = compute_phase_response(b, a, fs=1000.0)
    assert np.all(np.isfinite(phase))


# ---------------------------------------------------------------------------
# Impulse response
# ---------------------------------------------------------------------------

def test_impulse_response_shapes(fir_lowpass):
    t, y = compute_impulse_response(fir_lowpass, n_samples=256)
    assert t.shape == (256,)
    assert y.shape == (256,)


def test_impulse_response_t_axis(fir_lowpass):
    t, _ = compute_impulse_response(fir_lowpass, n_samples=256)
    npt.assert_array_equal(t, np.arange(256))


def test_impulse_response_sums_to_dc_gain(fir_lowpass):
    # For a lowpass FIR, sum of impulse response == DC gain == 1.0
    _, y = compute_impulse_response(fir_lowpass, n_samples=256)
    npt.assert_allclose(np.sum(y), 1.0, atol=1e-4)


# ---------------------------------------------------------------------------
# Step response
# ---------------------------------------------------------------------------

def test_step_response_shapes(fir_lowpass):
    t, y = compute_step_response(fir_lowpass, n_samples=256)
    assert t.shape == (256,)
    assert y.shape == (256,)


# ---------------------------------------------------------------------------
# Stability check
# ---------------------------------------------------------------------------

def test_check_stability_stable_pole():
    # Pole at 0.5, clearly inside unit circle
    assert check_stability(np.array([1.0, -0.5])) is True


def test_check_stability_unstable_pole():
    # Pole at 2.0, outside unit circle
    assert check_stability(np.array([1.0, -2.0])) is False


def test_check_stability_pole_on_unit_circle():
    # Pole exactly at 1.0 — condition is strictly inside (< 1.0)
    assert check_stability(np.array([1.0, -1.0])) is False


def test_check_stability_fir_trivial():
    # FIR has a = [1.0]; np.roots([1.0]) returns empty array
    # np.all of empty boolean array is True (vacuously stable)
    assert check_stability(np.array([1.0])) is True


def test_check_stability_butterworth(iir_lowpass):
    _, a = iir_lowpass.get_tf()
    assert check_stability(a) is True


# ---------------------------------------------------------------------------
# Pole-zero
# ---------------------------------------------------------------------------

def test_compute_pole_zero_fir(fir_lowpass):
    b, a = fir_lowpass.get_tf()
    zeros, poles = compute_pole_zero(b, a)
    # a = [1.0] → np.roots([1.0]) = [] → no poles
    assert len(poles) == 0
    # 51-tap FIR polynomial has degree 50 → 50 zeros
    assert len(zeros) == 50


def test_compute_pole_zero_iir(iir_lowpass):
    b, a = iir_lowpass.get_tf()
    zeros, poles = compute_pole_zero(b, a)
    # Number of poles == degree of denominator == len(a) - 1
    assert len(poles) == len(a) - 1
    # All Butterworth poles are inside the unit circle
    assert np.all(np.abs(poles) < 1.0)


# ---------------------------------------------------------------------------
# run_analysis smoke tests
# ---------------------------------------------------------------------------

def test_run_analysis_creates_files(tmp_path):
    fir = FIRFilter(FIRConfig(fs=1000.0, cutoff=100.0, order=11, name="smoke_fir"))
    run_analysis(fir, plots=["freq", "impulse"], output_dir=str(tmp_path), show=False)
    assert (tmp_path / "smoke_fir_freq.png").exists()
    assert (tmp_path / "smoke_fir_impulse.png").exists()


def test_run_analysis_energy_detector_skips_tf_plots(tmp_path):
    ed = EnergyDetector(EnergyDetectorConfig(name="ed_smoke"))
    run_analysis(ed, plots=["all"], output_dir=str(tmp_path), show=False)
    # impulse and step are generated (don't need TF)
    assert (tmp_path / "ed_smoke_impulse.png").exists()
    assert (tmp_path / "ed_smoke_step.png").exists()
    # TF-dependent plots are skipped
    assert not (tmp_path / "ed_smoke_freq.png").exists()
    assert not (tmp_path / "ed_smoke_phase.png").exists()
    assert not (tmp_path / "ed_smoke_pz.png").exists()


def test_run_analysis_creates_output_dir(tmp_path, fir_lowpass):
    new_dir = str(tmp_path / "new_subdir")
    run_analysis(fir_lowpass, plots=["impulse"], output_dir=new_dir, show=False)
    assert os.path.isdir(new_dir)
