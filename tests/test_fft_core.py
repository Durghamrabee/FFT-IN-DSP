import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from fft_core import (
    bitrev_indices,
    butterfly_details,
    build_fft_latex_report,
    build_fft_report_lines,
    check_power_of_two,
    dft_reference,
    run_dif_trace,
    run_dit_trace,
    run_fft_by_technique,
)


class FFTCoreTests(unittest.TestCase):
    def sample_signal(self, n):
        return [
            complex((idx % 5) - 2, ((-1) ** idx) * (idx + 1) / 3)
            for idx in range(n)
        ]

    def assertComplexListsAlmostEqual(self, lhs, rhs, tol=1e-9):
        self.assertEqual(len(lhs), len(rhs))
        for idx, (left_value, right_value) in enumerate(zip(lhs, rhs)):
            self.assertLessEqual(
                abs(left_value - right_value),
                tol,
                msg=f"Mismatch at index {idx}: {left_value} != {right_value}",
            )

    def test_check_power_of_two_rejects_invalid_sizes(self):
        for invalid_size in (0, 3, 6, 12):
            with self.assertRaises(ValueError):
                check_power_of_two(invalid_size)

    def test_bit_reversal_indices_for_8_point_fft(self):
        self.assertEqual(bitrev_indices(8), [0, 4, 2, 6, 1, 5, 3, 7])

    def test_forward_dit_and_dif_match_reference(self):
        for n in (2, 4, 8, 16):
            signal = self.sample_signal(n)
            reference = dft_reference(signal, inverse=False)

            dit_output, dit_stages, dit_ops = run_dit_trace(signal, inverse=False)
            dif_output, dif_stages, dif_ops = run_dif_trace(signal, inverse=False)

            self.assertComplexListsAlmostEqual(dit_output, reference)
            self.assertComplexListsAlmostEqual(dif_output, reference)
            self.assertEqual(len(dit_stages), int(math.log2(n)) + 1)
            self.assertEqual(len(dif_stages), int(math.log2(n)) + 1)
            self.assertEqual(len(dit_ops), int(math.log2(n)))
            self.assertEqual(len(dif_ops), int(math.log2(n)))

    def test_inverse_dit_and_dif_match_reference(self):
        for n in (2, 4, 8, 16):
            signal = self.sample_signal(n)
            reference = dft_reference(signal, inverse=True)

            idit_output, _, _ = run_dit_trace(signal, inverse=True)
            idif_output, _, _ = run_dif_trace(signal, inverse=True)

            self.assertComplexListsAlmostEqual(idit_output, reference)
            self.assertComplexListsAlmostEqual(idif_output, reference)

    def test_dif_final_stage_stays_in_bit_reversed_order(self):
        signal = self.sample_signal(8)
        output, stages, _ = run_dif_trace(signal, inverse=False)
        expected_final_stage = [output[idx] for idx in bitrev_indices(len(signal))]
        self.assertComplexListsAlmostEqual(stages[-1], expected_final_stage)

    def test_run_fft_by_technique_exposes_visual_orders(self):
        signal = self.sample_signal(8)

        dit_payload = run_fft_by_technique(signal, "DIT-FFT")
        dif_payload = run_fft_by_technique(signal, "DIF-FFT")
        idit_payload = run_fft_by_technique(signal, "IDIT-FFT")
        idif_payload = run_fft_by_technique(signal, "IDIF-FFT")

        self.assertEqual(dit_payload["left_order"], [0, 4, 2, 6, 1, 5, 3, 7])
        self.assertEqual(dit_payload["right_order"], list(range(8)))
        self.assertEqual(dif_payload["left_order"], list(range(8)))
        self.assertEqual(dif_payload["right_order"], [0, 4, 2, 6, 1, 5, 3, 7])
        self.assertEqual(idit_payload["left_order"], [0, 4, 2, 6, 1, 5, 3, 7])
        self.assertEqual(idif_payload["right_order"], [0, 4, 2, 6, 1, 5, 3, 7])

        self.assertLess(dit_payload["max_diff"], 1e-9)
        self.assertLess(dif_payload["max_diff"], 1e-9)
        self.assertLess(idit_payload["max_diff"], 1e-9)
        self.assertLess(idif_payload["max_diff"], 1e-9)

    def test_butterfly_details_exposes_inputs_outputs_and_twiddle(self):
        signal = self.sample_signal(8)
        payload = run_fft_by_technique(signal, "DIF-FFT")

        info = butterfly_details(payload["stages"], payload["ops"], 0, 1)

        self.assertEqual(info["style"], "DIF")
        self.assertEqual(info["indices"], payload["ops"][0]["pairs"][1])
        self.assertEqual(info["twiddle_label"], "W_8^1")
        self.assertEqual(info["top_out"], payload["stages"][1][info["indices"][0]])
        self.assertEqual(info["bottom_out"], payload["stages"][1][info["indices"][1]])
        self.assertEqual(info["top_rule"], "top = a + b")

    def test_build_fft_latex_report_contains_stage_math(self):
        signal = [complex(idx + 1, 0) for idx in range(4)]
        payload = run_fft_by_technique(signal, "DIT-FFT")
        payload["tech"] = "DIT-FFT"
        payload["n"] = 4
        payload["input_signal"] = signal

        report = build_fft_latex_report(payload)

        self.assertIn(r"\section*{FFT Mathematical Report: \texttt{DIT-FFT}}", report)
        self.assertNotIn("Presented by", report)
        self.assertNotIn("Credits:", report)
        self.assertIn(r"\subsubsection*{Stage S0}", report)
        self.assertIn(r"\subsubsection*{Stage Final Output}", report)
        self.assertNotIn(r"\subsubsection*{Stage S1}", report)
        self.assertIn(r"s_{0}^{(1)} = a + Wb", report)
        self.assertIn(r"\subsection*{Final Outputs}", report)
        self.assertIn(r"\end{document}", report)

    def test_build_fft_latex_report_summary_mode_omits_full_derivations(self):
        signal = [complex(idx + 1, 0) for idx in range(4)]
        payload = run_fft_by_technique(signal, "DIF-FFT")
        payload["tech"] = "DIF-FFT"
        payload["n"] = 4
        payload["input_signal"] = signal

        report = build_fft_latex_report(
            payload,
            detail_level="Summary",
            diagram_path="fft_diagram.png",
            spectrum_path="fft_spectrum.png",
            include_appendix=False,
        )

        self.assertIn(r"\subsection*{Diagram Snapshot}", report)
        self.assertIn(r"\subsection*{Magnitude and Phase Spectrum}", report)
        self.assertIn(r"Detailed butterfly algebra is omitted in Summary mode.", report)
        self.assertNotIn(r"\appendix", report)
        self.assertIn(r"\includegraphics[width=0.97\linewidth]{fft\_diagram.png}", report)
        self.assertIn(r"\includegraphics[width=0.97\linewidth]{fft\_spectrum.png}", report)

    def test_build_fft_report_lines_full_math_contains_end_to_end_results(self):
        signal = [complex(idx + 1, 0) for idx in range(4)]
        payload = run_fft_by_technique(signal, "DIT-FFT")
        payload["tech"] = "DIT-FFT"
        payload["n"] = 4
        payload["input_signal"] = signal

        lines = build_fft_report_lines(payload, detail_level="Full Math", include_appendix=True)
        text = "\n".join(lines)

        self.assertIn("FFT Mathematical Report: DIT-FFT", text)
        self.assertNotIn("Presented by", text)
        self.assertNotIn("Credits:", text)
        self.assertIn("Input Signal", text)
        self.assertIn("Stage States", text)
        self.assertIn("Butterfly Computation", text)
        self.assertIn("Final Output: stage length L = 4 | butterfly pairs = 2", text)
        self.assertIn("Stage Final Output | L = 4 | pairs = 2", text)
        self.assertNotIn("Stage S1 |", text)
        self.assertIn("s_0^(1) = a + Wb", text)
        self.assertIn("Stage-by-Stage Appendix", text)
        self.assertIn("Appendix for Stage Final Output", text)
        self.assertIn("X = [", text)
        self.assertIn("Final Outputs", text)
        self.assertIn("End of report", text)


if __name__ == "__main__":
    unittest.main()
