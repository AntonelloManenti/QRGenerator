# -*- mode: python ; coding: utf-8 -*-
import os
import re
from pathlib import Path

_src = Path('qr_generator.py').read_text(encoding='utf-8')
_match = re.search(r'APP_VERSION\s*=\s*"([^"]+)"', _src)
_version = _match.group(1) if _match else ''
_is_beta = (
    os.environ.get('APP_CHANNEL', '').lower() == 'beta'
    or bool(re.search(r'-(alpha|beta|rc)', _version, re.IGNORECASE))
)
_exe_icon = 'icona_beta.ico' if _is_beta else 'icona.ico'

a = Analysis(
    ['qr_generator.py'],
    pathex=[],
    binaries=[],
    datas=[('icona.ico', '.'), ('icona_beta.ico', '.'), ('logo.png', '.')],
    hiddenimports=[],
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
    name='QRGenerator',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=[_exe_icon],
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='QRGenerator',
)
