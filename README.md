# FFT IN DSP

A Python desktop app for exploring radix-2 FFT butterfly diagrams. Compare decimation in time (DIT) and decimation in frequency (DIF), inspect intermediate values, and export reports.

## Run on Windows

Use Python with Tkinter installed. From the repository root in PowerShell, run

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python .\src\sv_code_fft_butterrfly_app.py
```

The filename above matches the original entry point. If the default Python installation already has Matplotlib, double-click **Run FFT IN DSP.bat**.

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
