import ctypes
import sys
import tkinter as tk
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from sv_code_fft_butterrfly_app import FFTButterflyApp


APP_ID = "SVCode.FFTINDSP"
APP_TITLE = "FFT IN DSP"


def _resource_root():
    if hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return PROJECT_ROOT


def _configure_windows_shell():
    if sys.platform != "win32":
        return

    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass

    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
    except Exception:
        pass


def _apply_optional_icon(root):
    icon_path = _resource_root() / "assets" / "app.ico"
    if not icon_path.exists():
        return

    try:
        root.iconbitmap(default=str(icon_path))
    except Exception:
        pass


def main():
    _configure_windows_shell()
    root = tk.Tk()
    root.title(APP_TITLE)
    _apply_optional_icon(root)
    FFTButterflyApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
