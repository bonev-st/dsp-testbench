# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Setup & Commands

```bash
# One-time bootstrap (no system pip available)
curl -sS https://bootstrap.pypa.io/get-pip.py | python3 - --user --break-system-packages

# Install deps and package
pip install --user --break-system-packages -r requirements.txt
pip install --user --break-system-packages -e .

# Make ftb available on PATH
export PATH="$HOME/.local/bin:$PATH"
```

### CLI usage

```bash
ftb --help
ftb design-filter --type fir --subtype lowpass --fs 1000 --cutoff 100 --save my.json
ftb analyze --component my.json --plots all --no-show
ftb run-test --component my.json --signal sine --freq 50 --no-show
ftb export-json --type iir_butterworth --subtype highpass --fs 8000 --cutoff 200 --order 4 --output out.json
ftb wizard
```

Always pass `--no-show` in non-interactive/headless contexts to skip `plt.show()`.

Without install: `python3 -m filter_testbench.main <subcommand>`

## Architecture

### Component pattern

Every DSP block is a **paired dataclass + class**:
- `*Config` dataclass (inherits `ComponentConfig`) — holds parameters, serializes to JSON via `dataclasses.asdict()`
- `DSPComponent` subclass — computes coefficients in `__init__`, exposes `process(x)` and `get_tf()`

`process(x: np.ndarray)` is **stateless per call** — no hidden state is carried between calls (`lfilter` always starts from zero initial conditions).

### Registry (`registry.py`)

`REGISTRY` maps string keys (`"fir"`, `"iir_butterworth"`, `"dc_remover"`, `"moving_average"`, `"energy_detector"`) to `(ComponentClass, ConfigClass)` tuples.

- `build_component(comp_type, **kwargs)` — factory, passes kwargs directly to the config dataclass
- `load_from_dict(d)` — reconstructs a component from a deserialized JSON dict using the `"component_type"` key

**Adding a new component:** create `components/my_block.py`, add one line to `REGISTRY`, add CLI arg handling in `main.py::_filter_kwargs_from_args`.

### Key non-obvious behaviors

- **`EnergyDetector.process()`** returns a **shorter array** (`len(x) // window_size`). Any code comparing or plotting input vs. output must build separate time axes for this component.
- **`get_tf()`** raises `NotImplementedError` for `EnergyDetector`. `analysis.py::run_analysis` wraps the `get_tf()` call in `try/except NotImplementedError` and skips freq/phase/pole-zero/stability for components that raise it.
- **Matplotlib backend:** both `analysis.py` and `testbench.py` call `matplotlib.use("Agg")` at module import time. This makes them safe to import in headless environments.
- **JSON round-trip:** `component_type` is always present in the serialized dict and is the registry key used to reconstruct the object. All config fields are Python primitives so `dataclasses.asdict()` produces JSON-serializable output with no custom logic.
