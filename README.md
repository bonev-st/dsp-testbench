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
