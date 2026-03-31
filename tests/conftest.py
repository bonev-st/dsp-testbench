"""Shared pytest fixtures for the filter_testbench test suite."""

import numpy as np
import pytest

from filter_testbench.components.fir_filter import FIRFilter, FIRConfig
from filter_testbench.components.iir_filter import IIRFilter, IIRConfig
from filter_testbench.components.iir_bandpass import IIRBandpassFilter, IIRBandpassConfig
from filter_testbench.components.dc_remover import DCRemover, DCRemoverConfig
from filter_testbench.components.moving_average import MovingAverage, MovingAverageConfig
from filter_testbench.components.energy_detector import EnergyDetector, EnergyDetectorConfig


@pytest.fixture
def fir_lowpass():
    return FIRFilter(FIRConfig(fs=1000.0, cutoff=100.0, order=51))


@pytest.fixture
def iir_lowpass():
    return IIRFilter(IIRConfig(fs=1000.0, cutoff=100.0, order=4))


@pytest.fixture
def dc_remover():
    return DCRemover(DCRemoverConfig(fs=1000.0, fc=10.0))


@pytest.fixture
def moving_average():
    return MovingAverage(MovingAverageConfig(window_size=16))


@pytest.fixture
def energy_detector():
    return EnergyDetector(EnergyDetectorConfig(window_size=64, threshold=0.1))


@pytest.fixture
def iir_bandpass():
    return IIRBandpassFilter(IIRBandpassConfig(fs=1000.0, lowcut=100.0, highcut=300.0, order=4))
