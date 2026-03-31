"""
filter_testbench/embed.py
~~~~~~~~~~~~~~~~~~~~~~~~~
Generate CMSIS-DSP C/C++ coefficient headers from filter component configs.

Public API
----------
    generate(component_or_cfg, output_dir, lang='both', block_size=64,
             force=False, source_json=None)
        → list[pathlib.Path]   # files actually written

Typical call (from ftb embed or --embed-c/--embed-cpp flags):

    from filter_testbench.embed import generate
    from filter_testbench.export import load_component_json

    comp = load_component_json("my_filter.json")
    written = generate(comp, "examples/embedded/c", lang="c")

File naming convention
----------------------
  {name}_coeffs.h   / {name}_coeffs.hpp  — AUTO-GENERATED; overwritten freely
  {name}.h          / {name}.hpp         — first-time only (stable API)
  {name}.c          / {name}.cpp         — first-time only (stable logic)

CMSIS sign convention
---------------------
Standard (scipy/MATLAB):
    y[n] = b0*x[n] + b1*x[n-1] + b2*x[n-2] - a1*y[n-1] - a2*y[n-2]

CMSIS arm_biquad_cascade_df1_f32 ADDS the feedback coefficients, so:
    a1_cmsis = -a1_scipy
    a2_cmsis = -a2_scipy

FIR: arm_fir_f32 expects coefficients in time-reversed order: h[N-1]…h[0].
"""

from __future__ import annotations

import math
import re
import textwrap
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from scipy.signal import butter, firwin


# ---------------------------------------------------------------------------
# Internal data container
# ---------------------------------------------------------------------------

@dataclass
class _FD:
    """CMSIS-ready filter data derived from a component config."""
    name: str        # safe C identifier, lowercase  e.g. "lp100"
    prefix: str      # uppercase for macros            e.g. "LP100"
    comp_type: str   # original component_type
    api: str         # "fir" | "biquad" | "rms"
    cfg: dict        # original config dict (for comments)

    # FIR
    coeffs: list[float] | None = None
    num_taps: int | None = None

    # Biquad cascade DF1
    sos_cmsis: list[float] | None = None
    num_stages: int | None = None

    # Energy detector / RMS only
    window_size: int | None = None
    threshold: float | None = None

    fs: float = 1000.0
    block_size: int = 64


# ---------------------------------------------------------------------------
# Name helpers
# ---------------------------------------------------------------------------

def _safe(raw: str) -> str:
    """Convert any string to a lowercase, underscore-safe C identifier."""
    s = re.sub(r"[^a-zA-Z0-9]", "_", raw.strip())
    s = re.sub(r"_+", "_", s).strip("_").lower()
    return s or "filter"


# ---------------------------------------------------------------------------
# Coefficient transforms
# ---------------------------------------------------------------------------

def _sos_to_cmsis(sos: np.ndarray) -> list[float]:
    """Flatten scipy SOS array to CMSIS DF1 format.

    Per stage output: [b0, b1, b2, -a1, -a2]
    (sign-negated because CMSIS adds feedback, scipy/MATLAB subtracts it).
    """
    out: list[float] = []
    for row in sos:
        b0, b1, b2, a0, a1, a2 = row
        if abs(a0 - 1.0) > 1e-12:
            b0 /= a0; b1 /= a0; b2 /= a0
            a1 /= a0; a2 /= a0
        out.extend([b0, b1, b2, -a1, -a2])
    return out


