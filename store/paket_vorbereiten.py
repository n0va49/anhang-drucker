# -*- coding: utf-8 -*-
"""Legt den Inhalt des Store-Pakets an: Programmordner, Manifest und Logos.

Aufruf: python store/paket_vorbereiten.py dist/PrintPilotMail build/msix
"""
import base64
import io
import json
import os
import re
import shutil
import sys
from xml.sax.saxutils import escape

from PIL import Image

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.dirname(HIER)
sys.path.insert(0, WURZEL)
from icon_data import ICON_PNG  # noqa: E402


def paket_version():
    """Der Store verlangt vier Stellen, die letzte muss 0 sein."""
    with open(os.path.join(WURZEL, "anhang_drucker.py"), encoding="utf-8") as f:
        ver = re.search(r'^APP_VERSION = "([^"]+)"', f.read(), re.M).group(1)
    return ".".join((ver.split(".") + ["0", "0"])[:3] + ["0"])


def logo(breite, hoehe, anteil):
    symbol = Image.open(io.BytesIO(base64.b64decode(ICON_PNG))).convert("RGBA")
    k = round(min(breite, hoehe) * anteil)
    bild = Image.new("RGBA", (breite, hoehe), (0, 0, 0, 0))
    bild.paste(symbol.resize((k, k), Image.LANCZOS), ((breite - k) // 2, (hoehe - k) // 2))
    return bild


def main(programm, ziel):
    shutil.rmtree(ziel, ignore_errors=True)
    shutil.copytree(programm, os.path.join(ziel, "PrintPilotMail"))
    assets = os.path.join(ziel, "Assets")
    os.makedirs(assets)
    for scale in (100, 200, 400):
        def px(n):
            return n * scale // 100
        for name, b, h, anteil in (("StoreLogo", 50, 50, 1), ("Square44x44Logo", 44, 44, 1),
                                   ("Square150x150Logo", 150, 150, 0.6), ("Wide310x150Logo", 310, 150, 0.6)):
            logo(px(b), px(h), anteil).save(os.path.join(assets, f"{name}.scale-{scale}.png"))
    for n in (16, 24, 32, 48, 256):  # Taskleiste und Startmenü, ohne farbige Kachel
        for form in ("", "_altform-unplated", "_altform-lightunplated"):
            logo(n, n, 1).save(os.path.join(assets, f"Square44x44Logo.targetsize-{n}{form}.png"))

    with open(os.path.join(HIER, "identitaet.json"), encoding="utf-8") as f:
        ident = json.load(f)
    with open(os.path.join(HIER, "AppxManifest.xml"), encoding="utf-8") as f:
        manifest = f.read()
    for platz, wert in (("NAME", ident["name"]), ("PUBLISHER", ident["publisher"]),
                        ("PUBLISHER_DISPLAY_NAME", ident["publisher_display_name"]),
                        ("VERSION", paket_version())):
        manifest = manifest.replace(f"@{platz}@", escape(wert, {'"': "&quot;"}))
    with open(os.path.join(ziel, "AppxManifest.xml"), "w", encoding="utf-8") as f:
        f.write(manifest)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
