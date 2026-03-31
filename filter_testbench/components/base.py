"""Base classes for all DSP components."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, asdict

import numpy as np


@dataclass
class ComponentConfig:
    """Base configuration for every DSP component."""

    component_type: str
    name: str = ""


class DSPComponent(ABC):
    """Abstract base class for all DSP processing blocks."""

    def __init__(self, config: ComponentConfig) -> None:
        self.config = config

    @abstractmethod
    def process(self, x: np.ndarray) -> np.ndarray:
        """Apply this component to input signal x.

        Args:
            x: 1-D float64 array of input samples.

        Returns:
            Processed signal. Same length as x for filters; may differ for
            blocks like EnergyDetector.
        """
        ...

    @abstractmethod
    def get_tf(self) -> tuple[np.ndarray, np.ndarray]:
        """Return transfer-function coefficients (b, a).

        FIR filters return (b, [1.0]).
        Raises NotImplementedError for components with no meaningful TF.
        """
        ...

    def to_dict(self) -> dict:
        """Serialize config to a JSON-serializable dict."""
        return asdict(self.config)