def _extract(cfg: dict, block_size: int) -> _FD:
    """Compute CMSIS-ready parameters from a raw config dict."""
    raw_name = (cfg.get("name") or cfg.get("component_type", "filter")).strip()
    name = _safe(raw_name)
    prefix = name.upper()
    comp_type: str = cfg["component_type"]
    fs = float(cfg.get("fs", 1000.0))

    if comp_type == "fir":
        n = int(cfg.get("order", 51))
        fc = float(cfg.get("cutoff", 100.0))
        win = str(cfg.get("window", "hamming"))
        ftype = str(cfg.get("filter_type", "lowpass"))
        pass_zero = ftype == "lowpass"
        h = firwin(n, fc / (fs / 2.0), pass_zero=pass_zero, window=win)
        return _FD(name=name, prefix=prefix, comp_type=comp_type, api="fir",
                   cfg=cfg, fs=fs, block_size=block_size,
                   coeffs=h[::-1].tolist(), num_taps=n)

    if comp_type == "iir_butterworth":
        order = int(cfg.get("order", 4))
        fc = float(cfg.get("cutoff", 100.0))
        ftype = str(cfg.get("filter_type", "lowpass"))
        sos = butter(order, fc / (fs / 2.0), btype=ftype, output="sos")
        return _FD(name=name, prefix=prefix, comp_type=comp_type, api="biquad",
                   cfg=cfg, fs=fs, block_size=block_size,
                   sos_cmsis=_sos_to_cmsis(sos), num_stages=int(sos.shape[0]))

    if comp_type == "iir_bandpass":
        order = int(cfg.get("order", 4))
        lo = float(cfg.get("lowcut", 100.0))
        hi = float(cfg.get("highcut", 300.0))
        sos = butter(order, [lo, hi], btype="bandpass", fs=fs, output="sos")
        return _FD(name=name, prefix=prefix, comp_type=comp_type, api="biquad",
                   cfg=cfg, fs=fs, block_size=block_size,
                   sos_cmsis=_sos_to_cmsis(sos), num_stages=int(sos.shape[0]))

    if comp_type == "dc_remover":
        fc = float(cfg.get("fc", 10.0))
        R = math.exp(-2.0 * math.pi * fc / fs)
        return _FD(name=name, prefix=prefix, comp_type=comp_type, api="biquad",
                   cfg=cfg, fs=fs, block_size=block_size,
                   sos_cmsis=[1.0, -1.0, 0.0, R, 0.0], num_stages=1)

    if comp_type == "moving_average":
        n = int(cfg.get("window_size", 16))
        c = 1.0 / n
        return _FD(name=name, prefix=prefix, comp_type=comp_type, api="fir",
                   cfg=cfg, fs=fs, block_size=block_size,
                   coeffs=[c] * n, num_taps=n)

    if comp_type == "energy_detector":
        return _FD(name=name, prefix=prefix, comp_type=comp_type, api="rms",
                   cfg=cfg, fs=fs, block_size=block_size,
                   window_size=int(cfg.get("window_size", 64)),
                   threshold=float(cfg.get("threshold", 0.1)))

    raise ValueError(f"Unsupported component_type: {comp_type!r}")


# ---------------------------------------------------------------------------
# Array formatters
# ---------------------------------------------------------------------------

def _fmt_fir_array(fd: _FD) -> str:
    """Format a FIR coefficient array (one value per line)."""
    assert fd.coeffs is not None and fd.num_taps is not None
    lines = [f"    {v:+.10f}f," for v in fd.coeffs[:-1]]
    lines.append(f"    {fd.coeffs[-1]:+.10f}f")
    body = "\n".join(lines)
    return (
        f"/* Coefficients in time-reversed order (arm_fir_f32 convention).\n"
        f" * Regenerate: ftb embed --component <source.json> --lang c */\n"
        f"static const float32_t {fd.name}_coeffs[{fd.prefix}_NUM_TAPS] = {{\n"
        f"{body}\n"
        f"}};\n"
    )


def _fmt_biquad_array(fd: _FD) -> str:
    """Format a biquad coefficient array (one stage per line)."""
    assert fd.sos_cmsis is not None and fd.num_stages is not None
    lines = []
    for i in range(fd.num_stages):
        s = fd.sos_cmsis[i * 5:(i + 1) * 5]
        vals = ",  ".join(f"{v:+.10f}f" for v in s)
        comma = "," if i < fd.num_stages - 1 else ""
        lines.append(f"    /* Stage {i + 1} */  {vals}{comma}")
    body = "\n".join(lines)
    return (
        f"/* CMSIS DF1 per stage: {{b0, b1, b2, a1_cmsis, a2_cmsis}}\n"
        f" * a_cmsis = -a_scipy  (CMSIS adds feedback, scipy subtracts).\n"
        f" * Regenerate: ftb embed --component <source.json> --lang c */\n"
        f"static const float32_t {fd.name}_coeffs[{fd.prefix}_NUM_STAGES * 5U] = {{\n"
        f"{body}\n"
        f"}};\n"
    )


# ---------------------------------------------------------------------------
# Param helpers for comments
# ---------------------------------------------------------------------------

