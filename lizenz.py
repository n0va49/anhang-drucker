# -*- coding: utf-8 -*-
"""
Lizenzschlüssel mit digitaler Signatur (Ed25519).

Ein Schlüssel enthält Version, Seriennummer und Ablaufdatum und ist mit dem
privaten Schlüssel des Herstellers signiert. Das Programm enthält nur den
ÖFFENTLICHEN Prüfschlüssel: Damit lassen sich Lizenzen prüfen, aber keine
neuen erzeugen. Der private Schlüssel liegt ausschließlich beim Hersteller
(Datei lizenz_privat.pem neben dem Lizenz-Generator) und gehört niemals in
dieses Repository.

Format: 112 Zeichen aus ALPHABET, in Achtergruppen mit Bindestrichen.
Inhalt (70 Byte): Version (1) + Seriennummer (3) + Ablauftag ab 1.1.2026 (2)
+ Signatur (64).
"""
import datetime as _dt

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

PUBLIC_KEY = bytes.fromhex("9260bd3980999d5a32055da3a6e3ce50e83be6e418c3bb24b1251e342bfc180b")
ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # ohne I, O, 0, 1 (Verwechslungsgefahr)
VERSION = 3
PAYLOAD_BYTES = 6
SIG_BYTES = 64
RAW_BYTES = PAYLOAD_BYTES + SIG_BYTES          # 70 Byte
LENGTH = RAW_BYTES * 8 // 5                    # 112 Zeichen
GROUP = 8
EPOCH = _dt.date(2026, 1, 1)
STANDARD_TAGE = 365
_CONTEXT = b"PrintPilotMail-Lizenz|"


class LizenzFehler(ValueError):
    pass


def _encode(raw):
    n = int.from_bytes(raw, "big")
    chars = []
    for _i in range(LENGTH):
        chars.append(ALPHABET[n & 31])
        n >>= 5
    s = "".join(reversed(chars))
    return "-".join(s[i:i + GROUP] for i in range(0, LENGTH, GROUP))


def _decode(text):
    s = "".join(c for c in (text or "").upper() if c.isalnum())
    if len(s) != LENGTH or any(c not in ALPHABET for c in s):
        raise LizenzFehler("Der Lizenzschlüssel ist unvollständig oder hat ein altes Format. "
                           "Bitte den kompletten Schlüssel aus Ihrer E-Mail einfügen.")
    n = 0
    for c in s:
        n = (n << 5) | ALPHABET.index(c)
    return n.to_bytes(RAW_BYTES, "big")


def _payload(serial, day):
    return bytes([VERSION]) + serial.to_bytes(3, "big") + day.to_bytes(2, "big")


def erzeugen(serial, gueltig_bis, private_key):
    """Nur für den Hersteller (Lizenz-Generator). private_key: Ed25519PrivateKey."""
    if not 0 < serial < (1 << 24):
        raise LizenzFehler("Seriennummer außerhalb des gültigen Bereichs.")
    day = (gueltig_bis - EPOCH).days
    if not 0 < day < (1 << 16):
        raise LizenzFehler("Datum außerhalb des gültigen Bereichs.")
    payload = _payload(serial, day)
    return _encode(payload + private_key.sign(_CONTEXT + payload))


def pruefen(key_text):
    """Gibt (seriennummer, gueltig_bis) zurück oder wirft LizenzFehler.
    Ob das Datum schon vorbei ist, prüft das Programm selbst."""
    raw = _decode(key_text)
    payload, sig = raw[:PAYLOAD_BYTES], raw[PAYLOAD_BYTES:]
    try:
        Ed25519PublicKey.from_public_bytes(PUBLIC_KEY).verify(sig, _CONTEXT + payload)
    except InvalidSignature:
        raise LizenzFehler("Der Lizenzschlüssel ist ungültig. Bitte genau so einfügen, wie Sie ihn erhalten haben.")
    version = payload[0]
    serial = int.from_bytes(payload[1:4], "big")
    day = int.from_bytes(payload[4:6], "big")
    if version != VERSION or serial == 0:
        raise LizenzFehler("Der Lizenzschlüssel ist ungültig. Bitte genau so einfügen, wie Sie ihn erhalten haben.")
    return serial, EPOCH + _dt.timedelta(days=day)


def normalisieren(key_text):
    return _encode(_decode(key_text))
