"""Tests for the signal generator."""

import numpy as np
import numpy.testing as npt
import pytest

from filter_testbench.signals import generate_signal


# ---------------------------------------------------------------------------
# Impulse
# ---------------------------------------------------------------------------

def test_impulse_shape():
    x = generate_signal("impulse", n_samples=100, fs=1000.0)
    assert x.shape == (100,)


def test_impulse_first_sample_is_amplitude():
    x = generate_signal("impulse", n_samples=50, fs=1000.0, amplitude=3.0)
    assert x[0] == 3.0


def test_impulse_rest_are_zero():
    x = generate_signal("impulse", n_samples=50, fs=1000.0, amplitude=3.0)
    npt.assert_array_equal(x[1:], 0.0)


def test_impulse_default_amplitude():
    x = generate_signal("impulse", n_samples=10, fs=1000.0)
    assert x[0] == 1.0


# ---------------------------------------------------------------------------
# Step
# ---------------------------------------------------------------------------

def test_step_shape():
    x = generate_signal("step", n_samples=100, fs=1000.0)
    assert x.shape == (100,)


def test_step_first_quarter_is_zero():
    x = generate_signal("step", n_samples=100, fs=1000.0, amplitude=2.0)
    npt.assert_array_equal(x[:25], 0.0)


def test_step_remainder_is_amplitude():
    x = generate_signal("step", n_samples=100, fs=1000.0, amplitude=2.0)
    npt.assert_array_equal(x[25:], 2.0)


def test_step_exact_8_samples():
    x = generate_signal("step", n_samples=8, fs=1000.0)
    # step starts at index 8//4 == 2
    npt.assert_array_equal(x, [0, 0, 1, 1, 1, 1, 1, 1])


# ---------------------------------------------------------------------------
# Sine
# ---------------------------------------------------------------------------

def test_sine_shape():
    x = generate_signal("sine", n_samples=1000, fs=1000.0, freq=100.0)
    assert x.shape == (1000,)


def test_sine_first_sample_is_zero():
    # sin(2π * freq * 0/fs) == sin(0) == 0
    x = generate_signal("sine", n_samples=10, fs=1000.0, freq=100.0)
    assert x[0] == pytest.approx(0.0)


def test_sine_amplitude_bounds():
    x = generate_signal("sine", n_samples=10000, fs=10000.0, amplitude=2.0, freq=100.0)
    assert np.max(np.abs(x)) <= 2.0


# ---------------------------------------------------------------------------
# Noise
# ---------------------------------------------------------------------------

def test_noise_shape():
    x = generate_signal("noise", n_samples=500, fs=1000.0)
    assert x.shape == (500,)


def test_noise_is_deterministic():
    x1 = generate_signal("noise", n_samples=100, fs=1000.0)
    x2 = generate_signal("noise", n_samples=100, fs=1000.0)
    npt.assert_array_equal(x1, x2)


def test_noise_amplitude_scaling():
    x1 = generate_signal("noise", n_samples=50, fs=1000.0, amplitude=1.0)
    x3 = generate_signal("noise", n_samples=50, fs=1000.0, amplitude=3.0)
    npt.assert_allclose(x3, 3.0 * x1)


# ---------------------------------------------------------------------------
# Unknown kind
# ---------------------------------------------------------------------------

def test_unknown_kind_raises_value_error():
    with pytest.raises(ValueError, match="Unknown signal kind"):
        generate_signal("square", n_samples=10, fs=1000.0)


def test_unknown_kind_message_lists_valid_kinds():
    with pytest.raises(ValueError, match="Use impulse, step, sine, or noise"):
        generate_signal("square", n_samples=10, fs=1000.0)
