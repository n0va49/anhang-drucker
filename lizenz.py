# -*- coding: utf-8 -*-
"""
Lizenzschlüssel im üblichen Format XXXXX-XXXXX-XXXXX-XXXXX-XXXXX (25 Zeichen).

Aufbau (125 Bit): Prüfsumme (84 Bit, HMAC-SHA256 mit einem geheimen Schlüssel)
+ Version (3 Bit) + Seriennummer (24 Bit) + Ablaufdatum (14 Bit, Tage ab
1.1.2026). Version, Seriennummer und Datum sind mit der Prüfsumme verwürfelt,
damit aufeinanderfolgende Schlüssel nicht ähnlich aussehen. Die Prüfung läuft
offline. Weil der geheime Schlüssel im Programm steckt, könnte ein sehr
erfahrener Angreifer ihn theoretisch herauslesen; für ein Programm dieser
Preisklasse ist das üblich.
"""
import datetime as _dt
import hashlib
import hmac

_SECRET = bytes.fromhex("2ff4dce700a699645ec13083709a77a17038cd78891cc7a1805d06042d1dd535")
ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # ohne I, O, 0, 1 (Verwechslungsgefahr)
VERSION = 2
LENGTH = 25
LOW_BITS = 3 + 24 + 14
MAC_BITS = 125 - LOW_BITS
EPOCH = _dt.date(2026, 1, 1)
STANDARD_TAGE = 365


class LizenzFehler(ValueError):
    pass


def _mac(version, serial, day):
    msg = b"AnhangDrucker|%d|%d|%d" % (version, serial, day)
    d = int.from_bytes(hmac.new(_SECRET, msg, hashlib.sha256).digest(), "big")
    return d >> (256 - MAC_BITS)


def _mask(mac):
    return int.from_bytes(hashlib.sha256(mac.to_bytes(11, "big")).digest()[:8], "big") & ((1 << LOW_BITS) - 1)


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


def erzeugen(serial, gueltig_bis=None):
    """Nur für den Hersteller. gueltig_bis: letzter gültiger Tag (Standard: heute + 1 Jahr)."""
    if not 0 < serial < (1 << 24):
        raise LizenzFehler("Seriennummer außerhalb des gültigen Bereichs.")
    gueltig_bis = gueltig_bis or (_dt.date.today() + _dt.timedelta(days=STANDARD_TAGE))
    day = (gueltig_bis - EPOCH).days
    if not 0 < day < (1 << 14):
        raise LizenzFehler("Datum außerhalb des gültigen Bereichs.")
    mac = _mac(VERSION, serial, day)
    low = ((VERSION << 38) | (serial << 14) | day) ^ _mask(mac)
    return _encode((mac << LOW_BITS) | low)


def pruefen(key_text):
    """Gibt (seriennummer, gueltig_bis) zurück oder wirft LizenzFehler.
    Ob das Datum schon vorbei ist, prüft das Programm selbst."""
    n = _decode(key_text)
    mac = n >> LOW_BITS
    low = (n & ((1 << LOW_BITS) - 1)) ^ _mask(mac)
    version, serial, day = low >> 38, (low >> 14) & ((1 << 24) - 1), low & ((1 << 14) - 1)
    if version != VERSION or serial == 0 or not hmac.compare_digest(
            mac.to_bytes(11, "big"), _mac(version, serial, day).to_bytes(11, "big")):
        raise LizenzFehler("Der Lizenzschlüssel ist ungültig. Bitte genau so einfügen, wie Sie ihn erhalten haben.")
    return serial, EPOCH + _dt.timedelta(days=day)


def normalisieren(key_text):
    return _encode(_decode(key_text))
