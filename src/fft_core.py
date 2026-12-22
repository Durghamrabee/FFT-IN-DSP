import cmath
import math


TECHNIQUE_ORDER_DESCRIPTIONS = {
    "DIT-FFT": "Input is shown in bit-reversed order and the output is in natural order.",
    "DIF-FFT": "Input is in natural order and the output appears in bit-reversed order.",
    "IDIT-FFT": "Inverse DIT keeps the same visual ordering rule: bit-reversed input, natural output.",
    "IDIF-FFT": "Inverse DIF keeps the same visual ordering rule: natural input, bit-reversed output.",
}

def check_power_of_two(n):
    if n < 1 or (n & (n - 1)) != 0:
        raise ValueError("N must be a power of 2")


def bitrev_indices(n):
    check_power_of_two(n)
    m = int(math.log2(n))
    indices = []
    for value in range(n):
        reversed_bits = 0
        for bit in range(m):
            if value & (1 << bit):
                reversed_bits |= 1 << (m - 1 - bit)
        indices.append(reversed_bits)
    return indices


def run_dit_trace(x, inverse=False):
    n = len(x)
    check_power_of_two(n)

    bit_reversed = bitrev_indices(n)
    current = [x[index] for index in bit_reversed]

    stages = [current[:]]
    ops = []
    stage_count = int(math.log2(n))
    sign = +1 if inverse else -1

    for stage in range(1, stage_count + 1):
        length = 2 ** stage
        half = length // 2
        nxt = current[:]

        pair_list = []
        pow_list = []
        base_list = []

        for start in range(0, n, length):
            for offset in range(half):
                idx1 = start + offset
                idx2 = start + offset + half

                twiddle = cmath.exp(sign * 2j * math.pi * offset / length)
                a = current[idx1]
                b = current[idx2]

                nxt[idx1] = a + twiddle * b
                nxt[idx2] = a - twiddle * b

                pair_list.append((idx1, idx2))
                pow_list.append(offset)
                base_list.append(length)

        current = nxt
        stages.append(current[:])
        ops.append(
            {
                "pairs": pair_list,
                "powers": pow_list,
                "bases": base_list,
                "stageLen": length,
                "style": "DIT",
                "inverse": inverse,
            }
        )

    if inverse:
        current = [value / n for value in current]
        stages[-1] = current[:]

    return current, stages, ops


def run_dif_trace(x, inverse=False):
    n = len(x)
    check_power_of_two(n)

    current = x[:]
    stages = [current[:]]
    ops = []
    stage_count = int(math.log2(n))
    sign = +1 if inverse else -1

    for stage in range(1, stage_count + 1):
        length = 2 ** (stage_count - stage + 1)
        half = length // 2
        nxt = current[:]

        pair_list = []
        pow_list = []
        base_list = []

        for start in range(0, n, length):
            for offset in range(half):
                idx1 = start + offset
                idx2 = start + offset + half

                twiddle = cmath.exp(sign * 2j * math.pi * offset / length)
                a = current[idx1]
                b = current[idx2]

                nxt[idx1] = a + b
                nxt[idx2] = (a - b) * twiddle

                pair_list.append((idx1, idx2))
                pow_list.append(offset)
                base_list.append(length)

        current = nxt
        stages.append(current[:])
        ops.append(
            {
                "pairs": pair_list,
                "powers": pow_list,
                "bases": base_list,
                "stageLen": length,
                "style": "DIF",
                "inverse": inverse,
            }
        )

    bit_reversed = bitrev_indices(n)
    final_bit_reversed = current[:]
    output = [final_bit_reversed[index] for index in bit_reversed]

    if inverse:
        final_bit_reversed = [value / n for value in final_bit_reversed]
        output = [value / n for value in output]

    stages[-1] = final_bit_reversed[:]
    return output, stages, ops


def dft_reference(x, inverse=False):
    n = len(x)
    sign = +1 if inverse else -1
    scale = 1 / n if inverse else 1
    output = []

    for k in range(n):
        value = 0j
        for idx in range(n):
            value += x[idx] * cmath.exp(sign * 2j * math.pi * k * idx / n)
        output.append(scale * value)

    return output


