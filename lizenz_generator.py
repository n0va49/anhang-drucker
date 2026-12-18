# -*- coding: utf-8 -*-
"""
Lizenz-Generator (nur für den Hersteller, NICHT an Kunden weitergeben).

Erwartet die Datei privater_schluessel.pem im selben Ordner.
Erzeugt für einen Kundennamen einen Lizenzschlüssel, kopiert ihn in die
Zwischenablage und trägt ihn in lizenzen.csv ein.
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


def load_private_key():
    path = os.path.join(base_dir(), "privater_schluessel.pem")
    if not os.path.exists(path):
        print("FEHLER: privater_schluessel.pem fehlt in", base_dir())
        input("Enter zum Beenden …")
        sys.exit(1)
    with open(path, "rb") as f:
        return serialization.load_pem_private_key(f.read(), password=None)


def to_clipboard(text):
    if os.name == "nt":
        try:
            subprocess.run("clip", input=text.encode("utf-16-le"), check=True, shell=True)
            return True
        except Exception:
            return False
    return False


def main():
    key = load_private_key()
    csv_path = os.path.join(base_dir(), "lizenzen.csv")
    print("=== Lizenz-Generator Anhang-Drucker ===")
    print("Leere Eingabe beendet das Programm.\n")
    while True:
        name = input("Kundenname (Firma oder Person): ").strip()
        if not name:
            break
        email = input("E-Mail des Kunden (nur für deine Liste, optional): ").strip()
        order = input("Bestellnummer (optional): ").strip()
        try:
            code = lizenz.erzeugen(key, name)
            lizenz.pruefen(code)  # Gegenprobe
        except lizenz.LizenzFehler as e:
            print("FEHLER:", e, "\n")
            continue
        print("\nLizenzschlüssel für", name, ":\n")
        print(code, "\n")
        if to_clipboard(code):
            print("(in die Zwischenablage kopiert)\n")
        new = not os.path.exists(csv_path)
        with open(csv_path, "a", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f, delimiter=";")
            if new:
                w.writerow(["Datum", "Name", "E-Mail", "Bestellnummer", "Lizenzschlüssel"])
            w.writerow([dt.date.today().strftime("%d.%m.%Y"), name, email, order, code])


if __name__ == "__main__":
    main()
