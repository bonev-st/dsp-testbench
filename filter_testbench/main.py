"""CLI entry point for the DSP Filter Testbench."""

import argparse
import sys

from filter_testbench.registry import REGISTRY, build_component
from filter_testbench.export import save_component_json, load_component_json


# ---------------------------------------------------------------------------
# Subcommand handlers
# ---------------------------------------------------------------------------

def cmd_wizard(args: argparse.Namespace) -> None:
    from filter_testbench.wizard import run_wizard
    run_wizard()


def cmd_design_filter(args: argparse.Namespace) -> None:
    from filter_testbench.embed import generate as embed_generate
    kwargs = _filter_kwargs_from_args(args)
    component = build_component(args.type, **kwargs)
    print(f"Designed component: {args.type}")
    print("Config:", component.to_dict())
    if args.save:
        save_component_json(component, args.save)
    if args.report:
        from filter_testbench.report import generate_report
        generate_report(component, args.report)
    for lang, out_dir in (("c", args.embed_c), ("cpp", args.embed_cpp)):
        if out_dir:
            written = embed_generate(
                component, out_dir, lang=lang,
                block_size=args.block_size, force=args.force,
                source_json=args.save,
            )
            for p in written:
                print(f"  wrote: {p}")


def cmd_analyze(args: argparse.Namespace) -> None:
    from filter_testbench.analysis import run_analysis
    component = load_component_json(args.component)
    output_dir = args.output or "."
    plots = args.plots if args.plots else ["freq", "phase"]
    show = not args.no_show
    print(f"Analyzing: {args.component}")
    run_analysis(component, plots, output_dir, show=show)


def cmd_run_test(args: argparse.Namespace) -> None:
    from filter_testbench.testbench import run_test
    component = load_component_json(args.component)
    fs = args.fs if args.fs else getattr(component.config, "fs", 1000.0)
    output_dir = args.output or "."
    show = not args.no_show
    run_test(
        component,
        signal_kind=args.signal,
        duration=args.duration,
        fs=fs,
        amplitude=args.amplitude,
        freq=args.freq,
        output_dir=output_dir,
        show=show,
    )


def cmd_export_json(args: argparse.Namespace) -> None:
    kwargs = _filter_kwargs_from_args(args)
    component = build_component(args.type, **kwargs)
    save_component_json(component, args.output)


def cmd_embed(args: argparse.Namespace) -> None:
    from filter_testbench.embed import generate
    component = load_component_json(args.component)
    written = generate(
        component,
        output_dir=args.output_dir,
        lang=args.lang,
        block_size=args.block_size,
        force=args.force,
        source_json=args.component,
    )
    if written:
        for p in written:
            print(f"  wrote: {p}")
    else:
        print("  nothing written (stable files exist; use --force to overwrite)")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _filter_kwargs_from_args(args: argparse.Namespace) -> dict:
    """Extract component kwargs from parsed args for design-filter / export-json."""
    comp_type = args.type
    kwargs: dict = {}

    if args.name:
        kwargs["name"] = args.name

    if comp_type in ("fir", "iir_butterworth"):
        if args.subtype:
            kwargs["filter_type"] = args.subtype
        if args.fs is not None:
            kwargs["fs"] = args.fs
        if args.cutoff is not None:
            kwargs["cutoff"] = args.cutoff
        if args.order is not None:
            kwargs["order"] = args.order
        if comp_type == "fir" and args.window:
            kwargs["window"] = args.window

    elif comp_type == "iir_bandpass":
        if args.fs is not None:
            kwargs["fs"] = args.fs
        if args.lowcut is not None:
            kwargs["lowcut"] = args.lowcut
        if args.highcut is not None:
            kwargs["highcut"] = args.highcut
        if args.order is not None:
            kwargs["order"] = args.order

    elif comp_type == "dc_remover":
        if args.fs is not None:
            kwargs["fs"] = args.fs
        if args.fc is not None:
            kwargs["fc"] = args.fc

    elif comp_type == "moving_average":
        if args.window_size is not None:
            kwargs["window_size"] = args.window_size

    elif comp_type == "energy_detector":
        if args.window_size is not None:
            kwargs["window_size"] = args.window_size
        if args.threshold is not None:
            kwargs["threshold"] = args.threshold

    return kwargs


# ---------------------------------------------------------------------------
# Argument parsers
# ---------------------------------------------------------------------------

def _add_wizard_parser(sub: argparse._SubParsersAction) -> None:
    sub.add_parser("wizard", help="Interactive guided component design.")


