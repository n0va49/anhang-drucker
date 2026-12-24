# -*- mode: python ; coding: utf-8 -*-
# Baut PrintPilot Mail schlank:
#   PPM_ONEDIR=1  -> Ordner-Version dist/PrintPilotMail/ (schneller Start, für Updates)
#   sonst         -> Einzeldatei dist/PrintPilotMail.exe
import os
import re

from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs

ONEDIR = os.environ.get('PPM_ONEDIR') == '1'

datas = (collect_data_files('googleapiclient')
         + collect_data_files('pypdfium2')
         + collect_data_files('pypdfium2_raw'))
binaries = collect_dynamic_libs('pypdfium2_raw')

a = Analysis(
    ['anhang_drucker.py'],
    binaries=binaries,
    datas=datas,
    hiddenimports=['kontakt', 'windruck', 'e_rechnung'],
    excludes=['tkinter', 'msal'],
    noarchive=False,
)

# Dateien, die das Programm nicht braucht (spart ~150 MB beim Entpacken)
DROP = [
    r'^googleapiclient/discovery_cache/documents/(?!gmail\.v1\.json$).*',
    r'^PySide6/opengl32sw\.dll$',
    r'^PySide6/translations/.*',
    r'^PySide6/plugins/platforms/(qdirect2d|qminimal|qoffscreen)\.dll$',
    r'^PySide6/plugins/imageformats/(qicns|qtga|qtiff|qwbmp|qwebp|qgif)\.dll$',
    r'^PySide6/plugins/(tls|networkinformation|generic)/.*',
    r'^PIL/_avif\..*\.pyd$',
    r'^(libcrypto-3-x64|libssl-3-x64)\.dll$',
]
_DROP = [re.compile(p, re.I) for p in DROP]


def _keep(entry):
    name = str(entry[0]).replace('\\', '/')
    return not any(r.match(name) for r in _DROP)


a.binaries = [e for e in a.binaries if _keep(e)]
a.datas = [e for e in a.datas if _keep(e)]

pyz = PYZ(a.pure)

if ONEDIR:
    exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='PrintPilotMail',
              console=False, icon='icon.ico', upx=False)
    coll = COLLECT(exe, a.binaries, a.datas, name='PrintPilotMail', upx=False)
else:
    exe = EXE(pyz, a.scripts, a.binaries, a.datas, [], name='PrintPilotMail',
              console=False, icon='icon.ico', upx=False, runtime_tmpdir=None)