def max_difference(lhs, rhs):
    return max(abs(a - b) for a, b in zip(lhs, rhs))


def twiddle_symbol(n, k):
    return "1" if k == 0 else f"W_{n}^{k}"


def short_complex_str(value):
    if abs(value.imag) < 1e-10:
        return f"{value.real:.3f}"
    return f"{value.real:.2f}{value.imag:+.2f}j"


def complex_full_str(value):
    if abs(value.imag) < 1e-10:
        return f"{value.real:.6f}"
    return f"{value.real:.6f} {value.imag:+.6f}j"


def latex_escape(text):
    replacements = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }
    return "".join(replacements.get(char, char) for char in str(text))


def complex_latex_str(value, digits=6):
    value = complex(value)
    real = 0.0 if abs(value.real) < 1e-10 else value.real
    imag = 0.0 if abs(value.imag) < 1e-10 else value.imag
    if abs(imag) < 1e-10:
        return f"{real:.{digits}f}"
    sign = "+" if imag >= 0 else "-"
    return f"{real:.{digits}f} {sign} {abs(imag):.{digits}f}\\,j"


def _latex_vector(values):
    return r"\left[" + r",\; ".join(complex_latex_str(value) for value in values) + r"\right]"


def _twiddle_numeric_value(base, power, inverse=False):
    sign = +1 if inverse else -1
    return cmath.exp(sign * 2j * math.pi * power / base)


def butterfly_details(stages, ops, stage_index, pair_index):
    if stage_index < 0 or stage_index >= len(ops):
        raise IndexError(f"Stage index out of range: {stage_index}")

    stage_info = ops[stage_index]
    pair_count = len(stage_info["pairs"])
    if pair_index < 0 or pair_index >= pair_count:
        raise IndexError(f"Pair index out of range: {pair_index}")

    idx_top, idx_bottom = stage_info["pairs"][pair_index]
    twiddle_base = stage_info["bases"][pair_index]
    twiddle_power = stage_info["powers"][pair_index]
    style = stage_info["style"].upper()

    state_in = stages[stage_index]
    state_out = stages[stage_index + 1]

    top_in = state_in[idx_top]
    bottom_in = state_in[idx_bottom]
    top_out = state_out[idx_top]
    bottom_out = state_out[idx_bottom]

    if style == "DIT":
        top_rule = "top = a + W * b"
        bottom_rule = "bottom = a - W * b"
    else:
        top_rule = "top = a + b"
        bottom_rule = "bottom = (a - b) * W"

    return {
        "stage_index": stage_index,
        "pair_index": pair_index,
        "style": style,
        "inverse": bool(stage_info.get("inverse")),
        "stage_length": stage_info["stageLen"],
        "indices": (idx_top, idx_bottom),
        "twiddle_base": twiddle_base,
        "twiddle_power": twiddle_power,
        "twiddle_label": twiddle_symbol(twiddle_base, twiddle_power),
        "top_in": top_in,
        "bottom_in": bottom_in,
        "top_out": top_out,
        "bottom_out": bottom_out,
        "top_rule": top_rule,
        "bottom_rule": bottom_rule,
    }


def _latex_stage_state_lines(stages, mode="full"):
    lines = []
    if mode == "summary":
        indices = [0, len(stages) - 1] if len(stages) > 1 else [0]
    else:
        indices = list(range(len(stages)))

    seen = set()
    for state_index in indices:
        if state_index in seen:
            continue
        seen.add(state_index)
        state_values = stages[state_index]
        heading = _state_heading(state_index, len(stages))
        vector_label = _latex_state_vector_label(state_index, len(stages))
        lines.extend(
            [
                rf"\paragraph{{{heading}}}",
                rf"\[ {vector_label} = {_latex_vector(state_values)} \]",
            ]
        )
    return lines


def _vector_report_line(label, values):
    rendered = ", ".join(complex_full_str(value) for value in values)
    return f"{label} = [{rendered}]"


