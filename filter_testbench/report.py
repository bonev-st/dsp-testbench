"""Markdown report generator for DSP components."""



# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def generate_report(component, path: str) -> None:
    """Write a Markdown report with coefficients and Mermaid diagram to path."""
    sections = [
        f"# Filter Report: {component.config.component_type}",
    ]
    if component.config.name:
        sections.append(f"\n**Name:** {component.config.name}")
    sections += [
        "\n---\n",
        _section_config(component),
        "\n---\n",
        _section_coefficients(component),
        "\n---\n",
        _section_mermaid(component),
    ]
    md = "\n".join(sections) + "\n"
    with open(path, "w", encoding="utf-8") as f:
        f.write(md)
    print(f"Report saved: {path}")


# ---------------------------------------------------------------------------
# Section builders
# ---------------------------------------------------------------------------

def _section_config(component) -> str:
    lines = ["## Configuration\n"]
    lines.append("| Parameter | Value |")
    lines.append("|---|---|")
    for k, v in component.to_dict().items():
        lines.append(f"| {k} | {v} |")
    return "\n".join(lines)


def _section_coefficients(component) -> str:
    ct = component.config.component_type
    lines = ["## Coefficients\n"]
    if ct == "energy_detector":
        lines.append("_No filter coefficients (non-linear block)._")
    elif ct == "iir_bandpass":
        lines.append(_coeff_table_sos(component._sos))
    else:
        b, a = component.get_tf()
        lines.append(_coeff_table_ba(b, a))
    return "\n".join(lines)


def _section_mermaid(component) -> str:
    ct = component.config.component_type
    dispatch = {
        "fir":              _mermaid_fir,
        "iir_butterworth":  _mermaid_iir_butterworth,
        "iir_bandpass":     _mermaid_iir_bandpass,
        "dc_remover":       _mermaid_dc_remover,
        "moving_average":   _mermaid_moving_average,
        "energy_detector":  _mermaid_energy_detector,
    }
    if ct not in dispatch:
        raise NotImplementedError(f"No Mermaid diagram for type: {ct}")
    diagram = dispatch[ct](component)
    return "## Signal Flow Diagram\n\n```mermaid\n" + diagram + "\n```"


# ---------------------------------------------------------------------------
# Coefficient table helpers
# ---------------------------------------------------------------------------

def _fmt(v: float) -> str:
    return f"{v:.6f}"


def _index_table(label: str, values) -> str:
    lines = [f"### {label}\n"]
    lines.append("| Index | Value |")
    lines.append("|---|---|")
    for i, v in enumerate(values):
        lines.append(f"| {i} | {_fmt(v)} |")
    return "\n".join(lines)


def _coeff_table_ba(b, a) -> str:
    return _index_table("Numerator coefficients (b)", b) + "\n\n" + \
           _index_table("Denominator coefficients (a)", a)


def _coeff_table_sos(sos) -> str:
    lines = ["### SOS Sections\n"]
    lines.append("| Section | b0 | b1 | b2 | a0 | a1 | a2 |")
    lines.append("|---|---|---|---|---|---|---|")
    for i, row in enumerate(sos):
        b0, b1, b2, a0, a1, a2 = row
        lines.append(
            f"| {i + 1} | {_fmt(b0)} | {_fmt(b1)} | {_fmt(b2)} "
            f"| {_fmt(a0)} | {_fmt(a1)} | {_fmt(a2)} |"
        )
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Mermaid diagram helpers
#
# All diagrams use flowchart TD (top-down algorithmic flow).
# Shapes:
#   (["…"])  – terminal (input / output)
#   ["…"]    – process step (rectangle)
#   {"…"}    – decision (diamond)
#   [("…")]  – state register / memory (cylinder)
# Arrow styles:
#   -->      data flow (computation result moves forward)
#   -. label .->  state access (read or write to stored registers)
# ---------------------------------------------------------------------------

