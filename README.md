# Filter Testbench

A modular Python CLI tool for digital filter design, analysis, and testing.

## Installation

```bash
pip install -r requirements.txt
pip install -e .
```

After installation the `ftb` command is available.

To run without installing:

```bash
python3 -m filter_testbench.main <subcommand>
```

## Subcommands

### `wizard` — Interactive guided design

```bash
ftb wizard
```

Walks through component selection and parameter entry step by step, then
optionally saves the result to a JSON file.

---

### `design-filter` — Design a component from the CLI

```bash
# FIR lowpass at 100 Hz, 1 kHz sample rate, 51 taps
ftb design-filter --type fir --subtype lowpass --fs 1000 --cutoff 100 --order 51 --save my_fir.json

# IIR Butterworth highpass, order 4
ftb design-filter --type iir_butterworth --subtype highpass --fs 8000 --cutoff 200 --order 4 --save my_iir.json

# Moving average, 32 samples
ftb design-filter --type moving_average --window-size 32 --name ma32

# DC remover
ftb design-filter --type dc_remover --R 0.99 --name dc_block

# Energy detector
ftb design-filter --type energy_detector --window-size 64 --threshold 0.1
```

---

### `analyze` — Plot frequency/phase/impulse/step/pole-zero responses

```bash
# Default: frequency + phase plots
ftb analyze --component examples/fir_lowpass.json --no-show

# All plots, save to a specific directory
ftb analyze --component examples/iir_butterworth.json --plots all --output /tmp/plots --no-show

# Specific plots
ftb analyze --component examples/fir_lowpass.json --plots freq impulse pz --no-show
```

Available plot types: `freq`, `phase`, `impulse`, `step`, `pz`, `all`.

Stability is printed to the console for IIR components.

---

### `run-test` — Run a testbench against a test signal

```bash
# Sine wave test on FIR lowpass
ftb run-test --component examples/fir_lowpass.json --signal sine --freq 50 --no-show

# White noise test
ftb run-test --component examples/iir_butterworth.json --signal noise --duration 2 --no-show

# Impulse response via testbench
ftb run-test --component examples/moving_average.json --signal impulse --output /tmp/plots --no-show

# Step test on DC remover
ftb run-test --component examples/dc_remover.json --signal step --no-show

# Energy detector on noise
ftb run-test --component examples/energy_detector.json --signal noise --fs 1000 --no-show
```

Available signal types: `impulse`, `step`, `sine`, `noise`.

Metrics printed to console:

```
Testbench: lp100 | signal=sine
  Metric                       Value
  ---------------------------------
  Input RMS               0.707107
  Output RMS              0.583241
  Peak Output             0.821433
  RMS Gain (dB)              -1.67
  Plot saved: ./lp100_sine_test.png
```

---

### `export-json` — Export a component config to JSON

```bash
ftb export-json --type fir --subtype lowpass --fs 1000 --cutoff 100 --order 51 --output exported_fir.json
```

---

## Theory of Operation

Each DSP module in this testbench maps to a well-defined mathematical model.
The sections below explain the underlying signal processing theory, design
choices, and practical trade-offs for every component.

---

### FIR Filter (windowed-sinc)

A Finite Impulse Response (FIR) filter computes output as a weighted sum of the
current and past input samples — a discrete-time convolution:

```
y[n] = Σ_{k=0}^{N-1}  h[k] · x[n-k]
```

where `h[k]` are the `N` filter **taps** (coefficients) and `N` is the filter
order.  The z-domain transfer function has only zeros (no poles), so the filter
is **unconditionally stable**.

**Windowed-sinc design** (`firwin`)

The ideal lowpass impulse response is an infinite sinc function:

```
h_ideal[n] = (2·fc/fs) · sinc(2·fc·(n - (N-1)/2) / fs)
```

Truncating it to `N` samples and multiplying by a **window function** w[n]
controls the trade-off between transition-band width and stop-band attenuation:

| Window   | Main-lobe width | Side-lobe attenuation |
|----------|-----------------|----------------------|
| Rectangular | narrowest    | ~13 dB (poor)        |
| Hann     | moderate        | ~44 dB               |
| Hamming  | moderate        | ~53 dB (default)     |
| Blackman | widest          | ~74 dB               |

A **highpass** filter is obtained by spectral inversion: the lowpass prototype
taps `h_lp` are negated and the centre tap is incremented by 1, effectively
subtracting the lowpass response from a pure delay (an all-pass).  This
requires an **odd** tap count so that the delay is an integer sample; the
implementation silently increments even orders by one.

