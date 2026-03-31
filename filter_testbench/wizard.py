"""Interactive wizard for guided component design."""

from filter_testbench.registry import REGISTRY, build_component
from filter_testbench.export import save_component_json


def _prompt(question: str, default: str = "") -> str:
    """Prompt the user and return their input (or the default)."""
    hint = f" [{default}]" if default else ""
    answer = input(f"{question}{hint}: ").strip()
    return answer if answer else default


def _prompt_float(question: str, default: float) -> float:
    while True:
        raw = _prompt(question, str(default))
        try:
            return float(raw)
        except ValueError:
            print(f"  Please enter a number.")


def _prompt_int(question: str, default: int) -> int:
    while True:
        raw = _prompt(question, str(default))
        try:
            return int(raw)
        except ValueError:
            print(f"  Please enter an integer.")


def run_wizard() -> None:
    """Interactive CLI wizard that walks the user through component design."""
    print("\n=== Filter Testbench Wizard ===\n")

    component_names = list(REGISTRY.keys())
    print("Available components:")
    for i, name in enumerate(component_names, 1):
        print(f"  {i}. {name}")

    while True:
        raw = _prompt("Select component (number or name)", component_names[0])
        if raw.isdigit() and 1 <= int(raw) <= len(component_names):
            comp_type = component_names[int(raw) - 1]
            break
        if raw in REGISTRY:
            comp_type = raw
            break
        print(f"  Invalid choice. Enter a number 1-{len(component_names)} or a name from the list.")

    name = _prompt("Component name (optional label)", "")
    kwargs: dict = {"name": name}

    if comp_type in ("fir", "iir_butterworth"):
        print("\nFilter type:")
        print("  1. lowpass")
        print("  2. highpass")
        ft_choice = _prompt("Select (1/2)", "1")
        filter_type = "highpass" if ft_choice == "2" else "lowpass"
        kwargs["filter_type"] = filter_type
        kwargs["fs"] = _prompt_float("Sample rate (Hz)", 1000.0)
        kwargs["cutoff"] = _prompt_float("Cutoff frequency (Hz)", 100.0)
        default_order = 51 if comp_type == "fir" else 4
        kwargs["order"] = _prompt_int("Filter order (taps for FIR)", default_order)
        if comp_type == "fir":
            kwargs["window"] = _prompt("Window function", "hamming")

    elif comp_type == "dc_remover":
        kwargs["R"] = _prompt_float("Pole radius R (0 < R < 1)", 0.995)

    elif comp_type == "moving_average":
        kwargs["window_size"] = _prompt_int("Window size (samples)", 16)

    elif comp_type == "energy_detector":
        kwargs["window_size"] = _prompt_int("Window size (samples)", 64)
        kwargs["threshold"] = _prompt_float("Energy threshold", 0.1)

    component = build_component(comp_type, **kwargs)
    print(f"\nComponent created: {comp_type} — {name or '(no name)'}")
    print("Config:", component.to_dict())

    save_path = _prompt("\nSave to JSON file? (path or leave blank to skip)", "")
    if save_path:
        save_component_json(component, save_path)

    print("\nDone. Use 'ftb analyze' or 'ftb run-test' with the saved JSON.")
