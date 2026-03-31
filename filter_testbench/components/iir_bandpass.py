"""IIR Butterworth bandpass filter using Second-Order Sections (SOS)."""

from dataclasses import dataclass

import numpy as np
from scipy.signal import butter, sosfilt, sos2tf

from .base import ComponentConfig, DSPComponent


@dataclass
class IIRBandpassConfig(ComponentConfig):
    """Configuration for the IIR Butterworth bandpass filter."""

    component_type: str = "iir_bandpass"
    fs: float = 1000.0      # sample rate in Hz
    lowcut: float = 100.0   # lower cutoff frequency in Hz
    highcut: float = 300.0  # upper cutoff frequency in Hz
    order: int = 4          # filter order (per second-order section pair)


class IIRBandpassFilter(DSPComponent):
    """Butterworth IIR bandpass filter implemented with Second-Order Sections."""

    def __init__(self, config: IIRBandpassConfig) -> None:
        super().__init__(config)
        nyq = config.fs / 2.0
        self._sos = butter(
            config.order,
            [config.lowcut / nyq, config.highcut / nyq],
            btype="bandpass",
            output="sos",
        )

    def process(self, x: np.ndarray) -> np.ndarray:
        """Filter x with the designed SOS bandpass coefficients."""
        return sosfilt(self._sos, x)

    def get_tf(self) -> tuple[np.ndarray, np.ndarray]:
        """Return (b, a) transfer-function coefficients converted from SOS."""
        b, a = sos2tf(self._sos)
        return b, a