**Linear phase** — FIR filters designed this way have a symmetric `h[k]`,
which gives exactly linear phase (constant group delay = (N−1)/2 samples).
This is critical for applications where waveform shape matters (e.g. ECG,
audio).

**Key parameter:** `order` (number of taps `N`).  A larger `N` gives a
sharper transition band at the cost of more multiply-accumulate (MAC)
operations per sample and greater latency.  A practical rule of thumb for the
Kaiser formula is `N ≈ (A − 8) / (2.285 · Δω)` where `A` is the desired
stop-band attenuation in dB and `Δω = 2π·(f_stop − f_pass)/fs`.

---

### IIR Butterworth Filter (lowpass / highpass)

An Infinite Impulse Response (IIR) filter introduces feedback — the output
depends on both past inputs and past outputs:

```
y[n] = (1/a[0]) · ( Σ b[k]·x[n-k]  −  Σ a[k]·y[n-k] )
```

The z-domain transfer function is a ratio of polynomials:

```
H(z) = B(z)/A(z) = (b[0] + b[1]z⁻¹ + … + b[M]z⁻ᴹ)
                  / (1   + a[1]z⁻¹ + … + a[N]z⁻ᴺ)
```

**Butterworth approximation** maximises flatness in the passband.  The
magnitude response satisfies:

```
|H(jΩ)|² = 1 / (1 + (Ω/Ωc)^{2N})
```

giving −3 dB exactly at the cutoff and a roll-off of −20·N dB/decade beyond
it.  There is no ripple in either band.

**Bilinear transform** maps the continuous-time Butterworth prototype poles
from the s-plane to the z-plane while preserving the −3 dB point (with
frequency pre-warping applied internally by `scipy.signal.butter`).

**Direct-form I implementation** is used via `scipy.signal.lfilter`.  For
orders above ~6 the direct-form polynomial coefficients become numerically
ill-conditioned; the IIR Bandpass component uses SOS form instead (see below).

**Highpass variant** — a lowpass-to-highpass frequency transformation is
applied during the analog prototype stage, effectively replacing `s → Ωc/s`
before the bilinear transform.

**Key parameter:** `order`.  Each order adds one pole and rolls off the
stop-band by an extra −20 dB/decade.  Doubling the order roughly doubles
CPU cost.  The group delay is non-linear (increases near the cutoff), which
can distort transients.

---

### IIR Butterworth Bandpass (Second-Order Sections)

A bandpass filter passes frequencies between `lowcut` and `highcut` and
attenuates everything outside that band.  The design follows two steps:

1. **Lowpass prototype → bandpass** via the LP-to-BP frequency transformation
   `s → Q·(s/ω₀ + ω₀/s)`, where `ω₀ = sqrt(ωl·ωh)` is the geometric centre
   frequency and `Q = ω₀/(ωh − ωl)` is the quality factor.  This doubles the
   filter order: an order-`N` Butterworth lowpass becomes an order-`2N`
   bandpass.

2. **Second-Order Sections (SOS)** — the high-order transfer function is
   factored into a cascade of biquad (2nd-order) stages:

   ```
   H(z) = Π_k  (b0_k + b1_k·z⁻¹ + b2_k·z⁻²)
               / (1   + a1_k·z⁻¹ + a2_k·z⁻²)
   ```

   Each stage has at most two poles.  This decomposition is far more
   numerically stable than working with the full polynomial for orders above ~6
   because each biquad operates near its own pole pair rather than having to
   represent all poles with a single high-degree polynomial.

**`sosfilt`** processes the stages sequentially, piping the output of one
biquad into the input of the next.  On ARM Cortex-M targets each biquad maps
directly onto `arm_biquad_cascade_df1_f32` (see Embedded Examples).

**`get_tf()`** converts back to a single polynomial via `sos2tf` for analysis
purposes (frequency response, stability plots), but filtering always uses SOS.

---

### DC Remover (first-order IIR highpass)

DC offset (a constant bias on the signal) sits at 0 Hz.  Removing it is
equivalent to a very narrow highpass filter with the null exactly at DC.

The transfer function is:

```
H(z) = (1 − z⁻¹) / (1 − R·z⁻¹)
```

- The **numerator** `(1 − z⁻¹)` places a **zero at z = 1** (DC, ω = 0),
  giving exactly zero gain at 0 Hz regardless of `R`.
