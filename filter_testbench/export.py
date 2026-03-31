"""JSON serialization helpers for DSP components."""

import json


def save_component_json(component, path: str) -> None:
    """Serialize a component's config to a JSON file.

    Args:
        component: Any DSPComponent instance.
        path: Destination file path.
    """
    with open(path, "w") as f:
        json.dump(component.to_dict(), f, indent=2)
    print(f"Saved: {path}")


def load_component_json(path: str):
    """Load and reconstruct a component from a JSON file.

    Args:
        path: Path to a JSON file previously saved by save_component_json.

    Returns:
        Instantiated DSPComponent.
    """
    with open(path) as f:
        d = json.load(f)
    from filter_testbench.registry import load_from_dict
    return load_from_dict(d)
