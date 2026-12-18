# -*- coding: utf-8 -*-
"""
Lizenzschlüssel im üblichen Format XXXXX-XXXXX-XXXXX-XXXXX-XXXXX (25 Zeichen).

Aufbau (125 Bit): Prüfsumme (98 Bit, HMAC-SHA256 mit einem geheimen Schlüssel)
+ Version (3 Bit) + Seriennummer (24 Bit), Version und Seriennummer mit der
Prüfsumme verwürfelt, damit aufeinanderfolgende Schlüssel nicht ähnlich aussehen. Die Prüfung läuft offline.
Hinweis: Weil der geheime Schlüssel im Programm steckt, kann ein sehr
erfahrener Angreifer ihn theoretisch herauslesen. Für ein Programm dieser
Preisklasse ist das üblich und ausreichend.
"""
import hashlib
import hmac

_SECRET = bytes.fromhex("2ff4dce700a699645ec13083709a77a17038cd78891cc7a1805d06042d1dd535")
ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # ohne I, O, 0, 1 (Verwechslungsgefahr)
VERSION = 1
LENGTH = 25
MAC_BITS = 125 - 3 - 24


class LizenzFehler(ValueError):
    pass


def _mac(version, serial):
    msg = b"AnhangDrucker|%d|%d" % (version, serial)
    d = int.from_bytes(hmac.new(_SECRET, msg, hashlib.sha256).digest(), "big")
    return d >> (256 - MAC_BITS)


def _encode(n):
    chars = []
    for _i in range(LENGTH):
        chars.append(ALPHABET[n & 31])
        n >>= 5
    s = "".join(reversed(chars))
    return "-".join(s[i:i + 5] for i in range(0, LENGTH, 5))


def _decode(text):
    s = "".join(c for c in (text or "").upper() if c.isalnum())
    if len(s) != LENGTH or any(c not in ALPHABET for c in s):
        raise LizenzFehler("Der Lizenzschlüssel muss 25 Zeichen haben (XXXXX-XXXXX-XXXXX-XXXXX-XXXXX).")
    n = 0
    for c in s:
        n = (n << 5) | ALPHABET.index(c)
    return n


def _mask(mac):
    return int.from_bytes(hashlib.sha256(mac.to_bytes(13, "big")).digest()[:4], "big") & ((1 << 27) - 1)


def erzeugen(serial):
    """Nur für den Hersteller: erzeugt den Schlüssel zur Seriennummer (1 … 16.777.215)."""
    if not 0 < serial < (1 << 24):
        raise LizenzFehler("Seriennummer außerhalb des gültigen Bereichs.")
    mac = _mac(VERSION, serial)
    low = ((VERSION << 24) | serial) ^ _mask(mac)
    return _encode((mac << 27) | low)


def pruefen(key_text):
    """Gibt die Seriennummer zurück oder wirft LizenzFehler."""
    n = _decode(key_text)
    mac = n >> 27
    low = (n & ((1 << 27) - 1)) ^ _mask(mac)
    version, serial = low >> 24, low & ((1 << 24) - 1)
    if version != VERSION or serial == 0 or not hmac.compare_digest(
            mac.to_bytes(13, "big"), _mac(version, serial).to_bytes(13, "big")):
        raise LizenzFehler("Der Lizenzschlüssel ist ungültig. Bitte genau so einfügen, wie Sie ihn erhalten haben.")
    return serial


def normalisieren(key_text):
    return _encode(_decode(key_text))