- The **denominator** `(1 − R·z⁻¹)` places a **pole at z = R**, just inside
  the unit circle.  The closer `R` is to 1, the narrower and sharper the notch
  around DC, meaning lower frequencies are also passed.

The pole radius is derived from the desired −3 dB highpass cutoff `fc`:

```
R = exp(−2π·fc / fs)
```

In the time domain this is the classic leaky-integrator subtraction:

```
y[n] = x[n] − x[n−1] + R·y[n−1]
```

The `x[n] − x[n−1]` term is a first-difference (removes DC), and the
`R·y[n−1]` term is a one-pole smoother that bleeds energy back in to restore
the AC response.  Together they give a sharp notch at DC with minimal
distortion above `fc`.

**Stability:** the single pole lies at `z = R < 1`, always inside the unit
circle, so the filter is unconditionally stable for any `fc > 0`.

**Typical values:** `R = 0.99` corresponds to `fc ≈ fs/(200π) ≈ 1.6 Hz` at
`fs = 1 kHz`.  The default `fc = 10 Hz` gives `R ≈ 0.9391` at 1 kHz.

---

### Moving Average (FIR box filter)

The moving average computes the arithmetic mean of the last `N` input samples:

```
y[n] = (1/N) · Σ_{k=0}^{N-1} x[n-k]
```

This is a length-`N` FIR filter with all taps equal to `1/N` — a rectangular
(box) window.  Its frequency response has a closed-form expression:

```
|H(e^{jω})| = |sin(Nω/2)| / (N · |sin(ω/2)|)
```