def _stage_display_label(stage_index, stage_count):
    if stage_count > 0 and stage_index == stage_count - 1:
        return "Final Output"
    return f"S{stage_index}"


def _state_heading(state_index, state_count):
    if state_index == 0:
        return "Initial state"
    if state_count > 1 and state_index == state_count - 1:
        return "Final Output"
    return f"State after S{state_index - 1}"


def _state_vector_report_label(state_index, state_count):
    if state_count > 1 and state_index == state_count - 1:
        return "X"
    return f"s^({state_index})"


def _latex_state_vector_label(state_index, state_count):
    if state_count > 1 and state_index == state_count - 1:
        return r"\mathbf{X}"
    return rf"\mathbf{{s}}^{{({state_index})}}"


def _report_stage_state_lines(stages, mode="full"):
    lines = []
    if mode == "summary":
        indices = [0, len(stages) - 1] if len(stages) > 1 else [0]
    else:
        indices = list(range(len(stages)))

    seen = set()
    for state_index in indices:
        if state_index in seen:
            continue
        seen.add(state_index)
        heading = _state_heading(state_index, len(stages))
        lines.append(heading)
        lines.append(_vector_report_line(_state_vector_report_label(state_index, len(stages)), stages[state_index]))
        lines.append("")
    return lines


def _report_compact_pair_lines(stages, ops, stage_index, pair_index):
    info = butterfly_details(stages, ops, stage_index, pair_index)
    idx_top, idx_bottom = info["indices"]
    twiddle_value = _twiddle_numeric_value(
        info["twiddle_base"],
        info["twiddle_power"],
        inverse=info["inverse"],
    )
    top_value = complex_full_str(info["top_out"])
    bottom_value = complex_full_str(info["bottom_out"])

    if info["style"] == "DIT":
        equation = f"(s_{idx_top}^({stage_index + 1}), s_{idx_bottom}^({stage_index + 1})) = (a + Wb, a - Wb) = ({top_value}, {bottom_value})"
    else:
        equation = f"(s_{idx_top}^({stage_index + 1}), s_{idx_bottom}^({stage_index + 1})) = (a + b, (a - b)W) = ({top_value}, {bottom_value})"

    return [
        f"Pair {pair_index + 1}: indices ({idx_top}, {idx_bottom})",
        f"a = {complex_full_str(info['top_in'])} | b = {complex_full_str(info['bottom_in'])} | W = {complex_full_str(twiddle_value)}",
        equation,
        "",
    ]


def _report_full_pair_lines(stages, ops, stage_index, pair_index):
    info = butterfly_details(stages, ops, stage_index, pair_index)
    idx_top, idx_bottom = info["indices"]
    twiddle_value = _twiddle_numeric_value(
        info["twiddle_base"],
        info["twiddle_power"],
        inverse=info["inverse"],
    )
    twiddle_symbol_text = twiddle_symbol(info["twiddle_base"], info["twiddle_power"])
    lines = [
        f"Pair {pair_index + 1}: indices ({idx_top}, {idx_bottom})",
        f"a = s_{idx_top}^({stage_index}) = {complex_full_str(info['top_in'])}",
        f"b = s_{idx_bottom}^({stage_index}) = {complex_full_str(info['bottom_in'])}",
        f"W = {twiddle_symbol_text} = {complex_full_str(twiddle_value)}",
    ]

    if info["style"] == "DIT":
        lines.extend(
            [
                f"s_{idx_top}^({stage_index + 1}) = a + Wb = {complex_full_str(info['top_out'])}",
                f"s_{idx_bottom}^({stage_index + 1}) = a - Wb = {complex_full_str(info['bottom_out'])}",
            ]
        )
    else:
        lines.extend(
            [
                f"s_{idx_top}^({stage_index + 1}) = a + b = {complex_full_str(info['top_out'])}",
                f"s_{idx_bottom}^({stage_index + 1}) = (a - b)W = {complex_full_str(info['bottom_out'])}",
            ]
        )
    lines.append("")
    return lines