def _param_str(cfg: dict) -> str:
    skip = {"component_type", "name"}
    return "  ".join(f"{k}={v}" for k, v in cfg.items() if k not in skip)


def _autogen_banner(fd: _FD, ext: str, source_json: str | None) -> str:
    src = source_json or "<no source>"
    return (
        f"/* AUTO-GENERATED by `ftb embed` — do not edit manually.\n"
        f" * Source : {src}\n"
        f" * Filter : {fd.comp_type}  {_param_str(fd.cfg)}\n"
        f" * Regen  : ftb embed --component {src} --lang {'cpp' if ext == 'hpp' else 'c'}\n"
        f" */\n"
    )


# ---------------------------------------------------------------------------
# C coefficient header renderer
# ---------------------------------------------------------------------------

def _render_c_coeffs(fd: _FD, source_json: str | None) -> str:
    guard = f"{fd.prefix}_COEFFS_H"
    lines: list[str] = []
    lines.append(_autogen_banner(fd, "h", source_json))
    lines.append(f"#ifndef {guard}")
    lines.append(f"#define {guard}\n")
    lines.append('#include "arm_math.h"\n')

    if fd.api == "fir":
        assert fd.num_taps is not None
        lines.append(f"#define {fd.prefix}_NUM_TAPS    {fd.num_taps}U")
        lines.append(f"#define {fd.prefix}_BLOCK_SIZE  {fd.block_size}U"
                     "   /* adjust to match your DMA block size */")
        lines.append(f"#define {fd.prefix}_FS_HZ       {int(fd.fs)}U")
        fc = fd.cfg.get("cutoff") or fd.cfg.get("window_size")
        if fc is not None:
            lines.append(f"#define {fd.prefix}_FC_HZ       {int(fc)}U")
        lines.append("")
        lines.append(_fmt_fir_array(fd))

    elif fd.api == "biquad":
        assert fd.num_stages is not None
        lines.append(f"#define {fd.prefix}_NUM_STAGES  {fd.num_stages}U")
        lines.append(f"#define {fd.prefix}_BLOCK_SIZE  {fd.block_size}U"
                     "   /* adjust to match your DMA block size */")
        lines.append(f"#define {fd.prefix}_FS_HZ       {int(fd.fs)}U")
        ct = fd.cfg.get("component_type")
        if ct == "iir_bandpass":
            lines.append(f"#define {fd.prefix}_FLOW_HZ     {int(fd.cfg['lowcut'])}U")
            lines.append(f"#define {fd.prefix}_FHIGH_HZ    {int(fd.cfg['highcut'])}U")
        elif ct in ("iir_butterworth", "dc_remover"):
            fc_val = fd.cfg.get("cutoff") or fd.cfg.get("fc")
            if fc_val is not None:
                lines.append(f"#define {fd.prefix}_FC_HZ       {int(fc_val)}U")
        lines.append("")
        lines.append(_fmt_biquad_array(fd))

    else:  # rms / energy_detector
        assert fd.window_size is not None and fd.threshold is not None
        lines.append(f"#define {fd.prefix}_WINDOW_SIZE  {fd.window_size}U")
        lines.append(f"#define {fd.prefix}_THRESHOLD    {fd.threshold}f")
        lines.append(f"#define {fd.prefix}_FS_HZ        {int(fd.fs)}U")
        lines.append("")
        lines.append("/* No coefficient array — uses arm_rms_f32(). */\n")

    lines.append(f"#endif /* {guard} */")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# C++ coefficient header renderer
# ---------------------------------------------------------------------------

