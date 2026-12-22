import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from matplotlib.figure import Figure

from fft_core import run_fft_by_technique
from fft_renderer import ButterflyDiagramRenderer, SpectrumRenderer


class DummyCanvas:
    def __init__(self):
        self.draw_calls = 0

    def draw(self):
        self.draw_calls += 1


class FFTDiagramRendererTests(unittest.TestCase):
    def sample_signal(self, n=8):
        return [complex(index + 1, 0) for index in range(n)]

    def build_renderer(self):
        fig = Figure(figsize=(8, 5))
        ax = fig.add_subplot(111)
        canvas = DummyCanvas()
        return ButterflyDiagramRenderer(fig, ax, canvas), fig, ax, canvas

    def test_draw_placeholder_smoke(self):
        renderer, _, ax, canvas = self.build_renderer()
        renderer.draw_placeholder()
        self.assertEqual(canvas.draw_calls, 1)
        self.assertEqual(len(ax.texts), 2)

    def test_draw_bookstyle_butterfly_smoke(self):
        renderer, _, ax, canvas = self.build_renderer()
        payload = run_fft_by_technique(self.sample_signal(), "DIF-FFT")

        renderer.draw_bookstyle_butterfly(
            payload["stages"],
            payload["ops"],
            "DIF-FFT",
            8,
            payload["left_order"],
            payload["right_order"],
            show_values=True,
            show_twiddles=True,
        )

        self.assertEqual(canvas.draw_calls, 1)
        self.assertEqual(ax.get_title(), "DIF-FFT  (N = 8)")
        self.assertGreater(len(ax.texts), 0)

    def test_stage_labels_match_actual_stage_count(self):
        renderer, _, ax, _ = self.build_renderer()
        payload = run_fft_by_technique(self.sample_signal(), "DIT-FFT")

        renderer.draw_bookstyle_butterfly(
            payload["stages"],
            payload["ops"],
            "DIT-FFT",
            8,
            payload["left_order"],
            payload["right_order"],
            show_values=False,
            show_twiddles=False,
        )

        stage_labels = [text.get_text() for text in ax.texts if text.get_text().startswith("S")]
        self.assertEqual(stage_labels, ["S0", "S1"])
        self.assertIn("Output", [text.get_text() for text in ax.texts])

    def test_stage_labels_scale_with_size_without_duplicate_final_state(self):
        renderer, _, ax, _ = self.build_renderer()
        payload = run_fft_by_technique(self.sample_signal(16), "DIT-FFT")

        renderer.draw_bookstyle_butterfly(
            payload["stages"],
            payload["ops"],
            "DIT-FFT",
            16,
            payload["left_order"],
            payload["right_order"],
            show_values=False,
            show_twiddles=False,
        )

        stage_labels = [text.get_text() for text in ax.texts if text.get_text().startswith("S")]
        self.assertEqual(stage_labels, ["S0", "S1", "S2"])
        self.assertNotIn("S3", stage_labels)
        self.assertIn("Output", [text.get_text() for text in ax.texts])

    def test_active_stage_highlights_selected_stage(self):
        renderer, _, ax, canvas = self.build_renderer()
        payload = run_fft_by_technique(self.sample_signal(), "DIT-FFT")

        renderer.draw_bookstyle_butterfly(
            payload["stages"],
            payload["ops"],
            "DIT-FFT",
            8,
            payload["left_order"],
            payload["right_order"],
            show_values=False,
            show_twiddles=False,
            active_stage=1,
        )

        stage_alphas = {
            text.get_text(): text.get_alpha()
            for text in ax.texts
            if text.get_text() in {"S0", "S1", "Output"}
        }

        self.assertEqual(canvas.draw_calls, 1)
        self.assertGreater(stage_alphas["S1"], stage_alphas["S0"])
        self.assertGreater(stage_alphas["S1"], stage_alphas["Output"])

    def test_find_butterfly_at_returns_stage_and_pair(self):
        renderer, _, _, _ = self.build_renderer()
        payload = run_fft_by_technique(self.sample_signal(), "DIT-FFT")

        renderer.draw_bookstyle_butterfly(
            payload["stages"],
            payload["ops"],
            "DIT-FFT",
            8,
            payload["left_order"],
            payload["right_order"],
            show_values=False,
            show_twiddles=False,
        )

        match = renderer.find_butterfly_at(4.25, 1.125)

        self.assertIsNotNone(match)
        self.assertEqual(match["stage"], 0)
        self.assertEqual(match["pair_index"], 0)

    def test_zoom_changes_limits(self):
        renderer, _, _, _ = self.build_renderer()
        payload = run_fft_by_technique(self.sample_signal(), "DIT-FFT")

        renderer.draw_bookstyle_butterfly(
            payload["stages"],
            payload["ops"],
            "DIT-FFT",
            8,
            payload["left_order"],
            payload["right_order"],
        )
        before_xlim, before_ylim = renderer.current_view_limits()

        renderer.zoom(0.85)
        after_xlim, after_ylim = renderer.current_view_limits()

        self.assertLess(abs(after_xlim[1] - after_xlim[0]), abs(before_xlim[1] - before_xlim[0]))
        self.assertLess(abs(after_ylim[1] - after_ylim[0]), abs(before_ylim[1] - before_ylim[0]))

    def test_pan_changes_limits(self):
        renderer, _, _, _ = self.build_renderer()
        payload = run_fft_by_technique(self.sample_signal(), "DIT-FFT")

        renderer.draw_bookstyle_butterfly(
            payload["stages"],
            payload["ops"],
            "DIT-FFT",
            8,
            payload["left_order"],
            payload["right_order"],
        )
        before_xlim, before_ylim = renderer.current_view_limits()

        renderer.pan(1.5, -0.75)
        after_xlim, after_ylim = renderer.current_view_limits()

        self.assertEqual(after_xlim, (before_xlim[0] - 1.5, before_xlim[1] - 1.5))
        self.assertEqual(after_ylim, (before_ylim[0] + 0.75, before_ylim[1] + 0.75))

    def test_reset_view_restores_home_limits(self):
        renderer, _, _, _ = self.build_renderer()
        payload = run_fft_by_technique(self.sample_signal(), "DIT-FFT")

        renderer.draw_bookstyle_butterfly(
            payload["stages"],
            payload["ops"],
            "DIT-FFT",
            8,
            payload["left_order"],
            payload["right_order"],
        )
        home_xlim, home_ylim = renderer.current_view_limits()

        renderer.zoom(0.85)
        renderer.reset_view()
        reset_xlim, reset_ylim = renderer.current_view_limits()

        self.assertEqual(reset_xlim, home_xlim)
        self.assertEqual(reset_ylim, home_ylim)

    def test_spectrum_renderer_draws_magnitude_and_phase(self):
        fig = Figure(figsize=(8, 4))
        axes = fig.subplots(1, 2)
        canvas = DummyCanvas()
        renderer = SpectrumRenderer(fig, axes, canvas)
        values = [1 + 0j, 1 + 1j, -1 + 0j, 0j]

        renderer.draw_spectrum(values, "DIT-FFT", len(values))

        self.assertEqual(canvas.draw_calls, 1)
        self.assertIn("Magnitude Spectrum", axes[0].get_title())
        self.assertIn("Phase Spectrum", axes[1].get_title())
        self.assertGreater(len(axes[0].collections), 0)
        self.assertGreater(len(axes[1].collections), 0)


if __name__ == "__main__":
    unittest.main()
