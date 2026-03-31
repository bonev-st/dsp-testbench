"""IIR Butterworth filter (lowpass / highpass)."""

from dataclasses import dataclass

import numpy as np
from scipy.signal import butter, lfilter

from .base import ComponentConfig, DSPComponent


@dataclass
class IIRConfig(ComponentConfig):
    """Configuration for the IIR Butterworth filter."""

    component_type: str = "iir_butterworth"
    filter_type: str = "lowpass"   # "lowpass" | "highpass"
    fs: float = 1000.0             # sample rate in Hz
    cutoff: float = 100.0          # cutoff frequency in Hz
    order: int = 4                 # filter order


class IIRFilter(DSPComponent):
    """Butterworth IIR lowpass or highpass filter."""

    def __init__(self, config: IIRConfig) -> None:
        super().__init__(config)
        nyq = config.fs / 2.0
        self._b, self._a = butter(
            config.order,
            config.cutoff / nyq,
            btype=config.filter_type,
        )

    def process(self, x: np.ndarray) -> np.ndarray:
        """Filter x with the designed Butterworth coefficients."""
        return lfilter(self._b, self._a, x)

    def get_tf(self) -> tuple[np.ndarray, np.ndarray]:
        """Return (b, a) transfer-function coefficients."""
        return self._b.copy(), self._a.copy()
