import cmath
import math
import os
import shutil
import subprocess
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

from fft_core import (
    build_fft_latex_report,
    butterfly_details,
    complex_latex_str,
    max_difference,
    order_description,
)


class FFTAppReportMixin:
    def _detect_latex_engine(self):
        for engine_name in ("pdflatex", "xelatex"):
            engine_path = shutil.which(engine_name)
            if engine_path:
                return engine_name, engine_path
        return None, None

    def _refresh_latex_engine_status(self):
        engine_name, engine_path = self._detect_latex_engine()
        self.report_engine_name = engine_name
        self.report_engine_path = engine_path
        if engine_name:
            self.report_engine_var.set(
                f"Built-in MathText PDF is ready. Optional LaTeX engine detected: {engine_name} | {engine_path}"
            )
        else:
            self.report_engine_var.set(
                "Built-in MathText PDF is ready. No LaTeX engine detected, so the report will still render equations without external LaTeX."
            )

    def _show_report_window(self):
        if self.report_window is not None and self.report_window.winfo_exists():
            self.report_window.deiconify()
            self.report_window.lift()
            return

        window = tk.Toplevel(self.root)
        window.title("Report Builder Status")
        window.geometry("980x640")
        window.minsize(820, 540)
        window.configure(bg=self.ui["bg"])
        window.protocol("WM_DELETE_WINDOW", window.withdraw)
        self.report_window = window

        outer = ttk.Frame(window, style="Root.TFrame", padding=(16, 14, 16, 14))
        outer.pack(fill="both", expand=True)
        outer.grid_columnconfigure(0, weight=1)
        outer.grid_rowconfigure(3, weight=1)

        summary_var = tk.StringVar(value="No report has been built yet.")
        paths_var = tk.StringVar(value="Paths: -")
        engine_var = tk.StringVar(value=self.report_engine_var.get())

        header = ttk.Frame(outer, style="Header.TFrame", padding=(14, 12))
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        header.grid_columnconfigure(0, weight=1)
        ttk.Label(
            header,
            text="Report Builder Status",
            style="HeaderTitle.TLabel",
        ).grid(row=0, column=0, sticky="w")
        ttk.Label(
            header,
            text="PDF | Images | LaTeX",
            style="HeaderBadge.TLabel",
        ).grid(row=0, column=1, sticky="e", padx=(12, 0))

        summary_card = ttk.Frame(outer, style="Panel.TFrame", padding=14)
        summary_card.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        summary_card.grid_columnconfigure(0, weight=1)
        ttk.Label(
            summary_card,
            textvariable=summary_var,
            style="PanelStrong.TLabel",
            justify="left",
        ).grid(row=0, column=0, sticky="ew")
        ttk.Label(
            summary_card,
            textvariable=engine_var,
            style="PanelSmall.TLabel",
            justify="left",
            wraplength=900,
        ).grid(row=1, column=0, sticky="ew", pady=(6, 0))

        files_card = ttk.LabelFrame(outer, text="Generated Files", padding=10, style="Card.TLabelframe")
        files_card.grid(row=2, column=0, sticky="ew", pady=(0, 10))
        files_card.grid_columnconfigure(0, weight=1)
        paths_text = tk.Text(
            files_card,
            height=4,
            bg=self.ui["panel_alt"],
            fg=self.ui["text"],
            insertbackground=self.ui["text"],
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground=self.ui["border"],
            wrap="word",
            font=self.ui_fonts["small"],
        )
        paths_text.grid(row=0, column=0, sticky="ew")
        paths_text.insert("1.0", "Paths: -")
        paths_text.configure(state="disabled")

        log_card = ttk.LabelFrame(outer, text="Build Log", padding=10, style="Card.TLabelframe")
        log_card.grid(row=3, column=0, sticky="nsew")
        log_card.grid_columnconfigure(0, weight=1)
        log_card.grid_rowconfigure(0, weight=1)
        log_text = tk.Text(
            log_card,
            bg=self.ui["panel_alt"],
            fg=self.ui["text"],
            insertbackground=self.ui["text"],
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground=self.ui["border"],
            wrap="word",
            font=self.ui_fonts["mono"],
        )
        log_text.grid(row=0, column=0, sticky="nsew")
        log_scroll = ttk.Scrollbar(log_card, orient="vertical", command=log_text.yview)
        log_scroll.grid(row=0, column=1, sticky="ns")
        log_text.configure(yscrollcommand=log_scroll.set)
        log_text.insert("1.0", "Build a report to see the generated files and compiler log here.\n")
        log_text.configure(state="disabled")

        self.report_status_widgets = {
            "summary_var": summary_var,
            "paths_var": paths_var,
            "engine_var": engine_var,
            "paths_text": paths_text,
            "log_text": log_text,
        }

    def _update_report_window(self, summary, paths=None, log_text="", engine_text=None):
        self._show_report_window()
        widgets = self.report_status_widgets
        widgets["summary_var"].set(summary)
        widgets["paths_var"].set(paths or "Paths: -")
        widgets["engine_var"].set(engine_text or self.report_engine_var.get())
        paths_widget = widgets.get("paths_text")
        if paths_widget is not None:
            paths_widget.configure(state="normal")
            paths_widget.delete("1.0", tk.END)
            paths_widget.insert("1.0", (paths or "Paths: -").replace(" | ", "\n"))
            paths_widget.configure(state="disabled")
        log_widget = widgets["log_text"]
        log_widget.configure(state="normal")
        log_widget.delete("1.0", tk.END)
        log_widget.insert("1.0", log_text or "No compiler log available.\n")
        log_widget.configure(state="disabled")

    def _math_value(self, value, digits=4):
        return complex_latex_str(value, digits=digits)

    def _math_vector_chunks(self, label, values, chunk_size=4):
        lines = []
        for start in range(0, len(values), chunk_size):
            chunk = values[start:start + chunk_size]
            rendered = r"\left[" + r",\; ".join(self._math_value(value) for value in chunk) + r"\right]"
            if len(values) <= chunk_size:
                chunk_label = label
            else:
                chunk_label = rf"{label}_{{{start}:{start + len(chunk) - 1}}}"
            lines.append(rf"{chunk_label} = {rendered}")
        return lines

    def _twiddle_math_symbol(self, base, power):
        if power == 0:
            return "1"
        return rf"W_{{{base}}}^{{{power}}}"

    def _twiddle_numeric_value(self, base, power, inverse=False):
        sign = +1 if inverse else -1
        return cmath.exp(sign * 2j * math.pi * power / base)

    def _write_direct_math_report_pdf(
        self,
        pdf_path,
        payload,
        detail_level,
        diagram_path=None,
        spectrum_path=None,
        include_appendix=True,
    ):
        stages = payload["stages"]
        ops = payload["ops"]
        output = payload["X"]
        reference = payload["builtin"]
        n = payload.get("n", len(output))
        tech = payload.get("tech", "FFT")
        input_signal = payload.get("input_signal", stages[0])
        max_diff_value = payload.get("max_diff", max_difference(output, reference))
        detail_key = str(detail_level).strip().lower()
        if detail_key not in {"summary", "detailed", "full math"}:
            detail_key = "full math"

        page_width = 8.27
        page_height = 11.69
        left = 0.07
        right = 0.93
        fig = None
        y = 0.0
        page_number = 0
        colors = {
            "ink": "#0f172a",
            "muted": "#475569",
            "blue": "#1d4ed8",
            "blue_dark": "#1e3a8a",
            "line": "#cbd5e1",
            "soft": "#f8fafc",
            "soft_blue": "#eff6ff",
            "green": "#047857",
        }

        def close_page(pdf):
            nonlocal fig
            if fig is not None:
                pdf.savefig(fig, bbox_inches="tight")
                plt.close(fig)
                fig = None

        def new_page(pdf):
            nonlocal fig, y, page_number
            close_page(pdf)
            page_number += 1
            fig = plt.Figure(figsize=(page_width, page_height), dpi=130)
            fig.patch.set_facecolor("white")
            ax = fig.add_axes([0, 0, 1, 1])
            ax.axis("off")
            ax.add_patch(
                plt.Rectangle(
                    (0, 0.922),
                    1,
                    0.078,
                    transform=fig.transFigure,
                    facecolor=colors["blue_dark"],
                    edgecolor="none",
                    clip_on=False,
                )
            )
            fig.text(left, 0.972, "FFT Mathematical Report", fontsize=16, fontweight="bold", ha="left", va="top", color="white")
            fig.text(left, 0.943, f"{tech} | N = {n} | Detail: {detail_level}", fontsize=9.5, ha="left", va="top", color="#dbeafe")
            fig.text(right, 0.972, f"Page {page_number}", fontsize=9, ha="right", va="top", color="#dbeafe")
            ax.plot([left, right], [0.910, 0.910], color=colors["line"], linewidth=0.8, transform=fig.transFigure, clip_on=False)
            y = 0.885

        def ensure_space(pdf, amount):
            nonlocal y
            if fig is None or y - amount < 0.055:
                new_page(pdf)

        def add_text(pdf, text, fontsize=9.2, color="#0f172a", weight="normal", gap=0.024, indent=0.0):
            nonlocal y
            ensure_space(pdf, gap + 0.005)
            fig.text(left + indent, y, text, fontsize=fontsize, fontweight=weight, ha="left", va="top", color=color)
            y -= gap

        def add_heading(pdf, text):
            nonlocal y
            ensure_space(pdf, 0.058)
            y -= 0.008
            ax = fig.axes[0]
            ax.add_patch(
                plt.Rectangle(
                    (left, y - 0.026),
                    right - left,
                    0.034,
                    transform=fig.transFigure,
                    facecolor=colors["soft_blue"],
                    edgecolor=colors["line"],
                    linewidth=0.5,
                    clip_on=False,
                )
            )
            fig.text(left + 0.012, y, text, fontsize=12, fontweight="bold", ha="left", va="top", color=colors["blue_dark"])
            y -= 0.045

        def add_math(pdf, expression, fontsize=9.6, gap=0.034, indent=0.018, boxed=False):
            nonlocal y
            ensure_space(pdf, gap + 0.006)
            if boxed:
                ax = fig.axes[0]
                ax.add_patch(
                    plt.Rectangle(
                        (left + indent - 0.008, y - gap + 0.006),
                        right - left - indent,
                        gap + 0.002,
                        transform=fig.transFigure,
                        facecolor=colors["soft"],
                        edgecolor=colors["line"],
                        linewidth=0.4,
                        clip_on=False,
                    )
                )
            fig.text(left + indent, y, f"${expression}$", fontsize=fontsize, ha="left", va="top", color=colors["ink"])
            y -= gap

        def add_rule(pdf):
            nonlocal y
            ensure_space(pdf, 0.020)
            ax = fig.axes[0]
            ax.plot([left, right], [y, y], color=colors["line"], linewidth=0.8, transform=fig.transFigure, clip_on=False)
            y -= 0.022

        def add_summary_cards(pdf):
            nonlocal y
            ensure_space(pdf, 0.120)
            card_gap = 0.014
            card_width = ((right - left) - 2 * card_gap) / 3
            cards = [
                ("Technique", tech, colors["blue_dark"]),
                ("FFT Size", f"N = {n}", colors["green"]),
                ("Max Error", f"{max_diff_value:.3e}", "#b45309"),
            ]
            ax = fig.axes[0]
            for idx, (title, value, color) in enumerate(cards):
                x = left + idx * (card_width + card_gap)
                ax.add_patch(
                    plt.Rectangle(
                        (x, y - 0.078),
                        card_width,
                        0.078,
                        transform=fig.transFigure,
                        facecolor=colors["soft"],
                        edgecolor=colors["line"],
                        linewidth=0.6,
                        clip_on=False,
                    )
                )
                fig.text(x + 0.012, y - 0.015, title, fontsize=8.4, color=colors["muted"], ha="left", va="top")
                fig.text(x + 0.012, y - 0.045, value, fontsize=12, fontweight="bold", color=color, ha="left", va="top")
            y -= 0.102

        def add_table(pdf, headers, rows, column_widths=None, fontsize=8.0):
            nonlocal y
            if not rows:
                return
            column_count = len(headers)
            if column_widths is None:
                column_widths = [(right - left) / column_count] * column_count
            row_height = 0.030
            header_height = 0.032
            total_width = sum(column_widths)

            def draw_header():
                nonlocal y
                ensure_space(pdf, header_height + row_height + 0.010)
                ax = fig.axes[0]
                ax.add_patch(
                    plt.Rectangle(
                        (left, y - header_height),
                        total_width,
                        header_height,
                        transform=fig.transFigure,
                        facecolor=colors["blue_dark"],
                        edgecolor=colors["blue_dark"],
                        linewidth=0.6,
                        clip_on=False,
                    )
                )
                x = left
                for header, width in zip(headers, column_widths):
                    fig.text(x + 0.006, y - 0.009, header, fontsize=8.0, fontweight="bold", color="white", ha="left", va="top")
                    x += width
                y -= header_height

            draw_header()
            ax = fig.axes[0]
            for row_index, row in enumerate(rows):
                if y - row_height < 0.060:
                    new_page(pdf)
                    draw_header()
                    ax = fig.axes[0]
                fill = "white" if row_index % 2 == 0 else colors["soft"]
                ax.add_patch(
                    plt.Rectangle(
                        (left, y - row_height),
                        total_width,
                        row_height,
                        transform=fig.transFigure,
                        facecolor=fill,
                        edgecolor=colors["line"],
                        linewidth=0.35,
                        clip_on=False,
                    )
                )
                x = left
                for value, width in zip(row, column_widths):
                    fig.text(x + 0.006, y - 0.008, value, fontsize=fontsize, color=colors["ink"], ha="left", va="top")
                    x += width
                y -= row_height
            y -= 0.012

        def add_cover_page(pdf):
            fig_cover = plt.Figure(figsize=(page_width, page_height), dpi=130)
            fig_cover.patch.set_facecolor("white")
            ax = fig_cover.add_axes([0, 0, 1, 1])
            ax.axis("off")
            ax.add_patch(
                plt.Rectangle(
                    (0, 0.72),
                    1,
                    0.28,
                    transform=fig_cover.transFigure,
                    facecolor=colors["blue_dark"],
                    edgecolor="none",
                    clip_on=False,
                )
            )
            ax.add_patch(
                plt.Rectangle(
                    (0.07, 0.13),
                    0.86,
                    0.52,
                    transform=fig_cover.transFigure,
                    facecolor=colors["soft"],
                    edgecolor=colors["line"],
                    linewidth=0.8,
                    clip_on=False,
                )
            )
            fig_cover.text(0.07, 0.90, "FFT IN DSP", fontsize=27, fontweight="bold", ha="left", va="top", color="white")
            fig_cover.text(0.07, 0.845, "Mathematical Report", fontsize=18, ha="left", va="top", color="#dbeafe")
            fig_cover.text(0.09, 0.59, f"Technique: {tech}", fontsize=15, fontweight="bold", color=colors["ink"], ha="left", va="top")
            fig_cover.text(0.09, 0.535, f"FFT Size: N = {n}", fontsize=13, color=colors["muted"], ha="left", va="top")
            fig_cover.text(0.09, 0.490, f"Detail Level: {detail_level}", fontsize=13, color=colors["muted"], ha="left", va="top")
            fig_cover.text(0.09, 0.445, f"Maximum Reference Error: {max_diff_value:.6e}", fontsize=13, color=colors["muted"], ha="left", va="top")
            fig_cover.text(0.09, 0.365, "Transform Formula", fontsize=12, fontweight="bold", color=colors["blue_dark"], ha="left", va="top")
            if tech.startswith("I"):
                formula = rf"$x[n]=\frac{{1}}{{{n}}}\sum_{{k=0}}^{{{n - 1}}}X[k]e^{{j2\pi kn/{n}}}$"
            else:
                formula = rf"$X[k]=\sum_{{n=0}}^{{{n - 1}}}x[n]e^{{-j2\pi kn/{n}}}$"
            fig_cover.text(0.09, 0.325, formula, fontsize=14, color=colors["ink"], ha="left", va="top")
            pdf.savefig(fig_cover, bbox_inches="tight")
            plt.close(fig_cover)

        def add_snapshot_page(pdf, image_path, page_title, page_label, footer_text):
            if not image_path or not os.path.exists(image_path):
                return

            snapshot_fig = plt.Figure(figsize=(page_width, page_height), dpi=130)
            snapshot_fig.patch.set_facecolor("white")
            image = plt.imread(image_path)
            ax_bg = snapshot_fig.add_axes([0, 0, 1, 1])
            ax_bg.axis("off")
            ax_bg.add_patch(
                plt.Rectangle(
                    (0, 0.922),
                    1,
                    0.078,
                    transform=snapshot_fig.transFigure,
                    facecolor=colors["blue_dark"],
                    edgecolor="none",
                    clip_on=False,
                )
            )
            snapshot_fig.text(left, 0.972, page_title, fontsize=16, fontweight="bold", ha="left", va="top", color="white")
            snapshot_fig.text(left, 0.943, f"{tech} | N = {n}", fontsize=9.5, color="#dbeafe", ha="left", va="top")
            snapshot_fig.text(right, 0.972, page_label, fontsize=9, color="#dbeafe", ha="right", va="top")

            frame_x = 0.065
            frame_y = 0.085
            frame_w = 0.87
            frame_h = 0.815
            ax_bg.add_patch(
                plt.Rectangle(
                    (frame_x, frame_y),
                    frame_w,
                    frame_h,
                    transform=snapshot_fig.transFigure,
                    facecolor=colors["soft"],
                    edgecolor=colors["line"],
                    linewidth=0.8,
                    clip_on=False,
                )
            )

            image_height, image_width = image.shape[:2]
            image_aspect = image_width / image_height if image_height else 1
            frame_aspect = frame_w / frame_h
            padding = 0.035
            max_w = frame_w - 2 * padding
            max_h = frame_h - 2 * padding
            if image_aspect >= frame_aspect:
                plot_w = max_w
                plot_h = plot_w / image_aspect
            else:
                plot_h = max_h
                plot_w = plot_h * image_aspect
            plot_x = frame_x + (frame_w - plot_w) / 2
            plot_y = frame_y + (frame_h - plot_h) / 2

            ax = snapshot_fig.add_axes([plot_x, plot_y, plot_w, plot_h])
            ax.axis("off")
            ax.imshow(image)
            ax_bg.add_patch(
                plt.Rectangle(
                    (plot_x, plot_y),
                    plot_w,
                    plot_h,
                    transform=snapshot_fig.transFigure,
                    facecolor="none",
                    edgecolor="#94a3b8",
                    linewidth=0.6,
                    clip_on=False,
                )
            )
            snapshot_fig.text(
                0.5,
                0.055,
                footer_text,
                fontsize=8.8,
                color=colors["muted"],
                ha="center",
                va="top",
            )
            pdf.savefig(snapshot_fig, bbox_inches="tight")
            plt.close(snapshot_fig)

        def add_vector(pdf, label, values, chunk_size=4):
            for line in self._math_vector_chunks(label, values, chunk_size=chunk_size):
                add_math(pdf, line, fontsize=8.7, gap=0.031)

        def add_butterfly_pair(pdf, stage_index, pair_index, compact=False):
            info = butterfly_details(stages, ops, stage_index, pair_index)
            idx_top, idx_bottom = info["indices"]
            base = info["twiddle_base"]
            power = info["twiddle_power"]
            is_final_inverse_stage = info["inverse"] and stage_index == len(ops) - 1
            scale_prefix = rf"\frac{{1}}{{{n}}}" if is_final_inverse_stage else None
            a_value = self._math_value(info["top_in"])
            b_value = self._math_value(info["bottom_in"])
            w_value = self._math_value(self._twiddle_numeric_value(base, power, inverse=info["inverse"]))
            top_value = self._math_value(info["top_out"])
            bottom_value = self._math_value(info["bottom_out"])
            symbol = self._twiddle_math_symbol(base, power)

            add_text(
                pdf,
                f"Pair {pair_index + 1}: indices ({idx_top}, {idx_bottom})",
                fontsize=8.6,
                color="#334155",
                gap=0.020,
                indent=0.012,
            )
            add_math(
                pdf,
                rf"a=s_{{{idx_top}}}^{{({stage_index})}}={a_value}\quad b=s_{{{idx_bottom}}}^{{({stage_index})}}={b_value}\quad W={symbol}={w_value}",
                fontsize=8.5,
                gap=0.030,
                boxed=True,
            )

            if info["style"] == "DIT":
                top_rule = "a+Wb"
                bottom_rule = "a-Wb"
                top_substitution = rf"\left({a_value}\right)+\left({w_value}\right)\left({b_value}\right)"
                bottom_substitution = rf"\left({a_value}\right)-\left({w_value}\right)\left({b_value}\right)"
            else:
                top_rule = "a+b"
                bottom_rule = r"\left(a-b\right)W"
                top_substitution = rf"\left({a_value}\right)+\left({b_value}\right)"
                bottom_substitution = rf"\left(\left({a_value}\right)-\left({b_value}\right)\right)\left({w_value}\right)"

            if scale_prefix:
                top_rule = rf"{scale_prefix}\left({top_rule}\right)"
                bottom_rule = rf"{scale_prefix}\left({bottom_rule}\right)"
                top_substitution = rf"{scale_prefix}\left({top_substitution}\right)"
                bottom_substitution = rf"{scale_prefix}\left({bottom_substitution}\right)"

            if compact:
                add_math(
                    pdf,
                    rf"\left(s_{{{idx_top}}}^{{({stage_index + 1})}},s_{{{idx_bottom}}}^{{({stage_index + 1})}}\right)=\left({top_rule},\;{bottom_rule}\right)=\left({top_value},\;{bottom_value}\right)",
                    fontsize=8.3,
                    gap=0.031,
                    boxed=True,
                )
            else:
                add_math(
                    pdf,
                    rf"s_{{{idx_top}}}^{{({stage_index + 1})}}={top_substitution}={top_value}",
                    fontsize=8.25,
                    gap=0.031,
                    boxed=True,
                )
                add_math(
                    pdf,
                    rf"s_{{{idx_bottom}}}^{{({stage_index + 1})}}={bottom_substitution}={bottom_value}",
                    fontsize=8.25,
                    gap=0.034,
                    boxed=True,
                )

        with PdfPages(pdf_path) as pdf:
            add_cover_page(pdf)
            new_page(pdf)
            add_summary_cards(pdf)

            add_heading(pdf, "Transform Definition")
            if tech.startswith("I"):
                add_math(pdf, rf"x[n]=\frac{{1}}{{{n}}}\sum_{{k=0}}^{{{n - 1}}}X[k]e^{{j2\pi kn/{n}}}", boxed=True)
            else:
                add_math(pdf, rf"X[k]=\sum_{{n=0}}^{{{n - 1}}}x[n]e^{{-j2\pi kn/{n}}}", boxed=True)
            add_text(pdf, f"Ordering rule: {order_description(tech)}", fontsize=8.8, color="#475569")

            add_heading(pdf, "Input Signal")
            add_vector(pdf, "x", input_signal, chunk_size=4)

            add_heading(pdf, "Stage Overview")
            overview_rows = []
            for stage_index, stage_info in enumerate(ops):
                stage_label = "Final" if stage_index == len(ops) - 1 else f"S{stage_index}"
                overview_rows.append([stage_label, str(stage_info["stageLen"]), str(len(stage_info["pairs"])), stage_info["style"]])
            add_table(pdf, ["Stage", "L", "Pairs", "Style"], overview_rows, column_widths=[0.18, 0.14, 0.16, 0.18], fontsize=8.2)

            add_heading(pdf, "Stage States")
            if detail_key == "summary":
                state_indices = [0, len(stages) - 1] if len(stages) > 1 else [0]
            else:
                state_indices = list(range(len(stages)))
            for state_index in state_indices:
                label = "X" if state_index == len(stages) - 1 else rf"s^{{({state_index})}}"
                title = "Final Output" if state_index == len(stages) - 1 else f"State {state_index}"
                add_text(pdf, title, fontsize=8.8, color="#334155", weight="bold", gap=0.020)
                add_vector(pdf, label, stages[state_index], chunk_size=4)

            add_heading(pdf, "Butterfly Computation")
            if detail_key == "summary":
                add_text(pdf, "Per-pair derivations are omitted in Summary mode.", fontsize=9, color="#475569")
            else:
                compact = detail_key == "detailed"
                for stage_index, stage_info in enumerate(ops):
                    stage_label = "Final Output" if stage_index == len(ops) - 1 else f"S{stage_index}"
                    add_text(
                        pdf,
                        f"Stage {stage_label} | L = {stage_info['stageLen']}",
                        fontsize=9.4,
                        color="#1e3a8a",
                        weight="bold",
                        gap=0.025,
                    )
                    for pair_index in range(len(stage_info["pairs"])):
                        add_butterfly_pair(pdf, stage_index, pair_index, compact=compact)

            add_heading(pdf, "Final Outputs")
            output_rows = []
            for index, (value, ref_value) in enumerate(zip(output, reference)):
                output_rows.append(
                    [
                        str(index),
                        self._math_value(value),
                        self._math_value(ref_value),
                        f"{abs(value - ref_value):.3e}",
                    ]
                )
            add_table(
                pdf,
                ["k", "FFT output", "Reference", "|error|"],
                output_rows,
                column_widths=[0.08, 0.30, 0.30, 0.16],
                fontsize=7.8,
            )

            if include_appendix and detail_key != "summary":
                add_heading(pdf, "Compact Appendix")
                for stage_index, stage_info in enumerate(ops):
                    stage_label = "Final Output" if stage_index == len(ops) - 1 else f"S{stage_index}"
                    add_text(pdf, f"Appendix for Stage {stage_label}", fontsize=9.2, color="#1e3a8a", weight="bold", gap=0.025)
                    for pair_index in range(len(stage_info["pairs"])):
                        add_butterfly_pair(pdf, stage_index, pair_index, compact=True)

            close_page(pdf)

            add_snapshot_page(
                pdf,
                diagram_path,
                "FFT Diagram Snapshot",
                "Diagram",
                "Centered rendered butterfly diagram from the current workspace.",
            )
            add_snapshot_page(
                pdf,
                spectrum_path,
                "Magnitude and Phase Spectrum",
                "Spectrum",
                "Centered magnitude and phase spectrum generated from the final output.",
            )

    def _sanitize_report_stem(self, stem):
        safe = "".join(char if char.isalnum() or char in "-_" else "_" for char in stem)
        safe = safe.strip("_")
        return safe or "fft_report"

    def _build_report_package(self):
        if not self.last_run_payload:
            messagebox.showinfo("Build Report", "Run the FFT first, then build the report package.")
            return

        self._refresh_latex_engine_status()

        payload = dict(self.last_run_payload)
        default_name = f"{payload['tech'].replace('-', '_')}_N{payload['n']}_report.pdf"
        pdf_path = filedialog.asksaveasfilename(
            title="Build Report Package",
            defaultextension=".pdf",
            initialfile=default_name,
            filetypes=[("PDF Document", "*.pdf")],
        )
        if not pdf_path:
            return

        output_dir = os.path.dirname(pdf_path) or os.getcwd()
        pdf_filename = os.path.basename(pdf_path)
        stem = os.path.splitext(pdf_filename)[0]
        asset_stem = self._sanitize_report_stem(stem)
        diagram_filename = f"{asset_stem}_diagram.png"
        spectrum_filename = f"{asset_stem}_spectrum.png"
        diagram_path = os.path.join(output_dir, diagram_filename)
        spectrum_path = os.path.join(output_dir, spectrum_filename)
        tex_path = os.path.splitext(pdf_path)[0] + "_latex.tex"
        latex_companion_pdf_path = os.path.splitext(pdf_path)[0] + "_latex.pdf"
        include_diagram = self.report_include_diagram_var.get()
        include_appendix = self.report_include_appendix_var.get()
        detail_level = self.report_detail_var.get()
        export_latex_companion = self.report_auto_compile_var.get()

        log_lines = [
            f"Technique: {payload['tech']}",
            f"Size N: {payload['n']}",
            f"Detail level: {detail_level}",
            f"Include result snapshots: {include_diagram}",
            f"Include appendix: {include_appendix}",
            f"Direct PDF output: True",
            f"Export LaTeX companion: {export_latex_companion}",
            "",
        ]

        self._update_report_window(
            summary="Preparing report package...",
            paths=f"PDF target: {pdf_path}",
            log_text="\n".join(log_lines).strip() + "\n",
        )

        try:
            if include_diagram:
                self.fig.savefig(diagram_path, dpi=220, bbox_inches="tight")
                log_lines.append(f"Saved diagram snapshot: {diagram_path}")
                self.spectrum_fig.savefig(spectrum_path, dpi=220, bbox_inches="tight")
                log_lines.append(f"Saved spectrum snapshot: {spectrum_path}")
            else:
                diagram_path = None
                spectrum_path = None
                log_lines.append("Result snapshots skipped by report settings.")

            self._write_direct_math_report_pdf(
                pdf_path,
                payload,
                detail_level=detail_level,
                diagram_path=diagram_path,
                spectrum_path=spectrum_path,
                include_appendix=include_appendix,
            )
            log_lines.append(f"Wrote rendered MathText PDF report: {pdf_path}")

            summary = "Rendered mathematical PDF report built successfully."
            engine_text = self.report_engine_var.get()
            if export_latex_companion:
                report_text = build_fft_latex_report(
                    payload,
                    detail_level=detail_level,
                    diagram_path=(os.path.basename(diagram_path) if diagram_path else None),
                    spectrum_path=(os.path.basename(spectrum_path) if spectrum_path else None),
                    include_appendix=include_appendix,
                )
                with open(tex_path, "w", encoding="utf-8") as report_file:
                    report_file.write(report_text)
                log_lines.append(f"Wrote LaTeX companion source: {tex_path}")

                if self.report_engine_name:
                    log_lines.append("")
                    log_lines.append(f"Running optional LaTeX companion compiler: {self.report_engine_name}")
                    command = [
                        self.report_engine_name,
                        "-interaction=nonstopmode",
                        "-halt-on-error",
                        os.path.basename(tex_path),
                    ]
                    result = subprocess.run(
                        command,
                        cwd=output_dir,
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                    )
                    compiler_output = (result.stdout or "") + ("\n" + result.stderr if result.stderr else "")
                    if compiler_output.strip():
                        log_lines.append(compiler_output.strip())

                    generated_latex_pdf = os.path.splitext(tex_path)[0] + ".pdf"
                    if result.returncode == 0 and os.path.exists(generated_latex_pdf):
                        if os.path.abspath(generated_latex_pdf) != os.path.abspath(latex_companion_pdf_path):
                            try:
                                if os.path.exists(latex_companion_pdf_path):
                                    os.remove(latex_companion_pdf_path)
                                os.replace(generated_latex_pdf, latex_companion_pdf_path)
                            except OSError:
                                latex_companion_pdf_path = generated_latex_pdf
                        else:
                            latex_companion_pdf_path = generated_latex_pdf
                        log_lines.append(f"Generated LaTeX companion PDF: {latex_companion_pdf_path}")
                    else:
                        log_lines.append(f"LaTeX companion compilation failed with return code {result.returncode}.")
                else:
                    log_lines.append("No LaTeX engine detected. The companion .tex file was exported without compilation.")
            else:
                log_lines.append("LaTeX companion export is disabled.")

            paths = [f"PDF: {pdf_path}"]
            if include_diagram and diagram_path:
                paths.append(f"Diagram: {diagram_path}")
            if include_diagram and spectrum_path:
                paths.append(f"Spectrum: {spectrum_path}")
            if export_latex_companion and os.path.exists(tex_path):
                paths.append(f"TeX: {tex_path}")
            if export_latex_companion and os.path.exists(latex_companion_pdf_path):
                paths.append(f"LaTeX PDF: {latex_companion_pdf_path}")
            self._update_report_window(
                summary=summary,
                paths=" | ".join(paths),
                log_text="\n".join(log_lines).strip() + "\n",
                engine_text=engine_text,
            )
            self._update_status(saved_path=pdf_path, saved_kind="Math PDF report")
        except Exception as exc:
            log_lines.append("")
            log_lines.append(f"Build failed: {exc}")
            self._update_report_window(
                summary="Report build failed.",
                paths=f"PDF target: {pdf_path}",
                log_text="\n".join(log_lines).strip() + "\n",
            )
            messagebox.showerror("Build Report", str(exc))

    def _export_latex_report(self):
        self._build_report_package()
