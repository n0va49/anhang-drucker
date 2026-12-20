# -*- coding: utf-8 -*-
"""
Lizenz-Generator (nur für den Hersteller, NICHT an Kunden weitergeben).

Erzeugt signierte Lizenzschlüssel (112 Zeichen). Dazu braucht der Generator
die Datei lizenz_privat.pem im selben Ordner. Ohne diese Datei kann niemand
Schlüssel erzeugen – auch nicht mit diesem Programm. Die Datei niemals
weitergeben oder hochladen und sicher (z. B. auf einem USB-Stick) sichern.

Jeder Schlüssel bekommt eine fortlaufende Seriennummer; alle Schlüssel
werden in lizenzen.csv neben dem Programm festgehalten.
"""
import csv
import datetime as dt
import os
import subprocess
import sys

from cryptography.hazmat.primitives import serialization

import lizenz


def base_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


CSV = os.path.join(base_dir(), "lizenzen.csv")
KEY_FILE = os.path.join(base_dir(), "lizenz_privat.pem")
_KEY = None


def private_key():
    global _KEY
    if _KEY is None:
        if not os.path.exists(KEY_FILE):
            print(f"\nFEHLER: {KEY_FILE} nicht gefunden.\n"
                  "Lege die Datei lizenz_privat.pem in denselben Ordner wie den Generator.\n")
            input("Enter zum Beenden ...")
            sys.exit(1)
        with open(KEY_FILE, "rb") as f:
            _KEY = serialization.load_pem_private_key(f.read(), password=None)
    return _KEY
HEADER = ["Nr", "Datum", "Gültig bis", "Name", "E-Mail", "Bestellnummer", "Lizenzschlüssel"]


def last_serial():
    if not os.path.exists(CSV):
        return 0
    with open(CSV, newline="", encoding="utf-8-sig") as f:
        nums = [int(r["Nr"]) for r in csv.DictReader(f, delimiter=";") if (r.get("Nr") or "").isdigit()]
    return max(nums, default=0)


def append(rows):
    new = not os.path.exists(CSV)
    with open(CSV, "a", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        if new:
            w.writerow(HEADER)
        w.writerows(rows)


def to_clipboard(text):
    if os.name == "nt":
        try:
            subprocess.run("clip", input=text.encode("utf-16-le"), check=True, shell=True)
            return True
        except Exception:
            return False
    return False


def make(serial, until):
    code = lizenz.erzeugen(serial, until, private_key())
    assert lizenz.pruefen(code) == (serial, until)  # Gegenprobe
    return code


def ask_until():
    default = dt.date.today() + dt.timedelta(days=lizenz.STANDARD_TAGE)
    txt = input(f"Gültig bis (TT.MM.JJJJ, Enter = {default:%d.%m.%Y}): ").strip()
    if not txt:
        return default
    try:
        return dt.datetime.strptime(txt, "%d.%m.%Y").date()
    except ValueError:
        print("Ungültiges Datum, nehme", default.strftime("%d.%m.%Y"))
        return default


def single():
    name = input("Kundenname (Firma oder Person): ").strip()
    email = input("E-Mail des Kunden (nur für deine Liste, optional): ").strip()
    order = input("Bestellnummer (optional): ").strip()
    print("Tipp Verlängerung: als Datum das alte Ablaufdatum + 1 Jahr eingeben.")
    until = ask_until()
    nr = last_serial() + 1
    code = make(nr, until)
    append([[nr, dt.date.today().strftime("%d.%m.%Y"), until.strftime("%d.%m.%Y"), name, email, order, code]])
    print(f"\nLizenz Nr. {nr:06d}, gültig bis {until:%d.%m.%Y}:\n\n    {code}\n")
    if to_clipboard(code):
        print("(in die Zwischenablage kopiert)\n")


def batch():
    try:
        n = int(input("Wie viele Schlüssel? ").strip())
    except ValueError:
        print("Bitte eine Zahl eingeben.\n")
        return
    print("Achtung: Das Ablaufdatum steht fest im Schlüssel und zählt nicht erst ab dem Kauf.")
    print("Erzeuge Vorrat daher nur für die nächsten Wochen (z. B. 20 Stück).")
    until = ask_until()
    start = last_serial() + 1
    today = dt.date.today().strftime("%d.%m.%Y")
    codes = [make(start + i, until) for i in range(n)]
    append([[start + i, today, until.strftime("%d.%m.%Y"), "(Vorrat)", "", "", c] for i, c in enumerate(codes)])
    out = os.path.join(base_dir(), f"schluessel_{start:06d}-{start + n - 1:06d}.txt")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(codes) + "\n")
    print(f"\n{n} Schlüssel gespeichert in:\n    {out}\n"
          "(eine Zeile pro Schlüssel, z. B. zum Hochladen bei Digistore24 als Lizenzschlüssel-Liste)\n")


def main():
    print("=== Lizenz-Generator PrintPilot Mail ===\n")
    private_key()  # früh prüfen, ob die Schlüsseldatei da ist und zum Programm passt
    try:
        lizenz.pruefen(lizenz.erzeugen(1, dt.date.today(), private_key()))
    except lizenz.LizenzFehler:
        print("FEHLER: lizenz_privat.pem passt nicht zu dieser Programmversion.\n")
        input("Enter zum Beenden ...")
        sys.exit(1)
    while True:
        print("1 = Schlüssel für einen Kunden")
        print("2 = Mehrere Schlüssel auf Vorrat (Textdatei)")
        print("Enter = Beenden")
        c = input("> ").strip()
        if c == "1":
            single()
        elif c == "2":
            batch()
        elif not c:
            break


if __name__ == "__main__":
    main()