def _add_design_filter_parser(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("design-filter", help="Design a DSP component and optionally save to JSON.")
    p.add_argument("--type", required=True, choices=list(REGISTRY),
                   help="Component type.")
    p.add_argument("--subtype", choices=["lowpass", "highpass"],
                   help="Filter pass type (for fir / iir_butterworth).")
    p.add_argument("--fs", type=float, help="Sample rate in Hz.")
    p.add_argument("--cutoff", type=float, help="Cutoff frequency in Hz.")
    p.add_argument("--lowcut", type=float, help="Lower cutoff frequency in Hz (iir_bandpass).")
    p.add_argument("--highcut", type=float, help="Upper cutoff frequency in Hz (iir_bandpass).")
    p.add_argument("--order", type=int, help="Filter order / tap count.")
    p.add_argument("--window", default="hamming", help="Window function for FIR (default: hamming).")
    p.add_argument("--fc", type=float, help="Highpass cutoff frequency in Hz (dc_remover).")
    p.add_argument("--window-size", dest="window_size", type=int,
                   help="Window size for moving average / energy detector.")
    p.add_argument("--threshold", type=float, help="Energy threshold for energy detector.")
    p.add_argument("--name", default="", help="Optional label for the component.")
    p.add_argument("--save", metavar="PATH", help="Save component config to JSON.")
    p.add_argument("--report", metavar="PATH", help="Write a Markdown report with coefficients and Mermaid diagram to PATH.")
    p.add_argument("--embed-c", metavar="DIR", dest="embed_c",
                   help="Also generate CMSIS-DSP C files into DIR.")
    p.add_argument("--embed-cpp", metavar="DIR", dest="embed_cpp",
                   help="Also generate CMSIS-DSP C++ files into DIR.")
    p.add_argument("--block-size", type=int, default=64, dest="block_size",
                   help="BLOCK_SIZE macro for generated files (default: 64).")
    p.add_argument("--force", action="store_true",
                   help="Overwrite stable .h/.c files even if they already exist.")


def _add_analyze_parser(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("analyze", help="Analyze a saved component (plots).")
    p.add_argument("--component", required=True, metavar="PATH",
                   help="Path to component JSON file.")
    p.add_argument("--plots", nargs="+",
                   choices=["freq", "phase", "impulse", "step", "pz", "all"],
                   default=["freq", "phase"],
                   help="Plots to generate (default: freq phase).")
    p.add_argument("--output", metavar="DIR", default=".",
                   help="Output directory for PNG files (default: current dir).")
    p.add_argument("--no-show", action="store_true",
                   help="Do not display plots interactively (headless mode).")


def _add_run_test_parser(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("run-test", help="Run a component against a test signal.")
    p.add_argument("--component", required=True, metavar="PATH",
                   help="Path to component JSON file.")
    p.add_argument("--signal", required=True,
                   choices=["impulse", "step", "sine", "noise"],
                   help="Test signal type.")
    p.add_argument("--duration", type=float, default=1.0,
                   help="Signal duration in seconds (default: 1.0).")
    p.add_argument("--fs", type=float,
                   help="Sample rate in Hz (defaults to component fs if available).")
    p.add_argument("--freq", type=float, default=100.0,
                   help="Sine frequency in Hz (default: 100).")
    p.add_argument("--amplitude", type=float, default=1.0,
                   help="Signal amplitude (default: 1.0).")
    p.add_argument("--output", metavar="DIR", default=".",
                   help="Output directory for PNG files (default: current dir).")
    p.add_argument("--no-show", action="store_true",
                   help="Do not display plots interactively (headless mode).")


def _add_embed_parser(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser(
        "embed",
        help="Generate CMSIS-DSP C/C++ coefficient files from a saved component JSON.",
    )
    p.add_argument("--component", required=True, metavar="PATH",
                   help="Path to component JSON file (from design-filter --save).")
    p.add_argument("--lang", choices=["c", "cpp", "both"], default="both",
                   help="Language(s) to generate (default: both).")
    p.add_argument("--output-dir", metavar="DIR", default=".", dest="output_dir",
                   help="Output directory. For --lang both, c/ and cpp/ subdirs are created.")
    p.add_argument("--block-size", type=int, default=64, dest="block_size",
                   help="BLOCK_SIZE macro value (default: 64).")
    p.add_argument("--force", action="store_true",
                   help="Overwrite stable .h/.c files even if they already exist.")


def _add_export_json_parser(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("export-json", help="Export a component config to JSON.")
    p.add_argument("--type", required=True, choices=list(REGISTRY),
                   help="Component type.")
    p.add_argument("--subtype", choices=["lowpass", "highpass"],
                   help="Filter pass type (for fir / iir_butterworth).")
    p.add_argument("--fs", type=float, help="Sample rate in Hz.")
    p.add_argument("--cutoff", type=float, help="Cutoff frequency in Hz.")
    p.add_argument("--lowcut", type=float, help="Lower cutoff frequency in Hz (iir_bandpass).")
    p.add_argument("--highcut", type=float, help="Upper cutoff frequency in Hz (iir_bandpass).")
    p.add_argument("--order", type=int, help="Filter order / tap count.")
    p.add_argument("--window", default="hamming", help="Window function for FIR.")
    p.add_argument("--fc", type=float, help="Highpass cutoff frequency in Hz (dc_remover).")
    p.add_argument("--window-size", dest="window_size", type=int,
                   help="Window size for moving average / energy detector.")
    p.add_argument("--threshold", type=float, help="Energy threshold for energy detector.")
    p.add_argument("--name", default="", help="Optional label.")
    p.add_argument("--output", required=True, metavar="PATH",
                   help="Destination JSON file path.")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        prog="ftb",
        description="DSP Filter Testbench — design, analyze, and test digital filters.",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)
    _add_wizard_parser(sub)
    _add_design_filter_parser(sub)
    _add_analyze_parser(sub)
    _add_run_test_parser(sub)
    _add_export_json_parser(sub)
    _add_embed_parser(sub)

    args = parser.parse_args()

    handlers = {
        "wizard":        cmd_wizard,
        "design-filter": cmd_design_filter,
        "analyze":       cmd_analyze,
        "run-test":      cmd_run_test,
        "export-json":   cmd_export_json,
        "embed":         cmd_embed,
    }
    handlers[args.cmd](args)


if __name__ == "__main__":
    main()
