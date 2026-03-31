"""Tests for all DSP component classes."""

import numpy as np
import numpy.testing as npt
import pytest

from filter_testbench.components.base import DSPComponent
from filter_testbench.components.fir_filter import FIRFilter, FIRConfig
from filter_testbench.components.iir_filter import IIRFilter, IIRConfig
from filter_testbench.components.iir_bandpass import IIRBandpassFilter, IIRBandpassConfig
from filter_testbench.components.dc_remover import DCRemover, DCRemoverConfig
from filter_testbench.components.moving_average import MovingAverage, MovingAverageConfig
from filter_testbench.components.energy_detector import EnergyDetector, EnergyDetectorConfig
from filter_testbench.registry import build_component, load_from_dict
from filter_testbench.analysis import check_stability


# ---------------------------------------------------------------------------
# FIRFilter
# ---------------------------------------------------------------------------

def test_fir_is_dsp_component(fir_lowpass):
    assert isinstance(fir_lowpass, DSPComponent)


def test_fir_process_output_length(fir_lowpass):
    out = fir_lowpass.process(np.ones(300))
    assert len(out) == 300


def test_fir_get_tf_shapes(fir_lowpass):
    b, a = fir_lowpass.get_tf()
    assert len(b) == 51
    npt.assert_array_equal(a, [1.0])


def test_fir_coefficients_are_symmetric(fir_lowpass):
    b, _ = fir_lowpass.get_tf()
    npt.assert_allclose(b, b[::-1])


def test_fir_lowpass_dc_gain(fir_lowpass):
    out = fir_lowpass.process(np.ones(1000))
    # After transient (first 51 samples), DC gain of lowpass ≈ 1.0
    npt.assert_allclose(np.mean(out[100:]), 1.0, atol=1e-3)


def test_fir_highpass_attenuates_dc():
    fir_hp = FIRFilter(FIRConfig(filter_type="highpass", fs=1000.0, cutoff=100.0, order=51))
    out = fir_hp.process(np.ones(500))
    # After transient, highpass attenuates DC; firwin may leave a small residual numerically
    npt.assert_allclose(np.mean(out[200:]), 0.0, atol=1e-2)


def test_fir_stateless(fir_lowpass):
    x = np.random.default_rng(42).standard_normal(200)
    y1 = fir_lowpass.process(x)
    y2 = fir_lowpass.process(x)
    npt.assert_array_equal(y1, y2)


# ---------------------------------------------------------------------------
# IIRFilter
# ---------------------------------------------------------------------------

def test_iir_is_dsp_component(iir_lowpass):
    assert isinstance(iir_lowpass, DSPComponent)


def test_iir_process_output_length(iir_lowpass):
    assert len(iir_lowpass.process(np.ones(200))) == 200


def test_iir_get_tf_nontrivial(iir_lowpass):
    b, a = iir_lowpass.get_tf()
    assert len(b) > 1
    assert len(a) > 1
    assert a[0] == 1.0


def test_iir_stateless(iir_lowpass):
    x = np.random.default_rng(42).standard_normal(200)
    y1 = iir_lowpass.process(x)
    y2 = iir_lowpass.process(x)
    npt.assert_array_equal(y1, y2)


def test_iir_lowpass_dc_gain(iir_lowpass):
    out = iir_lowpass.process(np.ones(2000))
    npt.assert_allclose(np.mean(out[500:]), 1.0, atol=1e-4)


# ---------------------------------------------------------------------------
# DCRemover
# ---------------------------------------------------------------------------

def test_dc_remover_is_dsp_component(dc_remover):
    assert isinstance(dc_remover, DSPComponent)


def test_dc_remover_tf_exact():
    fs, fc = 1000.0, 20.0
    expected_R = np.exp(-2.0 * np.pi * fc / fs)
    comp = DCRemover(DCRemoverConfig(fs=fs, fc=fc))
    b, a = comp.get_tf()
    npt.assert_array_equal(b, [1.0, -1.0])
    npt.assert_allclose(a, [1.0, -expected_R])


def test_dc_remover_process_output_length(dc_remover):
    assert len(dc_remover.process(np.ones(100))) == 100


def test_dc_remover_stateless(dc_remover):
    x = np.random.default_rng(42).standard_normal(200)
    y1 = dc_remover.process(x)
    y2 = dc_remover.process(x)
    npt.assert_array_equal(y1, y2)


def test_dc_remover_attenuates_dc(dc_remover):
    # With R=0.995, convergence is slow — use large signal + generous tolerance
    out = dc_remover.process(np.ones(2000))
    npt.assert_allclose(np.mean(out[-200:]), 0.0, atol=1e-2)


def test_dc_remover_is_stable(dc_remover):
    _, a = dc_remover.get_tf()
    assert check_stability(a) is True


# ---------------------------------------------------------------------------
# MovingAverage
# ---------------------------------------------------------------------------

def test_moving_average_is_dsp_component(moving_average):
    assert isinstance(moving_average, DSPComponent)


def test_moving_average_process_output_length(moving_average):
    # Same length as input — NOT downsampled (unlike EnergyDetector)
    assert len(moving_average.process(np.ones(100))) == 100


