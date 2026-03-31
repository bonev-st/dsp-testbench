#!/usr/bin/env python3
"""
coeff_gen.py — Coefficient generator for ARM Cortex-M CMSIS-DSP filters
========================================================================

Regenerates all filter coefficients used by the C examples in this directory.
Outputs CMSIS-ready C arrays that can be pasted directly into the .c files.

Usage
-----
    python3 coeff_gen.py

Requirements
------------
    pip install numpy scipy

CMSIS sign convention reminder
-------------------------------
Standard difference equation (scipy / MATLAB):
    y[n] = b0*x[n] + b1*x[n-1] + b2*x[n-2] - a1*y[n-1] - a2*y[n-2]

CMSIS arm_biquad_cascade_df1_f32 ADDS the feedback:
    y[n] = b0*x[n] + b1*x[n-1] + b2*x[n-2] + a1_cmsis*y[n-1] + a2_cmsis*y[n-2]

Therefore: a1_cmsis = -a1_scipy,  a2_cmsis = -a2_scipy.

FIR coefficient order for arm_fir_f32
---------------------------------------
CMSIS expects coefficients in TIME-REVERSED order:
    coeffs[0] = h[N-1],  coeffs[1] = h[N-2],  ...,  coeffs[N-1] = h[0]
"""

import numpy as np
from scipy import signal


# ── helpers ─────────────────────────────────────────────────────────────────

def sos_to_cmsis(sos: np.ndarray) -> list[float]:
    """Convert scipy SOS array to a flat CMSIS DF1 coefficient list.

    Per stage: {b0, b1, b2, a1_cmsis, a2_cmsis}
    where a_cmsis values have their sign negated relative to scipy.
    """
    cmsis = []
    for sec in sos:
        b0, b1, b2, a0, a1, a2 = sec
        if not np.isclose(a0, 1.0):
            b0 /= a0; b1 /= a0; b2 /= a0
            a1 /= a0; a2 /= a0
        cmsis.extend([b0, b1, b2, -a1, -a2])
    return cmsis


def print_sos_header(title: str, params: str) -> None:
    bar = "=" * 70
    print(f"\n{bar}")
    print(f"  {title}")
    print(f"  {params}")
    print(f"{bar}")


def print_cmsis_array(name: str, coeffs: list[float], n_stages: int) -> None:
    print(f"\nstatic const float32_t {name}[{n_stages} * 5U] = {{")
    for i in range(n_stages):
        stage = coeffs[i*5:(i+1)*5]
        vals = ", ".join(f"{v:+.10f}f" for v in stage)
        suffix = "," if i < n_stages - 1 else ""
        print(f"    /* Stage {i+1} */  {vals}{suffix}")
    print("};")


def print_fir_array(name: str, coeffs: np.ndarray) -> None:
    n = len(coeffs)
    print(f"\nstatic const float32_t {name}[{n}U] = {{")
    for i, v in enumerate(coeffs):
        suffix = "," if i < n - 1 else ""
        print(f"    {v:+.10f}f{suffix}")
    print("};")


def freq_response_table(sos: np.ndarray, fs: float, freqs) -> None:
    w, h = signal.sosfreqz(sos, worN=8192, fs=fs)
    mag_db = 20 * np.log10(np.maximum(np.abs(h), 1e-12))
    print("\n  Frequency response check:")
    print(f"  {'Freq (Hz)':>12}  {'Gain (dB)':>10}")
    print(f"  {'-'*25}")
    for f in freqs:
        idx = np.argmin(np.abs(w - f))
        print(f"  {w[idx]:>12.1f}  {mag_db[idx]:>10.2f}")


# ── FIR lowpass ──────────────────────────────────────────────────────────────

def gen_fir_lowpass(fs: float = 1000.0, fc: float = 100.0, n_taps: int = 51,
                    window: str = "hamming") -> None:
    print_sos_header(
        "FIR Lowpass (windowed-sinc)",
        f"fs={fs:.0f} Hz  fc={fc:.0f} Hz  taps={n_taps}  window={window}"
    )
    h = signal.firwin(n_taps, fc / (fs / 2.0), window=window)
    h_cmsis = h[::-1]   # time-reversed for CMSIS

    print_fir_array("fir_lp_coeffs", h_cmsis)

    # Quick response table
    w, H = signal.freqz(h, worN=4096, fs=fs)
    mag_db = 20 * np.log10(np.maximum(np.abs(H), 1e-12))
    print("\n  Frequency response check:")
    for f in [fc*0.1, fc*0.5, fc, fc*1.5, fc*2]:
        idx = np.argmin(np.abs(w - f))
        print(f"  {w[idx]:>8.1f} Hz : {mag_db[idx]:>7.2f} dB")


# ── IIR Butterworth lowpass ──────────────────────────────────────────────────

def gen_iir_lp(fs: float = 1000.0, fc: float = 100.0, order: int = 4) -> None:
    print_sos_header(
        "IIR Butterworth Lowpass",
        f"fs={fs:.0f} Hz  fc={fc:.0f} Hz  order={order}"
    )
    sos = signal.butter(order, fc / (fs / 2.0), btype="lowpass", output="sos")
    n_stages = sos.shape[0]
    cmsis = sos_to_cmsis(sos)
    print_cmsis_array("iir_lp_coeffs", cmsis, n_stages)
    freq_response_table(sos, fs, [fc * 0.1, fc * 0.5, fc, fc * 2, fc * 5])


