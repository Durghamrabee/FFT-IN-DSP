# Desktop Build

This project is already a desktop GUI application built with `tkinter`.

To package it as a standalone Windows app:

1. Open `packaging/desktop`
2. Run `build_desktop.bat`
3. After the build finishes, open `dist`
4. Launch `FFT IN DSP.exe`

Main desktop entry:

- `packaging/desktop/desktop_launcher.py`
- Application source files live in `src/`

PyInstaller spec:

- `packaging/desktop/FFTButterflyDesktop.spec`

Notes:

- The packaged app is windowed, so no console window is shown.
- The app icon is loaded from `assets/app.ico` and embedded into the built `.exe`.