This is a **sinc-shaped** magnitude response in frequency.  The first null
occurs at `f = fs/N`, which is the effective cutoff.  The stop-band is not
flat — it contains side-lobes at `−13 dB` relative to the passband (the
rectangular window's characteristic attenuation).

**Why use it despite poor frequency selectivity?**

- Zero multiply cost on integer hardware (reduce to a sum + subtract of oldest
  sample using a circular buffer).
- Minimum group delay for a given smoothing window.
- Natural interpretation: the output is a time-domain average, directly
  meaningful for slowly varying physical quantities (temperature, pressure,
  slow envelope).
- With a power-of-two `N`, the division becomes a bit-shift.

**Cascading** two moving averages of length `N` gives a triangular impulse
response with better side-lobe suppression (~26 dB).  Three cascades approach
a Gaussian.

---

### Energy Detector (non-overlapping RMS)

The energy detector measures the short-time signal power level — not a filter
in the frequency-selective sense, but a **feature extractor** that converts a
waveform into a scalar energy envelope.

**Algorithm:**

1. Divide the input signal `x[n]` into non-overlapping **frames** of length
   `window_size` W.
2. For each frame `m`, compute the Root Mean Square (RMS):

   ```
   E[m] = sqrt( (1/W) · Σ_{k=0}^{W-1} x[m·W + k]² )
   ```

3. Return the array `E[0], E[1], …` whose length is `floor(len(x) / W)`.

The output is therefore **downsampled** by a factor of `W` relative to the
input — this is a critical behavioural difference from every other component
in the testbench (see the CLAUDE.md note on separate time axes).

**Energy vs. power vs. amplitude**

- `E[m]` is the RMS amplitude of the frame, proportional to `sqrt(power)`.
- Squaring `E[m]` gives mean power (`E²[m]`).
- The `threshold` config field is compared against `E[m]` (RMS, not power).

**Window size trade-off**

| Small W | Large W |
|---------|---------|
| Fine time resolution | Coarse time resolution |
| Higher output sample rate | Lower output sample rate |
| More noise in the energy estimate | Smoother, lower-variance estimate |

A good rule of thumb is `W ≥ 2·fs/f_min` where `f_min` is the lowest signal
frequency of interest, so that each window contains at least one full cycle.

**No transfer function** — because the squaring operation is non-linear,
`H(z) = B(z)/A(z)` does not exist for this block.  `get_tf()` raises
`NotImplementedError` and the analysis module skips frequency-domain plots.

---

## Supported Components

| Name | `--type` key | Key parameters |
|---|---|---|
| FIR filter | `fir` | `--subtype`, `--fs`, `--cutoff`, `--order`, `--window` |
| IIR Butterworth | `iir_butterworth` | `--subtype`, `--fs`, `--cutoff`, `--order` |
| DC remover | `dc_remover` | `--R` |
| Moving average | `moving_average` | `--window-size` |
| Energy detector | `energy_detector` | `--window-size`, `--threshold` |

## JSON Config Format

Component configs are stored as plain JSON. The `component_type` field is
required for reconstruction. All other fields match the component's parameters.

```json
{
  "component_type": "fir",
  "name": "lp100",
  "filter_type": "lowpass",
  "fs": 1000.0,
  "cutoff": 100.0,
  "order": 51,
  "window": "hamming"
}
```

See the `examples/` directory for ready-to-use configs.

## Adding a New Component

1. Create `filter_testbench/components/my_component.py` with a config dataclass
   and a class inheriting `DSPComponent`.
2. Add one entry to `REGISTRY` in `filter_testbench/registry.py`.
3. Add the relevant CLI args to `main.py` and handle them in `_filter_kwargs_from_args`.

## Running Tests

The test suite covers all components, the registry, signal generation, analysis, testbench, JSON export, and CLI subcommands.

```bash
# Install pytest if not already present
pip install pytest

# Run the full test suite
python3 -m pytest tests/ -v
```

### Test files

| File | What it covers |
|---|---|
| `tests/test_components.py` | FIRFilter, IIRFilter, DCRemover, MovingAverage, EnergyDetector |
| `tests/test_registry.py` | `build_component()`, `load_from_dict()` |
| `tests/test_signals.py` | `generate_signal()` — all four signal kinds |
| `tests/test_analysis.py` | Frequency/phase/impulse/step responses, stability, pole-zero, `run_analysis()` |
| `tests/test_testbench.py` | `compute_metrics()`, `run_test()` |
| `tests/test_export.py` | JSON save/load round-trips for all component types |
| `tests/test_cli.py` | CLI subcommands via subprocess |

### Run a single test file

```bash
python3 -m pytest tests/test_components.py -v
```

### Run tests for a specific component

```bash
python3 -m pytest tests/test_components.py -v -k "fir"
python3 -m pytest tests/test_components.py -v -k "energy_detector"
```

## Dependencies

- numpy
- scipy
- matplotlib

---

## Embedded Examples (ARM Cortex-M3 / M4 / M33)

Ready-to-use C and C++ implementations for all filter types, backed by
**CMSIS-DSP** (`arm_math.h`).  Files live in `examples/embedded/`.

### Directory layout

```
examples/embedded/
├── c/
│   ├── fir_lowpass.h / .c          FIR lowpass (51-tap Hamming, 100 Hz / 1 kHz)
│   ├── iir_butterworth.h / .c      IIR Butterworth LP + HP (order 4, SOS/biquad)
│   ├── iir_bandpass_sos.h / .c     IIR Butterworth BP 20-300 Hz / 2 kHz (3 SOS stages)
│   ├── dc_remover.h / .c           DC remover (1st-order IIR, fc=10 Hz / 1 kHz)
│   ├── energy_detector.h / .c      RMS energy detector (window=64, arm_rms_f32)
│   ├── moving_average.h / .c       Moving average N=16 (FIR box, arm_fir_f32)
│   └── coeff_gen.py                Python script to regenerate all coefficients
└── cpp/
    ├── FirFilter.hpp / .cpp        Template FIR + FirLowpass100Hz specialisation
    ├── IirBiquad.hpp / .cpp        Template biquad DF1 + LP/HP/BP specialisations
    ├── DcRemover.hpp / .cpp        DcRemover10Hz (inherits IirBiquad<1>)
    ├── EnergyDetector.hpp          Header-only template, EnergyDetector64 alias
    └── MovingAverage.hpp           Header-only template, MovingAverage16 alias
```

### Prerequisites

Add CMSIS-DSP to your project.  The simplest way is via your IDE's package
manager (STM32CubeIDE, MCUXpresso, SEGGER Embedded Studio) or manually:

```
# Clone CMSIS-DSP (or use the copy bundled with your MCU vendor SDK)
git clone --depth 1 https://github.com/ARM-software/CMSIS-DSP.git
```

Include path required: `CMSIS-DSP/Include` (provides `arm_math.h`).

Link with the pre-built static library for your core:
- Cortex-M3 (no FPU): `libarm_cortexM3l_math.a`
- Cortex-M4 (FPU):    `libarm_cortexM4lf_math.a`
- Cortex-M33 (FPU):   `libarm_cortexM33l_math.a`

Or build CMSIS-DSP from source; the CMake build is documented in the repo.

### CMSIS-DSP key facts

#### FIR filter (`arm_fir_f32`)

Coefficients must be stored in **time-reversed order**: `{h[N-1], ..., h[0]}`.
State buffer size = `numTaps + blockSize - 1`.

```c
arm_fir_init_f32(&S, numTaps, pCoeffs, pState, blockSize);
arm_fir_f32(&S, pSrc, pDst, blockSize);
```

#### IIR biquad cascade DF1 (`arm_biquad_cascade_df1_f32`)

Coefficients per stage (5 values): `{b0, b1, b2, a1_cmsis, a2_cmsis}`.

**Sign convention (critical):** CMSIS _adds_ the feedback, while scipy/MATLAB
_subtract_ it.  You must negate `a1` and `a2`:

```
a1_cmsis = -a1_scipy
a2_cmsis = -a2_scipy
```

State buffer = 4 values per stage: `{x[n-1], x[n-2], y[n-1], y[n-2]}`.

```c
arm_biquad_cascade_df1_init_f32(&S, numStages, pCoeffs, pState);
arm_biquad_cascade_df1_f32(&S, pSrc, pDst, blockSize);
```

#### RMS / energy (`arm_rms_f32`, `arm_power_f32`)

```c
arm_rms_f32(pSrc, blockSize, &rmsResult);    // RMS = sqrt(sum(x²)/N)
arm_power_f32(pSrc, blockSize, &powResult);  // Power = sum(x²)
```

### Quick-start C example

```c
#include "iir_bandpass_sos.h"
#include "energy_detector.h"

static iir_bp_t    g_bp;
static float32_t   g_buf_bp[IIR_BP_BLOCK_SIZE];
static float32_t   g_rms_full, g_rms_bp;

void app_init(void)
{
    iir_bp_init(&g_bp);
}

void app_process(const float32_t *adc_buf)
{
    iir_bp_process(&g_bp, adc_buf, g_buf_bp, IIR_BP_BLOCK_SIZE);

    energy_det_rms(adc_buf,   &g_rms_full);
    energy_det_rms(g_buf_bp,  &g_rms_bp);

    float32_t ratio = g_rms_bp / (g_rms_full + 1e-9f);

    if (g_rms_bp > ENERGY_DET_THRESHOLD && ratio > 0.85f) {
        /* thunder candidate — add persistence counter here */
    }
}
```

### Quick-start C++ example

```cpp
#include "IirBiquad.hpp"
#include "EnergyDetector.hpp"
#include "DcRemover.hpp"

static DcRemover10Hz      g_dc;
static IirBandpass20_300  g_bp;
static EnergyDetector64   g_ed;

void app_init() {
    /* constructors call arm_xxx_init automatically */
}

void app_process(const float32_t *adc_buf, float32_t *out_buf) {
    float32_t buf_dc[64];
    float32_t buf_bp[64];

    g_dc.process(adc_buf, buf_dc, 64);   // remove DC offset first
    g_bp.process(buf_dc,  buf_bp, 64);   // bandpass 20-300 Hz

    float32_t rms_full = g_ed.rms(buf_dc);
    float32_t rms_bp   = g_ed.rms(buf_bp);
    float32_t ratio    = rms_bp / (rms_full + 1e-9f);

    if (rms_bp > 0.1f && ratio > 0.85f) {
        /* thunder candidate */
    }
}
```

### Regenerating coefficients

Run `examples/embedded/c/coeff_gen.py` to recompute all coefficient arrays for
different sample rates, cutoff frequencies, or filter orders:

```bash
python3 examples/embedded/c/coeff_gen.py
```

The script prints CMSIS-ready C arrays (already sign-corrected) that can be
pasted directly into the `.c` / `.cpp` files.

### Filter selection guide

| Requirement | Use |
|---|---|
| Gentle smoothing, low CPU | `moving_average` (box FIR) |
| Sharp lowpass, linear phase | `fir_lowpass` (windowed sinc) |
| Low-latency lowpass / highpass | `iir_butterworth` (SOS biquad) |
| Bandpass (e.g. thunder 20-300 Hz) | `iir_bandpass_sos` (SOS biquad) |
| Remove ADC DC offset | `dc_remover` (1st-order biquad) |
| Signal presence / level detection | `energy_detector` (arm_rms_f32) |

### Cortex-M variant notes

| Core | FPU | Recommended IIR form | Notes |
|---|---|---|---|
| Cortex-M3 | none | DF1 (float32 in SW) | Use integer or Q15/Q31 for performance |
| Cortex-M4 | yes (single) | DF1 or DF2T | DF2T halves state memory; use with float32 only |
| Cortex-M33 | yes (single) | DF1 or DF2T | Same as M4; TrustZone does not affect DSP |
