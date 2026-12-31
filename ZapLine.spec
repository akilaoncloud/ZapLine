# -*- mode: python ; coding: utf-8 -*-

from PyInstaller.utils.hooks import collect_all

# Collect all Selenium and ttkbootstrap modules, binaries, and data (handles dynamic imports)
datas_selenium, binaries_selenium, hiddenimports_selenium = collect_all('selenium')
datas_ttkb, binaries_ttkb, hiddenimports_ttkb = collect_all('ttkbootstrap')

a = Analysis(
    ['src/gui.py'],
    pathex=['src'],

    # Include Selenium binaries only (no manual msedgedriver)
    binaries=binaries_selenium + binaries_ttkb,

    # Include project assets and Selenium internal data
    datas=[
        ('assets/zapline.ico', 'assets'),
        ('assets/sheet.xlsx', 'assets'),
        ('selectors.json', '.'),
    ] + datas_selenium + datas_ttkb,

    # Required to prevent missing module errors from Selenium dynamic imports
    hiddenimports=hiddenimports_selenium + hiddenimports_ttkb,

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
    [],
    exclude_binaries=True,
    name='ZapLine',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    icon=['assets/zapline.ico'],
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='ZapLine',
)
