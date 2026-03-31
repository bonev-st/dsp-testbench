"""Test signal generators."""

import numpy as np


def generate_signal(
    kind: str,
    n_samples: int,
    fs: float,
    amplitude: float = 1.0,
    freq: float = 100.0,
) -> np.ndarray:
    """Generate a test signal.

    Args:
        kind: One of "impulse", "step", "sine", "noise".
        n_samples: Number of samples to generate.
        fs: Sample rate in Hz (used for sine time axis).
        amplitude: Peak amplitude.
        freq: Sine frequency in Hz (ignored for other kinds).

    Returns:
        1-D float64 ndarray of length n_samples.
    """
    if kind == "impulse":
        x = np.zeros(n_samples)
        x[0] = amplitude
        return x

    if kind == "step":
        x = np.zeros(n_samples)
        x[n_samples // 4 :] = amplitude
        return x

    if kind == "sine":
        t = np.arange(n_samples) / fs
        return amplitude * np.sin(2 * np.pi * freq * t)

    if kind == "noise":
        rng = np.random.default_rng(seed=0)
        return amplitude * rng.standard_normal(n_samples)

    raise ValueError(f"Unknown signal kind: '{kind}'. Use impulse, step, sine, or noise.")
