"""Tests for JSON save/load round-trips."""

import json

import numpy.testing as npt
import pytest

from filter_testbench.export import save_component_json, load_component_json
from filter_testbench.components.base import DSPComponent
from filter_testbench.components.fir_filter import FIRFilter, FIRConfig
from filter_testbench.components.iir_filter import IIRFilter, IIRConfig
from filter_testbench.components.dc_remover import DCRemover, DCRemoverConfig
from filter_testbench.components.moving_average import MovingAverage, MovingAverageConfig
from filter_testbench.components.energy_detector import EnergyDetector, EnergyDetectorConfig


# ---------------------------------------------------------------------------
# save_component_json
# ---------------------------------------------------------------------------

def test_save_creates_file(tmp_path, fir_lowpass):
    path = str(tmp_path / "out.json")
    save_component_json(fir_lowpass, path)
    assert (tmp_path / "out.json").exists()


def test_save_produces_valid_json(tmp_path, fir_lowpass):
    path = str(tmp_path / "out.json")
    save_component_json(fir_lowpass, path)
    with open(path) as f:
        loaded = json.load(f)
    assert isinstance(loaded, dict)


def test_save_json_contains_component_type(tmp_path, fir_lowpass):
    path = str(tmp_path / "out.json")
    save_component_json(fir_lowpass, path)
    with open(path) as f:
        d = json.load(f)
    assert d["component_type"] == "fir"


# ---------------------------------------------------------------------------
# FIR round-trip
# ---------------------------------------------------------------------------

def test_fir_round_trip_type(tmp_path, fir_lowpass):
    path = str(tmp_path / "fir.json")
    save_component_json(fir_lowpass, path)
    rebuilt = load_component_json(path)
    assert isinstance(rebuilt, FIRFilter)


def test_fir_round_trip_coefficients(tmp_path, fir_lowpass):
    path = str(tmp_path / "fir.json")
    save_component_json(fir_lowpass, path)
    rebuilt = load_component_json(path)
    b_orig, _ = fir_lowpass.get_tf()
    b_new, _ = rebuilt.get_tf()
    npt.assert_allclose(b_new, b_orig, rtol=1e-10)


def test_fir_round_trip_config_fields(tmp_path, fir_lowpass):
    path = str(tmp_path / "fir.json")
    save_component_json(fir_lowpass, path)
    rebuilt = load_component_json(path)
    assert rebuilt.config.fs == fir_lowpass.config.fs
    assert rebuilt.config.cutoff == fir_lowpass.config.cutoff
    assert rebuilt.config.order == fir_lowpass.config.order
    assert rebuilt.config.filter_type == fir_lowpass.config.filter_type


# ---------------------------------------------------------------------------
# IIR round-trip
# ---------------------------------------------------------------------------

def test_iir_round_trip(tmp_path):
    iir = IIRFilter(IIRConfig(fs=2000.0, cutoff=300.0, order=6, filter_type="highpass", name="my_iir"))
    path = str(tmp_path / "iir.json")
    save_component_json(iir, path)
    rebuilt = load_component_json(path)
    assert isinstance(rebuilt, IIRFilter)
    b_orig, a_orig = iir.get_tf()
    b_new, a_new = rebuilt.get_tf()
    npt.assert_allclose(b_new, b_orig)
    npt.assert_allclose(a_new, a_orig)


# ---------------------------------------------------------------------------
# DCRemover round-trip
# ---------------------------------------------------------------------------

def test_dc_remover_round_trip(tmp_path):
    comp = DCRemover(DCRemoverConfig(fs=1000.0, fc=20.0, name="dc"))
    path = str(tmp_path / "dc.json")
    save_component_json(comp, path)
    rebuilt = load_component_json(path)
    import math
    assert rebuilt.config.fs == pytest.approx(1000.0)
    assert rebuilt.config.fc == pytest.approx(20.0)
    expected_R = math.exp(-2.0 * math.pi * 20.0 / 1000.0)
    b_new, a_new = rebuilt.get_tf()
    npt.assert_array_equal(b_new, [1.0, -1.0])
    npt.assert_allclose(a_new, [1.0, -expected_R])


# ---------------------------------------------------------------------------
# MovingAverage round-trip
# ---------------------------------------------------------------------------

def test_moving_average_round_trip(tmp_path):
    comp = MovingAverage(MovingAverageConfig(window_size=8))
    path = str(tmp_path / "ma.json")
    save_component_json(comp, path)
    rebuilt = load_component_json(path)
    assert rebuilt.config.window_size == 8


# ---------------------------------------------------------------------------
# EnergyDetector round-trip
# ---------------------------------------------------------------------------

def test_energy_detector_round_trip(tmp_path):
    comp = EnergyDetector(EnergyDetectorConfig(window_size=32, threshold=0.5, name="ed"))
    path = str(tmp_path / "ed.json")
    save_component_json(comp, path)
    rebuilt = load_component_json(path)
    assert isinstance(rebuilt, EnergyDetector)
    assert rebuilt.config.window_size == 32
    assert rebuilt.config.threshold == pytest.approx(0.5)


# ---------------------------------------------------------------------------
# Name preservation and base class
# ---------------------------------------------------------------------------

def test_round_trip_name_preserved(tmp_path):
    fir = FIRFilter(FIRConfig(name="my_special_filter", fs=1000.0, cutoff=100.0, order=11))
    path = str(tmp_path / "named.json")
    save_component_json(fir, path)
    rebuilt = load_component_json(path)
    assert rebuilt.config.name == "my_special_filter"


def test_load_returns_dsp_component(tmp_path, fir_lowpass):
    path = str(tmp_path / "base.json")
    save_component_json(fir_lowpass, path)
    rebuilt = load_component_json(path)
    assert isinstance(rebuilt, DSPComponent)