def build_fft_report_lines(payload, detail_level="Full Math", include_appendix=True):
    stages = payload["stages"]
    ops = payload["ops"]
    output = payload["X"]
    builtin = payload["builtin"]
    n = payload.get("n", len(output))
    tech = payload.get("tech", "FFT")
    input_signal = payload.get("input_signal", stages[0])
    left_order = payload.get("left_order", list(range(n)))
    right_order = payload.get("right_order", list(range(n)))
    max_diff_value = payload.get("max_diff", max_difference(output, builtin))
    detail_key = str(detail_level).strip().lower()
    if detail_key not in {"summary", "detailed", "full math"}:
        detail_key = "full math"

    lines = [
        f"FFT Mathematical Report: {tech}",
        "=" * 72,
        f"Technique: {tech}",
        f"N: {n}",
        f"Ordering rule: {order_description(tech)}",
        f"Detail level: {detail_level}",
        f"Stage appendix included: {'Yes' if include_appendix else 'No'}",
        f"Maximum difference versus reference DFT: {max_diff_value:.6e}",
        "",
        "Input Signal",
        "-" * 72,
        _vector_report_line("x", input_signal),
        "",
        "Visual Ordering",
        "-" * 72,
        f"Left labels  = {left_order}",
        f"Right labels = {right_order}",
        "",
        "Stage Overview",
        "-" * 72,
    ]

    for stage_index, stage_info in enumerate(ops):
        stage_label = _stage_display_label(stage_index, len(ops))
        lines.append(
            f"{stage_label}: stage length L = {stage_info['stageLen']} | butterfly pairs = {len(stage_info['pairs'])}"
        )
    lines.append("")

    if detail_key == "summary":
        lines.extend(["Key Stage States", "-" * 72])
        lines.extend(_report_stage_state_lines(stages, mode="summary"))
    else:
        lines.extend(["Stage States", "-" * 72])
        lines.extend(_report_stage_state_lines(stages, mode="full"))

    lines.extend(["Butterfly Computation", "-" * 72])
    if detail_key in {"detailed", "full math"}:
        for stage_index, stage_info in enumerate(ops):
            stage_label = _stage_display_label(stage_index, len(ops))
            lines.append(
                f"Stage {stage_label} | L = {stage_info['stageLen']} | pairs = {len(stage_info['pairs'])}"
            )
            lines.append("")
            for pair_index in range(len(stage_info["pairs"])):
                if detail_key == "full math":
                    lines.extend(_report_full_pair_lines(stages, ops, stage_index, pair_index))
                else:
                    lines.extend(_report_compact_pair_lines(stages, ops, stage_index, pair_index))
    else:
        lines.append("Detailed butterfly algebra is omitted in Summary mode. Enable Detailed or Full Math for per-pair derivations.")
        lines.append("")

    if include_appendix:
        lines.extend(["Stage-by-Stage Appendix", "-" * 72])
        for stage_index, stage_info in enumerate(ops):
            stage_label = _stage_display_label(stage_index, len(ops))
            lines.append(f"Appendix for Stage {stage_label}")
            lines.append(_vector_report_line(_state_vector_report_label(stage_index, len(stages)), stages[stage_index]))
            lines.append(_vector_report_line(_state_vector_report_label(stage_index + 1, len(stages)), stages[stage_index + 1]))
            lines.append("")
            for pair_index in range(len(stage_info["pairs"])):
                lines.extend(_report_compact_pair_lines(stages, ops, stage_index, pair_index))

    lines.extend(["Final Outputs", "-" * 72])
    for index, (value, reference) in enumerate(zip(output, builtin)):
        lines.append(
            f"X[{index}] = {complex_full_str(value)} | ref = {complex_full_str(reference)} | error = {abs(value - reference):.6e}"
        )
    lines.append("")
    lines.append("End of report")
    return lines


