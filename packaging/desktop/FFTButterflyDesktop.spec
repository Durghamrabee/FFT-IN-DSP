# -*- mode: python ; coding: utf-8 -*-

from pathlib import Path


spec_dir = Path(SPECPATH).resolve()
project_root = spec_dir.parents[1]
src_dir = project_root / 'src'
launcher_path = spec_dir / 'desktop_launcher.py'
icon_path = project_root / 'assets' / 'app.ico'
icon_preview_path = project_root / 'assets' / 'app_icon_preview.png'
datas = []
if icon_path.exists():
    datas.append((str(icon_path), 'assets'))
if icon_preview_path.exists():
    datas.append((str(icon_preview_path), 'assets'))


a = Analysis(
    [str(launcher_path)],
    pathex=[str(src_dir), str(project_root)],
    binaries=[],
    datas=datas,
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='FFT IN DSP',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(icon_path) if icon_path.exists() else None,
)
