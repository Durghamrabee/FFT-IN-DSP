import csv
import math
import os
import random
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import matplotlib

matplotlib.use("TkAgg")

from fft_app_compare import FFTAppCompareMixin
from fft_app_layout import FFTAppLayoutMixin
from fft_app_reporting import FFTAppReportMixin
from fft_core import (
    butterfly_details,
    complex_full_str,
    max_difference,
    order_description,
    run_fft_by_technique,
)


class FFTButterflyApp(FFTAppReportMixin, FFTAppCompareMixin, FFTAppLayoutMixin):
    def __init__(self, root):
        self.root = root
        self.root.title("FFT IN DSP")
        self.root.geometry("1280x760")
        self.root.minsize(1180, 680)
        self.root.configure(bg="#0b1020")

        self.tech_map = {
            "DIT-FFT": 1,
            "DIF-FFT": 2,
            "IDIT-FFT": 3,
            "IDIF-FFT": 4,
        }

        self.valid_sizes = [2, 4, 8, 16, 32]
        self.value_entries = []
        self.last_run_payload = None
        self.current_stage_index = 0
        self.selected_butterfly = None
        self.drag_context = None
        self.compare_window = None
        self.compare_renderers = {}
        self.compare_summary_var = tk.StringVar(value="Compare view is closed.")
        self.report_window = None
        self.report_status_widgets = {}

        self.show_values_var = tk.BooleanVar(value=True)
        self.show_twiddles_var = tk.BooleanVar(value=True)
        self.step_mode_var = tk.BooleanVar(value=False)
        self.report_detail_var = tk.StringVar(value="Full Math")
        self.report_include_diagram_var = tk.BooleanVar(value=True)
        self.report_include_appendix_var = tk.BooleanVar(value=True)
        self.report_auto_compile_var = tk.BooleanVar(value=True)
        self.mode_hint_var = tk.StringVar()
        self.vector_input_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Ready. Enter samples, then run the FFT.")
        self.result_box_title_var = tk.StringVar(value="Final FFT Outputs")
        self.result_box_meta_var = tk.StringVar(value="Awaiting first run")
        self.result_box_error_var = tk.StringVar(value="Max difference: -")
        self.stage_focus_var = tk.StringVar(value="Mode: full diagram")
        self.preset_var = tk.StringVar(value="Ramp")
        self.inspector_title_var = tk.StringVar(value="Butterfly Inspector")
        self.inspector_meta_var = tk.StringVar(value="Click a butterfly to inspect it. Drag inside the plot to pan.")
        self.inspector_inputs_var = tk.StringVar(value="Inputs: -")
        self.inspector_outputs_var = tk.StringVar(value="Outputs: -")
        self.inspector_rule_var = tk.StringVar(value="Rule: -")
        self.report_engine_var = tk.StringVar(value="LaTeX engine: checking...")

        self._build_ui()
        self._rebuild_inputs()
        self._update_mode_hint()
        self._set_results_placeholder()
        self._draw_placeholder()
        self._update_stage_focus_text()
        self._refresh_latex_engine_status()

    def _order_description(self, tech):
        return order_description(tech)

    def _update_mode_hint(self):
        tech = self.tech_var.get()
        n = self.n_var.get()
        self.mode_hint_var.set(f"{tech} | N = {n} | {self._order_description(tech)}")

    def _update_status(self, max_diff=None, saved_path=None, saved_kind="Diagram"):
        tech = self.tech_var.get()
        n = self.n_var.get()

        if saved_path:
            self.status_var.set(f"{tech} | N = {n} | {saved_kind} saved as {os.path.basename(saved_path)}")
            return

        if max_diff is None:
            self.status_var.set(f"{tech} | N = {n} | Ready to run.")
            return

        self.status_var.set(f"{tech} | N = {n} | Max difference vs reference = {max_diff:.3e}")

    def _set_inspector_placeholder(self):
        self.inspector_title_var.set("Butterfly Inspector")
        self.inspector_meta_var.set("Click a butterfly to inspect it. Drag inside the plot to pan.")
        self.inspector_inputs_var.set("Inputs: -")
        self.inspector_outputs_var.set("Outputs: -")
        self.inspector_rule_var.set("Rule: -")

    def _update_inspector_from_selection(self):
        if not self.last_run_payload or self.selected_butterfly is None:
            self._set_inspector_placeholder()
            return

        stage_index, pair_index = self.selected_butterfly
        try:
            info = butterfly_details(
                self.last_run_payload["stages"],
                self.last_run_payload["ops"],
                stage_index,
                pair_index,
            )
        except (IndexError, KeyError):
            self.selected_butterfly = None
            self._set_inspector_placeholder()
            return

        tech = self.last_run_payload["tech"]
        idx_top, idx_bottom = info["indices"]
        twiddle = info["twiddle_label"]
        self.inspector_title_var.set(
            f"Butterfly {self._stage_display_label(stage_index)} | Pair {pair_index + 1} | {tech}"
        )
        self.inspector_meta_var.set(
            f"Indices ({idx_top}, {idx_bottom}) | stage length = {info['stage_length']} | twiddle = {twiddle}"
        )
        self.inspector_inputs_var.set(
            f"Inputs: a = {complex_full_str(info['top_in'])} | b = {complex_full_str(info['bottom_in'])}"
        )
        self.inspector_outputs_var.set(
            f"Outputs: top = {complex_full_str(info['top_out'])} | bottom = {complex_full_str(info['bottom_out'])}"
        )
        self.inspector_rule_var.set(f"Rule: {info['top_rule']} ; {info['bottom_rule']}")

    def _current_signal(self):
        return [self._parse_complex(entry.get()) for entry in self.value_entries]

    def _run_payload_for_technique(self, signal, tech):
        payload = run_fft_by_technique(signal, tech)
        payload["tech"] = tech
        payload["n"] = len(signal)
        payload["input_signal"] = list(signal)
        return payload

    def _comparison_pair(self):
        tech = self.tech_var.get()
        if tech.startswith("ID"):
            return ("IDIT-FFT", "IDIF-FFT")
        return ("DIT-FFT", "DIF-FFT")

    def _stage_count(self):
        if not self.last_run_payload:
            return 0
        return len(self.last_run_payload["ops"])

    def _stage_display_label(self, stage_index):
        stage_count = self._stage_count()
        if stage_count > 0 and stage_index == stage_count - 1:
            return "Final Output"
        return f"S{stage_index}"

    def _active_stage_for_render(self):
        if not self.step_mode_var.get() or not self.last_run_payload:
            return None
        stage_count = self._stage_count()
        if stage_count == 0:
            return None
        return max(0, min(self.current_stage_index, stage_count - 1))

    def _sync_stage_buttons(self):
        stage_count = self._stage_count()
        has_stages = stage_count > 0 and self.step_mode_var.get()

        if has_stages and self.current_stage_index > 0:
            self.prev_stage_button.state(["!disabled"])
        else:
            self.prev_stage_button.state(["disabled"])

        if has_stages and self.current_stage_index < stage_count - 1:
            self.next_stage_button.state(["!disabled"])
        else:
            self.next_stage_button.state(["disabled"])

        self._refresh_stage_step_buttons()

    def _clear_stage_step_buttons(self):
        if not hasattr(self, "stage_steps_frame"):
            return
        for widget in self.stage_steps_frame.winfo_children():
            widget.destroy()

    def _refresh_stage_step_buttons(self):
        if not hasattr(self, "stage_steps_frame"):
            return

        self._clear_stage_step_buttons()
        stage_count = self._stage_count()
        if stage_count == 0:
            ttk.Label(
                self.stage_steps_frame,
                text="Run FFT to enable stage steps.",
                style="PanelSmall.TLabel",
            ).grid(row=0, column=0, sticky="w")
            return

        for column in range(stage_count + 1):
            self.stage_steps_frame.grid_columnconfigure(column, weight=1, uniform="stage_steps")

        all_style = "ActiveStage.TButton" if not self.step_mode_var.get() else "Stage.TButton"
        ttk.Button(
            self.stage_steps_frame,
            text="A",
            style=all_style,
            command=self._show_all_stages,
            width=2,
        ).grid(row=0, column=0, sticky="ew", padx=(0, 4))

        for stage_index in range(stage_count):
            style = (
                "ActiveStage.TButton"
                if self.step_mode_var.get() and stage_index == self.current_stage_index
                else "Stage.TButton"
            )
            label = "F" if stage_index == stage_count - 1 else str(stage_index)
            ttk.Button(
                self.stage_steps_frame,
                text=label,
                style=style,
                command=lambda index=stage_index: self._jump_to_stage(index),
                width=2,
            ).grid(row=0, column=stage_index + 1, sticky="ew", padx=(4, 0))

    def _update_stage_focus_text(self):
        if not self.last_run_payload:
            if self.step_mode_var.get():
                self.stage_focus_var.set("Step mode is ready | run FFT to navigate stages")
            else:
                self.stage_focus_var.set("Mode: full diagram")
            self._sync_stage_buttons()
            return

        if not self.step_mode_var.get():
            self.stage_focus_var.set("Mode: full diagram | every stage is visible")
            self._sync_stage_buttons()
            return

        ops = self.last_run_payload["ops"]
        stage = ops[self.current_stage_index]
        pair_count = len(stage["pairs"])
        length = stage["stageLen"]
        focus_label = self._stage_display_label(self.current_stage_index)
        self.stage_focus_var.set(
            f"Step mode | Focus {focus_label} | butterfly pairs = {pair_count} | stage length = {length}"
        )
        self._sync_stage_buttons()

    def _set_stage(self, stage_index):
        stage_count = self._stage_count()
        if stage_count == 0:
            self.current_stage_index = 0
            self._update_stage_focus_text()
            return

        self.current_stage_index = max(0, min(stage_index, stage_count - 1))
        self._update_stage_focus_text()
        self._redraw_last_diagram()

    def _toggle_step_mode(self):
        self._update_stage_focus_text()
        self._redraw_last_diagram()

    def _show_all_stages(self):
        self.step_mode_var.set(False)
        self._update_stage_focus_text()
        self._redraw_last_diagram()

    def _jump_to_stage(self, stage_index):
        self.step_mode_var.set(True)
        self._set_stage(stage_index)

    def _previous_stage(self):
        self._set_stage(self.current_stage_index - 1)

    def _next_stage(self):
        self._set_stage(self.current_stage_index + 1)

    def _format_input_value(self, value):
        value = complex(value)
        value = complex(
            0.0 if abs(value.real) < 1e-10 else value.real,
            0.0 if abs(value.imag) < 1e-10 else value.imag,
        )
        if abs(value.imag) < 1e-10:
            rounded = round(value.real)
            if abs(value.real - rounded) < 1e-10:
                return str(int(rounded))
            return f"{value.real:.6f}".rstrip("0").rstrip(".")

        real_part = f"{value.real:.6f}".rstrip("0").rstrip(".")
        imag_abs = f"{abs(value.imag):.6f}".rstrip("0").rstrip(".")
        sign = "+" if value.imag >= 0 else "-"
        return f"{real_part}{sign}{imag_abs}j"

    def _apply_preset(self):
        preset_name = self.preset_var.get()
        n = int(self.n_var.get())

        if preset_name == "Impulse":
            values = ["1" if idx == 0 else "0" for idx in range(n)]
        elif preset_name == "All Ones":
            values = ["1" for _ in range(n)]
        elif preset_name == "Alternating":
            values = ["1" if idx % 2 == 0 else "-1" for idx in range(n)]
        elif preset_name == "Sine":
            values = [
                self._format_input_value(math.sin(2 * math.pi * idx / n))
                for idx in range(n)
            ]
        elif preset_name == "Cosine":
            values = [
                self._format_input_value(math.cos(2 * math.pi * idx / n))
                for idx in range(n)
            ]
        elif preset_name == "Complex Tone":
            values = [
                self._format_input_value(
                    complex(math.cos(2 * math.pi * idx / n), math.sin(2 * math.pi * idx / n))
                )
                for idx in range(n)
            ]
        elif preset_name == "Random":
            values = [str(random.randint(-4, 4)) for _ in range(n)]
        else:
            values = [str(idx + 1) for idx in range(n)]

        for entry, value in zip(self.value_entries, values):
            entry.delete(0, tk.END)
            entry.insert(0, value)

        self._reset_workspace_view()
        self._update_status()

    def _widget_blocks_app_scroll(self, widget):
        if widget is None:
            return False

        direct_blockers = {
            self.canvas.get_tk_widget(),
            self.spectrum_canvas.get_tk_widget(),
            self.input_canvas,
            self.result_cards_canvas,
        }
        if widget in direct_blockers:
            return True

        return widget.winfo_class() in {"Text", "Entry", "TCombobox", "Listbox", "Spinbox"}

    def _widget_is_inside(self, widget, parent):
        while widget is not None:
            if widget == parent:
                return True
            widget = getattr(widget, "master", None)
        return False

    def _scroll_app_by_units(self, units):
        if hasattr(self, "setup_view") and self.setup_view.grid_info():
            app_canvas = getattr(self, "app_canvas", None)
        elif hasattr(self, "about_view") and self.about_view.grid_info():
            app_canvas = getattr(self, "about_canvas", None)
        else:
            app_canvas = None

        if app_canvas is not None:
            app_canvas.yview_scroll(units, "units")

    def _scroll_result_side_if_needed(self, widget, units):
        side_canvas = getattr(self, "result_side_canvas", None)
        side_content = getattr(self, "result_side_content", None)
        if side_canvas is None or side_content is None:
            return False
        if hasattr(self, "results_view") and not self.results_view.grid_info():
            return False
        if widget == side_canvas or self._widget_is_inside(widget, side_content):
            side_canvas.yview_scroll(units, "units")
            return True
        return False

    def _on_app_mousewheel(self, event):
        if event.delta != 0:
            units = -1 if event.delta > 0 else 1
            if self._scroll_result_side_if_needed(event.widget, units):
                return

        if self._widget_blocks_app_scroll(event.widget):
            return

        if event.delta == 0:
            return

        self._scroll_app_by_units(units)

    def _on_app_mousewheel_linux(self, event):
        if event.num == 4 and self._scroll_result_side_if_needed(event.widget, -1):
            return
        if event.num == 5 and self._scroll_result_side_if_needed(event.widget, 1):
            return

        if self._widget_blocks_app_scroll(event.widget):
            return

        if event.num == 4:
            self._scroll_app_by_units(-1)
        elif event.num == 5:
            self._scroll_app_by_units(1)

    def _reset_workspace_view(self):
        self.last_run_payload = None
        self.current_stage_index = 0
        self.selected_butterfly = None
        self._set_results_placeholder()
        self._update_stage_focus_text()
        self._draw_placeholder()
        if hasattr(self, "_show_setup_view"):
            self._show_setup_view()
        if self.compare_window is not None and self.compare_window.winfo_exists():
            self.compare_summary_var.set(
                "Main workspace was reset. Press Compare to refresh with the new signal."
            )

    def _draw_placeholder(self):
        self.renderer.draw_placeholder()
        if hasattr(self, "spectrum_renderer"):
            self.spectrum_renderer.draw_placeholder()

    def _redraw_last_diagram(self):
        if not self.last_run_payload:
            self._update_stage_focus_text()
            self._update_status()
            return

        payload = self.last_run_payload
        current_xlim, current_ylim = self.renderer.current_view_limits()
        self.renderer.draw_bookstyle_butterfly(
            payload["stages"],
            payload["ops"],
            payload["tech"],
            payload["n"],
            payload["left_order"],
            payload["right_order"],
            show_values=self.show_values_var.get(),
            show_twiddles=self.show_twiddles_var.get(),
            active_stage=self._active_stage_for_render(),
            selected_pair=self.selected_butterfly,
        )
        if hasattr(self, "spectrum_renderer"):
            self.spectrum_renderer.draw_spectrum(payload["X"], payload["tech"], payload["n"])
        self.renderer.apply_view_limits(current_xlim, current_ylim)
        self._update_inspector_from_selection()
        if self.compare_window is not None and self.compare_window.winfo_exists():
            self._refresh_compare_view()
        self._update_stage_focus_text()
        self._update_status(max_diff=payload["max_diff"])

    def _zoom_in_view(self):
        self.renderer.zoom(0.85)

    def _zoom_out_view(self):
        self.renderer.zoom(1.18)

    def _reset_plot_view(self):
        self.renderer.reset_view()

    def _on_plot_scroll(self, event):
        if event.inaxes is not self.ax:
            return

        factor = 0.85 if getattr(event, "step", 0) > 0 or event.button == "up" else 1.18
        self.renderer.zoom(factor, center=(event.xdata, event.ydata))

    def _on_plot_button_press(self, event):
        if event.inaxes is not self.ax or event.button != 1 or not self.last_run_payload:
            return

        self.drag_context = {
            "pixel_x": event.x,
            "pixel_y": event.y,
            "xdata": event.xdata,
            "ydata": event.ydata,
            "xlim": self.ax.get_xlim(),
            "ylim": self.ax.get_ylim(),
            "moved": False,
        }

    def _on_plot_motion(self, event):
        if not self.drag_context or event.inaxes is not self.ax:
            return
        if event.xdata is None or event.ydata is None:
            return

        dx_pixels = abs(event.x - self.drag_context["pixel_x"])
        dy_pixels = abs(event.y - self.drag_context["pixel_y"])
        if dx_pixels + dy_pixels < 6:
            return

        self.drag_context["moved"] = True
        delta_x = event.xdata - self.drag_context["xdata"]
        delta_y = event.ydata - self.drag_context["ydata"]
        xlim = self.drag_context["xlim"]
        ylim = self.drag_context["ylim"]
        self.renderer.apply_view_limits(
            (xlim[0] - delta_x, xlim[1] - delta_x),
            (ylim[0] - delta_y, ylim[1] - delta_y),
        )

    def _on_plot_button_release(self, event):
        if not self.drag_context:
            return

        was_drag = self.drag_context["moved"]
        self.drag_context = None

        if was_drag:
            self.status_var.set(f"{self.tech_var.get()} | N = {self.n_var.get()} | View panned.")
            return

        if event.inaxes is not self.ax:
            return

        self._select_butterfly_at(event.xdata, event.ydata)

    def _select_butterfly_at(self, x, y):
        if not self.last_run_payload:
            return

        match = self.renderer.find_butterfly_at(x, y)
        if match is None:
            self.selected_butterfly = None
            self._update_inspector_from_selection()
            self._redraw_last_diagram()
            return

        self.selected_butterfly = (match["stage"], match["pair_index"])
        if self.step_mode_var.get():
            self.current_stage_index = match["stage"]
        self._update_inspector_from_selection()
        self._redraw_last_diagram()

    def _save_png(self):
        if not self.last_run_payload:
            messagebox.showinfo("Save Image", "Run the FFT first, then save the visible result as an image.")
            return

        payload = self.last_run_payload
        figure, export_kind, suffix = self._visible_export_figure()
        initial_name = f"{payload['tech'].replace('-', '_')}_N{payload['n']}_{suffix}.png"
        path = filedialog.asksaveasfilename(
            title=f"Save {export_kind}",
            defaultextension=".png",
            initialfile=initial_name,
            filetypes=[("PNG Image", "*.png")],
        )
        if not path:
            return

        figure.savefig(path, dpi=220, bbox_inches="tight")
        self._update_status(saved_path=path, saved_kind=f"{export_kind} PNG")

    def _save_pdf(self):
        if not self.last_run_payload:
            messagebox.showinfo("Save PDF", "Run the FFT first, then export the visible result as a PDF.")
            return

        payload = self.last_run_payload
        figure, export_kind, suffix = self._visible_export_figure()
        initial_name = f"{payload['tech'].replace('-', '_')}_N{payload['n']}_{suffix}.pdf"
        path = filedialog.asksaveasfilename(
            title=f"Save {export_kind} PDF",
            defaultextension=".pdf",
            initialfile=initial_name,
            filetypes=[("PDF Document", "*.pdf")],
        )
        if not path:
            return

        figure.savefig(path, format="pdf", bbox_inches="tight")
        self._update_status(saved_path=path, saved_kind=f"{export_kind} PDF")

    def _visible_export_figure(self):
        if hasattr(self, "result_notebook") and self.result_notebook.select() == str(self.spectrum_tab):
            return self.spectrum_fig, "Spectrum", "spectrum"
        return self.fig, "Diagram", "diagram"

    def _export_results_csv(self):
        if not self.last_run_payload:
            messagebox.showinfo("Export CSV", "Run the FFT first, then export the results.")
            return

        payload = self.last_run_payload
        initial_name = f"{payload['tech'].replace('-', '_')}_N{payload['n']}_results.csv"
        path = filedialog.asksaveasfilename(
            title="Export Results CSV",
            defaultextension=".csv",
            initialfile=initial_name,
            filetypes=[("CSV File", "*.csv")],
        )
        if not path:
            return

        with open(path, "w", newline="", encoding="utf-8") as csv_file:
            writer = csv.writer(csv_file)
            writer.writerow(["technique", payload["tech"]])
            writer.writerow(["N", payload["n"]])
            writer.writerow([])
            writer.writerow(
                [
                    "k",
                    "output_real",
                    "output_imag",
                    "reference_real",
                    "reference_imag",
                    "abs_error",
                ]
            )
            for idx, (output_value, reference_value) in enumerate(zip(payload["X"], payload["builtin"])):
                writer.writerow(
                    [
                        idx,
                        f"{output_value.real:.12f}",
                        f"{output_value.imag:.12f}",
                        f"{reference_value.real:.12f}",
                        f"{reference_value.imag:.12f}",
                        f"{abs(output_value - reference_value):.12e}",
                    ]
                )

        self._update_status(saved_path=path, saved_kind="CSV export")

    def _export_latex_report(self):
        self._build_report_package()

    def _on_size_change(self, event=None):
        self._rebuild_inputs()
        self._update_mode_hint()
        self._reset_workspace_view()
        self._update_status()

    def _on_tech_change(self, event=None):
        self._update_mode_hint()
        self._reset_workspace_view()
        self._update_status()

    def _rebuild_inputs(self):
        for widget in self.inputs_container.winfo_children():
            widget.destroy()

        self.value_entries.clear()
        n = int(self.n_var.get())
        if n <= 8:
            column_count = 1
        elif n <= 16:
            column_count = 2
        else:
            column_count = 4
        rows_per_column = math.ceil(n / column_count)

        for column in range(4):
            self.inputs_container.grid_columnconfigure(column, weight=0, uniform="")
        for column in range(column_count):
            self.inputs_container.grid_columnconfigure(column, weight=1, uniform="input_cols")

        for index in range(n):
            column = index // rows_per_column
            row_index = index % rows_per_column

            row = ttk.Frame(self.inputs_container, style="Panel.TFrame")
            row.grid(
                row=row_index,
                column=column,
                sticky="ew",
                padx=(0, 12 if column < column_count - 1 else 0),
                pady=4,
            )
            row.grid_columnconfigure(1, weight=1)

            ttk.Label(row, text=f"x({index})", style="Panel.TLabel", width=5).grid(
                row=0,
                column=0,
                sticky="w",
                padx=(0, 10),
            )

            entry = ttk.Entry(row, width=18, style="Compact.TEntry")
            entry.grid(row=0, column=1, sticky="ew")
            entry.insert(0, "0")
            self.value_entries.append(entry)

    def _fill_example(self):
        n = int(self.n_var.get())
        for index, entry in enumerate(self.value_entries):
            entry.delete(0, tk.END)
            entry.insert(0, str(index + 1 if index < n else 0))
        self._reset_workspace_view()
        self._update_status()

    def _clear_inputs(self):
        for entry in self.value_entries:
            entry.delete(0, tk.END)
            entry.insert(0, "0")
        self._reset_workspace_view()
        self._update_status()

    def _vector_input_parts(self, text):
        cleaned = text.strip()
        if cleaned.startswith(("[", "(", "{")) and cleaned.endswith(("]", ")", "}")):
            cleaned = cleaned[1:-1]
        cleaned = cleaned.replace(";", ",")
        if not cleaned.strip():
            return []
        if "," in cleaned:
            return [part.strip() for part in cleaned.split(",") if part.strip()]
        return [part.strip() for part in cleaned.split() if part.strip()]

    def _apply_vector_input(self):
        parts = self._vector_input_parts(self.vector_input_var.get())
        n = int(self.n_var.get())
        if len(parts) != n:
            messagebox.showerror(
                "Parse Vector",
                f"Enter exactly {n} values for N = {n}. Received {len(parts)} values.",
            )
            return

        try:
            values = [self._parse_complex(part) for part in parts]
        except ValueError as exc:
            messagebox.showerror("Parse Vector", str(exc))
            return

        for entry, value in zip(self.value_entries, values):
            entry.delete(0, tk.END)
            entry.insert(0, self._format_input_value(value))

        self._reset_workspace_view()
        self.status_var.set(f"{self.tech_var.get()} | N = {n} | Parsed {n} vector samples.")

    def _parse_complex(self, text):
        text = text.strip().replace("i", "j")
        if not text:
            return 0j
        try:
            return complex(text)
        except Exception as exc:
            raise ValueError(f"Invalid complex value: {text}") from exc

    def _run(self):
        try:
            n = int(self.n_var.get())
            signal = self._current_signal()
            tech = self.tech_var.get()
            payload = self._run_payload_for_technique(signal, tech)
            self.show_results(payload["X"], payload["builtin"], payload["stages"])
            self.last_run_payload = payload
            self.current_stage_index = 0
            self.selected_butterfly = None
            self._update_inspector_from_selection()
            self._update_stage_focus_text()
            if hasattr(self, "_show_results_view"):
                self._show_results_view()
                self.root.update_idletasks()
            self.renderer.draw_bookstyle_butterfly(
                payload["stages"],
                payload["ops"],
                tech,
                n,
                payload["left_order"],
                payload["right_order"],
                show_values=self.show_values_var.get(),
                show_twiddles=self.show_twiddles_var.get(),
                active_stage=self._active_stage_for_render(),
                selected_pair=self.selected_butterfly,
            )
            if hasattr(self, "spectrum_renderer"):
                self.spectrum_renderer.draw_spectrum(payload["X"], tech, n)
            if hasattr(self, "result_notebook"):
                self.result_notebook.select(self.diagram_tab)
            if self.compare_window is not None and self.compare_window.winfo_exists():
                self._refresh_compare_view()
            self._update_status(max_diff=payload["max_diff"])
        except Exception as exc:
            messagebox.showerror("Error", str(exc))

    def show_results(self, X, builtin, stages=None):
        tech = self.tech_var.get()
        n = self.n_var.get()
        max_diff = max_difference(X, builtin)
        self._update_result_box(tech, n, X, max_diff)
        return max_diff

    def _update_result_box(self, tech, n, X, max_diff):
        self.result_box_title_var.set(f"{tech} Output Cards")
        self.result_box_meta_var.set(f"N = {n} | {len(X)} final frequency bins | {self._order_description(tech)}")
        self.result_box_error_var.set(f"Max difference: {max_diff:.6e}")
        self._populate_result_cards(X)


def main():
    root = tk.Tk()
    icon_path = Path(__file__).resolve().parents[1] / "assets" / "app.ico"
    if icon_path.exists():
        try:
            root.iconbitmap(default=str(icon_path))
        except Exception:
            pass
    FFTButterflyApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
