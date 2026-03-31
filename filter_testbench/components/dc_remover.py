"""DC remover (first-order IIR high-pass notch at DC)."""

from dataclasses import dataclass

import numpy as np
from scipy.signal import lfilter

from .base import ComponentConfig, DSPComponent


@dataclass
class DCRemoverConfig(ComponentConfig):
    """Configuration for the DC remover block."""

    component_type: str = "dc_remover"
    fs: float = 1000.0   # sample rate in Hz
    fc: float = 10.0     # highpass cutoff frequency in Hz


class DCRemover(DSPComponent):
    """Removes DC offset using y[n] = x[n] - x[n-1] + R*y[n-1].

    The pole radius R is derived from the cutoff frequency:
        R = exp(-2 * pi * fc / fs)
    """

    def __init__(self, config: DCRemoverConfig) -> None:
        super().__init__(config)
        R = np.exp(-2.0 * np.pi * config.fc / config.fs)
        self._b = np.array([1.0, -1.0])
        self._a = np.array([1.0, -R])

    def process(self, x: np.ndarray) -> np.ndarray:
        """Apply DC removal to x."""
        return lfilter(self._b, self._a, x)

    def get_tf(self) -> tuple[np.ndarray, np.ndarray]:
        """Return (b, a) transfer-function coefficients."""
        return self._b.copy(), self._a.copy()