def _latex_compact_pair_lines(stages, ops, stage_index, pair_index):
    info = butterfly_details(stages, ops, stage_index, pair_index)
    idx_top, idx_bottom = info["indices"]
    twiddle_value = _twiddle_numeric_value(
        info["twiddle_base"],
        info["twiddle_power"],
        inverse=info["inverse"],
    )
    a_value = complex_latex_str(info["top_in"])
    b_value = complex_latex_str(info["bottom_in"])
    w_value = complex_latex_str(twiddle_value)
    top_value = complex_latex_str(info["top_out"])
    bottom_value = complex_latex_str(info["bottom_out"])

    if info["style"] == "DIT":
        equation = rf"\[ (s_{{{idx_top}}}^{{({stage_index + 1})}}, s_{{{idx_bottom}}}^{{({stage_index + 1})}}) = (a + Wb,\; a - Wb) = ({top_value},\; {bottom_value}) \]"
    else:
        equation = rf"\[ (s_{{{idx_top}}}^{{({stage_index + 1})}}, s_{{{idx_bottom}}}^{{({stage_index + 1})}}) = (a + b,\; (a - b)W) = ({top_value},\; {bottom_value}) \]"

    return [
        rf"\paragraph{{Pair {pair_index + 1}: indices $({idx_top}, {idx_bottom})$}}",
        rf"\[ a = {a_value}, \qquad b = {b_value}, \qquad W = {w_value} \]",
        equation,
    ]


def _latex_full_pair_lines(stages, ops, stage_index, pair_index):
    info = butterfly_details(stages, ops, stage_index, pair_index)
    idx_top, idx_bottom = info["indices"]
    twiddle_value = _twiddle_numeric_value(
        info["twiddle_base"],
        info["twiddle_power"],
        inverse=info["inverse"],
    )
    twiddle_symbol_text = (
        "1"
        if info["twiddle_power"] == 0
        else rf"W_{{{info['twiddle_base']}}}^{{{info['twiddle_power']}}}"
    )
    twiddle_exp = (
        rf"e^{{+j 2\pi \cdot {info['twiddle_power']} / {info['twiddle_base']}}}"
        if info["inverse"]
        else rf"e^{{-j 2\pi \cdot {info['twiddle_power']} / {info['twiddle_base']}}}"
    )
    a_value = complex_latex_str(info["top_in"])
    b_value = complex_latex_str(info["bottom_in"])
    w_value = complex_latex_str(twiddle_value)
    top_value = complex_latex_str(info["top_out"])
    bottom_value = complex_latex_str(info["bottom_out"])

    lines = [
        rf"\paragraph{{Pair {pair_index + 1}: indices $({idx_top}, {idx_bottom})$}}",
        rf"\[ a = s_{{{idx_top}}}^{{({stage_index})}} = {a_value}, \qquad b = s_{{{idx_bottom}}}^{{({stage_index})}} = {b_value} \]",
        rf"\[ W = {twiddle_symbol_text} = {twiddle_exp} = {w_value} \]",
    ]

    if info["style"] == "DIT":
        lines.extend(
            [
                rf"\[ s_{{{idx_top}}}^{{({stage_index + 1})}} = a + Wb = \left({a_value}\right) + \left({w_value}\right)\left({b_value}\right) = {top_value} \]",
                rf"\[ s_{{{idx_bottom}}}^{{({stage_index + 1})}} = a - Wb = \left({a_value}\right) - \left({w_value}\right)\left({b_value}\right) = {bottom_value} \]",
            ]
        )
    else:
        lines.extend(
            [
                rf"\[ s_{{{idx_top}}}^{{({stage_index + 1})}} = a + b = \left({a_value}\right) + \left({b_value}\right) = {top_value} \]",
                rf"\[ s_{{{idx_bottom}}}^{{({stage_index + 1})}} = (a - b)W = \left(\left({a_value}\right) - \left({b_value}\right)\right)\left({w_value}\right) = {bottom_value} \]",
            ]
        )
    return lines


