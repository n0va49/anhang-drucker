# -*- coding: utf-8 -*-
"""
Lizenz-Generator (nur für den Hersteller, NICHT an Kunden weitergeben).

Erzeugt Lizenzschlüssel im Format XXXXX-XXXXX-XXXXX-XXXXX-XXXXX.
Jeder Schlüssel bekommt eine fortlaufende Seriennummer; alle Schlüssel
werden in lizenzen.csv neben dem Programm festgehalten.
"""
import csv
import datetime as dt
import os
import subprocess
import sys

import lizenz


def base_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


CSV = os.path.join(base_dir(), "lizenzen.csv")
HEADER = ["Nr", "Datum", "Name", "E-Mail", "Bestellnummer", "Lizenzschlüssel"]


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


def make(serial):
    code = lizenz.erzeugen(serial)
    assert lizenz.pruefen(code) == serial  # Gegenprobe
    return code


def single():
    name = input("Kundenname (Firma oder Person): ").strip()
    email = input("E-Mail des Kunden (nur für deine Liste, optional): ").strip()
    order = input("Bestellnummer (optional): ").strip()
    nr = last_serial() + 1
    code = make(nr)
    append([[nr, dt.date.today().strftime("%d.%m.%Y"), name, email, order, code]])
    print(f"\nLizenz Nr. {nr:06d}:\n\n    {code}\n")
    if to_clipboard(code):
        print("(in die Zwischenablage kopiert)\n")


def batch():
    try:
        n = int(input("Wie viele Schlüssel? ").strip())
    except ValueError:
        print("Bitte eine Zahl eingeben.\n")
        return
    start = last_serial() + 1
    today = dt.date.today().strftime("%d.%m.%Y")
    codes = [make(start + i) for i in range(n)]
    append([[start + i, today, "(Vorrat)", "", "", c] for i, c in enumerate(codes)])
    out = os.path.join(base_dir(), f"schluessel_{start:06d}-{start + n - 1:06d}.txt")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(codes) + "\n")
    print(f"\n{n} Schlüssel gespeichert in:\n    {out}\n"
          "(eine Zeile pro Schlüssel, z. B. zum Hochladen bei Digistore24 als Lizenzschlüssel-Liste)\n")


def main():
    print("=== Lizenz-Generator Anhang-Drucker ===\n")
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
