"""Component registry — maps string names to (ComponentClass, ConfigClass) pairs."""

from filter_testbench.components.fir_filter import FIRFilter, FIRConfig
from filter_testbench.components.iir_filter import IIRFilter, IIRConfig
from filter_testbench.components.iir_bandpass import IIRBandpassFilter, IIRBandpassConfig
from filter_testbench.components.dc_remover import DCRemover, DCRemoverConfig
from filter_testbench.components.moving_average import MovingAverage, MovingAverageConfig
from filter_testbench.components.energy_detector import EnergyDetector, EnergyDetectorConfig

REGISTRY: dict[str, tuple[type, type]] = {
    "fir":              (FIRFilter,           FIRConfig),
    "iir_butterworth":  (IIRFilter,           IIRConfig),
    "iir_bandpass":     (IIRBandpassFilter,   IIRBandpassConfig),
    "dc_remover":       (DCRemover,           DCRemoverConfig),
    "moving_average":   (MovingAverage,       MovingAverageConfig),
    "energy_detector":  (EnergyDetector,      EnergyDetectorConfig),
}


def build_component(comp_type: str, **kwargs):
    """Instantiate a component by registry name, passing kwargs to its config.

    Args:
        comp_type: Registry key (e.g. "fir", "iir_butterworth").
        **kwargs: Config field values (may include "name", "filter_type", etc.).

    Returns:
        Instantiated DSPComponent.
    """
    if comp_type not in REGISTRY:
        raise ValueError(f"Unknown component type: '{comp_type}'. Available: {list(REGISTRY)}")
    cls, cfg_cls = REGISTRY[comp_type]
    config = cfg_cls(component_type=comp_type, **kwargs)
    return cls(config)


def load_from_dict(d: dict):
    """Reconstruct a component from a deserialized JSON dict.

    The dict must contain a 'component_type' key matching a registry entry.
    """
    d = dict(d)  # don't mutate caller's dict
    comp_type = d.pop("component_type")
    return build_component(comp_type, **d)
