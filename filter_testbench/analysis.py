"""Analysis functions: frequency/phase response, impulse/step response, stability, pole-zero."""

import os
from typing import Optional

import numpy as np
import matplotlib
matplotlib.use("Agg")  # non-interactive backend; overridden below when show=True
import matplotlib.pyplot as plt
from scipy.signal import freqz

from filter_testbench.signals import generate_signal


# ---------------------------------------------------------------------------
# Computation
# ---------------------------------------------------------------------------

def compute_frequency_response(
    b: np.ndarray, a: np.ndarray, fs: float, n_points: int = 512
) -> tuple[np.ndarray, np.ndarray]:
    """Compute the magnitude frequency response.

    Returns:
        (freqs_hz, magnitude_db): frequency axis and magnitude in dB.
    """
    w, h = freqz(b, a, worN=n_points, fs=fs)
    mag_db = 20 * np.log10(np.abs(h) + 1e-12)
    return w, mag_db


def compute_phase_response(
    b: np.ndarray, a: np.ndarray, fs: float, n_points: int = 512
) -> tuple[np.ndarray, np.ndarray]:
    """Compute the phase frequency response.

    Returns:
        (freqs_hz, phase_rad): frequency axis and unwrapped phase in radians.
    """
    w, h = freqz(b, a, worN=n_points, fs=fs)
    phase = np.unwrap(np.angle(h))
    return w, phase


def compute_impulse_response(component, n_samples: int = 256) -> tuple[np.ndarray, np.ndarray]:
    """Feed an impulse through the component.

    Returns:
        (t, y): sample indices and output signal.
    """
    x = generate_signal("impulse", n_samples, fs=1.0)
    y = component.process(x)
    t = np.arange(len(y))
    return t, y


def compute_step_response(component, n_samples: int = 256) -> tuple[np.ndarray, np.ndarray]:
    """Feed a step signal through the component.

    Returns:
        (t, y): sample indices and output signal.
    """
    x = generate_signal("step", n_samples, fs=1.0)
    y = component.process(x)
    t = np.arange(len(y))
    return t, y


def check_stability(a: np.ndarray) -> bool:
    """Return True if all poles lie strictly inside the unit circle."""
    poles = np.roots(a)
    return bool(np.all(np.abs(poles) < 1.0))


