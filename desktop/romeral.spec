# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec for the gate app. Builds a --onedir bundle so the
# cashier's desktop shortcut starts instantly, without a self-extraction
# step on every launch.
#
# hiddenimports lists every stdlib-shipped keyring backend because every
# `import keyring` in this codebase is inside a function (lazy import),
# which hides keyring's own dynamic backend discovery from PyInstaller's
# static analysis. Listing a backend that doesn't exist on the build
# platform is harmless: PyInstaller skips it silently.

a = Analysis(
    ['romeral.py'],
    pathex=[],
    binaries=[],
    # The window and taskbar icon are set at runtime from this file.
    datas=[('assets/romeral.ico', 'assets')],
    hiddenimports=[
        'keyring.backends.Windows',
        'keyring.backends.macOS',
        'keyring.backends.SecretService',
        'keyring.backends.kwallet',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='ROMERAL',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    # Full logo (Logo160x160.png from the brand folder), 16 to 256 px.
    icon='assets/romeral.ico',
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name='ROMERAL',
)
