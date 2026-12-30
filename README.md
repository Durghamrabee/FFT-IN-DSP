# FFT in DSP · Radix-2 butterfly diagrams

**Python · Tkinter · Matplotlib** · [Run on Windows](#run-on-windows) · [Tests](#tests) · [Desktop build](#build-the-windows-executable)

Two algorithms can produce the same spectrum while connecting the samples differently. This desktop app lets you inspect each butterfly, compare the result with a direct discrete Fourier transform (DFT), and run the inverse transform to recover the input.

## An eight-point example

Set the length to **8** and enter `1, 2, 3, 4, 5, 6, 7, 8`. Run **DIT-FFT**, then **DIF-FFT** with the same input. Both diagrams below come from the project's [butterfly renderer](src/fft_renderer.py).

### 1. Decimation in time

![Three stages of the eight-point DIT transform with bit-reversed input indices](docs/dit-fft.png)

Read the left edge from top to bottom. The input indices are **0, 4, 2, 6, 1, 5, 3, 7**. Reversing the three bits of each index gives this order. The first butterfly combines samples 1 and 5, giving a sum of 6 and a difference of −4. The bins on the right appear in natural order.

### 2. Decimation in frequency

![Eight-point DIF butterfly diagram with natural input order and bit-reversed output indices](docs/dif-fft.png)

Here the input indices run from 0 through 7. The first stage connects samples four positions apart. The right edge shows the bit-reversed bin order, so compare the two diagrams by **bin label** rather than row number.

### 3. Magnitude and phase

![Magnitude and phase for eight samples with a DC magnitude of 36 and symmetric magnitudes around bin four](docs/spectrum.png)

The DC bin is the sum of the eight samples, **36**. Bins 1 and 7 form a complex-conjugate pair and have equal magnitudes. The center bin, `X[4] = −4`, has magnitude 4.

## Numerical checks

| Check for this vector | Result |
| --- | --- |
| DIT and DIF against the [direct DFT](src/fft_core.py) | Maximum absolute error below 3 × 10⁻¹⁴ for each method |
| IDIT and IDIF applied to their respective spectra | All eight samples recovered within 10⁻¹⁰ |
| Automated checks | [Transform and report tests](tests/test_fft_core.py) · [Rendering tests](tests/test_fft_renderer.py) |

The numerical bounds describe this example. Floating-point error depends on the input and transform length.

## Run on Windows

Use Python with Tkinter installed. From the repository root in PowerShell, run

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python .\src\sv_code_fft_butterrfly_app.py
```

If the default Python installation already has Matplotlib, double-click **Run FFT IN DSP.bat**.

For LaTeX report compilation, put pdfLaTeX or XeLaTeX on PATH.

## Tests

```powershell
python -m unittest discover -s tests -v
```

## Build the Windows executable

```powershell
python -m pip install pyinstaller
.\packaging\desktop\build_desktop.bat
```

The build writes `dist/FFT IN DSP.exe`. See the [desktop build notes](packaging/desktop/DESKTOP_BUILD.md).

## Project files

| Directory | Contents |
| --- | --- |
| [src](src/) | FFT algorithms, diagrams, interface, comparison and reporting |
| [tests](tests/) | Numerical and rendering tests |
| [assets](assets/) | Windows icon and preview |
| [packaging/desktop](packaging/desktop/) | PyInstaller configuration, launcher and installer scripts |

Generated executables, release archives, build intermediates and Python caches stay outside version control.

[Engineering portfolio](https://github.com/Durghamrabee) · [Z-Transform Solver Studio](https://github.com/Durghamrabee/ZTrans)