def build_fft_latex_report(payload, detail_level="Full Math", diagram_path=None, include_appendix=True, spectrum_path=None):
    stages = payload["stages"]
    ops = payload["ops"]
    output = payload["X"]
    builtin = payload["builtin"]
    n = payload.get("n", len(output))
    tech = payload.get("tech", "FFT")
    input_signal = payload.get("input_signal", stages[0])
    left_order = payload.get("left_order", list(range(n)))
    right_order = payload.get("right_order", list(range(n)))
    max_diff_value = payload.get("max_diff", max_difference(output, builtin))
    detail_key = str(detail_level).strip().lower()
    if detail_key not in {"summary", "detailed", "full math"}:
        detail_key = "full math"
    diagram_enabled = bool(diagram_path)
    spectrum_enabled = bool(spectrum_path)
    safe_diagram_path = diagram_path.replace("\\", "/") if diagram_enabled else None
    safe_spectrum_path = spectrum_path.replace("\\", "/") if spectrum_enabled else None

    lines = [
        r"\documentclass[11pt]{article}",
        r"\usepackage[a4paper,margin=1in]{geometry}",
        r"\usepackage{amsmath}",
        r"\usepackage{amssymb}",
        r"\usepackage{array}",
        r"\usepackage{graphicx}",
        r"\usepackage{longtable}",
        r"\usepackage{booktabs}",
        r"\usepackage[T1]{fontenc}",
        r"\begin{document}",
        rf"\section*{{FFT Mathematical Report: \texttt{{{latex_escape(tech)}}}}}",
        r"",
        r"\subsection*{Run Summary}",
        r"\begin{itemize}",
        rf"  \item Technique: \texttt{{{latex_escape(tech)}}}",
        rf"  \item Size: $N = {n}$",
        rf"  \item Ordering rule: {latex_escape(order_description(tech))}",
        rf"  \item Detail level: {latex_escape(detail_level)}",
        rf"  \item Stage appendix included: {'Yes' if include_appendix else 'No'}",
        rf"  \item Diagram snapshot included: {'Yes' if diagram_enabled else 'No'}",
        rf"  \item Spectrum snapshot included: {'Yes' if spectrum_enabled else 'No'}",
        rf"  \item Maximum difference versus reference DFT: ${max_diff_value:.6e}$",
        r"\end{itemize}",
        r"\subsection*{Input Signal}",
        rf"\[ x = {_latex_vector(input_signal)} \]",
        r"\subsection*{Visual Ordering}",
        rf"\[ \text{{Left labels}} = {left_order}, \qquad \text{{Right labels}} = {right_order} \]",
    ]

    if diagram_enabled:
        lines.extend(
            [
                r"\subsection*{Diagram Snapshot}",
                r"\begin{center}",
                rf"\includegraphics[width=0.97\linewidth]{{{latex_escape(safe_diagram_path)}}}",
                r"\end{center}",
            ]
        )

    if spectrum_enabled:
        lines.extend(
            [
                r"\subsection*{Magnitude and Phase Spectrum}",
                r"\begin{center}",
                rf"\includegraphics[width=0.97\linewidth]{{{latex_escape(safe_spectrum_path)}}}",
                r"\end{center}",
            ]
        )

    lines.extend(
        [
            r"\subsection*{Stage Overview}",
            r"\begin{longtable}{@{}ccc@{}}",
            r"\toprule",
            r"Stage & Stage Length $L$ & Butterfly Pairs \\",
            r"\midrule",
            r"\endhead",
        ]
    )
    for stage_index, stage_info in enumerate(ops):
        stage_label = latex_escape(_stage_display_label(stage_index, len(ops)))
        lines.append(rf"\texttt{{{stage_label}}} & ${stage_info['stageLen']}$ & ${len(stage_info['pairs'])}$ \\")
    lines.extend(
        [
            r"\bottomrule",
            r"\end{longtable}",
        ]
    )

    if detail_key == "summary":
        lines.append(r"\subsection*{Key Stage States}")
        lines.extend(_latex_stage_state_lines(stages, mode="summary"))
    else:
        lines.append(r"\subsection*{Stage States}")
        lines.extend(_latex_stage_state_lines(stages, mode="full"))

    if detail_key in {"detailed", "full math"}:
        lines.append(r"\subsection*{Butterfly Computation}")
        for stage_index, stage_info in enumerate(ops):
            stage_label = latex_escape(_stage_display_label(stage_index, len(ops)))
            lines.extend(
                [
                    rf"\subsubsection*{{Stage {stage_label}}}",
                    rf"Stage length $L = {stage_info['stageLen']}$ with {len(stage_info['pairs'])} butterfly pairs.",
                ]
            )

            for pair_index in range(len(stage_info["pairs"])):
                if detail_key == "full math":
                    lines.extend(_latex_full_pair_lines(stages, ops, stage_index, pair_index))
                else:
                    lines.extend(_latex_compact_pair_lines(stages, ops, stage_index, pair_index))
    else:
        lines.extend(
            [
                r"\subsection*{Butterfly Computation}",
                r"Detailed butterfly algebra is omitted in Summary mode. Enable Detailed or Full Math for per-pair derivations.",
            ]
        )

    if include_appendix:
        lines.extend(
            [
                r"\appendix",
                r"\section*{Stage-by-Stage Appendix}",
            ]
        )
        for stage_index, stage_info in enumerate(ops):
            stage_label = latex_escape(_stage_display_label(stage_index, len(ops)))
            before_label = _latex_state_vector_label(stage_index, len(stages))
            after_label = _latex_state_vector_label(stage_index + 1, len(stages))
            lines.extend(
                [
                    rf"\subsection*{{Appendix for Stage {stage_label}}}",
                    rf"\[ {before_label} = {_latex_vector(stages[stage_index])} \]",
                    rf"\[ {after_label} = {_latex_vector(stages[stage_index + 1])} \]",
                ]
            )
            for pair_index in range(len(stage_info["pairs"])):
                lines.extend(_latex_compact_pair_lines(stages, ops, stage_index, pair_index))

    lines.extend(
        [
            r"\subsection*{Final Outputs}",
            r"\begin{longtable}{@{}r>{\raggedright\arraybackslash}p{0.28\linewidth}>{\raggedright\arraybackslash}p{0.28\linewidth}r@{}}",
            r"\toprule",
            r"$k$ & $X[k]$ & Reference DFT & $|error|$ \\",
            r"\midrule",
            r"\endhead",
        ]
    )
    for index, (value, reference) in enumerate(zip(output, builtin)):
        lines.append(
            rf"{index} & ${complex_latex_str(value)}$ & ${complex_latex_str(reference)}$ & ${abs(value - reference):.6e}$ \\"
        )
    lines.extend(
        [
            r"\bottomrule",
            r"\end{longtable}",
            r"\end{document}",
        ]
    )
    return "\n".join(lines) + "\n"


