"""Tests for the component registry."""

import pytest

from filter_testbench.registry import REGISTRY, build_component, load_from_dict
from filter_testbench.components.fir_filter import FIRFilter
from filter_testbench.components.iir_filter import IIRFilter
from filter_testbench.components.dc_remover import DCRemover
from filter_testbench.components.moving_average import MovingAverage
from filter_testbench.components.energy_detector import EnergyDetector


def test_registry_has_expected_keys():
    assert set(REGISTRY.keys()) == {
        "fir", "iir_butterworth", "iir_bandpass", "dc_remover", "moving_average", "energy_detector"
    }


def test_build_fir():
    c = build_component("fir")
    assert isinstance(c, FIRFilter)
    assert c.config.component_type == "fir"


def test_build_iir_butterworth():
    c = build_component("iir_butterworth")
    assert isinstance(c, IIRFilter)


def test_build_dc_remover():
    c = build_component("dc_remover")
    assert isinstance(c, DCRemover)


def test_build_moving_average():
    c = build_component("moving_average")
    assert isinstance(c, MovingAverage)


def test_build_energy_detector():
    c = build_component("energy_detector")
    assert isinstance(c, EnergyDetector)


def test_build_component_with_kwargs():
    c = build_component("fir", fs=2000.0, cutoff=200.0, order=31)
    assert c.config.fs == 2000.0
    assert c.config.cutoff == 200.0
    assert c.config.order == 31


def test_build_unknown_raises_value_error():
    with pytest.raises(ValueError, match="Unknown component type: 'unknown'"):
        build_component("unknown")


def test_build_empty_string_raises_value_error():
    with pytest.raises(ValueError):
        build_component("")


def test_load_from_dict_fir():
    d = {
        "component_type": "fir",
        "name": "test",
        "filter_type": "lowpass",
        "fs": 1000.0,
        "cutoff": 150.0,
        "order": 11,
        "window": "hamming",
    }
    c = load_from_dict(d)
    assert isinstance(c, FIRFilter)
    assert c.config.cutoff == 150.0


def test_load_from_dict_does_not_mutate_input():
    d = {
        "component_type": "fir",
        "name": "",
        "filter_type": "lowpass",
        "fs": 1000.0,
        "cutoff": 100.0,
        "order": 11,
        "window": "hamming",
    }
    load_from_dict(d)
    assert "component_type" in d


def test_load_from_dict_energy_detector():
    d = {
        "component_type": "energy_detector",
        "name": "",
        "window_size": 32,
        "threshold": 0.5,
    }
    c = load_from_dict(d)
    assert isinstance(c, EnergyDetector)
    assert c.config.window_size == 32


def test_load_from_dict_unknown_raises():
    with pytest.raises(ValueError):
        load_from_dict({"component_type": "nonexistent"})
