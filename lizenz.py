# -*- coding: utf-8 -*-
"""
Lizenzschlüssel (offline prüfbar).

Ein Schlüssel enthält den Namen des Kunden und das Ausstellungsdatum,
signiert mit dem privaten Ed25519-Schlüssel des Herstellers. Das Programm
enthält nur den öffentlichen Schlüssel: Es kann Schlüssel prüfen, aber
keine neuen erzeugen.
"""
import base64
import datetime as _dt

# Öffentlicher Schlüssel (passend zu privater_schluessel.pem des Herstellers)
PUBLIC_KEY_HEX = "3bc8ba477fa3d4795522dcd285889a8771f37c8505aeb20613f0cfccff8e5454"

FORMAT_VERSION = 1
EPOCH = _dt.date(2026, 1, 1)
MAX_NAME_BYTES = 60


class LizenzFehler(ValueError):
    pass


def _b32(data):
    s = base64.b32encode(data).decode("ascii").rstrip("=")
    return "-".join(s[i:i + 5] for i in range(0, len(s), 5))


def _unb32(text):
    s = "".join(c for c in text.upper() if c.isalnum())
    s = s.replace("0", "O").replace("1", "I").replace("8", "B")  # häufige Tippfehler
    s += "=" * (-len(s) % 8)
    try:
        return base64.b32decode(s)
    except Exception:
        raise LizenzFehler("Der Lizenzschlüssel ist unvollständig oder enthält ungültige Zeichen.")


def _payload(name, issued):
    raw = name.strip().encode("utf-8")
    if not raw:
        raise LizenzFehler("Name fehlt.")
    if len(raw) > MAX_NAME_BYTES:
        raise LizenzFehler(f"Name ist zu lang (höchstens {MAX_NAME_BYTES} Zeichen).")
    days = (issued - EPOCH).days
    return bytes([FORMAT_VERSION]) + days.to_bytes(2, "big") + raw


def erzeugen(private_key, name, issued=None):
    """Nur für den Hersteller: private_key ist ein Ed25519PrivateKey."""
    p = _payload(name, issued or _dt.date.today())
    return _b32(p + private_key.sign(p))


def pruefen(key_text):
    """Gibt (name, ausstellungsdatum) zurück oder wirft LizenzFehler."""
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

    data = _unb32(key_text or "")
    if len(data) < 3 + 1 + 64 or data[0] != FORMAT_VERSION:
        raise LizenzFehler("Das ist kein gültiger Lizenzschlüssel.")
    payload, sig = data[:-64], data[-64:]
    pub = Ed25519PublicKey.from_public_bytes(bytes.fromhex(PUBLIC_KEY_HEX))
    try:
        pub.verify(sig, payload)
    except InvalidSignature:
        raise LizenzFehler("Der Lizenzschlüssel ist ungültig. Bitte genau so einfügen, wie Sie ihn erhalten haben.")
    issued = EPOCH + _dt.timedelta(days=int.from_bytes(payload[1:3], "big"))
    return payload[3:].decode("utf-8"), issued