def _mermaid_fir(component) -> str:
    N = component.config.order
    return "\n".join([
        "flowchart TD",
        '    IN(["x[n]"]) --> SHIFT',
        f'    SHIFT["Step 1 — Shift state buffer:<br/>buf[k] &larr; buf[k-1]  for k = N-1 .. 1<br/>buf[0] &larr; x[n]<br/><i>N = {N} taps</i>"]',
        "    SHIFT --> MAC",
        '    MAC["Step 2 — Multiply-accumulate:<br/>acc = 0<br/>for k = 0 to N-1:<br/>&nbsp;&nbsp;&nbsp;&nbsp;acc += b[k] &times; buf[k]"]',
        "    MAC --> OUT",
        '    OUT(["y[n] = acc"])',
        '    STATE[("State:<br/>buf[0 .. N-1]<br/>N past input samples")] -. read .-> MAC',
        "    SHIFT -. write .-> STATE",
    ])


def _mermaid_moving_average(component) -> str:
    W = component.config.window_size
    return "\n".join([
        "flowchart TD",
        '    IN(["x[n]"]) --> INSERT',
        f'    INSERT["Step 1 — Insert into circular buffer:<br/>buf[ptr] &larr; x[n]<br/>ptr &larr; (ptr + 1) mod W<br/><i>W = {W}</i>"]',
        "    INSERT --> SUM",
        '    SUM["Step 2 — Sum all samples:<br/>total = 0<br/>for k = 0 to W-1:<br/>&nbsp;&nbsp;&nbsp;&nbsp;total += buf[k]"]',
        "    SUM --> AVG",
        f'    AVG["Step 3 — Average:<br/>y[n] = total / {W}"]',
        "    AVG --> OUT",
        '    OUT(["y[n]"])',
        '    STATE[("State:<br/>buf[0 .. W-1]<br/>ptr  (write pointer)")] -. read .-> SUM',
        "    INSERT -. write .-> STATE",
    ])


def _mermaid_iir_butterworth(component) -> str:
    N = component.config.order
    b, a = component.get_tf()

    def _coeff_lines(name, coeffs):
        return "<br/>".join(
            f"&nbsp;&nbsp;{name}[{i}]={_fmt(v)}" for i, v in enumerate(coeffs)
        )

    b_lines = _coeff_lines("b", b)
    a_lines = _coeff_lines("a", a[1:])  # skip a[0]=1

    return "\n".join([
        "flowchart TD",
        '    IN(["x[n]"]) --> FEEDBACK',
        f'    FEEDBACK["Step 1 — Feedback (compute w[n]):<br/>w[n] = x[n]<br/>&nbsp;&nbsp;&nbsp;&nbsp;&minus; a[1]&times;w[n-1] &minus; a[2]&times;w[n-2]<br/>&nbsp;&nbsp;&nbsp;&nbsp;&minus; ... &minus; a[N]&times;w[n-N]<br/><i>N = {N}</i>"]',
        "    FEEDBACK --> FORWARD",
        f'    FORWARD["Step 2 — Feedforward (compute y[n]):<br/>y[n] = b[0]&times;w[n]<br/>&nbsp;&nbsp;&nbsp;&nbsp;+ b[1]&times;w[n-1] + ... + b[N]&times;w[n-N]"]',
        "    FORWARD --> SHIFTW",
        '    SHIFTW["Step 3 — Shift state registers:<br/>w[n-N] &larr; w[n-N+1], ... , w[n-1] &larr; w[n]"]',
        "    SHIFTW --> OUT",
        '    OUT(["y[n]"])',
        f'    CB["Coefficients b:<br/>{b_lines}"]',
        f'    CA["Coefficients a[1..N]:<br/>{a_lines}"]',
        '    WSTATE[("State:<br/>w[n-1 .. n-N]<br/>N delay registers")] -. read .-> FEEDBACK',
        "    SHIFTW -. write .-> WSTATE",
        "    CB -. params .-> FORWARD",
        "    CA -. params .-> FEEDBACK",
    ])


