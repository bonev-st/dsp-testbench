"""Testbench orchestration — run a component against a test signal."""

import os

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from filter_testbench.signals import generate_signal


def compute_metrics(x_in: np.ndarray, x_out: np.ndarray) -> dict:
    """Compute simple time-domain metrics.

    Args:
        x_in: Input signal.
        x_out: Output signal (may be shorter for EnergyDetector).

    Returns:
        Dict with input_rms, output_rms, peak_output, rms_gain_db.
    """
    input_rms = float(np.sqrt(np.mean(x_in**2)))
    output_rms = float(np.sqrt(np.mean(x_out**2)))
    peak_output = float(np.max(np.abs(x_out)))
    if input_rms > 0:
        rms_gain_db = float(20 * np.log10(output_rms / input_rms + 1e-12))
    else:
        rms_gain_db = float("-inf")
    return {
        "input_rms": input_rms,
        "output_rms": output_rms,
        "peak_output": peak_output,
        "rms_gain_db": rms_gain_db,
    }


def print_metrics(metrics: dict) -> None:
    """Print metrics in a simple table to stdout."""
    print(f"  {'Metric':<20} {'Value':>12}")
    print(f"  {'-'*33}")
    print(f"  {'Input RMS':<20} {metrics['input_rms']:>12.6f}")
    print(f"  {'Output RMS':<20} {metrics['output_rms']:>12.6f}")
    print(f"  {'Peak Output':<20} {metrics['peak_output']:>12.6f}")
    print(f"  {'RMS Gain (dB)':<20} {metrics['rms_gain_db']:>12.2f}")


def run_test(
    component,
    signal_kind: str,
    duration: float,
    fs: float,
    amplitude: float,
    freq: float,
    output_dir: str,
    show: bool = False,
) -> None:
    """Run a component against a generated test signal.

    Saves a PNG with input and output plots; prints metrics to stdout.

    Args:
        component: Any DSPComponent instance.
        signal_kind: "impulse", "step", "sine", or "noise".
        duration: Signal duration in seconds.
        fs: Sample rate in Hz.
        amplitude: Signal amplitude.
        freq: Sine frequency in Hz (ignored for other kinds).
        output_dir: Directory for the output PNG.
        show: If True, display the plot interactively.
    """
    os.makedirs(output_dir, exist_ok=True)
    label = component.config.name or component.config.component_type

    n_samples = int(duration * fs)
    x = generate_signal(signal_kind, n_samples, fs=fs, amplitude=amplitude, freq=freq)
    y = component.process(x)

    metrics = compute_metrics(x, y)
    print(f"\nTestbench: {label} | signal={signal_kind}")
    print_metrics(metrics)

    # Build time axes — y may be shorter (e.g. EnergyDetector)
    t_in = np.arange(len(x)) / fs
    if len(y) == len(x):
        t_out = t_in
    else:
        # EnergyDetector: each output sample represents window_size input samples
        w = len(x) // len(y)
        t_out = (np.arange(len(y)) + 0.5) * w / fs

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 6), sharex=False)
    ax1.plot(t_in, x)
    ax1.set_title(f"Input — {signal_kind}")
    ax1.set_xlabel("Time (s)")
    ax1.set_ylabel("Amplitude")
    ax1.grid(True)

    ax2.plot(t_out, y)
    ax2.set_title(f"Output — {label}")
    ax2.set_xlabel("Time (s)")
    ax2.set_ylabel("Amplitude")
    ax2.grid(True)

    fig.suptitle(f"Testbench: {label} | {signal_kind} signal", fontsize=12)
    fig.tight_layout()

    filename = f"{label}_{signal_kind}_test.png"
    output_path = os.path.join(output_dir, filename)
    fig.savefig(output_path, dpi=100)
    if show:
        plt.show()
    plt.close(fig)
    print(f"  Plot saved: {output_path}")
