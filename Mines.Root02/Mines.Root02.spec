# -*- mode: python ; coding: utf-8 -*-
# PyInstaller Spec for mines.root02
# Produces standalone, portable Windows mines.root02.exe without requiring Python on end-user PC.

import sys
from PyInstaller.utils.hooks import collect_data_files

# Global declarations for IDE language servers (Pylance / Pyright)
try:
    Analysis = Analysis  # type: ignore # noqa: F821
    PYZ = PYZ  # type: ignore # noqa: F821
    EXE = EXE  # type: ignore # noqa: F821
except NameError:
    from PyInstaller.building.build_main import Analysis  # type: ignore
    from PyInstaller.building.api import PYZ, EXE  # type: ignore

block_cipher = None

# Collect CustomTkinter font and theme assets
customtkinter_datas = collect_data_files('customtkinter')

added_datas = [
    ('data', 'data'),
    ('assets', 'assets'),
] + customtkinter_datas

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=added_datas,
    hiddenimports=[
        'pynput.keyboard._win32',
        'pynput.mouse._win32',
        'customtkinter',
        'pyperclip',
        'PIL',
        'PIL.Image',
        'PIL.ImageTk',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'tkinter.test',
        'unittest',
        'pytest',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='mines.root02',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # Windowed GUI application (no black command prompt popup)
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='assets/icon.ico' if sys.platform.startswith('win') else None,
    version='version_info.txt' if sys.platform.startswith('win') else None,
    # Standard user execution - DO NOT require administrator rights
    uac_admin=False,
)