def _mermaid_iir_bandpass(component) -> str:
    n_sec = component._sos.shape[0]

    # Show first section's coefficients as a concrete example
    b0, b1, b2, a0, a1, a2 = component._sos[0]
    coeff_example = (
        f"b0={_fmt(b0)}, b1={_fmt(b1)}, b2={_fmt(b2)}<br/>"
        f"a1={_fmt(a1)}, a2={_fmt(a2)}"
    )

    lines = [
        "flowchart TD",
        '    IN(["x[n]"]) --> LOOP',
        f'    LOOP["Cascade {n_sec} biquad sections in series:<br/>x_in = x[n]  then  x_in &larr; y  after each section"]',
        "    LOOP --> BQ",
        '    BQ["Per-section DF-II Transposed:<br/>y    = b0&times;x_in + d1<br/>d1\'  = b1&times;x_in &minus; a1&times;y + d2<br/>d2\'  = b2&times;x_in &minus; a2&times;y<br/>d1 &larr; d1\'  ,  d2 &larr; d2\'"]',
        "    BQ --> OUT",
        '    OUT(["y[n] = y  (after last section)"])',
        f'    COEFF["Section coefficients (see table):<br/>Section 1 example:<br/>{coeff_example}<br/>... ({n_sec} sections total)"]',
        '    STATE[("Per-section state:<br/>d1[0..N-1], d2[0..N-1]<br/>2 &times; N registers")] -. read/write .-> BQ',
        "    COEFF -. params .-> BQ",
    ]
    return "\n".join(lines)


def _mermaid_dc_remover(component) -> str:
    R = -float(component._a[1])
    fc = component.config.fc
    fs = component.config.fs
    return "\n".join([
        "flowchart TD",
        '    IN(["x[n]"]) --> COMP',
        f'    COMP["Compute output:<br/>y[n] = x[n] &minus; x_prev + R &times; y_prev<br/><br/>R = exp(&minus;2&pi;&times;fc/fs)<br/>&nbsp;&nbsp;&nbsp;= exp(&minus;2&pi;&times;{fc}/{fs})<br/>&nbsp;&nbsp;&nbsp;= {_fmt(R)}"]',
        "    COMP --> UPDATE",
        '    UPDATE["Update state:<br/>x_prev &larr; x[n]<br/>y_prev &larr; y[n]"]',
        "    UPDATE --> OUT",
        '    OUT(["y[n]"])',
        '    STATE[("State:<br/>x_prev = x[n-1]<br/>y_prev = y[n-1]")] -. read .-> COMP',
        "    UPDATE -. write .-> STATE",
    ])


def _mermaid_energy_detector(component) -> str:
    W = component.config.window_size
    thr = component.config.threshold
    return "\n".join([
        "flowchart TD",
        '    IN(["x[n]"]) --> STORE',
        f'    STORE["Step 1 — Store sample:<br/>buf[ptr] &larr; x[n]<br/>ptr &larr; (ptr + 1) mod W<br/><i>W = {W} samples per window</i>"]',
        "    STORE --> FULL",
        '    FULL{"ptr == 0?<br/>(window complete)"}',
        '    FULL -->|"No — keep buffering"| SKIP(["wait for next x[n]"])',
        '    FULL -->|"Yes — window ready"| RMS',
        '    RMS["Step 2 — Compute RMS:<br/>sum_sq = 0<br/>for k = 0 to W-1:<br/>&nbsp;&nbsp;&nbsp;&nbsp;sum_sq += buf[k]&sup2;<br/>rms = sqrt(sum_sq / W)"]',
        "    RMS --> CMP",
        f'    CMP{{"{_fmt(thr)} = threshold<br/>rms &gt; threshold ?"}}',
        '    CMP -->|"Yes"| ACT(["Output: rms  — ACTIVE"])',
        '    CMP -->|"No"| INACT(["Output: rms  — INACTIVE"])',
        '    STATE[("State:<br/>buf[0 .. W-1]<br/>ptr  (write pointer)")] -. read .-> RMS',
        "    STORE -. write .-> STATE",
    ])
