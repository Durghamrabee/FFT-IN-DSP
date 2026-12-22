import math
import tkinter as tk
from tkinter import messagebox, ttk

import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from fft_core import complex_full_str
from fft_renderer import ButterflyDiagramRenderer, SpectrumRenderer


class FFTAppCompareMixin:
    def _close_compare_view(self):
        if self.compare_window is not None:
            try:
                self.compare_window.destroy()
            except tk.TclError:
                pass
        self.compare_window = None
        self.compare_renderers = {}
        self.compare_summary_var.set("Compare view is closed.")

    def _build_compare_window(self):
        if self.compare_window is not None and self.compare_window.winfo_exists():
            return

        window = tk.Toplevel(self.root)
        window.title("FFT Compare View")
        window.geometry("1320x760")
        window.minsize(1060, 640)
        window.configure(bg=self.ui["bg"])
        window.protocol("WM_DELETE_WINDOW", self._close_compare_view)
        self.compare_window = window
        self.compare_renderers = {}

        outer = ttk.Frame(window, style="Root.TFrame", padding=(16, 14, 16, 14))
        outer.pack(fill="both", expand=True)
        outer.grid_columnconfigure(0, weight=1)
        outer.grid_rowconfigure(1, weight=1)

        header = ttk.Frame(outer, style="Header.TFrame", padding=(14, 12))
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        header.grid_columnconfigure(0, weight=1)
        ttk.Label(
            header,
            text="FFT Comparison Workspace",
            style="HeaderTitle.TLabel",
        ).grid(row=0, column=0, sticky="w")
        ttk.Label(
            header,
            textvariable=self.compare_summary_var,
            style="HeaderMeta.TLabel",
            justify="left",
        ).grid(row=1, column=0, sticky="w", pady=(2, 0))
        ttk.Label(
            header,
            text="Diagram | Spectrum | Outputs",
            style="HeaderBadge.TLabel",
        ).grid(row=0, column=1, rowspan=2, sticky="e", padx=(12, 0))

        figures_host = ttk.Frame(outer, style="Root.TFrame")
        figures_host.grid(row=1, column=0, sticky="nsew")
        figures_host.grid_columnconfigure(0, weight=1, uniform="compare")
        figures_host.grid_columnconfigure(1, weight=1, uniform="compare")
        figures_host.grid_rowconfigure(0, weight=1)

        self._build_compare_slot(figures_host, "left", column=0)
        self._build_compare_slot(figures_host, "right", column=1)

    def _build_compare_slot(self, parent, slot_name, column):
        panel = ttk.Frame(parent, style="Panel.TFrame", padding=10)
        panel.grid(row=0, column=column, sticky="nsew", padx=(0, 8) if column == 0 else (8, 0))
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(1, weight=1)

        title_var = tk.StringVar(value="")
        meta_var = tk.StringVar(value="")
        header = ttk.Frame(panel, style="Panel.TFrame")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        header.grid_columnconfigure(0, weight=1)
        ttk.Label(header, textvariable=title_var, style="PanelStrong.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(header, textvariable=meta_var, style="PanelSmall.TLabel").grid(row=1, column=0, sticky="w", pady=(2, 0))

        notebook = ttk.Notebook(panel, style="Result.TNotebook")
        notebook.grid(row=1, column=0, sticky="nsew")

        diagram_tab = ttk.Frame(notebook, style="Panel.TFrame", padding=8)
        spectrum_tab = ttk.Frame(notebook, style="Panel.TFrame", padding=8)
        outputs_tab = ttk.Frame(notebook, style="Panel.TFrame", padding=8)
        notebook.add(diagram_tab, text="Diagram")
        notebook.add(spectrum_tab, text="Spectrum")
        notebook.add(outputs_tab, text="Outputs")

        diagram_tab.grid_columnconfigure(0, weight=1)
        diagram_tab.grid_rowconfigure(0, weight=1)
        diagram_fig = plt.Figure(figsize=(6.4, 4.7), dpi=100)
        diagram_axis = diagram_fig.add_subplot(111)
        diagram_fig.patch.set_facecolor(self.ui["canvas_bg"])
        diagram_canvas = FigureCanvasTkAgg(diagram_fig, master=diagram_tab)
        diagram_canvas.get_tk_widget().grid(row=0, column=0, sticky="nsew")
        diagram_renderer = ButterflyDiagramRenderer(diagram_fig, diagram_axis, diagram_canvas)

        spectrum_tab.grid_columnconfigure(0, weight=1)
        spectrum_tab.grid_rowconfigure(0, weight=1)
        spectrum_fig = plt.Figure(figsize=(6.4, 4.7), dpi=100)
        spectrum_axes = spectrum_fig.subplots(1, 2)
        spectrum_fig.patch.set_facecolor(self.ui["canvas_bg"])
        spectrum_canvas = FigureCanvasTkAgg(spectrum_fig, master=spectrum_tab)
        spectrum_canvas.get_tk_widget().grid(row=0, column=0, sticky="nsew")
        spectrum_renderer = SpectrumRenderer(spectrum_fig, spectrum_axes, spectrum_canvas)

        outputs_tab.grid_columnconfigure(0, weight=1)
        outputs_tab.grid_rowconfigure(0, weight=1)
        output_tree = ttk.Treeview(
            outputs_tab,
            columns=("k", "output", "magnitude", "phase", "reference", "error"),
            show="headings",
            height=14,
            style="Modern.Treeview",
        )
        headings = {
            "k": "k",
            "output": "Output",
            "magnitude": "|X(k)|",
            "phase": "Phase",
            "reference": "Reference",
            "error": "|error|",
        }
        widths = {
            "k": 44,
            "output": 150,
            "magnitude": 84,
            "phase": 84,
            "reference": 150,
            "error": 92,
        }
        for name, heading in headings.items():
            output_tree.heading(name, text=heading)
            output_tree.column(name, width=widths[name], anchor="center", stretch=name in {"output", "reference"})
        output_scroll = ttk.Scrollbar(outputs_tab, orient="vertical", command=output_tree.yview)
        output_tree.configure(yscrollcommand=output_scroll.set)
        output_tree.grid(row=0, column=0, sticky="nsew")
        output_scroll.grid(row=0, column=1, sticky="ns")

        self.compare_renderers[slot_name] = {
            "title_var": title_var,
            "meta_var": meta_var,
            "diagram_renderer": diagram_renderer,
            "spectrum_renderer": spectrum_renderer,
            "output_tree": output_tree,
            "notebook": notebook,
        }

    def _populate_compare_outputs(self, tree, payload):
        tree.delete(*tree.get_children())
        for index, (output_value, reference_value) in enumerate(zip(payload["X"], payload["builtin"])):
            magnitude = abs(output_value)
            phase = 0.0 if magnitude < 1e-10 else math.atan2(output_value.imag, output_value.real)
            tree.insert(
                "",
                "end",
                values=(
                    index,
                    complex_full_str(output_value),
                    f"{magnitude:.6g}",
                    f"{phase:.6g}",
                    complex_full_str(reference_value),
                    f"{abs(output_value - reference_value):.3e}",
                ),
            )

    def _refresh_compare_view(self):
        if self.compare_window is None or not self.compare_window.winfo_exists():
            return

        signal = None
        if self.last_run_payload is not None:
            signal = list(self.last_run_payload.get("input_signal", []))
        if signal is None:
            signal = self._current_signal()
        left_tech, right_tech = self._comparison_pair()
        active_stage = self._active_stage_for_render()
        payloads = {
            left_tech: self._run_payload_for_technique(signal, left_tech),
            right_tech: self._run_payload_for_technique(signal, right_tech),
        }
        slot_map = {"left": left_tech, "right": right_tech}

        for slot_name, tech in slot_map.items():
            slot = self.compare_renderers[slot_name]
            payload = payloads[tech]
            slot["title_var"].set(f"{tech} | max diff {payload['max_diff']:.3e}")
            slot["meta_var"].set(self._order_description(tech))
            slot["diagram_renderer"].draw_bookstyle_butterfly(
                payload["stages"],
                payload["ops"],
                tech,
                payload["n"],
                payload["left_order"],
                payload["right_order"],
                show_values=self.show_values_var.get(),
                show_twiddles=self.show_twiddles_var.get(),
                active_stage=active_stage,
            )
            slot["spectrum_renderer"].draw_spectrum(payload["X"], tech, payload["n"])
            self._populate_compare_outputs(slot["output_tree"], payload)

        compare_mode = "step-synced" if active_stage is not None else "full diagram"
        self.compare_summary_var.set(
            f"{left_tech} vs {right_tech} | N = {len(signal)} | compare mode: {compare_mode}"
        )

    def _open_compare_view(self):
        try:
            self._build_compare_window()
            self._refresh_compare_view()
            self.status_var.set(f"{self.tech_var.get()} | N = {self.n_var.get()} | Compare view updated.")
        except Exception as exc:
            messagebox.showerror("Compare View", str(exc))