# ── IIR Butterworth highpass ─────────────────────────────────────────────────

def gen_iir_hp(fs: float = 8000.0, fc: float = 200.0, order: int = 4) -> None:
    print_sos_header(
        "IIR Butterworth Highpass",
        f"fs={fs:.0f} Hz  fc={fc:.0f} Hz  order={order}"
    )
    sos = signal.butter(order, fc / (fs / 2.0), btype="highpass", output="sos")
    n_stages = sos.shape[0]
    cmsis = sos_to_cmsis(sos)
    print_cmsis_array("iir_hp_coeffs", cmsis, n_stages)
    freq_response_table(sos, fs, [fc * 0.1, fc * 0.5, fc, fc * 2, fc * 5])


# ── IIR Butterworth bandpass (SOS) ───────────────────────────────────────────

def gen_iir_bp(fs: float = 2000.0, f_low: float = 20.0,
               f_high: float = 300.0, proto_order: int = 3) -> None:
    """
    Note: butter(N=proto_order, ..., btype='bandpass') produces a total filter
    of order 2*proto_order.  For proto_order=3, total order = 6, = 3 SOS stages.
    """
    print_sos_header(
        "IIR Butterworth Bandpass (SOS)",
        f"fs={fs:.0f} Hz  f_low={f_low:.0f} Hz  f_high={f_high:.0f} Hz  "
        f"proto_order={proto_order} (total order={2*proto_order})"
    )
    sos = signal.butter(proto_order, [f_low, f_high], btype="bandpass",
                        fs=fs, output="sos")
    n_stages = sos.shape[0]
    cmsis = sos_to_cmsis(sos)
    print_cmsis_array("iir_bp_coeffs", cmsis, n_stages)
    freq_response_table(sos, fs,
                        [f_low * 0.1, f_low, (f_low * f_high) ** 0.5, f_high,
                         f_high * 2, f_high * 5])


# ── DC remover ───────────────────────────────────────────────────────────────

def gen_dc_remover(fs: float = 1000.0, fc: float = 10.0) -> None:
    print_sos_header(
        "DC Remover (first-order IIR highpass)",
        f"fs={fs:.0f} Hz  fc={fc:.0f} Hz"
    )
    R = np.exp(-2.0 * np.pi * fc / fs)
    print(f"\n  R = exp(-2*pi*{fc}/{fs}) = {R:.10f}")
    print(f"\n  Difference equation: y[n] = x[n] - x[n-1] + {R:.10f}*y[n-1]")
    print(f"\n  As biquad (1 stage):")
    print(f"    scipy:  b=[1, -1, 0],  a=[1, {-R:.10f}, 0]")
    print(f"    CMSIS:  {{b0=1, b1=-1, b2=0, a1_cmsis={R:.10f}, a2_cmsis=0}}")
    print(f"\nstatic const float32_t dc_rem_coeffs[1U * 5U] = {{")
    print(f"    /* b0,    b1,     b2,    a1_cmsis (=+R),   a2_cmsis */")
    print(f"    +1.0f,  -1.0f,  +0.0f,  +{R:.10f}f,  +0.0f")
    print(f"}};")


# ── Moving average ───────────────────────────────────────────────────────────

def gen_moving_average(n: int = 16) -> None:
    print_sos_header(
        "Moving Average (FIR box filter)",
        f"N={n} taps  all coefficients = 1/{n} = {1.0/n:.10f}"
    )
    coeff = 1.0 / n
    print(f"\nstatic const float32_t ma_coeffs[{n}U] = {{")
    row = [f"{coeff:.10f}f"] * n
    for i in range(0, n, 4):
        chunk = row[i:i+4]
        suffix = "," if i + 4 < n else ""
        print(f"    {', '.join(chunk)}{suffix}")
    print("};")
    print(f"\n  Frequency nulls (fs/N multiples): ", end="")
    # Assume fs=1000 as default
    fs_example = 1000.0
    nulls = [fs_example / n * k for k in range(1, 4)]
    print(", ".join(f"{f:.1f} Hz" for f in nulls))


# ── main ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 70)
    print("  CMSIS-DSP Coefficient Generator")
    print("  Targets: ARM Cortex-M3 / M4 / M33")
    print("=" * 70)

    gen_fir_lowpass(fs=1000.0, fc=100.0, n_taps=51, window="hamming")
    gen_iir_lp(fs=1000.0, fc=100.0, order=4)
    gen_iir_hp(fs=8000.0, fc=200.0, order=4)
    gen_iir_bp(fs=2000.0, f_low=20.0, f_high=300.0, proto_order=3)
    gen_dc_remover(fs=1000.0, fc=10.0)
    gen_moving_average(n=16)

    print("\n" + "=" * 70)
    print("  Done. Paste the arrays into the corresponding .c files.")
    print("=" * 70)
