import math

from fft_core import short_complex_str, twiddle_symbol


CHART_COLORS = {
    "canvas": "#fbfcfe",
    "text": "#111214",
    "muted": "#667085",
    "line": "#111214",
    "grid": "#e8edf2",
    "border": "#d7dde5",
    "accent": "#2f6df6",
    "marker": "#111214",
}


class ButterflyDiagramRenderer:
    def __init__(self, fig, ax, canvas):
        self.fig = fig
        self.ax = ax
        self.canvas = canvas
        self.home_xlim = None
        self.home_ylim = None
        self.butterfly_regions = []

    def _capture_home_view(self):
        self.home_xlim = self.ax.get_xlim()
        self.home_ylim = self.ax.get_ylim()

    def has_home_view(self):
        return self.home_xlim is not None and self.home_ylim is not None

    def current_view_limits(self):
        return self.ax.get_xlim(), self.ax.get_ylim()

    def apply_view_limits(self, xlim, ylim):
        self.ax.set_xlim(xlim)
        self.ax.set_ylim(ylim)
        self.canvas.draw()

    def pan(self, delta_x, delta_y):
        x0, x1 = self.ax.get_xlim()
        y0, y1 = self.ax.get_ylim()
        self.ax.set_xlim(x0 - delta_x, x1 - delta_x)
        self.ax.set_ylim(y0 - delta_y, y1 - delta_y)
        self.canvas.draw()

    def reset_view(self):
        if not self.has_home_view():
            return
        self.ax.set_xlim(self.home_xlim)
        self.ax.set_ylim(self.home_ylim)
        self.canvas.draw()

    def zoom(self, factor, center=None):
        x0, x1 = self.ax.get_xlim()
        y0, y1 = self.ax.get_ylim()

        if center is None:
            cx = (x0 + x1) / 2
            cy = (y0 + y1) / 2
        else:
            cx, cy = center
            if cx is None:
                cx = (x0 + x1) / 2
            if cy is None:
                cy = (y0 + y1) / 2

        new_xlim = (cx + (x0 - cx) * factor, cx + (x1 - cx) * factor)
        new_ylim = (cy + (y0 - cy) * factor, cy + (y1 - cy) * factor)
        self.ax.set_xlim(new_xlim)
        self.ax.set_ylim(new_ylim)
        self.canvas.draw()

    def draw_placeholder(self):
        self.butterfly_regions = []
        self.ax.clear()
        self.ax.set_facecolor(CHART_COLORS["canvas"])
        self.fig.patch.set_facecolor(CHART_COLORS["canvas"])
        self.ax.axis("off")
        self.ax.text(
            0.5,
            0.60,
            "FFT Butterfly Workspace",
            transform=self.ax.transAxes,
            ha="center",
            va="center",
            fontsize=20,
            fontweight="bold",
            color=CHART_COLORS["text"],
        )
        self.ax.text(
            0.5,
            0.48,
            "Choose a technique, enter x(n), then press Run FFT.",
            transform=self.ax.transAxes,
            ha="center",
            va="center",
            fontsize=11,
            color=CHART_COLORS["muted"],
        )
        self._capture_home_view()
        self.fig.tight_layout(pad=1.2)
        self.canvas.draw()

    def draw_sum_circle(self, x, y, rx, ry, line_color="black", text_color="black", linewidth=1.0, alpha=1.0):
        th = [2 * math.pi * t / 120 for t in range(121)]
        xs = [x + rx * math.cos(t) for t in th]
        ys = [y + ry * math.sin(t) for t in th]
        self.ax.plot(xs, ys, linewidth=linewidth, color=line_color, alpha=alpha)
        self.ax.text(x, y, "+", ha="center", va="center", fontsize=8, fontweight="bold", color=text_color, alpha=alpha)

    def draw_clean_arrow_segment(self, x1, y1, x2, y2, color="black", linewidth=1.0, alpha=1.0):
        self.ax.plot([x1, x2], [y1, y2], linewidth=linewidth, color=color, alpha=alpha)
        if abs(y2 - y1) < 1e-12:
            dx = x2 - x1
            xa = x1 + 0.62 * dx
            da = 0.14 * dx
            self.ax.arrow(
                xa,
                y1,
                da,
                0,
                head_width=0.12,
                head_length=max(0.08, abs(da) * 0.25),
                fc=color,
                ec=color,
                length_includes_head=True,
                linewidth=max(0.8, linewidth * 0.8),
                alpha=alpha,
            )

    def find_butterfly_at(self, x, y):
        if x is None or y is None:
            return None

        best_match = None
        best_score = None
        for region in self.butterfly_regions:
            rx = max(region["radius_x"], 1e-9)
            ry = max(region["radius_y"], 1e-9)
            dx = (x - region["center_x"]) / rx
            dy = (y - region["center_y"]) / ry
            score = dx * dx + dy * dy
            if score > 1.25:
                continue
            if best_score is None or score < best_score:
                best_match = region
                best_score = score

        return None if best_match is None else dict(best_match)

    def draw_bookstyle_butterfly(
        self,
        stages,
        ops,
        mode_name,
        n,
        left_order,
        right_order,
        show_values=True,
        show_twiddles=True,
        active_stage=None,
        selected_pair=None,
    ):
        self.butterfly_regions = []
        self.ax.clear()
        ax = self.ax
        ax.set_facecolor(CHART_COLORS["canvas"])
        self.fig.patch.set_facecolor(CHART_COLORS["canvas"])

        nStages = len(stages) - 1

        if n <= 8:
            xGap, yGap = 3.7, 2.25
            nodeFont, labelFont, midFont, twFont = 8, 12, 10, 10
            mid_stride = 1
            io_stride = 1
            value_stride = 1
            circle_rx = circle_ry = 0.16
            marker_size = 3.5
        elif n == 16:
            xGap, yGap = 4.0, 1.50
            nodeFont, labelFont, midFont, twFont = 6.8, 10, 8, 8
            mid_stride = 2
            io_stride = 1
            value_stride = 1 if active_stage is not None else 2
            circle_rx = circle_ry = 0.145
            marker_size = 3.1
        else:
            xGap, yGap = 4.2, 0.95
            nodeFont, labelFont, midFont, twFont = 5.4, 8.8, 6.2, 6.1
            mid_stride = 4
            io_stride = 2
            value_stride = 1 if active_stage is not None else 4
            circle_rx = circle_ry = 0.13
            marker_size = 2.8

        leftMargin = 2.4
        Xc = [leftMargin + s * xGap for s in range(nStages + 1)]
        Yc = [k * yGap for k in range(n)]
        accent = CHART_COLORS["accent"]
        compact_mode = n >= 16

        ax.set_xlim(0, Xc[-1] + 4.2)
        ax.set_ylim(Yc[-1] + 1.5, -1.5)
        ax.axis("off")

        for s in range(1, nStages):
            xv = Xc[s] - 0.45
            separator_alpha = 1.0 if active_stage is None or active_stage in (s - 1, s) else 0.20
            ax.plot(
                [xv, xv],
                [Yc[0] - 0.8, Yc[-1] + 0.8],
                linestyle="--",
                linewidth=0.8,
                color=CHART_COLORS["border"],
                alpha=separator_alpha,
            )

        for state_index in range(1, nStages):
            stage_alpha = 1.0 if active_stage is None or active_stage == state_index - 1 else 0.28
            ax.text(
                Xc[state_index],
                Yc[0] - 1.05,
                f"S{state_index - 1}",
                fontsize=labelFont,
                ha="center",
                va="bottom",
                fontweight="bold",
                alpha=stage_alpha,
            )

        output_alpha = 1.0 if active_stage is None or active_stage == nStages - 1 else 0.28
        ax.text(
            Xc[-1],
            Yc[0] - 1.05,
            "Output",
            fontsize=max(8, labelFont - 1),
            ha="center",
            va="bottom",
            fontweight="bold",
            color=CHART_COLORS["muted"],
            alpha=output_alpha,
        )

        for s in range(1, nStages):
            state_alpha = 1.0 if active_stage is None or active_stage in (s - 1, s) else 0.24
            for k in range(n):
                if compact_mode and (k % mid_stride != 0) and k not in (0, n - 1):
                    continue
                ax.text(Xc[s] - 0.18, Yc[k] - 0.22, f"s_{k}", fontsize=midFont, ha="left", alpha=state_alpha)

        for s in range(nStages):
            thisPairs = ops[s]["pairs"]
            thisPow = ops[s]["powers"]
            thisBase = ops[s]["bases"]
            style = ops[s]["style"]
            is_active_stage = active_stage is None or active_stage == s
            stage_alpha = 1.0 if is_active_stage else 0.12
            stage_lw = 1.35 if is_active_stage else 0.8

            xL = Xc[s]
            xR = Xc[s + 1]
            xNode = xL + 0.50 * (xR - xL)

            for p, pair in enumerate(thisPairs):
                i1, i2 = pair
                y1 = Yc[i1]
                y2 = Yc[i2]
                is_selected_pair = selected_pair == (s, p)
                pair_alpha = 1.0 if is_selected_pair else stage_alpha
                pair_lw = stage_lw + 0.85 if is_selected_pair else stage_lw
                pair_color = accent if is_selected_pair else CHART_COLORS["line"]
                label_color = accent if is_selected_pair else CHART_COLORS["line"]

                self.draw_clean_arrow_segment(xL, y1, xNode - 0.18, y1, color=pair_color, linewidth=pair_lw, alpha=pair_alpha)
                self.draw_clean_arrow_segment(xL, y2, xNode - 0.18, y2, color=pair_color, linewidth=pair_lw, alpha=pair_alpha)

                ax.plot([xL, xNode - 0.18], [y1, y2], linewidth=pair_lw, color=pair_color, alpha=pair_alpha)
                ax.plot([xL, xNode - 0.18], [y2, y1], linewidth=pair_lw, color=pair_color, alpha=pair_alpha)

                self.draw_sum_circle(
                    xNode,
                    y1,
                    circle_rx,
                    circle_ry,
                    line_color=pair_color,
                    text_color=label_color,
                    linewidth=pair_lw,
                    alpha=pair_alpha,
                )
                self.draw_sum_circle(
                    xNode,
                    y2,
                    circle_rx,
                    circle_ry,
                    line_color=pair_color,
                    text_color=label_color,
                    linewidth=pair_lw,
                    alpha=pair_alpha,
                )

                self.draw_clean_arrow_segment(xNode + 0.18, y1, xR, y1, color=pair_color, linewidth=pair_lw, alpha=pair_alpha)
                self.draw_clean_arrow_segment(xNode + 0.18, y2, xR, y2, color=pair_color, linewidth=pair_lw, alpha=pair_alpha)

                labelW = twiddle_symbol(thisBase[p], thisPow[p])
                self.butterfly_regions.append(
                    {
                        "stage": s,
                        "pair_index": p,
                        "center_x": xNode,
                        "center_y": (y1 + y2) / 2,
                        "radius_x": max(0.9, 0.34 * (xR - xL)),
                        "radius_y": max(0.45, 0.42 * abs(y2 - y1)),
                    }
                )

                if show_twiddles:
                    if style.upper() == "DIT":
                        ax.text((xL + xNode) / 2, y1 - 0.30, "1", fontsize=twFont, ha="center", alpha=pair_alpha, color=label_color)
                        ax.text((xL + xNode) / 2, y2 - 0.30, labelW, fontsize=twFont, ha="center", alpha=pair_alpha, color=label_color)
                    else:
                        ax.text((xNode + xR) / 2, y1 - 0.30, "1", fontsize=twFont, ha="center", alpha=pair_alpha, color=label_color)
                        ax.text((xNode + xR) / 2, y2 - 0.30, labelW, fontsize=twFont, ha="center", alpha=pair_alpha, color=label_color)

                    ax.text(xNode - 0.32, y2 + 0.28, "-1", fontsize=twFont, ha="center", alpha=pair_alpha, color=label_color)

        for s in range(nStages + 1):
            vals = stages[s]
            x = Xc[s]
            state_alpha = 1.0 if active_stage is None or s in (active_stage, active_stage + 1) else 0.22

            for k in range(n):
                y = Yc[k]
                ax.plot(
                    x,
                    y,
                    marker="o",
                    markersize=marker_size,
                    markerfacecolor="white",
                    markeredgecolor=CHART_COLORS["marker"],
                    alpha=state_alpha,
                )

                if s == 0:
                    if (not compact_mode) or k % io_stride == 0 or k in (0, n - 1):
                        ax.text(x - 0.42, y, f"x[{left_order[k]}]", fontsize=labelFont, ha="right", va="center", alpha=state_alpha)
                elif s == nStages:
                    if (not compact_mode) or k % io_stride == 0 or k in (0, n - 1):
                        ax.text(x + 0.42, y, f"X[{right_order[k]}]", fontsize=labelFont, ha="left", va="center", alpha=state_alpha)

                show_value_here = show_values and (
                    (not compact_mode)
                    or active_stage is not None
                    or s in (0, nStages)
                    or k % value_stride == 0
                    or k in (0, n - 1)
                )
                if show_value_here:
                    ax.text(x + 0.08, y + 0.32, short_complex_str(vals[k]), fontsize=nodeFont, ha="center", alpha=state_alpha)

        if compact_mode:
            ax.text(
                0.99,
                1.02,
                "Adaptive compact layout enabled",
                transform=ax.transAxes,
                ha="right",
                va="bottom",
                fontsize=8,
                color=CHART_COLORS["muted"],
            )
        ax.set_title(f"{mode_name}  (N = {n})", fontsize=14, fontweight="bold", color=CHART_COLORS["text"], pad=16)
        self._capture_home_view()
        self.fig.tight_layout(pad=1.2)
        self.canvas.draw()