def _render_cpp_coeffs(fd: _FD, source_json: str | None) -> str:
    guard = f"{fd.prefix}_COEFFS_HPP"
    lines: list[str] = []
    lines.append(_autogen_banner(fd, "hpp", source_json))
    lines.append(f"#ifndef {guard}")
    lines.append(f"#define {guard}\n")
    lines.append('#include "arm_math.h"\n')

    if fd.api == "fir":
        assert fd.num_taps is not None
        lines.append(f"static constexpr uint16_t {fd.prefix}_NUM_TAPS   = {fd.num_taps}U;")
        lines.append(f"static constexpr uint32_t {fd.prefix}_BLOCK_SIZE = {fd.block_size}U;"
                     "  /* adjust to match your DMA block size */")
        lines.append(f"static constexpr uint32_t {fd.prefix}_FS_HZ      = {int(fd.fs)}U;")
        fc = fd.cfg.get("cutoff") or fd.cfg.get("window_size")
        if fc is not None:
            lines.append(f"static constexpr uint32_t {fd.prefix}_FC_HZ      = {int(fc)}U;")
        lines.append("")
        lines.append(_fmt_fir_array(fd).replace(
            f"{fd.name}_coeffs[{fd.prefix}_NUM_TAPS]",
            f"{fd.name}_coeffs[{fd.prefix}_NUM_TAPS]"
        ))

    elif fd.api == "biquad":
        assert fd.num_stages is not None
        lines.append(f"static constexpr uint8_t  {fd.prefix}_NUM_STAGES = {fd.num_stages}U;")
        lines.append(f"static constexpr uint32_t {fd.prefix}_BLOCK_SIZE = {fd.block_size}U;"
                     "  /* adjust to match your DMA block size */")
        lines.append(f"static constexpr uint32_t {fd.prefix}_FS_HZ      = {int(fd.fs)}U;")
        ct = fd.cfg.get("component_type")
        if ct == "iir_bandpass":
            lines.append(f"static constexpr uint32_t {fd.prefix}_FLOW_HZ    = {int(fd.cfg['lowcut'])}U;")
            lines.append(f"static constexpr uint32_t {fd.prefix}_FHIGH_HZ   = {int(fd.cfg['highcut'])}U;")
        elif ct in ("iir_butterworth", "dc_remover"):
            fc_val = fd.cfg.get("cutoff") or fd.cfg.get("fc")
            if fc_val is not None:
                lines.append(f"static constexpr uint32_t {fd.prefix}_FC_HZ      = {int(fc_val)}U;")
        lines.append("")
        lines.append(_fmt_biquad_array(fd).replace(
            f"{fd.name}_coeffs[{fd.prefix}_NUM_STAGES * 5U]",
            f"{fd.name}_coeffs[{fd.prefix}_NUM_STAGES * 5U]"
        ))

    else:  # rms
        assert fd.window_size is not None and fd.threshold is not None
        lines.append(f"static constexpr uint32_t {fd.prefix}_WINDOW_SIZE = {fd.window_size}U;")
        lines.append(f"static constexpr float    {fd.prefix}_THRESHOLD   = {fd.threshold}f;")
        lines.append(f"static constexpr uint32_t {fd.prefix}_FS_HZ       = {int(fd.fs)}U;")
        lines.append("")
        lines.append("/* No coefficient array — uses arm_rms_f32(). */\n")

    lines.append(f"#endif /* {guard} */")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Full C file pair renderers (first-time generation only)
# ---------------------------------------------------------------------------

def _render_c_header(fd: _FD) -> str:
    guard = f"{fd.name.upper()}_H"
    n = fd.name

    if fd.api == "fir":
        struct_body = (
            f"    arm_fir_instance_f32 inst;\n"
            f"    float32_t state[{fd.prefix}_NUM_TAPS + {fd.prefix}_BLOCK_SIZE - 1U];"
        )
        api_decls = (
            f"void {n}_init({n}_t *filt);\n"
            f"void {n}_process({n}_t *filt, const float32_t *p_src,\n"
            f"                 float32_t *p_dst, uint32_t block_size);\n"
            f"void {n}_reset({n}_t *filt);"
        )
    elif fd.api == "biquad":
        struct_body = (
            f"    arm_biquad_cascade_df1_instance_f32 inst;\n"
            f"    float32_t state[{fd.prefix}_NUM_STAGES * 4U];"
        )
        api_decls = (
            f"void {n}_init({n}_t *filt);\n"
            f"void {n}_process({n}_t *filt, const float32_t *p_src,\n"
            f"                 float32_t *p_dst, uint32_t block_size);\n"
            f"void {n}_reset({n}_t *filt);"
        )
    else:  # rms
        struct_body = ""
        api_decls = (
            f"void {n}_process(const float32_t *p_src, float32_t threshold,\n"
            f"                 float32_t *rms_out, uint8_t *detected_out);"
        )

    struct_section = (
        f"typedef struct {{\n{struct_body}\n}} {n}_t;\n\n"
        if fd.api != "rms" else ""
    )

    return textwrap.dedent(f"""\
        /* Generated by ftb embed — stable API header; safe to edit. */
        #ifndef {guard}
        #define {guard}

        #include <stdint.h>
        #include "{n}_coeffs.h"

        #ifdef __cplusplus
        extern "C" {{
        #endif

        {struct_section}{api_decls}

        #ifdef __cplusplus
        }}
        #endif

        #endif /* {guard} */
    """)