def order_description(technique):
    return TECHNIQUE_ORDER_DESCRIPTIONS.get(technique, "")


def run_fft_by_technique(x, technique):
    n = len(x)

    if technique == "DIT-FFT":
        output, stages, ops = run_dit_trace(x, inverse=False)
        builtin = dft_reference(x, inverse=False)
        left_order = bitrev_indices(n)
        right_order = list(range(n))
    elif technique == "DIF-FFT":
        output, stages, ops = run_dif_trace(x, inverse=False)
        builtin = dft_reference(x, inverse=False)
        left_order = list(range(n))
        right_order = bitrev_indices(n)
    elif technique == "IDIT-FFT":
        output, stages, ops = run_dit_trace(x, inverse=True)
        builtin = dft_reference(x, inverse=True)
        left_order = bitrev_indices(n)
        right_order = list(range(n))
    elif technique == "IDIF-FFT":
        output, stages, ops = run_dif_trace(x, inverse=True)
        builtin = dft_reference(x, inverse=True)
        left_order = list(range(n))
        right_order = bitrev_indices(n)
    else:
        raise ValueError(f"Unsupported technique: {technique}")

    return {
        "X": output,
        "stages": stages,
        "ops": ops,
        "builtin": builtin,
        "left_order": left_order,
        "right_order": right_order,
        "max_diff": max_difference(output, builtin),
    }
