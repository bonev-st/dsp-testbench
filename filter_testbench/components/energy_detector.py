"""Energy detector — computes RMS energy per non-overlapping window."""

from dataclasses import dataclass

import numpy as np

from .base import ComponentConfig, DSPComponent


@dataclass
class EnergyDetectorConfig(ComponentConfig):
    """Configuration for the energy detector."""

    component_type: str = "energy_detector"
    window_size: int = 64    # samples per energy window
    threshold: float = 0.1  # RMS energy threshold for activity detection


class EnergyDetector(DSPComponent):
    """Computes RMS energy over non-overlapping windows.

    Output length = len(x) // window_size (downsampled).
    """

    def __init__(self, config: EnergyDetectorConfig) -> None:
        super().__init__(config)

    def process(self, x: np.ndarray) -> np.ndarray:
        """Return per-window RMS energy array (shorter than input)."""
        w = self.config.window_size
        n_windows = len(x) // w
        trimmed = x[: n_windows * w].reshape(n_windows, w)
        return np.sqrt(np.mean(trimmed**2, axis=1))

    def get_tf(self) -> tuple[np.ndarray, np.ndarray]:
        """Not applicable for EnergyDetector."""
        raise NotImplementedError("EnergyDetector has no transfer function.")