def _render_c_source(fd: _FD) -> str:
    n = fd.name
    p = fd.prefix

    if fd.api == "fir":
        body = textwrap.dedent(f"""\
            #include "{n}.h"
            #include <string.h>

            void {n}_init({n}_t *filt)
            {{
                if (filt == NULL) {{ return; }}
                memset(filt->state, 0, sizeof(filt->state));
                arm_fir_init_f32(&filt->inst, {p}_NUM_TAPS,
                                 {n}_coeffs, filt->state, {p}_BLOCK_SIZE);
            }}

            void {n}_process({n}_t *filt, const float32_t *p_src,
                             float32_t *p_dst, uint32_t block_size)
            {{
                if (!filt || !p_src || !p_dst || !block_size) {{ return; }}
                arm_fir_f32(&filt->inst, p_src, p_dst, block_size);
            }}

            void {n}_reset({n}_t *filt)
            {{
                if (filt == NULL) {{ return; }}
                memset(filt->state, 0, sizeof(filt->state));
            }}
        """)
    elif fd.api == "biquad":
        body = textwrap.dedent(f"""\
            #include "{n}.h"
            #include <string.h>

            void {n}_init({n}_t *filt)
            {{
                if (filt == NULL) {{ return; }}
                memset(filt->state, 0, sizeof(filt->state));
                arm_biquad_cascade_df1_init_f32(&filt->inst, {p}_NUM_STAGES,
                                                {n}_coeffs, filt->state);
            }}

            void {n}_process({n}_t *filt, const float32_t *p_src,
                             float32_t *p_dst, uint32_t block_size)
            {{
                if (!filt || !p_src || !p_dst || !block_size) {{ return; }}
                arm_biquad_cascade_df1_f32(&filt->inst, p_src, p_dst, block_size);
            }}

            void {n}_reset({n}_t *filt)
            {{
                if (filt == NULL) {{ return; }}
                memset(filt->state, 0, sizeof(filt->state));
            }}
        """)
    else:  # rms
        body = textwrap.dedent(f"""\
            #include "{n}.h"

            void {n}_process(const float32_t *p_src, float32_t threshold,
                             float32_t *rms_out, uint8_t *detected_out)
            {{
                if (!p_src || !rms_out) {{ return; }}
                arm_rms_f32(p_src, {p}_WINDOW_SIZE, rms_out);
                if (detected_out) {{
                    *detected_out = (*rms_out > threshold) ? 1U : 0U;
                }}
            }}
        """)

    return f"/* Generated by ftb embed — stable source; safe to edit. */\n{body}"


# ---------------------------------------------------------------------------
# Full C++ header renderer (header-only, for first-time generation)
# ---------------------------------------------------------------------------

