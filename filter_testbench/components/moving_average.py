"""Moving average (FIR box filter)."""

from dataclasses import dataclass

import numpy as np
from scipy.signal import lfilter

from .base import ComponentConfig, DSPComponent


@dataclass
class MovingAverageConfig(ComponentConfig):
    """Configuration for the moving average block."""

    component_type: str = "moving_average"
    window_size: int = 16  # number of samples to average


class MovingAverage(DSPComponent):
    """Computes a causal moving average over window_size samples."""

    def __init__(self, config: MovingAverageConfig) -> None:
        super().__init__(config)
        w = config.window_size
        self._b = np.ones(w) / w
        self._a = np.array([1.0])

    def process(self, x: np.ndarray) -> np.ndarray:
        """Apply moving average to x (causal, same length as input)."""
        return lfilter(self._b, self._a, x)

    def get_tf(self) -> tuple[np.ndarray, np.ndarray]:
        """Return (b, a) transfer-function coefficients."""
        return self._b.copy(), self._a.copy()