class SpectrumRenderer:
    def __init__(self, fig, axes, canvas):
        self.fig = fig
        self.axes = axes
        self.canvas = canvas

    def draw_placeholder(self):
        for ax in self.axes:
            ax.clear()
            ax.set_facecolor(CHART_COLORS["canvas"])
            ax.axis("off")
        self.axes[0].text(
            0.5,
            0.5,
            "Run FFT to view magnitude and phase spectra.",
            transform=self.axes[0].transAxes,
            ha="center",
            va="center",
            fontsize=12,
            color=CHART_COLORS["muted"],
        )
        self.fig.tight_layout(pad=2.0)
        self.canvas.draw()

    def _format_value_label(self, value):
        if abs(value) < 1e-10:
            return "0"
        if abs(value - round(value)) < 1e-10:
            return str(int(round(value)))
        return f"{value:.2f}"

    def _stem_plot(self, ax, y_values, title, ylabel, n, allow_negative=False):
        ax.clear()
        x_values = list(range(n))
        ax.set_facecolor(CHART_COLORS["canvas"])
        line_color = CHART_COLORS["line"]
        marker_color = CHART_COLORS["accent"]
        axis_color = CHART_COLORS["text"]

        ax.axhline(0, color=axis_color, linewidth=1.0)
        ax.vlines(x_values, 0, y_values, color=line_color, linewidth=1.2)
        ax.scatter(x_values, y_values, s=28, color=marker_color, zorder=3)

        max_abs = max([abs(value) for value in y_values] + [1.0])
        y_margin = max(0.18, max_abs * 0.18)
        if allow_negative:
            ax.set_ylim(-max_abs - y_margin, max_abs + y_margin)
        else:
            ax.set_ylim(-y_margin * 0.65, max_abs + y_margin)

        ax.set_xlim(-0.8, n - 0.2)
        ax.set_xticks(x_values)
        ax.tick_params(axis="both", labelsize=8)
        ax.set_title(title, fontsize=12, fontweight="bold", color=CHART_COLORS["text"], pad=10)
        ax.set_xlabel("k", fontsize=10)
        ax.set_ylabel(ylabel, fontsize=10)
        ax.grid(axis="y", color=CHART_COLORS["grid"], linewidth=0.7, linestyle="--")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color(axis_color)
        ax.spines["bottom"].set_color(axis_color)

        label_stride = 1 if n <= 16 else 2
        for index, value in enumerate(y_values):
            if abs(value) < 1e-9:
                continue
            if index % label_stride != 0 and abs(value) < max_abs * 0.60:
                continue
            label = self._format_value_label(value)
            if allow_negative and value < 0:
                y = value - y_margin * 0.10
                va = "top"
            else:
                y = value + y_margin * 0.08
                va = "bottom"
            ax.text(index, y, label, ha="center", va=va, fontsize=8.5, color=CHART_COLORS["muted"])

    def draw_spectrum(self, values, mode_name, n):
        magnitudes = [abs(value) for value in values]
        phases = [
            0.0 if abs(value) < 1e-10 else math.atan2(value.imag, value.real)
            for value in values
        ]

        self._stem_plot(
            self.axes[0],
            magnitudes,
            rf"Magnitude Spectrum  $|X(k)|$",
            r"$|X(k)|$",
            n,
            allow_negative=False,
        )
        self._stem_plot(
            self.axes[1],
            phases,
            r"Phase Spectrum  $\angle X(k)$",
            "Phase (rad)",
            n,
            allow_negative=True,
        )
        self.axes[0].text(
            0.96,
            0.92,
            f"N = {n}",
            transform=self.axes[0].transAxes,
            ha="right",
            va="top",
            fontsize=11,
            fontweight="bold",
            color=CHART_COLORS["muted"],
        )
        self.fig.suptitle(f"{mode_name} Frequency Spectrum", fontsize=14, fontweight="bold", color=CHART_COLORS["text"])
        self.fig.tight_layout(rect=[0, 0, 1, 0.94], pad=1.5)
        self.canvas.draw()