def compute_pole_zero(
    b: np.ndarray, a: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Compute zeros and poles.

    Returns:
        (zeros, poles): arrays of complex values.
    """
    zeros = np.roots(b)
    poles = np.roots(a)
    return zeros, poles


# ---------------------------------------------------------------------------
# Plotting helpers
# ---------------------------------------------------------------------------

def _save_and_show(fig: plt.Figure, output_path: str, show: bool) -> None:
    """Save figure to disk and optionally display it."""
    fig.tight_layout()
    fig.savefig(output_path, dpi=100)
    if show:
        plt.show()
    plt.close(fig)
    print(f"  Plot saved: {output_path}")


def plot_frequency_response(
    freqs: np.ndarray,
    magnitude_db: np.ndarray,
    title: str,
    output_path: str,
    show: bool = False,
) -> None:
    """Plot and save the magnitude frequency response."""
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(freqs, magnitude_db)
    ax.set_xlabel("Frequency (Hz)")
    ax.set_ylabel("Magnitude (dB)")
    ax.set_title(title)
    ax.set_ylim(bottom=-100)
    ax.grid(True)
    _save_and_show(fig, output_path, show)


def plot_phase_response(
    freqs: np.ndarray,
    phase: np.ndarray,
    title: str,
    output_path: str,
    show: bool = False,
) -> None:
    """Plot and save the phase frequency response."""
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(freqs, np.degrees(phase))
    ax.set_xlabel("Frequency (Hz)")
    ax.set_ylabel("Phase (degrees)")
    ax.set_title(title)
    ax.grid(True)
    _save_and_show(fig, output_path, show)


def plot_impulse_response(
    t: np.ndarray,
    y: np.ndarray,
    title: str,
    output_path: str,
    show: bool = False,
) -> None:
    """Plot and save the impulse response."""
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.stem(t, y, markerfmt="C0o", linefmt="C0-", basefmt="k-")
    ax.set_xlabel("Sample")
    ax.set_ylabel("Amplitude")
    ax.set_title(title)
    ax.grid(True)
    _save_and_show(fig, output_path, show)


def plot_step_response(
    t: np.ndarray,
    y: np.ndarray,
    title: str,
    output_path: str,
    show: bool = False,
) -> None:
    """Plot and save the step response."""
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(t, y)
    ax.set_xlabel("Sample")
    ax.set_ylabel("Amplitude")
    ax.set_title(title)
    ax.grid(True)
    _save_and_show(fig, output_path, show)


def plot_pole_zero(
    zeros: np.ndarray,
    poles: np.ndarray,
    title: str,
    output_path: str,
    show: bool = False,
) -> None:
    """Plot and save the pole-zero diagram."""
    fig, ax = plt.subplots(figsize=(5, 5))
    unit_circle = np.exp(1j * np.linspace(0, 2 * np.pi, 300))
    ax.plot(unit_circle.real, unit_circle.imag, "k--", linewidth=0.8, label="Unit circle")
    ax.plot(zeros.real, zeros.imag, "bo", markersize=8, label="Zeros")
    ax.plot(poles.real, poles.imag, "rx", markersize=10, markeredgewidth=2, label="Poles")
    ax.axhline(0, color="k", linewidth=0.5)
    ax.axvline(0, color="k", linewidth=0.5)
    ax.set_xlabel("Real")
    ax.set_ylabel("Imaginary")
    ax.set_title(title)
    ax.legend()
    ax.set_aspect("equal")
    ax.grid(True)
    _save_and_show(fig, output_path, show)


# ---------------------------------------------------------------------------
# Orchestrator
# ---------------------------------------------------------------------------

_ALL_PLOTS = ["freq", "phase", "impulse", "step", "pz"]


def run_analysis(
    component,
    plots: list[str],
    output_dir: str,
    show: bool = False,
) -> None:
    """Run requested analyses and save plots.

    Args:
        component: Any DSPComponent instance.
        plots: List of plot names or ["all"].
        output_dir: Directory where PNG files are written.
        show: If True, display each plot interactively.
    """
    os.makedirs(output_dir, exist_ok=True)
    label = component.config.name or component.config.component_type

    if "all" in plots:
        plots = _ALL_PLOTS

    # Get transfer function once (may raise NotImplementedError for EnergyDetector)
    try:
        b, a = component.get_tf()
        has_tf = True
    except NotImplementedError:
        has_tf = False
        print("  Note: this component has no transfer function; skipping freq/phase/pz/stability.")

    # Determine sample rate for freq-domain plots
    fs = getattr(component.config, "fs", 1.0)

    for plot in plots:
        if plot == "freq":
            if not has_tf:
                continue
            freqs, mag = compute_frequency_response(b, a, fs)
            plot_frequency_response(
                freqs, mag,
                title=f"{label} — Frequency Response",
                output_path=os.path.join(output_dir, f"{label}_freq.png"),
                show=show,
            )

        elif plot == "phase":
            if not has_tf:
                continue
            freqs, phase = compute_phase_response(b, a, fs)
            plot_phase_response(
                freqs, phase,
                title=f"{label} — Phase Response",
                output_path=os.path.join(output_dir, f"{label}_phase.png"),
                show=show,
            )

        elif plot == "impulse":
            t, y = compute_impulse_response(component)
            plot_impulse_response(
                t, y,
                title=f"{label} — Impulse Response",
                output_path=os.path.join(output_dir, f"{label}_impulse.png"),
                show=show,
            )

        elif plot == "step":
            t, y = compute_step_response(component)
            plot_step_response(
                t, y,
                title=f"{label} — Step Response",
                output_path=os.path.join(output_dir, f"{label}_step.png"),
                show=show,
            )

        elif plot == "pz":
            if not has_tf:
                continue
            zeros, poles = compute_pole_zero(b, a)
            plot_pole_zero(
                zeros, poles,
                title=f"{label} — Pole-Zero",
                output_path=os.path.join(output_dir, f"{label}_pz.png"),
                show=show,
            )

        else:
            print(f"  Warning: unknown plot type '{plot}', skipping.")

    # Print stability result for components with a transfer function
    if has_tf and len(a) > 1:
        stable = check_stability(a)
        status = "STABLE" if stable else "UNSTABLE (poles outside unit circle)"
        print(f"  Stability: {status}")