def _render_cpp_header(fd: _FD) -> str:
    n = fd.name
    p = fd.prefix
    cls = "".join(w.capitalize() for w in n.split("_"))

    if fd.api == "fir":
        body = textwrap.dedent(f"""\
            /* Generated by ftb embed — stable C++ header; safe to edit. */
            #pragma once
            #include <cstring>
            #include "arm_math.h"
            #include "{n}_coeffs.hpp"

            /** FIR filter: {_param_str(fd.cfg)} */
            class {cls} {{
            public:
                {cls}() {{
                    std::memset(state_, 0, sizeof(state_));
                    arm_fir_init_f32(&inst_, {p}_NUM_TAPS,
                                     {n}_coeffs, state_, {p}_BLOCK_SIZE);
                }}
                void process(const float32_t *src, float32_t *dst, uint32_t n) {{
                    arm_fir_f32(&inst_, src, dst, n);
                }}
                void reset() {{ std::memset(state_, 0, sizeof(state_)); }}

            private:
                arm_fir_instance_f32 inst_{{}};
                float32_t state_[{p}_NUM_TAPS + {p}_BLOCK_SIZE - 1U]{{}};
            }};
        """)
    elif fd.api == "biquad":
        body = textwrap.dedent(f"""\
            /* Generated by ftb embed — stable C++ header; safe to edit. */
            #pragma once
            #include <cstring>
            #include "arm_math.h"
            #include "{n}_coeffs.hpp"

            /** IIR biquad cascade: {_param_str(fd.cfg)} */
            class {cls} {{
            public:
                {cls}() {{
                    std::memset(state_, 0, sizeof(state_));
                    arm_biquad_cascade_df1_init_f32(&inst_, {p}_NUM_STAGES,
                                                    {n}_coeffs, state_);
                }}
                void process(const float32_t *src, float32_t *dst, uint32_t n) {{
                    arm_biquad_cascade_df1_f32(&inst_, src, dst, n);
                }}
                void reset() {{ std::memset(state_, 0, sizeof(state_)); }}

            private:
                arm_biquad_cascade_df1_instance_f32 inst_{{}};
                float32_t state_[{p}_NUM_STAGES * 4U]{{}};
            }};
        """)
    else:  # rms
        body = textwrap.dedent(f"""\
            /* Generated by ftb embed — stable C++ header; safe to edit. */
            #pragma once
            #include "arm_math.h"
            #include "{n}_coeffs.hpp"

            /** RMS energy detector: {_param_str(fd.cfg)} */
            struct {cls}Result {{
                float32_t rms;
                bool detected;
            }};

            class {cls} {{
            public:
                {cls}Result detect(const float32_t *src, float32_t thr) const {{
                    {cls}Result r{{}};
                    arm_rms_f32(src, {p}_WINDOW_SIZE, &r.rms);
                    r.detected = (r.rms > thr);
                    return r;
                }}
                float32_t rms(const float32_t *src) const {{
                    float32_t v{{}};
                    arm_rms_f32(src, {p}_WINDOW_SIZE, &v);
                    return v;
                }}
            }};
        """)

    return body


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def generate(
    component_or_cfg,
    output_dir: str | Path,
    lang: str = "both",
    block_size: int = 64,
    force: bool = False,
    source_json: str | None = None,
) -> list[Path]:
    """Generate CMSIS-DSP coefficient files from a filter component.

    Parameters
    ----------
    component_or_cfg : DSPComponent | dict
        A DSPComponent instance (has .to_dict()) or a raw config dict.
    output_dir : str | Path
        Directory where files will be written.  Created if absent.
        For ``lang='both'`` this is the parent; C files go to
        ``<output_dir>/c/`` and C++ to ``<output_dir>/cpp/``.
        For a single language the files land directly in ``output_dir``.
    lang : {'c', 'cpp', 'both'}
        Language(s) to generate.
    block_size : int
        Default BLOCK_SIZE macro value (adjust to your DMA transfer size).
    force : bool
        If True, overwrite stable .h/.c (or .hpp) files even if they exist.
        The *_coeffs.h file is ALWAYS overwritten.
    source_json : str | None
        Source JSON filename to embed in the auto-generated comment.

    Returns
    -------
    list[Path]
        Paths of all files written (coeffs + optionally full pair).
    """
    # Normalise input to a dict
    if hasattr(component_or_cfg, "to_dict"):
        cfg: dict = component_or_cfg.to_dict()
    else:
        cfg = dict(component_or_cfg)

    output_dir = Path(output_dir)
    written: list[Path] = []

    def _write(path: Path, content: str, *, always: bool) -> None:
        if path.exists() and not always and not force:
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        written.append(path)

    langs = {"c", "cpp"} if lang == "both" else {lang}

    if "c" in langs:
        c_dir = output_dir / "c" if lang == "both" else output_dir
        fd = _extract(cfg, block_size)
        _write(c_dir / f"{fd.name}_coeffs.h",
               _render_c_coeffs(fd, source_json), always=True)
        _write(c_dir / f"{fd.name}.h",
               _render_c_header(fd), always=False)
        _write(c_dir / f"{fd.name}.c",
               _render_c_source(fd), always=False)

    if "cpp" in langs:
        cpp_dir = output_dir / "cpp" if lang == "both" else output_dir
        fd = _extract(cfg, block_size)
        _write(cpp_dir / f"{fd.name}_coeffs.hpp",
               _render_cpp_coeffs(fd, source_json), always=True)
        _write(cpp_dir / f"{fd.name}.hpp",
               _render_cpp_header(fd), always=False)

    return written