def test_moving_average_tf_coefficients():
    comp = MovingAverage(MovingAverageConfig(window_size=4))
    b, a = comp.get_tf()
    npt.assert_allclose(b, [0.25, 0.25, 0.25, 0.25])
    npt.assert_array_equal(a, [1.0])
    assert np.sum(b) == pytest.approx(1.0)


def test_moving_average_stateless(moving_average):
    x = np.random.default_rng(42).standard_normal(200)
    y1 = moving_average.process(x)
    y2 = moving_average.process(x)
    npt.assert_array_equal(y1, y2)


def test_moving_average_initial_transient():
    comp = MovingAverage(MovingAverageConfig(window_size=4))
    out = comp.process(np.ones(8))
    expected = [0.25, 0.5, 0.75, 1.0, 1.0, 1.0, 1.0, 1.0]
    npt.assert_allclose(out, expected, atol=1e-12)


# ---------------------------------------------------------------------------
# EnergyDetector
# ---------------------------------------------------------------------------

def test_energy_detector_is_dsp_component(energy_detector):
    assert isinstance(energy_detector, DSPComponent)


def test_energy_detector_output_length_exact(energy_detector):
    # 256 samples with window_size=64 → exactly 4 windows
    out = energy_detector.process(np.ones(256))
    assert len(out) == 4


def test_energy_detector_output_length_non_multiple(energy_detector):
    # 300 samples with window_size=64 → 4 full windows (300//64=4), last 44 discarded
    out = energy_detector.process(np.ones(300))
    assert len(out) == 4


def test_energy_detector_get_tf_raises(energy_detector):
    with pytest.raises(NotImplementedError, match="EnergyDetector has no transfer function."):
        energy_detector.get_tf()


def test_energy_detector_rms_constant_signal():
    comp = EnergyDetector(EnergyDetectorConfig(window_size=64))
    out = comp.process(2.0 * np.ones(640))
    # RMS of a constant c is c itself
    npt.assert_allclose(out, 2.0, rtol=1e-10)


def test_energy_detector_rms_zero_signal(energy_detector):
    out = energy_detector.process(np.zeros(256))
    npt.assert_array_equal(out, 0.0)


def test_energy_detector_stateless(energy_detector):
    x = np.random.default_rng(42).standard_normal(256)
    y1 = energy_detector.process(x)
    y2 = energy_detector.process(x)
    npt.assert_array_equal(y1, y2)


# ---------------------------------------------------------------------------
# IIRBandpassFilter
# ---------------------------------------------------------------------------

def test_bandpass_is_dsp_component(iir_bandpass):
    assert isinstance(iir_bandpass, DSPComponent)


def test_bandpass_process_output_length(iir_bandpass):
    assert len(iir_bandpass.process(np.ones(500))) == 500


def test_bandpass_get_tf_nontrivial(iir_bandpass):
    b, a = iir_bandpass.get_tf()
    assert len(b) > 1
    assert len(a) > 1
    assert a[0] == pytest.approx(1.0)


def test_bandpass_stateless(iir_bandpass):
    x = np.random.default_rng(42).standard_normal(200)
    y1 = iir_bandpass.process(x)
    y2 = iir_bandpass.process(x)
    npt.assert_array_equal(y1, y2)


def test_bandpass_is_stable(iir_bandpass):
    _, a = iir_bandpass.get_tf()
    assert check_stability(a) is True


def test_bandpass_passband_passes(iir_bandpass):
    """A sine at the centre frequency should pass through with reasonable gain."""
    fs = 1000.0
    t = np.arange(0, 2.0, 1.0 / fs)
    centre = 200.0  # Hz — midpoint of 100–300 Hz band
    x = np.sin(2 * np.pi * centre * t)
    y = iir_bandpass.process(x)
    # After transient, steady-state amplitude should be close to 1
    npt.assert_allclose(np.max(np.abs(y[500:])), 1.0, atol=0.05)


def test_bandpass_stopband_attenuates_low(iir_bandpass):
    """A very low-frequency sine (well below lowcut) should be strongly attenuated."""
    fs = 1000.0
    t = np.arange(0, 2.0, 1.0 / fs)
    x = np.sin(2 * np.pi * 10.0 * t)  # 10 Hz — far below 100 Hz lowcut
    y = iir_bandpass.process(x)
    npt.assert_array_less(np.max(np.abs(y[500:])), 0.01)


def test_bandpass_stopband_attenuates_high(iir_bandpass):
    """A high-frequency sine (well above highcut) should be strongly attenuated."""
    fs = 1000.0
    t = np.arange(0, 2.0, 1.0 / fs)
    x = np.sin(2 * np.pi * 480.0 * t)  # 480 Hz — far above 300 Hz highcut
    y = iir_bandpass.process(x)
    npt.assert_array_less(np.max(np.abs(y[500:])), 0.01)


def test_bandpass_json_round_trip():
    """Config survives to_dict() → load_from_dict() and produces same output."""
    original = build_component("iir_bandpass", fs=1000.0, lowcut=150.0, highcut=250.0, order=2)
    restored = load_from_dict(original.to_dict())
    x = np.random.default_rng(7).standard_normal(300)
    npt.assert_allclose(original.process(x), restored.process(x))
