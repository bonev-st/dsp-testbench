"""FIR filter (lowpass / highpass) using a windowed-sinc design."""

from dataclasses import dataclass

import numpy as np
from scipy.signal import firwin, lfilter

from .base import ComponentConfig, DSPComponent


@dataclass
class FIRConfig(ComponentConfig):
    """Configuration for the FIR filter."""

    component_type: str = "fir"
    filter_type: str = "lowpass"   # "lowpass" | "highpass"
    fs: float = 1000.0             # sample rate in Hz
    cutoff: float = 100.0          # cutoff frequency in Hz
    order: int = 51                # number of taps (odd recommended)
    window: str = "hamming"        # scipy window name


class FIRFilter(DSPComponent):
    """FIR lowpass or highpass filter designed with scipy.signal.firwin."""

    def __init__(self, config: FIRConfig) -> None:
        super().__init__(config)
        nyq = config.fs / 2.0
        pass_zero = config.filter_type == "lowpass"
        n_taps = config.order
        if not pass_zero and n_taps % 2 == 0:
            import warnings
            n_taps += 1
            warnings.warn(
                f"FIR highpass requires an odd tap count; order adjusted from "
                f"{config.order} to {n_taps}.",
                UserWarning,
                stacklevel=2,
            )
        self._b = firwin(
            n_taps,
            config.cutoff / nyq,
            pass_zero=pass_zero,
            window=config.window,
        )
        self._a = np.array([1.0])

    def process(self, x: np.ndarray) -> np.ndarray:
        """Filter x with the designed FIR taps."""
        return lfilter(self._b, self._a, x)

    def get_tf(self) -> tuple[np.ndarray, np.ndarray]:
        """Return (b, [1.0]) transfer-function coefficients."""
        return self._b.copy(), self._a.copy()
