# -*- coding: utf-8 -*-
"""
PrintPilot Mail (früher Anhang-Drucker)
Liest ein E-Mail-Postfach (IMAP mit App-Passwort, z. B. Gmail, GMX, WEB.DE,
T-Online, IONOS – oder Gmail über die Google-API), sammelt alle PDF-, JPEG-
und PNG-Anhänge in einer Liste und druckt sie auf Knopfdruck.
"""
import base64
import email
import email.policy
import imaplib
import json
import socket
import os
import shutil
import sys
import time
import traceback
from datetime import datetime
from email.utils import parseaddr, parsedate_to_datetime

from PySide6.QtCore import (QObject, QRunnable, QThreadPool, QTimer, Qt,
                            QUrl, Signal, QRectF, QByteArray, QUrlQuery)
from PySide6.QtGui import (QDesktopServices, QImage, QImageReader, QPainter, QAction,
                           QShortcut, QKeySequence, QTextDocument, QFont, QPageLayout,
                           QIcon, QPixmap, QPalette, QColor)
from PySide6.QtPrintSupport import QPrintDialog, QPrinter, QPrinterInfo
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QCheckBox,
                               QComboBox, QDialog, QDialogButtonBox, QFileDialog,
                               QFormLayout, QHBoxLayout,
                               QHeaderView, QLabel, QLineEdit, QMainWindow,
                               QMessageBox, QPushButton, QSpinBox,
                               QStatusBar, QTableWidget, QTableWidgetItem,
                               QVBoxLayout, QWidget, QGroupBox, QSizePolicy,
                               QSystemTrayIcon, QMenu, QTextBrowser, QStyleFactory)

import lizenz
import sprachen
import store_modus
from icon_data import ICON_PNG
from sprachen import _

APP_NAME = "PrintPilot Mail"
APP_VERSION = "4.0.2"
TRIAL_DAYS = 14
SHOP_URL = "https://printpilot-mail.de/#preise"
COPYRIGHT_HOLDER = "N0VA49"
COPYRIGHT_YEAR = 2026
SUPPORT_EMAIL = ""
try:  # wird beim Bauen aus den GitHub-Variablen SUPPORT_EMAIL und SHOP_URL erzeugt
    import kontakt
    SUPPORT_EMAIL = getattr(kontakt, "SUPPORT_EMAIL", "") or SUPPORT_EMAIL
    SHOP_URL = getattr(kontakt, "SHOP_URL", "") or SHOP_URL
except ImportError:
    pass
SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]
STATE_VERSION = 2
MIN_TEXT_IMAGE = 15 * 1024  # kleinere Bilder im Text gelten als Logo/Symbol
ALLOWED_EXT = {".pdf": "PDF", ".jpg": "JPEG", ".jpeg": "JPEG", ".png": "PNG"}
ALLOWED_MIME = {"application/pdf": "PDF", "image/jpeg": "JPEG",
                "image/jpg": "JPEG", "image/png": "PNG"}


# --------------------------------------------------------------------------
# Pfade
# --------------------------------------------------------------------------
def app_dir():
    """Ordner der exe (bzw. des Skripts)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def data_dir():
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    d = os.path.join(base, "PrintPilotMail")
    if store_modus.ist_store():
        return store_modus.daten_ordner(d)
    old = os.path.join(base, "AnhangDrucker")  # Daten der Vorversion übernehmen
    if not os.path.exists(d) and os.path.isdir(old):
        try:
            os.rename(old, d)
        except OSError:
            pass
    os.makedirs(d, exist_ok=True)
    return d


def cache_dir():
    d = os.path.join(data_dir(), "anhaenge")
    os.makedirs(d, exist_ok=True)
    return d


CREDENTIALS_FILE = lambda: os.path.join(data_dir(), "credentials.json")
TOKEN_FILE = lambda: os.path.join(data_dir(), "token.json")
STATE_FILE = lambda: os.path.join(data_dir(), "status.json")
SETTINGS_FILE = lambda: os.path.join(data_dir(), "einstellungen.json")
ACCOUNT_FILE = lambda: os.path.join(data_dir(), "konto.json")
LICENSE_FILE = lambda: os.path.join(data_dir(), "lizenz.json")


def load_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save_json(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def find_credentials():
    """credentials.json suchen: AppData, dann neben der exe."""
    p = CREDENTIALS_FILE()
    if os.path.exists(p):
        return p
    for name in os.listdir(app_dir()):
        low = name.lower()
        if low == "credentials.json" or (low.startswith("client_secret") and low.endswith(".json")):
            src = os.path.join(app_dir(), name)
            shutil.copyfile(src, p)
            return p
    return None


def safe_filename(name):
    keep = "".join(c if c not in '<>:"/\\|?*\r\n\t' else "_" for c in name)
    return keep.strip() or "anhang"


def human_size(n):
    if n is None:
        return ""
    for unit in ["B", "KB", "MB", "GB"]:
        if n < 1024:
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} TB"


# --------------------------------------------------------------------------
# Gmail
# --------------------------------------------------------------------------
class Gmail:
    """Gmail über die Google-API (braucht eine eigene credentials.json)."""
    kind = "gmail_api"

    def __init__(self):
        self.service = None
        self.email = None

    def login(self, interactive=True):
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build

        creds = None
        if os.path.exists(TOKEN_FILE()):
            try:
                creds = Credentials.from_authorized_user_file(TOKEN_FILE(), SCOPES)
            except Exception:
                creds = None
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
            except Exception:
                creds = None
        if not creds or not creds.valid:
            if not interactive:
                raise RuntimeError("Nicht angemeldet.")
            cred_path = find_credentials()
            if not cred_path:
                raise FileNotFoundError("credentials.json fehlt")
            flow = InstalledAppFlow.from_client_secrets_file(cred_path, SCOPES)
            creds = flow.run_local_server(
                port=0, open_browser=True,
                authorization_prompt_message="",
                success_message="Anmeldung erfolgreich. Sie können dieses Fenster schließen und zum Programm zurückkehren.")
        with open(TOKEN_FILE(), "w", encoding="utf-8") as f:
            f.write(creds.to_json())
        self.service = build("gmail", "v1", credentials=creds, cache_discovery=False)
        prof = self.service.users().getProfile(userId="me").execute()
        self.email = prof.get("emailAddress")
        return self.email

    def close(self):
        self.service = None

    def logout(self):
        self.service = None
        self.email = None
        try:
            os.remove(TOKEN_FILE())
        except FileNotFoundError:
            pass

    # ---- Nachrichten --------------------------------------------------
    @property
    def connected(self):
        return self.service is not None

    def get_message(self, msg_id):
        return self.service.users().messages().get(userId="me", id=msg_id, format="full").execute()

    def list_message_ids(self, days, limit):
        query = (f"has:attachment newer_than:{days}d "
                 "-in:sent -in:drafts -in:chats -in:trash -in:spam")
        ids, token = [], None
        while len(ids) < limit:
            resp = self.service.users().messages().list(
                userId="me", q=query, pageToken=token,
                maxResults=min(100, limit - len(ids))).execute()
            ids.extend(m["id"] for m in resp.get("messages", []))
            token = resp.get("nextPageToken")
            if not token:
                break
        return ids

    def get_messages(self, ids, progress=None):
        """Volle Nachrichten in Stapeln zu 25 abrufen."""
        results = {}
        errors = []

        def cb(request_id, response, exception):
            if exception is not None:
                errors.append((request_id, exception))
            else:
                results[request_id] = response

        for i in range(0, len(ids), 25):
            chunk = ids[i:i + 25]
            for attempt in range(3):
                batch = self.service.new_batch_http_request(callback=cb)
                todo = [m for m in chunk if m not in results]
                if not todo:
                    break
                errors.clear()
                for mid in todo:
                    batch.add(self.service.users().messages().get(
                        userId="me", id=mid, format="full"), request_id=mid)
                batch.execute()
                if not errors:
                    break
                time.sleep(1.5 * (attempt + 1))
            if progress:
                progress(min(i + 25, len(ids)), len(ids))
        return results

    def download_attachment(self, msg_id, att_id):
        att = self.service.users().messages().attachments().get(
            userId="me", messageId=msg_id, id=att_id).execute()
        return base64.urlsafe_b64decode(att["data"].encode("ascii"))


# --------------------------------------------------------------------------
# Passwort sicher ablegen (Windows: DPAPI, an das Windows-Konto gebunden)
# --------------------------------------------------------------------------
def _dpapi(data, protect):
    import ctypes
    from ctypes import wintypes

    class BLOB(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    buf = ctypes.create_string_buffer(data, len(data))
    blob_in = BLOB(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char)))
    blob_out = BLOB()
    fn = ctypes.windll.crypt32.CryptProtectData if protect else ctypes.windll.crypt32.CryptUnprotectData
    if not fn(ctypes.byref(blob_in), None, None, None, None, 0x01, ctypes.byref(blob_out)):
        raise OSError("Passwort konnte nicht ver-/entschlüsselt werden.")
    try:
        return ctypes.string_at(blob_out.pbData, blob_out.cbData)
    finally:
        ctypes.windll.kernel32.LocalFree(blob_out.pbData)


def protect_secret(text):
    raw = text.encode("utf-8")
    if os.name == "nt":
        return "dpapi:" + base64.b64encode(_dpapi(raw, True)).decode("ascii")
    return "b64:" + base64.b64encode(raw).decode("ascii")


def unprotect_secret(stored):
    if not stored:
        return ""
    kind, _, val = stored.partition(":")
    raw = base64.b64decode(val)
    if kind == "dpapi":
        raw = _dpapi(raw, False)
    return raw.decode("utf-8")


# --------------------------------------------------------------------------
# IMAP (Gmail mit App-Passwort, GMX, WEB.DE, T-Online, IONOS, …)
# --------------------------------------------------------------------------
# Name -> (Server, Port, Hinweis)
# Name -> (Server, Port, Hinweis, Domains für die automatische Erkennung)
# Port 993 = SSL/TLS, andere Ports (z. B. 143, 1143) = STARTTLS
PROVIDERS = [
    ('Gmail / Google Workspace', 'imap.gmail.com', 993, 'Bei Gmail brauchen Sie ein App-Passwort (nicht Ihr normales Passwort): Google-Konto → Sicherheit → 2-Schritt-Bestätigung einschalten → App-Passwörter. Das 16-stellige Passwort hier eintragen.', 'gmail.com googlemail.com'),
    ('GMX', 'imap.gmx.net', 993, 'Bei GMX zuerst im Webmail unter Einstellungen → POP3/IMAP Abruf den IMAP-Zugriff erlauben. Mit 2-Faktor-Schutz: ein Anwendungspasswort verwenden.', 'gmx.de gmx.net gmx.at gmx.ch'),
    ('WEB.DE', 'imap.web.de', 993, 'Bei WEB.DE zuerst im Webmail unter Einstellungen → POP3/IMAP Abruf den IMAP-Zugriff erlauben. Mit 2-Faktor-Schutz: ein Anwendungspasswort verwenden.', 'web.de'),
    ('T-Online / Telekom', 'secureimap.t-online.de', 993, 'Bei T-Online im E-Mail-Center ein eigenes „Passwort für E-Mail-Programme“ anlegen und hier eintragen.', 't-online.de magenta.de'),
    ('freenet', 'mx.freenet.de', 993, 'Falls nötig, im Webmail des Anbieters den IMAP-Zugriff einschalten. Mit 2-Faktor-Schutz ein App-Passwort verwenden.', 'freenet.de'),
    ('IONOS (1&1)', 'imap.ionos.de', 993, 'Ihr normales Passwort des E-Mail-Postfachs.', 'online.de onlinehome.de'),
    ('STRATO', 'imap.strato.de', 993, 'Ihr normales Passwort des E-Mail-Postfachs.', ''),
    ('Vodafone / Arcor', 'imap.vodafonemail.de', 993, 'Falls nötig, im Webmail des Anbieters den IMAP-Zugriff einschalten. Mit 2-Faktor-Schutz ein App-Passwort verwenden.', 'vodafonemail.de arcor.de'),
    ('mail.de', 'imap.mail.de', 993, 'Mit 2-Faktor-Schutz brauchen Sie ein App-Passwort, das Sie in den Kontoeinstellungen Ihres Anbieters erzeugen. Sonst Ihr normales Passwort.', 'mail.de'),
    ('Posteo', 'posteo.de', 993, 'Mit 2-Faktor-Schutz brauchen Sie ein App-Passwort, das Sie in den Kontoeinstellungen Ihres Anbieters erzeugen. Sonst Ihr normales Passwort.', 'posteo.de posteo.net'),
    ('mailbox.org', 'imap.mailbox.org', 993, 'Mit 2-Faktor-Schutz brauchen Sie ein App-Passwort, das Sie in den Kontoeinstellungen Ihres Anbieters erzeugen. Sonst Ihr normales Passwort.', 'mailbox.org'),
    ('1blu', 'imap.1blu.de', 993, 'Ihr normales Passwort des E-Mail-Postfachs.', ''),
    ('Hetzner', 'mail.your-server.de', 993, 'Ihr normales Passwort des E-Mail-Postfachs.', ''),
    ('Hostinger', 'imap.hostinger.com', 993, 'Ihr normales Passwort des E-Mail-Postfachs.', ''),
    ('A1 (Österreich)', 'securemail.a1.net', 993, 'Mit 2-Faktor-Schutz brauchen Sie ein App-Passwort, das Sie in den Kontoeinstellungen Ihres Anbieters erzeugen. Sonst Ihr normales Passwort.', 'aon.at a1.net'),
    ('Bluewin / Swisscom', 'imaps.bluewin.ch', 993, 'Mit 2-Faktor-Schutz brauchen Sie ein App-Passwort, das Sie in den Kontoeinstellungen Ihres Anbieters erzeugen. Sonst Ihr normales Passwort.', 'bluewin.ch'),
    ('mail.com', 'imap.mail.com', 993, 'Falls nötig, im Webmail des Anbieters den IMAP-Zugriff einschalten. Mit 2-Faktor-Schutz ein App-Passwort verwenden.', 'mail.com email.com usa.com post.com'),
    ('Yahoo Mail', 'imap.mail.yahoo.com', 993, 'Bei Yahoo in den Kontoeinstellungen ein App-Passwort erzeugen und hier eintragen.', 'yahoo.com yahoo.de yahoo.fr yahoo.co.uk yahoo.it yahoo.es ymail.com'),
    ('AOL Mail', 'imap.aol.com', 993, 'Mit 2-Faktor-Schutz brauchen Sie ein App-Passwort, das Sie in den Kontoeinstellungen Ihres Anbieters erzeugen. Sonst Ihr normales Passwort.', 'aol.com aol.de'),
    ('iCloud Mail', 'imap.mail.me.com', 993, 'Bei iCloud unter appleid.apple.com ein app-spezifisches Passwort erzeugen.', 'icloud.com me.com mac.com'),
    ('Zoho Mail (EU)', 'imap.zoho.eu', 993, 'Falls nötig, im Webmail des Anbieters den IMAP-Zugriff einschalten. Mit 2-Faktor-Schutz ein App-Passwort verwenden.', 'zohomail.eu'),
    ('Zoho Mail', 'imap.zoho.com', 993, 'Falls nötig, im Webmail des Anbieters den IMAP-Zugriff einschalten. Mit 2-Faktor-Schutz ein App-Passwort verwenden.', 'zoho.com zohomail.com'),
    ('Fastmail', 'imap.fastmail.com', 993, 'Mit 2-Faktor-Schutz brauchen Sie ein App-Passwort, das Sie in den Kontoeinstellungen Ihres Anbieters erzeugen. Sonst Ihr normales Passwort.', 'fastmail.com fastmail.fm'),
    ('Proton Mail (Bridge)', '127.0.0.1', 1143, 'Proton Mail geht nur über die Proton Mail Bridge (ab Proton Mail Plus). Bridge starten und das dort angezeigte Passwort hier eintragen.', 'proton.me protonmail.com pm.me'),
    ('Orange', 'imap.orange.fr', 993, 'Mit 2-Faktor-Schutz brauchen Sie ein App-Passwort, das Sie in den Kontoeinstellungen Ihres Anbieters erzeugen. Sonst Ihr normales Passwort.', 'orange.fr wanadoo.fr'),
    ('Free', 'imap.free.fr', 993, 'Falls nötig, im Webmail des Anbieters den IMAP-Zugriff einschalten. Mit 2-Faktor-Schutz ein App-Passwort verwenden.', 'free.fr'),
    ('SFR', 'imap.sfr.fr', 993, 'Mit 2-Faktor-Schutz brauchen Sie ein App-Passwort, das Sie in den Kontoeinstellungen Ihres Anbieters erzeugen. Sonst Ihr normales Passwort.', 'sfr.fr neuf.fr'),
    ('La Poste', 'imap.laposte.net', 993, 'Falls nötig, im Webmail des Anbieters den IMAP-Zugriff einschalten. Mit 2-Faktor-Schutz ein App-Passwort verwenden.', 'laposte.net'),
    ('Libero', 'imapmail.libero.it', 993, 'Mit 2-Faktor-Schutz brauchen Sie ein App-Passwort, das Sie in den Kontoeinstellungen Ihres Anbieters erzeugen. Sonst Ihr normales Passwort.', 'libero.it'),
    ('Virgilio', 'in.virgilio.it', 993, 'Mit 2-Faktor-Schutz brauchen Sie ein App-Passwort, das Sie in den Kontoeinstellungen Ihres Anbieters erzeugen. Sonst Ihr normales Passwort.', 'virgilio.it'),
    ('KPN', 'imap.kpnmail.nl', 993, 'Mit 2-Faktor-Schutz brauchen Sie ein App-Passwort, das Sie in den Kontoeinstellungen Ihres Anbieters erzeugen. Sonst Ihr normales Passwort.', 'kpnmail.nl planet.nl'),
    ('Ziggo', 'imap.ziggo.nl', 993, 'Mit 2-Faktor-Schutz brauchen Sie ein App-Passwort, das Sie in den Kontoeinstellungen Ihres Anbieters erzeugen. Sonst Ihr normales Passwort.', 'ziggo.nl'),
    ('WP Poczta', 'imap.wp.pl', 993, 'Falls nötig, im Webmail des Anbieters den IMAP-Zugriff einschalten. Mit 2-Faktor-Schutz ein App-Passwort verwenden.', 'wp.pl'),
    ('Onet Poczta', 'imap.poczta.onet.pl', 993, 'Falls nötig, im Webmail des Anbieters den IMAP-Zugriff einschalten. Mit 2-Faktor-Schutz ein App-Passwort verwenden.', 'onet.pl op.pl'),
    ('Interia', 'poczta.interia.pl', 993, 'Falls nötig, im Webmail des Anbieters den IMAP-Zugriff einschalten. Mit 2-Faktor-Schutz ein App-Passwort verwenden.', 'interia.pl'),
    ('o2.pl', 'poczta.o2.pl', 993, 'Falls nötig, im Webmail des Anbieters den IMAP-Zugriff einschalten. Mit 2-Faktor-Schutz ein App-Passwort verwenden.', 'o2.pl tlen.pl'),
    ('Seznam', 'imap.seznam.cz', 993, 'Falls nötig, im Webmail des Anbieters den IMAP-Zugriff einschalten. Mit 2-Faktor-Schutz ein App-Passwort verwenden.', 'seznam.cz'),
    ('Yandex Mail', 'imap.yandex.com', 993, 'Mit 2-Faktor-Schutz brauchen Sie ein App-Passwort, das Sie in den Kontoeinstellungen Ihres Anbieters erzeugen. Sonst Ihr normales Passwort.', 'yandex.ru yandex.com ya.ru'),
    ('Mail.ru', 'imap.mail.ru', 993, 'Mit 2-Faktor-Schutz brauchen Sie ein App-Passwort, das Sie in den Kontoeinstellungen Ihres Anbieters erzeugen. Sonst Ihr normales Passwort.', 'mail.ru inbox.ru list.ru bk.ru'),
    ('Anderer Anbieter (IMAP)', '', 993, 'Server und Port finden Sie in der Hilfe Ihres E-Mail-Anbieters (Stichwort „IMAP-Server“). Hinweis: Outlook.com/Hotmail erlaubt keine Anmeldung per Passwort mehr.', ''),
]


def provider_for_email(addr):
    dom = addr.rsplit("@", 1)[-1].strip().lower()
    for i, p in enumerate(PROVIDERS):
        if dom and dom in p[4].split():
            return i
    return None


INTERESTING_BS = ('"application" "pdf"', '"image" "jpeg"', '"image" "jpg"', '"image" "png"',
                  '"application" "octet-stream"', '.pdf"', '.jpg"', '.jpeg"', '.png"')
TEXT_MIME = ("text/plain", "text/html")


def _imap_date(days):
    d = datetime.fromtimestamp(time.time() - days * 86400)
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    return f"{d.day:02d}-{months[d.month - 1]}-{d.year}"


def _imap_quote(name):
    return '"' + name.replace("\\", "\\\\").replace('"', '\\"') + '"'


# Anbieter, deren App-Passwörter mit Leerzeichen angezeigt werden (z. B. „abcd efgh ijkl mnop“)
_APP_PW_HOSTS = ("imap.gmail.com", "imap.mail.yahoo.com", "imap.mail.me.com", "imap.aol.com")


def _clean_login(host, user, password):
    """Entfernt unsichtbare Zeichen, die beim Kopieren von E-Mail-Adresse oder
    App-Passwort leicht mitkommen (Leerzeichen am Anfang/Ende, Zeilenumbrüche,
    geschützte Leerzeichen). Gmail lehnt solche Anmeldungen sonst mit
    „Failed to parse your command“ ab."""
    ws = "\u00a0\u2007\u202f\u200b\ufeff"
    user = "".join(ch for ch in (user or "") if ch not in ws).strip()
    pw = (password or "").replace("\r", "").replace("\n", "").replace("\t", "")
    for ch in ws:
        pw = pw.replace(ch, " " if ch in "\u00a0\u2007\u202f" else "")
    pw = pw.strip()
    compact = pw.replace(" ", "")
    if (host or "").lower() in _APP_PW_HOSTS and len(compact) == 16 and compact.isalnum():
        pw = compact
    return user, pw


def _imap_login(conn, user, password):
    """LOGIN mit korrekt gequoteter Adresse; bei Umlauten o. Ä. im Passwort
    AUTHENTICATE PLAIN (UTF-8), weil LOGIN nur ASCII erlaubt."""
    try:
        (user + password).encode("ascii")
    except UnicodeEncodeError:
        cred = ("\0" + user + "\0" + password).encode("utf-8")
        return conn.authenticate("PLAIN", lambda _resp: cred)
    return conn.login(_imap_quote(user), password)


def mime_to_payload(part, part_id="0"):
    """Wandelt eine email.message in das Gmail-API-Format um, das der Rest des
    Programms versteht. Text wird direkt mitgeliefert, Dateien bekommen eine
    attachmentId (= Teil-Nummer) und werden bei Bedarf nachgeladen."""
    headers = []
    for k, v in part.items():
        try:
            v = str(v)
        except Exception:
            v = ""
        headers.append({"name": k, "value": v})
    mime = part.get_content_type()
    try:
        fname = part.get_filename() or ""
    except Exception:
        fname = ""
    node = {"partId": part_id, "mimeType": mime, "filename": fname,
            "headers": headers, "body": {"size": 0}}
    if part.is_multipart():
        node["parts"] = [mime_to_payload(p, f"{part_id}.{i}")
                         for i, p in enumerate(part.get_payload())]
        return node
    try:
        data = part.get_payload(decode=True) or b""
    except Exception:
        data = b""
    node["body"]["size"] = len(data)
    if not data:
        return node
    if mime in TEXT_MIME and not (part.get("Content-Disposition", "").lower().startswith("attachment")):
        node["body"]["data"] = base64.urlsafe_b64encode(data).decode("ascii")
    else:
        node["body"]["attachmentId"] = part_id
    return node


def find_part(part, part_id):
    if part_id == "0":
        return part
    idx = [int(x) for x in part_id.split(".")[1:]]
    for i in idx:
        part = part.get_payload()[i]
    return part


class ImapMail:
    kind = "imap"

    def __init__(self):
        self.conn = None
        self.email = None
        self.uidvalidity = None
        self._cache = {}  # uid -> email.message (zuletzt geladene)

    @property
    def connected(self):
        return self.conn is not None

    @staticmethod
    def account():
        return load_json(ACCOUNT_FILE(), {})

    def login(self, interactive=True):
        acc = self.account()
        if acc.get("mode") != "imap" or not acc.get("host"):
            raise RuntimeError(_("Kein E-Mail-Konto eingerichtet."))
        self.connect(acc["host"], int(acc.get("port") or 993), acc["user"],
                     unprotect_secret(acc.get("password")), acc.get("folder") or "INBOX")
        return self.email

    def connect(self, host, port, user, password, folder):
        self.close()
        try:
            if int(port) == 993:
                conn = imaplib.IMAP4_SSL(host, port, timeout=30)
            else:
                import ssl
                conn = imaplib.IMAP4(host, port, timeout=30)
                ctx = ssl.create_default_context()
                if host in ("127.0.0.1", "localhost"):  # z. B. Proton Mail Bridge (eigenes Zertifikat)
                    ctx.check_hostname = False
                    ctx.verify_mode = ssl.CERT_NONE
                conn.starttls(ssl_context=ctx)
        except (socket.gaierror, OSError, imaplib.IMAP4.error) as e:
            raise RuntimeError(_("Server {server} nicht erreichbar ({fehler}).").format(server=f"{host}:{port}", fehler=e))
        user, password = _clean_login(host, user, password)
        try:
            _imap_login(conn, user, password)
        except imaplib.IMAP4.error as e:
            raise RuntimeError(
                _("Anmeldung abgelehnt. Bitte E-Mail-Adresse und Passwort prüfen. Bei Gmail, Yahoo, iCloud "
                  "und aktivem 2-Faktor-Schutz brauchen Sie ein App-Passwort.") + "\n\n(Server: "
                + (e.args[0].decode(errors="replace") if e.args and isinstance(e.args[0], bytes) else str(e)) + ")")
        typ, data = conn.select(_imap_quote(folder), readonly=True)
        if typ != "OK":
            conn.logout()
            raise RuntimeError(_("Ordner „{ordner}“ nicht gefunden.").format(ordner=folder))
        typ, data = conn.response("UIDVALIDITY")
        self.uidvalidity = (data[0].decode() if data and data[0] else "0")
        self.conn, self.email, self.folder = conn, user, folder
        self.login_data = (host, port, user, password, folder)

    def close(self):
        if self.conn is not None:
            try:
                self.conn.logout()
            except Exception:
                pass
        self.conn = None

    def logout(self):
        self.close()
        self.email = None
        acc = self.account()
        acc.pop("password", None)
        save_json(ACCOUNT_FILE(), acc)

    def _cmd(self, fn, *args):
        """IMAP-Befehl; bei abgebrochener Verbindung einmal neu verbinden."""
        try:
            return fn(self.conn)(*args)
        except (imaplib.IMAP4.abort, OSError, AttributeError):
            self.connect(*self.login_data)
            return fn(self.conn)(*args)

    def _mid(self, uid):
        return f"imap-{self.uidvalidity}-{uid}"

    @staticmethod
    def _uid(mid):
        return mid.rsplit("-", 1)[1]

    def list_message_ids(self, days, limit):
        self._cmd(lambda c: c.noop)
        typ, data = self._cmd(lambda c: c.uid, "SEARCH", None, "SINCE", _imap_date(days))
        uids = data[0].split() if data and data[0] else []
        uids = [u.decode() for u in reversed(uids)][:limit]
        return [self._mid(u) for u in uids]

    def get_messages(self, ids, progress=None):
        import re
        results = {}
        uid_map = {self._uid(m): m for m in ids}
        uids = list(uid_map)
        wanted = []
        for i in range(0, len(uids), 100):
            chunk = uids[i:i + 100]
            typ, data = self._cmd(lambda c: c.uid, "FETCH", ",".join(chunk), "(UID BODYSTRUCTURE)")
            records = []
            for item in data or []:
                piece = (item[0] + b" " + item[1]) if isinstance(item, tuple) else (item or b"")
                if re.match(rb"\d+ \(", piece) or not records:
                    records.append(piece)
                else:
                    records[-1] += piece
            for rec in records:
                txt = rec.decode("utf-8", "replace")
                m = re.search(r"UID (\d+)", txt)
                if not m:
                    continue
                uid = m.group(1)
                mid = uid_map.get(uid, self._mid(uid))
                if any(k in txt.lower() for k in INTERESTING_BS):
                    wanted.append(uid)
                else:
                    results[mid] = {"id": mid, "payload": {"headers": []}}
        for n, uid in enumerate(wanted, 1):
            mid = uid_map.get(uid, self._mid(uid))
            try:
                results[mid] = self.get_message(mid)
            except Exception:
                traceback.print_exc()
            if progress:
                progress(n, len(wanted))
        return results

    def _fetch(self, uid):
        if uid in self._cache:
            return self._cache[uid]
        typ, data = self._cmd(lambda c: c.uid, "FETCH", uid, "(INTERNALDATE BODY.PEEK[])")
        raw, meta = None, b""
        for item in data or []:
            if isinstance(item, tuple):
                meta, raw = item[0], item[1]
                break
        if raw is None:
            raise RuntimeError(_("E-Mail nicht mehr auf dem Server gefunden."))
        msg = email.message_from_bytes(raw, policy=email.policy.default)
        ts = 0
        tup = imaplib.Internaldate2tuple(meta)
        if tup:
            ts = time.mktime(tup)
        if len(self._cache) > 20:
            self._cache.clear()
        self._cache[uid] = (msg, ts)
        return msg, ts

    def get_message(self, msg_id):
        msg, ts = self._fetch(self._uid(msg_id))
        return {"id": msg_id, "threadId": msg_id, "internalDate": str(int(ts * 1000)),
                "payload": mime_to_payload(msg)}

    def download_attachment(self, msg_id, att_id):
        msg, _ts = self._fetch(self._uid(msg_id))
        return find_part(msg, att_id).get_payload(decode=True) or b""


def make_backend():
    acc = load_json(ACCOUNT_FILE(), {})
    return Gmail() if acc.get("mode") == "gmail_api" else ImapMail()


def header(msg, name):
    for h in msg.get("payload", {}).get("headers", []):
        if h.get("name", "").lower() == name.lower():
            return h.get("value", "")
    return ""


def walk_parts(part):
    yield part
    for p in part.get("parts", []) or []:
        yield from walk_parts(p)


def extract_attachments(msg):
    """Liefert eine Liste von Anhang-Einträgen (dict) einer Nachricht."""
    out = []
    sender_raw = header(msg, "From")
    name, addr = parseaddr(sender_raw)
    subject = header(msg, "Subject") or "(kein Betreff)"
    try:
        ts = int(msg.get("internalDate", "0")) / 1000.0
    except ValueError:
        ts = 0
    if not ts:
        try:
            ts = parsedate_to_datetime(header(msg, "Date")).timestamp()
        except Exception:
            ts = 0
    for idx, part in enumerate(walk_parts(msg.get("payload", {}))):
        fname = part.get("filename") or ""
        mime = (part.get("mimeType") or "").lower()
        body = part.get("body", {}) or {}
        if not (body.get("attachmentId") or body.get("data")):
            continue
        disp = ""
        cid = False
        for h in part.get("headers", []) or []:
            n = h.get("name", "").lower()
            if n == "content-disposition":
                disp = h.get("value", "").lower()
            elif n == "content-id":
                cid = True
        if not fname:
            # Bild im Text ohne Dateinamen
            if mime in ("image/jpeg", "image/jpg", "image/png") and (cid or disp.startswith("inline")):
                fname = f"bild_{part.get('partId', idx)}." + ("png" if mime == "image/png" else "jpg")
            else:
                continue
        ext = os.path.splitext(fname)[1].lower()
        ftype = ALLOWED_EXT.get(ext) or ALLOWED_MIME.get(mime)
        if not ftype:
            continue
        inline = disp.startswith("inline") or (cid and not disp.startswith("attachment"))
        out.append({
            "key": f"{msg['id']}:{part.get('partId', idx)}:{fname}",
            "msg_id": msg["id"],
            "thread_id": msg.get("threadId"),
            "att_id": body.get("attachmentId"),
            "inline_data": body.get("data") if not body.get("attachmentId") else None,
            "filename": fname,
            "type": ftype,
            "size": body.get("size"),
            "inline": inline,
            "sender_name": name or addr,
            "sender_addr": addr,
            "subject": subject,
            "ts": ts,
            "to": header(msg, "To"),
            "cc": header(msg, "Cc"),
            "date": header(msg, "Date"),
        })
    return out


# --------------------------------------------------------------------------
# Ganze E-Mail (Kopffeld + Inhalt + Bilder) als HTML aufbereiten
# --------------------------------------------------------------------------
MAIL_IMG_MAX_W = 640  # Breite in Dokument-Pixeln (passt auf A4 hoch)


def _part_header(part, name):
    for h in part.get("headers", []) or []:
        if h.get("name", "").lower() == name:
            return h.get("value", "")
    return ""


def _decode_part_text(part):
    import re
    data = (part.get("body") or {}).get("data")
    if not data:
        return ""
    raw = base64.urlsafe_b64decode(data.encode("ascii"))
    m = re.search(r'charset="?([\w\-]+)', _part_header(part, "content-type"), re.I)
    for cs in ([m.group(1)] if m else []) + ["utf-8", "cp1252"]:
        try:
            return raw.decode(cs)
        except (LookupError, UnicodeDecodeError):
            continue
    return raw.decode("utf-8", "replace")


def build_mail_html(msg, folder, get_attachment):
    """Schreibt folder/email.html mit Kopffeld, Text und eingebetteten Bildern.
    get_attachment(att_id) -> bytes"""
    import html as htmlmod
    import io
    import re
    from PIL import Image

    os.makedirs(folder, exist_ok=True)
    html_body, text_body = None, None
    images = []  # (cid, dateiname, breite, höhe)
    n = 0

    def save_image(data, ext):
        nonlocal n
        n += 1
        fname = f"bild_{n}.{ext}"
        with open(os.path.join(folder, fname), "wb") as f:
            f.write(data)
        try:
            w, h = Image.open(io.BytesIO(data)).size
        except Exception:
            w, h = MAIL_IMG_MAX_W, int(MAIL_IMG_MAX_W * 0.75)
        if w > MAIL_IMG_MAX_W:
            w, h = MAIL_IMG_MAX_W, max(1, int(h * MAIL_IMG_MAX_W / w))
        return fname, w, h

    for part in walk_parts(msg.get("payload", {})):
        mime = (part.get("mimeType") or "").lower()
        body = part.get("body") or {}
        disp = _part_header(part, "content-disposition").lower()
        if mime == "text/html" and html_body is None and not disp.startswith("attachment"):
            html_body = _decode_part_text(part)
        elif mime == "text/plain" and text_body is None and not disp.startswith("attachment"):
            text_body = _decode_part_text(part)
        elif mime.startswith("image/") and (body.get("attachmentId") or body.get("data")):
            if disp.startswith("attachment") and not _part_header(part, "content-id"):
                continue
            data = get_attachment(body["attachmentId"]) if body.get("attachmentId") else \
                base64.urlsafe_b64decode(body["data"].encode("ascii"))
            ext = mime.split("/")[1].replace("jpeg", "jpg")
            fname, w, h = save_image(data, ext)
            cid = _part_header(part, "content-id").strip().strip("<>")
            images.append([cid, fname, w, h, False])

    def img_repl(m):
        tag = m.group(0)
        src = re.search(r'src\s*=\s*["\']([^"\']+)["\']', tag, re.I)
        if not src:
            return ""
        src = src.group(1).strip()
        if src.lower().startswith("cid:"):
            cid = src[4:]
            for im in images:
                if im[0] and im[0] == cid:
                    im[4] = True
                    return f'<img src="{im[1]}" width="{im[2]}" height="{im[3]}">'
            return ""
        if src.lower().startswith("data:image/"):
            mm = re.match(r"data:image/(\w+);base64,(.*)", src, re.I | re.S)
            if mm:
                try:
                    data = base64.b64decode(mm.group(2))
                    fname, w, h = save_image(data, mm.group(1).lower().replace("jpeg", "jpg"))
                    return f'<img src="{fname}" width="{w}" height="{h}">'
                except Exception:
                    return ""
        return ""  # externe Bilder (Internet) werden nicht geladen

    if html_body:
        content = re.sub(r"<(script|head)\b.*?</\1>", "", html_body, flags=re.I | re.S)
        content = re.sub(r"<img\b[^>]*>", img_repl, content, flags=re.I)
        m = re.search(r"<body[^>]*>(.*)</body>", content, re.I | re.S)
        if m:
            content = m.group(1)
    else:
        content = ('<div style="white-space: pre-wrap; font-family: Arial;">'
                   + htmlmod.escape(text_body or "") + "</div>")
    rest = [im for im in images if not im[4]]
    if rest:
        content += "<hr>" + "".join(
            f'<p><img src="{im[1]}" width="{im[2]}" height="{im[3]}"></p>' for im in rest)

    esc = lambda v: htmlmod.escape(v or "")
    datum = header(msg, "Date")
    try:
        datum = parsedate_to_datetime(datum).astimezone().strftime("%d.%m.%Y %H:%M Uhr")
    except Exception:
        pass
    rows = [("Von", header(msg, "From")), ("An", header(msg, "To")), ("Cc", header(msg, "Cc")),
            ("Datum", datum), ("Betreff", header(msg, "Subject"))]
    head = "".join(f'<tr><td width="70"><b>{k}:</b></td><td>{esc(v)}</td></tr>'
                   for k, v in rows if v)
    doc = ('<html><head><meta charset="utf-8"><title>' + esc(header(msg, "Subject")) + '</title></head>'
           '<body style="font-family: Arial; font-size: 10pt;">'
           f'<table cellspacing="0" cellpadding="2">{head}</table>'
           "<hr>" + content + "</body></html>")
    path = os.path.join(folder, "email.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(doc)
    return path


def print_mail_html(printer, path, grayscale=False):
    import re
    folder = os.path.dirname(path)
    with open(path, "r", encoding="utf-8") as f:
        html = f.read()
    doc = QTextDocument()
    doc.setDefaultFont(QFont("Arial", 10))
    for fname in set(re.findall(r'<img src="([^"]+)"', html)):
        img = QImage(os.path.join(folder, fname))
        if not img.isNull():
            if grayscale:
                img = img.convertToFormat(QImage.Format_Grayscale8)
            doc.addResource(QTextDocument.ImageResource, QUrl(fname), img)
    doc.setHtml(html)
    printer.setPageOrientation(QPageLayout.Portrait)
    doc.print_(printer)


# --------------------------------------------------------------------------
# Drucken
# --------------------------------------------------------------------------
def _draw_image_fit(painter, printer, img):
    page = printer.pageRect(QPrinter.DevicePixel)
    pw, ph = page.width(), page.height()
    iw, ih = img.width(), img.height()
    if iw <= 0 or ih <= 0:
        return
    scale = min(pw / iw, ph / ih)
    w, h = iw * scale, ih * scale
    x, y = (pw - w) / 2, (ph - h) / 2
    painter.drawImage(QRectF(x, y, w, h), img)


def _set_orientation_for(printer, w, h, auto_rotate):
    from PySide6.QtGui import QPageLayout
    if not auto_rotate:
        return
    printer.setPageOrientation(QPageLayout.Landscape if w > h * 1.05 else QPageLayout.Portrait)


def print_files(printer, files, auto_rotate=True, grayscale=False):
    """files: Liste von (pfad, typ). Druckt alle in einem Druckauftrag."""
    import pypdfium2 as pdfium

    if len(files) == 1 and files[0][1] == "MAIL":
        print_mail_html(printer, files[0][0], grayscale)
        return

    # Erste Seite bestimmt Ausrichtung des ersten Blatts
    pages = []  # Liste von callables, die (w,h) und Render-Funktion liefern
    for path, ftype in files:
        if ftype == "PDF":
            pdf = pdfium.PdfDocument(path)
            for i in range(len(pdf)):
                pages.append(("pdf", pdf, i))
        else:
            pages.append(("img", path, None))

    painter = QPainter()
    started = False
    try:
        for kind, src, idx in pages:
            if kind == "pdf":
                page = src[idx]
                w_pt, h_pt = page.get_size()
            else:
                reader = QImageReader(src)
                reader.setAutoTransform(True)
                img = reader.read()
                if img.isNull():
                    raise RuntimeError(_("Bild konnte nicht gelesen werden: {datei}").format(datei=os.path.basename(src)))
                w_pt, h_pt = img.width(), img.height()

            _set_orientation_for(printer, w_pt, h_pt, auto_rotate)
            if not started:
                if not painter.begin(printer):
                    raise RuntimeError(_("Drucker konnte nicht gestartet werden."))
                started = True
            else:
                printer.newPage()

            if kind == "pdf":
                dpi = min(printer.resolution(), 300)
                scale = dpi / 72.0
                bitmap = page.render(scale=scale, draw_annots=True, may_draw_forms=True)
                pil = bitmap.to_pil().convert("L" if grayscale else "RGB").convert("RGB")
                data = pil.tobytes("raw", "RGB")
                qimg = QImage(data, pil.width, pil.height, pil.width * 3,
                              QImage.Format_RGB888).copy()
                _draw_image_fit(painter, printer, qimg)
                page.close()
            else:
                if grayscale:
                    img = img.convertToFormat(QImage.Format_Grayscale8)
                _draw_image_fit(painter, printer, img)
    finally:
        if started:
            painter.end()
        for kind, src, idx in pages:
            if kind == "pdf" and idx == 0:
                try:
                    src.close()
                except Exception:
                    pass


# --------------------------------------------------------------------------
# Hintergrund-Arbeit
# --------------------------------------------------------------------------
class WorkerSignals(QObject):
    done = Signal(object)
    error = Signal(str)
    progress = Signal(str)


class Worker(QRunnable):
    def __init__(self, fn, *args, **kwargs):
        super().__init__()
        self.fn, self.args, self.kwargs = fn, args, kwargs
        self.signals = WorkerSignals()

    def run(self):
        try:
            res = self.fn(*self.args, progress=self.signals.progress.emit, **self.kwargs)
            self.signals.done.emit(res)
        except Exception as e:  # noqa
            traceback.print_exc()
            self.signals.error.emit(self._msg(e))

    @staticmethod
    def _msg(e):
        if isinstance(e, FileNotFoundError) and "credentials" in str(e):
            return "CREDENTIALS"
        txt = str(e) or e.__class__.__name__
        return txt




# --------------------------------------------------------------------------
# Darstellung, Autostart, Symbol
# --------------------------------------------------------------------------
FONT_SIZES = {"normal": 9, "gross": 11, "sehr_gross": 13}


def app_icon():
    pm = QPixmap()
    pm.loadFromData(QByteArray(base64.b64decode("".join(ICON_PNG) if isinstance(ICON_PNG, tuple) else ICON_PNG)), "PNG")
    return QIcon(pm)


def dark_palette():
    p = QPalette()
    base, window, text = QColor(37, 37, 38), QColor(45, 45, 48), QColor(230, 230, 230)
    p.setColor(QPalette.Window, window)
    p.setColor(QPalette.WindowText, text)
    p.setColor(QPalette.Base, base)
    p.setColor(QPalette.AlternateBase, QColor(55, 55, 58))
    p.setColor(QPalette.ToolTipBase, window)
    p.setColor(QPalette.ToolTipText, text)
    p.setColor(QPalette.Text, text)
    p.setColor(QPalette.Button, window)
    p.setColor(QPalette.ButtonText, text)
    p.setColor(QPalette.BrightText, QColor(255, 80, 80))
    p.setColor(QPalette.Link, QColor(100, 170, 255))
    p.setColor(QPalette.Highlight, QColor(25, 118, 210))
    p.setColor(QPalette.HighlightedText, QColor(255, 255, 255))
    p.setColor(QPalette.PlaceholderText, QColor(150, 150, 150))
    for role in (QPalette.WindowText, QPalette.Text, QPalette.ButtonText):
        p.setColor(QPalette.Disabled, role, QColor(120, 120, 120))
    return p


def system_is_dark():
    try:
        return QApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark
    except Exception:
        return False


def apply_appearance(app, settings):
    app.setStyle(QStyleFactory.create("Fusion"))
    theme = settings.get("theme", "light")
    dark = theme == "dark" or (theme == "system" and system_is_dark())
    app.setPalette(dark_palette() if dark else app.style().standardPalette())
    f = app.font()
    f.setPointSize(FONT_SIZES.get(settings.get("font_size", "normal"), 9))
    app.setFont(f)


RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_NAME = "PrintPilotMail"


def own_command(extra_args=()):
    if getattr(sys, "frozen", False):
        parts = [sys.executable]
    else:
        parts = [sys.executable, os.path.abspath(__file__)]
    return parts + list(extra_args)


def set_autostart(enabled, hidden):
    if os.name != "nt":
        return
    if store_modus.ist_store():
        try:
            store_modus.autostart_setzen(enabled)
        except store_modus.AutostartGesperrt:
            raise RuntimeError(_("Der Autostart ist in Windows abgeschaltet. Bitte in den Windows-Einstellungen "
                                 "unter „Apps → Autostart“ für PrintPilot Mail einschalten."))
        return
    import subprocess
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
        if enabled:
            cmd = subprocess.list2cmdline(own_command(["--minimiert"] if hidden else []))
            winreg.SetValueEx(k, RUN_NAME, 0, winreg.REG_SZ, cmd)
        else:
            try:
                winreg.DeleteValue(k, RUN_NAME)
            except FileNotFoundError:
                pass


def _pyi_umgebung_bereinigen():
    """Entfernt interne PyInstaller-Variablen, damit ein neu gestartetes PrintPilot
    nicht den (beim Beenden gelöschten) Temp-Ordner _MEI… der alten Instanz benutzt
    („Failed to load Python DLL“)."""
    for k in list(os.environ):
        if k.upper().startswith('_PYI_') or k.upper() in ('_MEIPASS2', '_PYI_SPLASH_IPC'):
            os.environ.pop(k, None)
    os.environ['PYINSTALLER_RESET_ENVIRONMENT'] = '1'


def restart_program():
    from PySide6.QtCore import QProcess
    cmd = own_command()
    _pyi_umgebung_bereinigen()
    QProcess.startDetached(cmd[0], cmd[1:])
    QApplication.instance().quit()


# --------------------------------------------------------------------------
# Einstellungen, Hilfe
# --------------------------------------------------------------------------
class SettingsDialog(QDialog):
    def __init__(self, parent, settings):
        super().__init__(parent)
        self.settings = settings
        self.setWindowTitle(APP_NAME + " – " + _("Einstellungen"))
        self.setMinimumWidth(640)
        lay = QVBoxLayout(self)

        g1 = QGroupBox(_("Darstellung"))
        f1 = QFormLayout(g1)
        self.cmb_lang = QComboBox()
        for code, name in sprachen.LANGUAGES:
            self.cmb_lang.addItem(name, code)
        self.cmb_lang.setCurrentIndex(max(0, self.cmb_lang.findData(sprachen.current_language())))
        self.cmb_theme = QComboBox()
        for key, label in (("light", _("Hell")), ("dark", _("Dunkel")), ("system", _("Wie Windows"))):
            self.cmb_theme.addItem(label, key)
        self.cmb_theme.setCurrentIndex(max(0, self.cmb_theme.findData(settings.get("theme", "light"))))
        self.cmb_font = QComboBox()
        for key, label in (("normal", _("Normal")), ("gross", _("Groß")), ("sehr_gross", _("Sehr groß"))):
            self.cmb_font.addItem(label, key)
        self.cmb_font.setCurrentIndex(max(0, self.cmb_font.findData(settings.get("font_size", "normal"))))
        f1.addRow(_("Sprache:"), self.cmb_lang)
        f1.addRow(_("Design:"), self.cmb_theme)
        f1.addRow(_("Schriftgröße:"), self.cmb_font)
        lay.addWidget(g1)

        g2 = QGroupBox(_("Allgemein"))
        v2 = QVBoxLayout(g2)
        self.cb_autostart = QCheckBox(_("Mit Windows starten"))
        autostart = settings.get("autostart", False)
        if store_modus.ist_store():  # kann auch in den Windows-Einstellungen umgeschaltet werden
            try:
                autostart = store_modus.autostart_aktiv()
            except Exception:
                traceback.print_exc()
        self.cb_autostart.setChecked(autostart)
        self.cb_hidden = QCheckBox(_("Beim Windows-Start nur im Infobereich (neben der Uhr) starten"))
        self.cb_hidden.setChecked(settings.get("autostart_hidden", True))
        self.cb_tray = QCheckBox(_("Beim Schließen im Infobereich weiterlaufen"))
        self.cb_tray.setChecked(settings.get("close_to_tray", False))
        self.cb_notify = QCheckBox(_("Hinweis anzeigen, wenn neue Anhänge eingehen"))
        self.cb_notify.setChecked(settings.get("notify", True))
        self.cb_autostart.toggled.connect(self.cb_hidden.setEnabled)
        self.cb_hidden.setEnabled(self.cb_autostart.isChecked())
        if os.name != "nt":
            self.cb_autostart.setEnabled(False)
            self.cb_hidden.setEnabled(False)
        v2.addWidget(self.cb_autostart)
        hid = QHBoxLayout()
        hid.addSpacing(22)
        hid.addWidget(self.cb_hidden)
        v2.addLayout(hid)
        v2.addWidget(self.cb_tray)
        v2.addWidget(self.cb_notify)
        lay.addWidget(g2)

        bb = QDialogButtonBox()
        bb.addButton(_("Speichern"), QDialogButtonBox.AcceptRole)
        bb.addButton(_("Abbrechen"), QDialogButtonBox.RejectRole)
        bb.accepted.connect(self.on_ok)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self.lang_changed = False

    def on_ok(self):
        s = self.settings
        new_lang = self.cmb_lang.currentData()
        self.lang_changed = new_lang != sprachen.current_language()
        s["language"] = new_lang
        s["theme"] = self.cmb_theme.currentData()
        s["font_size"] = self.cmb_font.currentData()
        s["autostart"] = self.cb_autostart.isChecked()
        s["autostart_hidden"] = self.cb_hidden.isChecked()
        s["close_to_tray"] = self.cb_tray.isChecked()
        s["notify"] = self.cb_notify.isChecked()
        try:
            set_autostart(s["autostart"], s["autostart_hidden"])
        except Exception as e:
            QMessageBox.warning(self, APP_NAME, _("Autostart konnte nicht geändert werden:") + f"\n{e}")
        save_json(SETTINGS_FILE(), s)
        self.accept()


def manual_html():
    import html as h
    parts = [f"<h2>{h.escape(APP_NAME)} – {h.escape(_('Bedienungsanleitung'))}</h2>"]
    for head, bullets in sprachen.manual():
        parts.append(f"<h3>{h.escape(head)}</h3><ul>")
        parts += [f"<li>{h.escape(b)}</li>" for b in bullets]
        parts.append("</ul>")
    if SUPPORT_EMAIL:
        parts.append(f"<hr><p><b>{h.escape(_('Support:'))}</b> {h.escape(SUPPORT_EMAIL)}</p>")
    return "".join(parts)


class HelpDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle(APP_NAME + " – " + _("Bedienungsanleitung"))
        self.resize(720, 640)
        lay = QVBoxLayout(self)
        tb = QTextBrowser()
        tb.setOpenExternalLinks(True)
        tb.setHtml(manual_html())
        lay.addWidget(tb)
        bb = QDialogButtonBox()
        if SUPPORT_EMAIL:
            b_sup = bb.addButton(_("Support kontaktieren …"), QDialogButtonBox.ActionRole)
            b_sup.clicked.connect(lambda: open_support_mail(parent))
        bb.addButton(_("Schließen"), QDialogButtonBox.RejectRole)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)


def legal_html(kind):
    """kind: 'eula' oder 'privacy' – in der aktiven Sprache."""
    import html as h
    L = sprachen.legal()
    vals = dict(app=APP_NAME, firma=COPYRIGHT_HOLDER, email=SUPPORT_EMAIL or "–",
                tage=TRIAL_DAYS, jahr=COPYRIGHT_YEAR)
    title = L["eula_title"] if kind == "eula" else L["privacy_title"]
    parts = [f"<h2>{h.escape(title)}</h2>",
             f"<p><i>{h.escape(APP_NAME)} – {h.escape(L['stand'].format(**vals))}</i></p>"]
    for head, text in L[kind]:
        parts.append(f"<h3>{h.escape(head)}</h3><p>{h.escape(text.format(**vals))}</p>")
    parts.append(f"<hr><p>© {COPYRIGHT_YEAR} {h.escape(COPYRIGHT_HOLDER)}</p>")
    return "".join(parts)


class LegalDialog(QDialog):
    def __init__(self, parent, kind):
        super().__init__(parent)
        L = sprachen.legal()
        self.setWindowTitle(APP_NAME + " – " + (L["eula_title"] if kind == "eula" else L["privacy_title"]))
        self.resize(720, 640)
        lay = QVBoxLayout(self)
        tb = QTextBrowser()
        tb.setHtml(legal_html(kind))
        lay.addWidget(tb)
        bb = QDialogButtonBox()
        bb.addButton(_("Schließen"), QDialogButtonBox.RejectRole)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)


class AboutDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        import html as h
        L = sprachen.legal()
        self.setWindowTitle(_("Über {app}").format(app=APP_NAME))
        self.setMinimumWidth(460)
        lay = QVBoxLayout(self)
        top = QHBoxLayout()
        ic = QLabel()
        ic.setPixmap(app_icon().pixmap(72, 72))
        top.addWidget(ic, 0, Qt.AlignTop)
        lic = getattr(parent, "lic", None)
        txt = (f"<h2>{h.escape(APP_NAME)}</h2>"
               f"<p>{h.escape(_('Version {v}').format(v=APP_VERSION))}<br>"
               f"{h.escape(lic.label()) if lic else ''}</p>")
        if SUPPORT_EMAIL:
            txt += f"<p>{h.escape(_('Support:'))} {h.escape(SUPPORT_EMAIL)}</p>"
        txt += (f"<h3>{h.escape(L['legal'])}</h3>"
                f'<p><a href="eula">{h.escape(L["eula_title"])}</a> | '
                f'<a href="privacy">{h.escape(L["privacy_title"])}</a></p>'
                f"<p>© {COPYRIGHT_YEAR} {h.escape(COPYRIGHT_HOLDER)}</p>")
        info = QLabel(txt)
        info.setTextFormat(Qt.RichText)
        info.setWordWrap(True)
        info.linkActivated.connect(lambda kind: LegalDialog(self, kind).exec())
        top.addWidget(info, 1)
        lay.addLayout(top)
        bb = QDialogButtonBox()
        bb.addButton(_("Schließen"), QDialogButtonBox.RejectRole)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)


def open_support_mail(win):
    """Öffnet das Standard-Mailprogramm mit vorausgefüllter Support-Anfrage."""
    import platform
    lic = getattr(win, "lic", None)
    body = (f"\n\n\n-----\n{APP_NAME} {APP_VERSION}\n"
            f"Windows: {platform.platform()}\n"
            f"{lic.label() if lic else ''}\n")
    url = QUrl()
    url.setScheme("mailto")
    url.setPath(SUPPORT_EMAIL)
    q = QUrlQuery()
    q.addQueryItem("subject", f"{APP_NAME} {APP_VERSION} – Support")
    q.addQueryItem("body", body)
    url.setQuery(q)
    if not QDesktopServices.openUrl(url):
        QApplication.clipboard().setText(SUPPORT_EMAIL)
        QMessageBox.information(win, APP_NAME, _("Support:") + " " + SUPPORT_EMAIL)

# --------------------------------------------------------------------------
# Lizenz und Testphase
# --------------------------------------------------------------------------
class LicenseState:
    def __init__(self):
        self.data = load_json(LICENSE_FILE(), {})
        self.serial = None
        self.expires = None
        if self.data.get("key"):
            try:
                self.serial, self.expires = lizenz.pruefen(self.data["key"])
            except lizenz.LizenzFehler:
                self.serial = None
        first = self._first_start()
        self.trial_left = max(0, TRIAL_DAYS - int((time.time() - first) // 86400))

    def _first_start(self):
        """Erster Programmstart (Datei + Registry, das frühere Datum zählt)."""
        now = int(time.time())
        cands = [int(self.data.get("first", 0) or 0)]
        reg = None
        if os.name == "nt":
            try:
                import winreg
                for old in (r"Software\AnhangDrucker",):
                    try:
                        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, old) as ok:
                            cands.append(int(winreg.QueryValueEx(ok, "t")[0]))
                    except OSError:
                        pass
                reg = winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\PrintPilotMail")
                cands.append(int(winreg.QueryValueEx(reg, "t")[0]))
            except Exception:
                pass
        first = min([c for c in cands if c > 0] or [now])
        if self.data.get("first") != first:
            self.data["first"] = first
            save_json(LICENSE_FILE(), self.data)
        if reg is not None:
            try:
                import winreg
                winreg.SetValueEx(reg, "t", 0, winreg.REG_SZ, str(first))
            except Exception:
                pass
        return first

    @property
    def licensed(self):
        return bool(self.serial) and not self.expired

    @property
    def expired(self):
        return bool(self.serial) and self.days_left < 0

    @property
    def days_left(self):
        from datetime import date
        return (self.expires - date.today()).days if self.expires else 0

    def expiry_text(self):
        return self.expires.strftime("%d.%m.%Y") if self.expires else ""

    @property
    def name(self):
        return (self.data.get("name") or "").strip()

    @property
    def may_print(self):
        if self.serial:
            return not self.expired
        return self.trial_left > 0

    def activate(self, key, name=""):
        serial, expires = lizenz.pruefen(key)
        from datetime import date
        if expires < date.today():
            raise lizenz.LizenzFehler(_("Lizenz abgelaufen am {datum}").format(datum=expires.strftime("%d.%m.%Y")))
        self.data["key"] = lizenz.normalisieren(key)
        self.data["name"] = name.strip()
        save_json(LICENSE_FILE(), self.data)
        self.serial, self.expires = serial, expires
        return serial

    def label(self):
        if self.expired:
            return _("Lizenz abgelaufen am {datum}").format(datum=self.expiry_text())
        if self.licensed:
            nr = f"{self.serial:06d}"
            if self.name:
                txt = _("Lizenziert für: {name}").format(name=self.name) + f" ({_('Nr.')} {nr})"
            else:
                txt = _("Lizenziert (Nr. {nr})").format(nr=nr)
            return txt + " – " + _("gültig bis {datum}").format(datum=self.expiry_text())
        if self.trial_left > 0:
            return (_("Testversion: noch 1 Tag") if self.trial_left == 1 else
                    _("Testversion: noch {n} Tage").format(n=self.trial_left))
        return _("Testphase abgelaufen")


class LicenseDialog(QDialog):
    def __init__(self, parent, lic):
        super().__init__(parent)
        self.lic = lic
        self.setWindowTitle(APP_NAME + " – " + _("Lizenz"))
        self.setMinimumWidth(520)
        lay = QVBoxLayout(self)
        info = QLabel()
        info.setWordWrap(True)
        info.setTextFormat(Qt.RichText)
        info.setOpenExternalLinks(True)
        txt = f"<b>{lic.label()}</b><br><br>"
        txt += _("Eine Lizenz gilt jeweils 1 Jahr. Danach kann sie verlängert werden.") + "<br><br>"
        if lic.licensed and lic.days_left <= 30 and SHOP_URL:
            txt += _("Lizenz verlängern:") + f' <a href="{SHOP_URL}">{SHOP_URL}</a><br><br>'
        if not lic.licensed and not lic.expired:
            txt += _("Sie können {app} {n} Tage kostenlos und ohne Einschränkung testen. "
                     "Danach ist zum Drucken ein Lizenzschlüssel nötig. Die Liste und die Vorschau "
                     "funktionieren weiterhin.").format(app=APP_NAME, n=TRIAL_DAYS) + "<br><br>"
            if SHOP_URL:
                txt += _("Lizenz kaufen:") + f' <a href="{SHOP_URL}">{SHOP_URL}</a><br><br>'
        if lic.expired and SHOP_URL:
            txt += _("Lizenz verlängern:") + f' <a href="{SHOP_URL}">{SHOP_URL}</a><br><br>'
        if SUPPORT_EMAIL:
            txt += _("Fragen:") + f' <a href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a><br><br>'
        txt += _("Lizenzschlüssel hier einfügen:")
        info.setText(txt)
        lay.addWidget(info)
        self.ed = QLineEdit()
        self.ed.setPlaceholderText("XXXXX-XXXXX-XXXXX-XXXXX-XXXXX")
        f = self.ed.font()
        f.setFamily("Consolas")
        f.setPointSize(f.pointSize() + 2)
        self.ed.setFont(f)
        if lic.data.get("key"):
            self.ed.setText(lic.data["key"])
        lay.addWidget(self.ed)
        lay.addWidget(QLabel(_("Name / Firma (optional):")))
        self.ed_name = QLineEdit(lic.name)
        lay.addWidget(self.ed_name)
        bb = QDialogButtonBox()
        self.btn_ok = bb.addButton(_("Aktivieren"), QDialogButtonBox.AcceptRole)
        bb.addButton(_("Schließen"), QDialogButtonBox.RejectRole)
        bb.accepted.connect(self.on_ok)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def on_ok(self):
        try:
            self.lic.activate(self.ed.text(), self.ed_name.text())
        except lizenz.LizenzFehler as e:
            QMessageBox.warning(self, APP_NAME, _(str(e)))
            return
        QMessageBox.information(self, APP_NAME, _("Vielen Dank! {app} ist jetzt lizenziert.").format(app=APP_NAME)
                                + "\n\n" + self.lic.label())
        self.accept()


# --------------------------------------------------------------------------
# Konto einrichten
# --------------------------------------------------------------------------
class AccountDialog(QDialog):
    GMAIL_API = "Gmail über Google-API (eigene credentials.json, für Fortgeschrittene)"

    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle(APP_NAME + " – " + _("E-Mail-Konto einrichten"))
        self.setMinimumWidth(560)
        self.result_account = None
        acc = load_json(ACCOUNT_FILE(), {})
        lay = QVBoxLayout(self)
        form = QFormLayout()
        self.cmb = QComboBox()
        for p in PROVIDERS:
            self.cmb.addItem(_(p[0]))
        self.cmb.addItem(_(self.GMAIL_API))
        self.ed_user = QLineEdit(acc.get("user", ""))
        self.ed_user.setPlaceholderText(_("name@beispiel.de"))
        self.ed_pw = QLineEdit()
        self.ed_pw.setEchoMode(QLineEdit.Password)
        self.ed_pw.setPlaceholderText(_("App-Passwort bzw. Passwort") + ((" " + _("(gespeichert)")) if acc.get("password") else ""))
        self.ed_host = QLineEdit(acc.get("host", ""))
        self.sp_port = QSpinBox()
        self.sp_port.setRange(1, 65535)
        self.sp_port.setValue(int(acc.get("port", 993)))
        self.ed_folder = QLineEdit(acc.get("folder", "INBOX"))
        self.ed_folder.setToolTip(_("Ordner, der durchsucht wird. Standard: INBOX (Posteingang)"))
        self.btn_cred = QPushButton(_("credentials.json auswählen …"))
        self.btn_cred.clicked.connect(self.on_cred)
        self.hint = QLabel()
        self.hint.setWordWrap(True)
        self.hint.setStyleSheet("background: palette(alternate-base); padding: 8px; border-radius: 4px;")
        form.addRow(_("Anbieter:"), self.cmb)
        form.addRow(_("E-Mail-Adresse:"), self.ed_user)
        form.addRow(_("Passwort:"), self.ed_pw)
        form.addRow(_("IMAP-Server:"), self.ed_host)
        form.addRow(_("Port:"), self.sp_port)
        self.sp_port.setToolTip(_("993 = SSL/TLS, andere Ports = STARTTLS"))
        form.addRow(_("Ordner:"), self.ed_folder)
        form.addRow("", self.btn_cred)
        self.form = form
        lay.addLayout(form)
        lay.addWidget(self.hint)
        note = QLabel(_("Das Programm liest nur. Es löscht, verschiebt oder markiert keine E-Mails. "
                        "Das Passwort wird verschlüsselt nur auf diesem PC gespeichert."))
        note.setWordWrap(True)
        note.setStyleSheet("color: gray;")
        lay.addWidget(note)
        bb = QDialogButtonBox()
        self.btn_test = bb.addButton(_("Verbindung prüfen und speichern"), QDialogButtonBox.AcceptRole)
        bb.addButton(_("Abbrechen"), QDialogButtonBox.RejectRole)
        bb.accepted.connect(self.on_ok)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self.cmb.currentIndexChanged.connect(self.on_provider)
        self.ed_user.editingFinished.connect(self.on_user_done)
        # Vorauswahl
        if acc.get("mode") == "gmail_api":
            self.cmb.setCurrentIndex(len(PROVIDERS))
        else:
            idx = next((i for i, p in enumerate(PROVIDERS) if p[1] and p[1] == acc.get("host")), None)
            if idx is None and acc.get("host"):
                idx = len(PROVIDERS) - 1
            self.cmb.setCurrentIndex(idx or 0)
        self.on_provider(keep=bool(acc.get("host")))

    def is_api(self):
        return self.cmb.currentIndex() == len(PROVIDERS)

    def on_provider(self, *_a, keep=False):
        api = self.is_api()
        for w in (self.ed_user, self.ed_pw, self.ed_host, self.sp_port, self.ed_folder):
            w.setVisible(not api)
            self.form.labelForField(w).setVisible(not api)
        self.btn_cred.setVisible(api)
        if api:
            self.hint.setText(_("Für Fortgeschrittene: Sie brauchen ein eigenes Google-Cloud-Projekt mit aktivierter "
                                "Gmail-API und einer OAuth-Client-Datei (Desktop-App). Mit IMAP und App-Passwort "
                                "(Eintrag „Gmail / Google Workspace“) geht es einfacher.")
                              + (("\n\n" + _("credentials.json ist vorhanden.")) if find_credentials() else ""))
            return
        name, host, port, hint, _doms = PROVIDERS[self.cmb.currentIndex()]
        if host and not keep:
            self.ed_host.setText(host)
            self.sp_port.setValue(port)
        self.ed_host.setReadOnly(bool(host))
        self.hint.setText(_(hint))

    def on_user_done(self):
        idx = provider_for_email(self.ed_user.text())
        if idx is not None and idx != self.cmb.currentIndex():
            self.cmb.setCurrentIndex(idx)

    def on_cred(self):
        path, _x = QFileDialog.getOpenFileName(self, _("credentials.json auswählen …"), os.path.expanduser("~"),
                                              _("JSON-Dateien (*.json)"))
        if not path:
            return
        data = load_json(path, None)
        if not data or "installed" not in data:
            QMessageBox.warning(self, APP_NAME, _("Das ist keine OAuth-Client-Datei vom Typ „Desktop-App“."))
            return
        shutil.copyfile(path, CREDENTIALS_FILE())
        self.on_provider()

    def on_ok(self):
        if self.is_api():
            if not find_credentials():
                QMessageBox.warning(self, APP_NAME, _("Bitte zuerst die credentials.json auswählen."))
                return
            acc = {"mode": "gmail_api"}
            save_json(ACCOUNT_FILE(), acc)
            self.result_account = acc
            self.accept()
            return
        old = load_json(ACCOUNT_FILE(), {})
        user = self.ed_user.text().strip()
        host = self.ed_host.text().strip()
        pw = self.ed_pw.text().replace(" ", "") if "gmail" in host else self.ed_pw.text()
        if not pw and old.get("password") and old.get("user") == user and old.get("host") == host:
            pw = unprotect_secret(old["password"])
        if not (user and host and pw):
            QMessageBox.warning(self, APP_NAME, _("Bitte E-Mail-Adresse, Passwort und Server ausfüllen."))
            return
        folder = self.ed_folder.text().strip() or "INBOX"
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            m = ImapMail()
            m.connect(host, self.sp_port.value(), user, pw, folder)
            m.close()
        except Exception as e:
            QApplication.restoreOverrideCursor()
            QMessageBox.warning(self, APP_NAME, str(e))
            return
        QApplication.restoreOverrideCursor()
        acc = {"mode": "imap", "host": host, "port": self.sp_port.value(), "user": user,
               "folder": folder, "password": protect_secret(pw)}
        save_json(ACCOUNT_FILE(), acc)
        self.result_account = acc
        self.accept()

# --------------------------------------------------------------------------
# Hauptfenster
# --------------------------------------------------------------------------
COLS = ["", "Datum", "Absender", "Betreff", "Datei", "Anhänge", "Typ", "Größe", "Gedruckt"]  # werden übersetzt


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} {APP_VERSION}")
        self.resize(1150, 680)
        self.pool = QThreadPool.globalInstance()
        self.gmail = make_backend()
        self.lic = LicenseState()
        self.busy = False
        self.settings = load_json(SETTINGS_FILE(), {})
        self.state = load_json(STATE_FILE(), {"printed": {}, "hidden": {}, "messages": {}})
        for k in ("printed", "hidden", "messages"):
            self.state.setdefault(k, {})
        if self.state.get("version") != STATE_VERSION:
            self.state["messages"] = {}  # neu einlesen (neue Erkennung)
            self.state["version"] = STATE_VERSION
        self.items = []  # angezeigte Anhänge

        self.setWindowIcon(app_icon())
        self._quitting = False
        self._tray_hint_shown = False
        self.build_menus()
        self.build_tray()

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)

        # --- Kopfzeile: Konto
        top = QHBoxLayout()
        self.lbl_account = QLabel(_("Nicht angemeldet"))
        self.lbl_account.setStyleSheet("font-weight: bold;")
        self.btn_login = QPushButton(_("Anmelden"))
        self.btn_login.clicked.connect(self.on_login)
        self.btn_logout = QPushButton(_("Abmelden"))
        self.btn_logout.clicked.connect(self.on_logout)
        self.btn_account = QPushButton(_("E-Mail-Konto einrichten …"))
        self.btn_account.clicked.connect(self.on_account)
        self.lbl_license = QLabel("")
        self.btn_license = QPushButton(_("Lizenz …"))
        self.btn_license.clicked.connect(self.on_license)
        top.addWidget(QLabel(_("Konto:")))
        top.addWidget(self.lbl_account)
        top.addStretch(1)
        top.addWidget(self.lbl_license)
        top.addWidget(self.btn_license)
        top.addSpacing(12)
        top.addWidget(self.btn_account)
        top.addWidget(self.btn_login)
        top.addWidget(self.btn_logout)
        root.addLayout(top)

        # --- Filter
        filt = QGroupBox(_("Suche"))
        fl = QHBoxLayout(filt)
        self.sp_days = QSpinBox()
        self.sp_days.setRange(1, 3650)
        self.sp_days.setValue(int(self.settings.get("days", 30)))
        self.sp_days.setSuffix(_(" Tage"))
        self.cb_types = {}
        fl.addWidget(QLabel(_("Zeitraum: letzte")))
        fl.addWidget(self.sp_days)
        fl.addSpacing(12)
        for t in ("PDF", "JPEG", "PNG"):
            cb = QCheckBox(t)
            cb.setChecked(self.settings.get("type_" + t, True))
            cb.stateChanged.connect(self.refresh_table)
            self.cb_types[t] = cb
            fl.addWidget(cb)
        fl.addSpacing(12)
        self.cb_hide_printed = QCheckBox(_("Gedruckte ausblenden"))
        self.cb_hide_printed.setChecked(self.settings.get("hide_printed", False))
        self.cb_hide_printed.stateChanged.connect(self.refresh_table)
        self.cb_hide_inline = QCheckBox(_("Eingebettete Bilder/Logos ausblenden"))
        self.cb_hide_inline.setChecked(self.settings.get("hide_inline", True))
        self.cb_hide_inline.stateChanged.connect(self.refresh_table)
        self.cb_header = QCheckBox(_("Kopffeld mitdrucken"))
        self.cb_header.setToolTip(_("Bei E-Mails ohne Anhang, deren Bilder im Text stehen: die ganze E-Mail "
                                    "mit Absender, Empfänger, Datum, Betreff und Inhalt als ein Dokument drucken "
                                    "(z. B. als Nachweis). Aus: nur die Bilder einzeln drucken."))
        self.cb_header.setChecked(self.settings.get("print_header", False))
        self.cb_header.stateChanged.connect(lambda *_a: self.load_cached_items())
        fl.addWidget(self.cb_hide_printed)
        fl.addWidget(self.cb_hide_inline)
        fl.addWidget(self.cb_header)
        fl.addSpacing(12)
        self.ed_search = QLineEdit()
        self.ed_search.setPlaceholderText(_("Filtern nach Absender, Betreff, Datei …"))
        self.ed_search.textChanged.connect(self.refresh_table)
        fl.addWidget(self.ed_search, 1)
        root.addWidget(filt)

        # --- Aktualisieren-Zeile
        ref = QHBoxLayout()
        self.btn_refresh = QPushButton(_("E-Mails jetzt abrufen"))
        self.btn_refresh.clicked.connect(lambda: self.on_refresh(full=True))
        self.btn_refresh.setToolTip(_("Liest alle E-Mails im Zeitraum neu ein und gleicht die Liste mit dem Postfach ab."))
        self.cb_auto = QCheckBox(_("Automatisch abrufen alle"))
        self.cb_auto.setChecked(self.settings.get("auto", True))
        self.sp_auto = QSpinBox()
        self.sp_auto.setRange(10, 86400)
        self.sp_auto.setSingleStep(10)
        self.sp_auto.setValue(int(self.settings.get("auto_sec", 60)))
        self.sp_auto.setSuffix(" " + _("Sek."))
        self.cb_auto.stateChanged.connect(self.update_timer)
        self.sp_auto.valueChanged.connect(self.update_timer)
        ref.addWidget(self.btn_refresh)
        ref.addSpacing(12)
        ref.addWidget(self.cb_auto)
        ref.addWidget(self.sp_auto)
        ref.addStretch(1)
        self.lbl_count = QLabel("")
        ref.addWidget(self.lbl_count)
        root.addLayout(ref)

        # --- Tabelle
        self.table = QTableWidget(0, len(COLS))
        self.table.setHorizontalHeaderLabels([_(c) if c else c for c in COLS])
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.table.setSortingEnabled(False)
        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(QHeaderView.Interactive)
        hh.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        hh.setSectionResizeMode(3, QHeaderView.Stretch)
        for c, w in {1: 120, 2: 200, 4: 220, 5: 70, 6: 55, 7: 75, 8: 120}.items():
            self.table.setColumnWidth(c, w)
        self.table.doubleClicked.connect(self.on_open)
        self.table.setContextMenuPolicy(Qt.ActionsContextMenu)
        for text, fn in [(_("Öffnen / Vorschau"), self.on_open),
                         (_("Drucken"), self.on_print),
                         (_("Speichern unter …"), self.on_save),
                         (_("Als gedruckt markieren"), lambda: self.mark_printed(True)),
                         (_("Als nicht gedruckt markieren"), lambda: self.mark_printed(False)),
                         (_("Aus Liste entfernen"), self.on_hide)]:
            a = QAction(text, self.table)
            a.triggered.connect(fn)
            self.table.addAction(a)
        root.addWidget(self.table, 1)
        sc = QShortcut(QKeySequence(Qt.Key_Delete), self.table)
        sc.setContext(Qt.WidgetWithChildrenShortcut)
        sc.activated.connect(lambda: self.on_delete(prefer_selection=True))

        # --- Druck-Leiste
        pr = QGroupBox(_("Drucken"))
        pl = QHBoxLayout(pr)
        self.cb_all = QCheckBox(_("Alle auswählen"))
        self.cb_all.toggled.connect(self.check_all)
        self.btn_delete = QPushButton(_("Markierte löschen"))
        self.btn_delete.setToolTip(_("Entfernt die angehakten Einträge aus der Liste (im Postfach wird nichts gelöscht)"))
        self.btn_delete.clicked.connect(self.on_delete)
        self.cmb_printer = QComboBox()
        self.cmb_printer.setMinimumWidth(240)
        self.load_printers()
        self.sp_copies = QSpinBox()
        self.sp_copies.setRange(1, 99)
        self.sp_copies.setValue(1)
        self.cmb_color = QComboBox()
        self.cmb_color.addItems([_("Schwarzweiß"), _("Farbe")])
        self.cmb_color.setCurrentIndex(0)  # Standard: immer Schwarzweiß
        self.cb_dialog = QCheckBox(_("Druckdialog anzeigen"))
        self.cb_dialog.setChecked(self.settings.get("show_dialog", False))
        self.btn_print = QPushButton(_("Angehakte drucken"))
        self.btn_print.setStyleSheet("font-weight: bold; padding: 6px 14px;")
        self.btn_print.clicked.connect(self.on_print)
        pl.addWidget(self.cb_all)
        pl.addWidget(self.btn_delete)
        pl.addSpacing(16)
        pl.addWidget(QLabel(_("Drucker:")))
        pl.addWidget(self.cmb_printer)
        pl.addWidget(QLabel(_("Kopien:")))
        pl.addWidget(self.sp_copies)
        pl.addWidget(QLabel(_("Druck:")))
        pl.addWidget(self.cmb_color)
        pl.addWidget(self.cb_dialog)
        pl.addStretch(1)
        pl.addWidget(self.btn_print)
        pr.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        filt.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        root.addWidget(pr)

        self.setStatusBar(QStatusBar())
        self.timer = QTimer(self)
        self.timer.timeout.connect(lambda: self.on_refresh(silent=True))

        self.update_buttons()
        self.update_license_label()
        self.load_cached_items()
        QTimer.singleShot(300, self.try_auto_login)
        QTimer.singleShot(800, self.check_license_expiry)

    # ---------------- Menüs, Infobereich ------------------------------
    def build_menus(self):
        mb = self.menuBar()
        m_file = mb.addMenu(_("&Datei"))
        a = m_file.addAction(_("E-Mail-Konto einrichten …"))
        a.triggered.connect(self.on_account)
        m_file.addSeparator()
        a = m_file.addAction(_("Beenden"))
        a.setShortcut(QKeySequence("Ctrl+Q"))
        a.triggered.connect(self.quit_app)

        m_set = mb.addMenu(_("&Einstellungen"))
        a = m_set.addAction(_("Einstellungen …"))
        a.triggered.connect(self.on_settings)

        m_lic = mb.addMenu(_("&Lizenz"))
        a = m_lic.addAction(_("Lizenz anzeigen / eingeben …"))
        a.triggered.connect(self.on_license)
        if SHOP_URL:
            a = m_lic.addAction(_("Lizenz kaufen / verlängern …"))
            a.triggered.connect(lambda: QDesktopServices.openUrl(QUrl(SHOP_URL)))

        m_help = mb.addMenu("?")
        a = m_help.addAction(_("Bedienungsanleitung"))
        a.setShortcut(QKeySequence("F1"))
        a.triggered.connect(lambda: HelpDialog(self).exec())
        if SUPPORT_EMAIL:
            a = m_help.addAction(_("Support kontaktieren …"))
            a.triggered.connect(lambda: open_support_mail(self))
        a = m_help.addAction(_("Datenordner öffnen"))
        a.triggered.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(data_dir())))
        m_help.addSeparator()
        L = sprachen.legal()
        a = m_help.addAction(L["eula_title"])
        a.triggered.connect(lambda: LegalDialog(self, "eula").exec())
        a = m_help.addAction(L["privacy_title"])
        a.triggered.connect(lambda: LegalDialog(self, "privacy").exec())
        m_help.addSeparator()
        a = m_help.addAction(_("Über {app}").format(app=APP_NAME))
        a.triggered.connect(self.on_about)

    def build_tray(self):
        self.tray = None
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self.tray = QSystemTrayIcon(app_icon(), self)
        self.tray.setToolTip(APP_NAME)
        menu = QMenu(self)
        menu.addAction(_("Öffnen"), self.show_from_tray)
        menu.addAction(_("E-Mails jetzt abrufen"), lambda: self.on_refresh())
        menu.addSeparator()
        menu.addAction(_("Beenden"), self.quit_app)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(
            lambda r: self.show_from_tray() if r in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick) else None)
        self.tray.messageClicked.connect(self.show_from_tray)
        self.tray.show()

    def show_from_tray(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def quit_app(self):
        self._quitting = True
        self.close()
        QApplication.instance().quit()

    def notify_new(self, n):
        if n <= 0 or not self.settings.get("notify", True) or not self.tray:
            return
        self.tray.showMessage(APP_NAME, _("Neu: {n} Anhänge seit dem letzten Abruf").format(n=n),
                              app_icon(), 8000)

    def on_settings(self):
        dlg = SettingsDialog(self, self.settings)
        if dlg.exec() != QDialog.Accepted:
            return
        apply_appearance(QApplication.instance(), self.settings)
        if dlg.lang_changed and QMessageBox.question(
                self, APP_NAME, _("Die Sprache wird nach einem Neustart des Programms übernommen. Jetzt neu starten?")
        ) == QMessageBox.Yes:
            self.save_settings()
            self._quitting = True
            restart_program()

    def on_about(self):
        AboutDialog(self).exec()

    # ---------------- Lizenz ---------------------------------------
    def update_license_label(self):
        self.lbl_license.setText(self.lic.label())
        if self.lic.licensed and self.lic.days_left > 30:
            color = "#2e7d32"
        elif self.lic.may_print:
            color = "#e65100"
        else:
            color = "#c62828"
        self.lbl_license.setStyleSheet(f"color: {color}; font-weight: bold;")
        self.btn_license.setText(_("Lizenz …") if self.lic.licensed else _("Lizenz eingeben / kaufen …"))
        title = f"{APP_NAME} {APP_VERSION}"
        if not self.lic.licensed:
            title += " – " + self.lic.label()
        self.setWindowTitle(title)

    def check_license_expiry(self):
        """Hinweis 1 Monat und 1 Woche vor Ablauf (je einmal) und bei abgelaufener Lizenz."""
        import html as h
        lic = self.lic
        if not lic.serial:
            return
        link = f'<br><br><a href="{h.escape(SHOP_URL)}">{h.escape(SHOP_URL)}</a>' if SHOP_URL else ""
        if lic.expired:
            text = h.escape(_("Die Lizenz ist abgelaufen. Zum Drucken und Speichern bitte die Lizenz verlängern."))
        elif lic.days_left <= 30:
            stage = "7" if lic.days_left <= 7 else "30"
            flag = f"hinweis_{stage}_{lic.data.get('key')}"
            if lic.data.get(flag):
                return
            lic.data[flag] = 1
            save_json(LICENSE_FILE(), lic.data)
            text = h.escape(_("Ihre Lizenz läuft in {n} Tagen ab (am {datum}). Bitte verlängern Sie sie rechtzeitig, "
                              "damit Sie weiter drucken können.").format(n=max(lic.days_left, 0), datum=lic.expiry_text()))
        else:
            return
        box = QMessageBox(self)
        box.setWindowTitle(APP_NAME + " – " + _("Lizenz"))
        box.setIcon(QMessageBox.Warning if lic.expired or lic.days_left <= 7 else QMessageBox.Information)
        box.setTextFormat(Qt.RichText)
        box.setTextInteractionFlags(Qt.TextBrowserInteraction)
        box.setText(text + link)
        btn_buy = box.addButton(_("Lizenz verlängern …"), QMessageBox.AcceptRole) if SHOP_URL else None
        btn_key = box.addButton(_("Lizenz anzeigen / eingeben …"), QMessageBox.ActionRole)
        box.addButton(_("Schließen"), QMessageBox.RejectRole)
        if not self.isVisible():
            self.show_from_tray()
        box.exec()
        if btn_buy is not None and box.clickedButton() is btn_buy:
            QDesktopServices.openUrl(QUrl(SHOP_URL))
        elif box.clickedButton() is btn_key:
            self.on_license()

    def on_license(self):
        LicenseDialog(self, self.lic).exec()
        self.update_license_label()

    def check_license(self):
        if self.lic.may_print:
            return True
        if self.lic.expired:
            msg = _("Die Lizenz ist abgelaufen. Zum Drucken und Speichern bitte die Lizenz verlängern.")
        else:
            msg = (_("Die Testphase ist abgelaufen.") + "\n\n" +
                   _("Zum Drucken und Speichern bitte einen Lizenzschlüssel eingeben."))
        QMessageBox.information(self, APP_NAME, msg)
        self.on_license()
        return self.lic.may_print

    # ---------------- Hilfen ---------------------------------------
    def status(self, txt):
        self.statusBar().showMessage(txt)

    def run_bg(self, fn, on_done, on_error=None, *args):
        self.busy = True
        self.update_buttons()
        w = Worker(fn, *args)
        w.signals.progress.connect(self.status)

        def done(res):
            self.busy = False
            self.update_buttons()
            on_done(res)

        def err(msg):
            self.busy = False
            self.update_buttons()
            (on_error or self.show_error)(msg)

        w.signals.done.connect(done)
        w.signals.error.connect(err)
        self._last_worker = w
        self.pool.start(w)

    def show_error(self, msg):
        self.status(_("Fehler:") + " " + msg)
        QMessageBox.warning(self, APP_NAME, msg)

    def update_buttons(self):
        logged = self.gmail.connected
        self.btn_login.setVisible(not logged)
        self.btn_logout.setVisible(logged)
        self.btn_refresh.setEnabled(logged and not self.busy)
        self.btn_print.setEnabled(not self.busy)
        self.btn_login.setEnabled(not self.busy)

    def save_settings(self):
        s = {
            "days": self.sp_days.value(),
            "hide_printed": self.cb_hide_printed.isChecked(),
            "hide_inline": self.cb_hide_inline.isChecked(),
            "auto": self.cb_auto.isChecked(),
            "auto_sec": self.sp_auto.value(),
            "show_dialog": self.cb_dialog.isChecked(),
            "print_header": self.cb_header.isChecked(),
            "printer": self.cmb_printer.currentText(),
        }
        for t, cb in self.cb_types.items():
            s["type_" + t] = cb.isChecked()
        self.settings.update(s)
        save_json(SETTINGS_FILE(), self.settings)

    def save_state(self):
        save_json(STATE_FILE(), self.state)

    def load_printers(self):
        self.cmb_printer.clear()
        names = QPrinterInfo.availablePrinterNames()
        default = QPrinterInfo.defaultPrinterName()
        for n in names:
            self.cmb_printer.addItem(n)
        want = self.settings.get("printer") or default
        if want in names:
            self.cmb_printer.setCurrentText(want)
        if not names:
            self.cmb_printer.addItem(_("(kein Drucker gefunden)"))

    def update_timer(self):
        if self.cb_auto.isChecked() and self.gmail.connected:
            self.timer.start(self.sp_auto.value() * 1000)
        else:
            self.timer.stop()

    # ---------------- Anmeldung ------------------------------------
    def try_auto_login(self):
        acc = load_json(ACCOUNT_FILE(), {})
        if acc.get("mode") == "gmail_api":
            if os.path.exists(TOKEN_FILE()):
                self.status(_("Anmeldung wird wiederhergestellt …"))
                self.run_bg(lambda progress: self.gmail.login(interactive=False),
                            self.after_login, lambda m: (self.status(_("Bitte anmelden.")), self.update_buttons()))
            else:
                self.status(_("Bitte anmelden."))
        elif acc.get("mode") == "imap" and acc.get("password"):
            self.status(_("Verbinde mit {server} …").format(server=acc.get('host')))
            self.run_bg(lambda progress: self.gmail.login(interactive=False), self.after_login,
                        lambda m: (self.status(_("Anmeldung fehlgeschlagen:") + " " + m.splitlines()[0]),
                                   self.update_buttons()))
        else:
            self.status(_("Willkommen! Bitte zuerst Ihr E-Mail-Konto einrichten."))
            QTimer.singleShot(200, self.on_account)

    def on_account(self):
        if self.busy:
            return
        dlg = AccountDialog(self)
        if dlg.exec() != QDialog.Accepted:
            return
        acc = dlg.result_account
        if self.gmail.connected:
            try:
                self.gmail.close() if hasattr(self.gmail, "close") else None
            except Exception:
                pass
        self.gmail = make_backend()
        self.timer.stop()
        self.update_buttons()
        if acc["mode"] == "imap":
            # Verbindung wurde im Dialog schon geprüft
            self.status(_("Verbinde mit {server} …").format(server=acc['host']))
            self.run_bg(lambda progress: self.gmail.login(interactive=False), self.after_login)
        else:
            self.on_login()

    def on_login(self):
        acc = load_json(ACCOUNT_FILE(), {})
        if acc.get("mode") == "imap" and acc.get("password"):
            self.status(_("Verbinde mit {server} …").format(server=acc.get('host')))
            self.run_bg(lambda progress: self.gmail.login(interactive=False), self.after_login)
            return
        if acc.get("mode") != "gmail_api":
            self.on_account()
            return
        if not find_credentials():
            QMessageBox.information(
                self, APP_NAME,
                _("Es fehlt noch die Datei credentials.json.") + "\n\n" +
                _("Bitte unter „E-Mail-Konto einrichten …“ auswählen."))
            return
        self.status(_("Browser wird geöffnet – bitte bei Google anmelden …"))
        self.run_bg(lambda progress: self.gmail.login(interactive=True), self.after_login)

    def after_login(self, email):
        self.lbl_account.setText(email or _("angemeldet"))
        self.status(_("Angemeldet als {konto}").format(konto=email))
        self.update_buttons()
        self.update_timer()
        self.on_refresh()

    def on_logout(self):
        if QMessageBox.question(self, APP_NAME, _("Wirklich abmelden?")) != QMessageBox.Yes:
            return
        self.gmail.logout()
        self.lbl_account.setText(_("Nicht angemeldet"))
        self.status(_("Abgemeldet. Das gespeicherte Passwort wurde gelöscht."))
        self.timer.stop()
        self.update_buttons()

    # ---------------- Abrufen --------------------------------------
    def on_refresh(self, silent=False, full=None):
        if not self.gmail.connected or self.busy:
            return
        if full is None:
            full = not silent  # Knopf „E-Mails jetzt abrufen“: alles neu einlesen
        self.save_settings()
        days = self.sp_days.value()
        known = {} if full else dict(self.state["messages"])
        own = (self.gmail.email or "").lower()

        def job(progress):
            progress(_("Suche nach E-Mails mit Anhängen …"))
            ids = self.gmail.list_message_ids(days, limit=1000)
            new_ids = [i for i in ids if i not in known]
            if new_ids:
                progress(_("{n} neue E-Mails werden gelesen …").format(n=len(new_ids)))
                msgs = self.gmail.get_messages(
                    new_ids, progress=lambda a, b: progress(_("E-Mails lesen …") + f" {a}/{b}"))
                for mid, m in msgs.items():
                    atts = [a for a in extract_attachments(m) if a["sender_addr"].lower() != own]
                    for a in atts:
                        a.pop("inline_data", None) if a.get("att_id") else None
                    known[mid] = atts
            # mit dem Postfach abgleichen: gelöschte oder verschobene E-Mails verschwinden
            current = set(ids)
            return ids, {k: v for k, v in known.items() if k in current}

        def done(res):
            ids, known_new = res
            before = {a["key"] for a in getattr(self, "all_items", [])}
            if full:
                # vollständiger Abgleich: aus der Liste gelöschte Einträge wieder anzeigen
                self.state["hidden"] = {}
            self.state["messages"] = known_new
            self.save_state()
            self.current_ids = set(ids)
            self.load_cached_items()
            if before:
                self.notify_new(sum(1 for a in self.all_items
                                    if a["key"] not in before and a["key"] not in self.state["printed"]))
            self.status(_("Aktualisiert um {zeit} – {n} Anhänge in der Liste.").format(
                zeit=f"{datetime.now():%H:%M:%S}", n=len(self.items)))

        if not silent:
            self.status(_("Abrufen …"))
        self.run_bg(job, done, None if not silent else (lambda m: self.status(_("Automatischer Abruf fehlgeschlagen:") + " " + m)))

    def load_cached_items(self):
        days = self.sp_days.value()
        cutoff = time.time() - days * 86400
        items = []
        with_header = self.cb_header.isChecked()
        for mid, atts in self.state["messages"].items():
            real = [a for a in atts if not a.get("inline") or a["type"] == "PDF"]
            if real or not atts:
                cand = atts
            else:
                # Keine echten Anhänge: Bilder aus dem E-Mail-Text werden zu Anhängen
                imgs = [a for a in atts if (a.get("size") or 0) >= MIN_TEXT_IMAGE]
                if not imgs:
                    continue
                if with_header:
                    a0 = imgs[0]
                    cand = [dict(a0, key=f"{mid}:mail", kind="mail", type="E-Mail",
                                 filename=_("Ganze E-Mail mit Kopffeld ({n} Bilder)").format(n=len(imgs)),
                                 size=sum(x.get("size") or 0 for x in imgs), count=len(imgs),
                                 att_id=None, inline=False)]
                else:
                    cand = [dict(a, from_text=True, count=len(imgs)) for a in imgs]
            for a in cand:
                if a["ts"] >= cutoff and a["key"] not in self.state["hidden"]:
                    items.append(a)
        items.sort(key=lambda a: a["ts"], reverse=True)
        self.all_items = items
        self.refresh_table()

    def refresh_table(self, *_a):
        if not hasattr(self, "all_items"):
            return
        checked = {it["key"] for row, it in enumerate(self.items)
                   if self.table.item(row, 0) and self.table.item(row, 0).checkState() == Qt.Checked}
        types = {t for t, cb in self.cb_types.items() if cb.isChecked()}
        needle = self.ed_search.text().strip().lower()
        hide_printed = self.cb_hide_printed.isChecked()
        hide_inline = self.cb_hide_inline.isChecked()
        rows = []
        for a in self.all_items:
            if a["type"] == "E-Mail":
                if not ({"JPEG", "PNG"} & types):
                    continue
            elif a["type"] not in types:
                continue
            if hide_printed and a["key"] in self.state["printed"]:
                continue
            if hide_inline and a.get("inline") and not a.get("from_text") and a["type"] != "PDF":
                continue
            if needle and needle not in " ".join(
                    [a["sender_name"], a["sender_addr"], a["subject"], a["filename"]]).lower():
                continue
            rows.append(a)
        self.items = rows
        self.table.setRowCount(len(rows))
        for r, a in enumerate(rows):
            chk = QTableWidgetItem()
            chk.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            chk.setCheckState(Qt.Checked if a["key"] in checked else Qt.Unchecked)
            self.table.setItem(r, 0, chk)
            dt = datetime.fromtimestamp(a["ts"]).strftime("%d.%m.%Y %H:%M") if a["ts"] else ""
            sender = a["sender_name"] if a["sender_name"] == a["sender_addr"] else f"{a['sender_name']} <{a['sender_addr']}>"
            printed = self.state["printed"].get(a["key"], "")
            vals = [dt, sender, a["subject"], a["filename"], self.attachment_count(a),
                    a["type"], human_size(a.get("size")), printed]
            for c, v in enumerate(vals, start=1):
                it = QTableWidgetItem(v)
                it.setToolTip(v)
                if c == 5:
                    it.setTextAlignment(Qt.AlignCenter)
                    it.setToolTip(_("Diese E-Mail hat {n} Anhang/Anhänge (PDF/JPEG/PNG)").format(n=v))
                if c == 4 and a.get("from_text"):
                    it.setText(f"{v}  (" + _("Bild im Text") + ")")
                    it.setToolTip(_("Bild aus dem E-Mail-Text, als Anhang übernommen"))
                self.table.setItem(r, c, it)
            if printed:
                for c in range(1, len(COLS)):
                    self.table.item(r, c).setForeground(Qt.gray)
        n_new = sum(1 for a in rows if a["key"] not in self.state["printed"])
        self.lbl_count.setText(_("{n} Anhänge, davon {neu} noch nicht gedruckt").format(n=len(rows), neu=n_new))

    def attachment_count(self, a):
        """Anzahl der PDF/JPEG/PNG-Anhänge der E-Mail (ohne Signatur-Logos)."""
        if a.get("count"):
            return str(a["count"])
        atts = self.state["messages"].get(a["msg_id"], [])
        n = sum(1 for x in atts if not (x.get("inline") and x["type"] != "PDF")) or len(atts)
        return str(max(n, 1))

    # ---------------- Auswahl --------------------------------------
    def check_all(self, on):
        for r in range(self.table.rowCount()):
            self.table.item(r, 0).setCheckState(Qt.Checked if on else Qt.Unchecked)
        if hasattr(self, "cb_all") and self.cb_all.isChecked() != bool(on):
            self.cb_all.blockSignals(True)
            self.cb_all.setChecked(bool(on))
            self.cb_all.blockSignals(False)

    def target_items(self, prefer_checked=True):
        checked = [self.items[r] for r in range(self.table.rowCount())
                   if self.table.item(r, 0).checkState() == Qt.Checked]
        if prefer_checked and checked:
            return checked
        rows = sorted({i.row() for i in self.table.selectedIndexes()})
        return [self.items[r] for r in rows]

    # ---------------- Dateien --------------------------------------
    def local_path(self, a):
        folder = os.path.join(cache_dir(), a["msg_id"])
        os.makedirs(folder, exist_ok=True)
        part = a["key"].split(":")[1].replace(".", "_")
        return os.path.join(folder, f"{part}_{safe_filename(a['filename'])}")

    def fetch_files(self, items, progress):
        paths = []
        for i, a in enumerate(items, 1):
            if a.get("kind") == "mail":
                folder = os.path.join(cache_dir(), a["msg_id"], "email")
                p = os.path.join(folder, "email.html")
                if not os.path.exists(p):
                    if not self.gmail.connected:
                        raise RuntimeError(_("Bitte zuerst anmelden."))
                    progress(_("Lade E-Mail") + f" {i}/{len(items)}: {a['subject']}")
                    m = self.gmail.get_message(a["msg_id"])
                    build_mail_html(m, folder,
                                    lambda att_id: self.gmail.download_attachment(a["msg_id"], att_id))
                paths.append((p, "MAIL"))
                continue
            p = self.local_path(a)
            if not os.path.exists(p) or os.path.getsize(p) == 0:
                progress(_("Lade Anhang") + f" {i}/{len(items)}: {a['filename']}")
                if a.get("att_id"):
                    if not self.gmail.connected:
                        raise RuntimeError(_("Bitte zuerst anmelden."))
                    try:
                        data = self.gmail.download_attachment(a["msg_id"], a["att_id"])
                    except Exception:
                        # Anhang-IDs können sich ändern -> Nachricht neu laden
                        m = self.gmail.get_message(a["msg_id"])
                        fresh = [x for x in extract_attachments(m) if x["key"] == a["key"]]
                        if not fresh or not fresh[0].get("att_id"):
                            raise
                        data = self.gmail.download_attachment(a["msg_id"], fresh[0]["att_id"])
                else:
                    data = base64.urlsafe_b64decode((a.get("inline_data") or "").encode("ascii"))
                with open(p, "wb") as f:
                    f.write(data)
            paths.append((p, a["type"]))
        return paths

    def on_open(self, *_a):
        items = self.target_items(prefer_checked=False)[:5]
        if not items:
            return
        self.run_bg(lambda progress: self.fetch_files(items, progress),
                    lambda paths: [QDesktopServices.openUrl(QUrl.fromLocalFile(p)) for p, _t in paths])

    def on_save(self):
        if not self.check_license():
            return
        items = self.target_items(prefer_checked=False)
        if not items:
            return
        folder = QFileDialog.getExistingDirectory(self, _("Zielordner wählen"), os.path.expanduser("~"))
        if not folder:
            return

        def done(paths):
            for (p, t), a in zip(paths, items):
                if t == "MAIL":
                    dest = os.path.join(folder, safe_filename("E-Mail " + a["subject"])[:120] + ".pdf")
                    pr = QPrinter(QPrinter.HighResolution)
                    pr.setOutputFormat(QPrinter.PdfFormat)
                    pr.setOutputFileName(dest)
                    print_mail_html(pr, p)
                    continue
                dest = os.path.join(folder, safe_filename(a["filename"]))
                base, ext = os.path.splitext(dest)
                n = 1
                while os.path.exists(dest):
                    dest = f"{base} ({n}){ext}"
                    n += 1
                shutil.copyfile(p, dest)
            self.status(_("{n} Datei(en) gespeichert in {ordner}").format(n=len(paths), ordner=folder))

        self.run_bg(lambda progress: self.fetch_files(items, progress), done)

    # ---------------- Drucken --------------------------------------
    def on_print(self):
        if not self.check_license():
            return
        items = self.target_items()
        if not items:
            QMessageBox.information(self, APP_NAME, _("Bitte zuerst Anhänge anhaken (oder Zeilen markieren)."))
            return
        self.save_settings()

        def done(paths):
            printer = QPrinter(QPrinter.HighResolution)
            name = self.cmb_printer.currentText()
            if name in QPrinterInfo.availablePrinterNames():
                printer.setPrinterName(name)
            printer.setCopyCount(self.sp_copies.value())
            grayscale = self.cmb_color.currentIndex() == 0
            printer.setColorMode(QPrinter.GrayScale if grayscale else QPrinter.Color)
            printer.setFullPage(False)
            if self.cb_dialog.isChecked():
                dlg = QPrintDialog(printer, self)
                dlg.setWindowTitle(_("{n} Anhang/Anhänge drucken").format(n=len(paths)))
                if dlg.exec() != QPrintDialog.Accepted:
                    self.status(_("Drucken abgebrochen."))
                    return
            QApplication.setOverrideCursor(Qt.WaitCursor)
            ok = 0
            errors = []
            try:
                for (p, t), a in zip(paths, items):
                    self.status(_("Drucke {datei} …").format(datei=a['filename']))
                    QApplication.processEvents()
                    try:
                        printer.setDocName(a["filename"])
                        print_files(printer, [(p, t)],
                                    grayscale=printer.colorMode() == QPrinter.GrayScale)
                        self.state["printed"][a["key"]] = datetime.now().strftime("%d.%m.%Y %H:%M")
                        ok += 1
                    except Exception as e:
                        traceback.print_exc()
                        errors.append(f"{a['filename']}: {e}")
            finally:
                QApplication.restoreOverrideCursor()
            self.save_state()
            self.check_all(False)
            self.refresh_table()
            self.status(_("{n} Anhang/Anhänge an „{drucker}“ gesendet.").format(n=ok, drucker=printer.printerName()))
            if errors:
                QMessageBox.warning(self, APP_NAME, _("Einige Dateien konnten nicht gedruckt werden:") + "\n\n" + "\n".join(errors))

        self.run_bg(lambda progress: self.fetch_files(items, progress), done)

    def mark_printed(self, on):
        for a in self.target_items(prefer_checked=False):
            if on:
                self.state["printed"][a["key"]] = datetime.now().strftime("%d.%m.%Y %H:%M") + " (manuell)"
            else:
                self.state["printed"].pop(a["key"], None)
        self.save_state()
        self.refresh_table()

    def on_delete(self, prefer_selection=False):
        items = []
        if prefer_selection:
            rows = sorted({i.row() for i in self.table.selectedIndexes()})
            items = [self.items[r] for r in rows]
        if not items:
            items = self.target_items()
        if not items:
            QMessageBox.information(self, APP_NAME, _("Bitte zuerst Einträge anhaken oder markieren."))
            return
        if QMessageBox.question(
                self, APP_NAME,
                _("{n} Eintrag/Einträge aus der Liste löschen?").format(n=len(items)) + "\n\n" +
                _("Die E-Mails im Postfach bleiben unverändert.")) != QMessageBox.Yes:
            return
        for a in items:
            self.state["hidden"][a["key"]] = 1
            try:
                os.remove(self.local_path(a))
            except OSError:
                pass
        self.save_state()
        self.check_all(False)
        self.load_cached_items()
        self.status(_("{n} Eintrag/Einträge gelöscht.").format(n=len(items)))

    def on_hide(self):
        for a in self.target_items(prefer_checked=False):
            self.state["hidden"][a["key"]] = 1
        self.save_state()
        self.load_cached_items()

    def closeEvent(self, ev):
        try:
            self.save_settings()
        except Exception:
            pass
        if not self._quitting and self.tray and self.settings.get("close_to_tray"):
            ev.ignore()
            self.hide()
            if not self._tray_hint_shown:
                self._tray_hint_shown = True
                self.tray.showMessage(APP_NAME, _("{app} läuft im Infobereich weiter. Beenden über Rechtsklick auf das Symbol.")
                                      .format(app=APP_NAME), app_icon(), 6000)
            return
        if self.tray:
            self.tray.hide()
        super().closeEvent(ev)
        QApplication.instance().quit()


def selftest(out_dir):
    """Prüft Bibliotheken und Druckpfad ohne Google-Konto (schreibt PDF statt zu drucken)."""
    from googleapiclient.discovery import build
    from google.auth.credentials import AnonymousCredentials
    app = QApplication(sys.argv)
    log = []
    build("gmail", "v1", credentials=AnonymousCredentials(), cache_discovery=False)
    log.append("gmail api ok")
    from PIL import Image
    import pypdfium2 as pdfium
    img_path = os.path.join(out_dir, "test.png")
    Image.new("RGB", (900, 500), (200, 30, 30)).save(img_path)
    pdf = pdfium.PdfDocument.new()
    pdf.new_page(595, 842)
    pdf_path = os.path.join(out_dir, "test.pdf")
    pdf.save(pdf_path)
    pdf.close()
    printer = QPrinter(QPrinter.HighResolution)
    printer.setOutputFormat(QPrinter.PdfFormat)
    printer.setOutputFileName(os.path.join(out_dir, "druck.pdf"))
    print_files(printer, [(pdf_path, "PDF"), (img_path, "PNG")], grayscale=True)
    mail = {"id": "x", "payload": {"mimeType": "text/plain", "headers": [
        {"name": "From", "value": "Test <t@example.com>"}, {"name": "Subject", "value": "Test"}],
        "body": {"data": base64.urlsafe_b64encode("Hallo Welt äöü".encode()).decode()}}}
    mp = build_mail_html(mail, os.path.join(out_dir, "mail"), lambda _id: b"")
    pm = QPrinter(QPrinter.HighResolution)
    pm.setOutputFormat(QPrinter.PdfFormat)
    pm.setOutputFileName(os.path.join(out_dir, "mail.pdf"))
    print_files(pm, [(mp, "MAIL")], grayscale=True)
    log.append("mail ok, seiten=%d" % len(pdfium.PdfDocument(os.path.join(out_dir, "mail.pdf"))))
    log.append("druck ok, seiten=%d" % len(pdfium.PdfDocument(os.path.join(out_dir, "druck.pdf"))))
    log.append("drucker: " + ", ".join(QPrinterInfo.availablePrinterNames()))
    with open(os.path.join(out_dir, "selbsttest.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(log))


def main():
    if len(sys.argv) >= 3 and sys.argv[1] == "--selbsttest":
        try:
            selftest(sys.argv[2])
        except Exception:
            with open(os.path.join(sys.argv[2], "selbsttest.txt"), "w", encoding="utf-8") as f:
                f.write(traceback.format_exc())
        return
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setQuitOnLastWindowClosed(False)
    app.setWindowIcon(app_icon())
    settings = load_json(SETTINGS_FILE(), {})
    if not settings.get("language"):
        settings["language"] = sprachen.system_language()
        save_json(SETTINGS_FILE(), settings)
    sprachen.set_language(settings["language"])
    apply_appearance(app, settings)
    w = MainWindow()
    if not ("--minimiert" in sys.argv and w.tray):
        w.show()
    sys.exit(app.exec())


# ===========================================================================
# Erweiterung 2.7 Druck: keine ausgelassenen Seiten, beidseitiger Druck
# ===========================================================================
# ---------------------------------------------------------------------------
# PrintPilot Mail 2.7 – Korrekturen
#  * Druck: keine ausgelassenen Seiten mehr bei vielen Anhängen
#      - jeder Anhang bekommt einen eigenen, frischen QPrinter (kein Wiederverwenden)
#      - Ausrichtung wird nicht mehr mitten im Druckauftrag umgeschaltet;
#        Querformat-Seiten werden stattdessen gedreht aufs Blatt gelegt
#      - große Seitenbilder werden in Streifen an den Drucker geschickt
#      - Schwarzweiß wird als Graustufenbild gesendet (1/3 der Datenmenge)
#      - newPage()/end() werden geprüft, Seitenzahl wird kontrolliert
#      - Anhänge werden atomar zwischengespeichert, kaputte Cache-Dateien neu geladen
#  * Neues Kästchen „Beidseitig drucken“ (Standard: aus = jede Seite auf ein Blatt)
# ---------------------------------------------------------------------------


from PySide6.QtCore import QThread as _QThread
from PySide6.QtGui import QTransform as _QTransform

_NEW_TR = {
    'Beidseitig drucken': {
        'en': 'Double-sided', 'fr': 'Recto verso', 'es': 'Doble cara',
        'it': 'Fronte/retro', 'pt': 'Frente e verso', 'nl': 'Dubbelzijdig',
        'pl': 'Dwustronnie', 'ru': 'Двусторонняя печать', 'tr': 'Çift taraflı'},
    'Aus: jede Seite wird auf ein eigenes Blatt gedruckt.\nAn: Vorder- und Rückseite werden bedruckt (falls der Drucker das kann).': {
        'en': 'Off: every page is printed on its own sheet.\nOn: both sides of the sheet are printed (if the printer supports it).',
        'fr': 'Désactivé : chaque page est imprimée sur une feuille.\nActivé : recto et verso sont imprimés (si l’imprimante le permet).',
        'es': 'Desactivado: cada página se imprime en una hoja.\nActivado: se imprimen ambas caras (si la impresora lo permite).',
        'it': 'Disattivato: ogni pagina su un foglio proprio.\nAttivato: stampa su entrambi i lati (se la stampante lo supporta).',
        'pt': 'Desligado: cada página numa folha própria.\nLigado: imprime frente e verso (se a impressora suportar).',
        'nl': 'Uit: elke pagina op een eigen vel.\nAan: voor- en achterkant worden bedrukt (als de printer dat kan).',
        'pl': 'Wył.: każda strona na osobnym arkuszu.\nWł.: druk na obu stronach (jeśli drukarka to obsługuje).',
        'ru': 'Выкл.: каждая страница на отдельном листе.\nВкл.: печать с двух сторон (если принтер поддерживает).',
        'tr': 'Kapalı: her sayfa ayrı bir sayfaya yazdırılır.\nAçık: kağıdın iki yüzü de yazdırılır (yazıcı destekliyorsa).'},
    'Seite {n} konnte nicht an den Drucker übergeben werden.': {
        'en': 'Page {n} could not be sent to the printer.'},
    'Druckauftrag konnte nicht abgeschlossen werden.': {
        'en': 'The print job could not be completed.'},
    'PDF ist leer oder beschädigt: {datei}': {
        'en': 'PDF is empty or damaged: {datei}'},
}
try:
    for _de, _tr in _NEW_TR.items():
        for _lang, _txt in _tr.items():
            sprachen.TR.setdefault(_lang, {})[_de] = _txt
except Exception:
    pass

_BAND_ROWS = 512          # Bildstreifen-Höhe für den Drucker
_MAX_DPI = 300


def _page_px(printer):
    r = printer.pageRect(QPrinter.DevicePixel)
    return r.width(), r.height()


def _needs_rotation(printer, w, h, auto_rotate):
    """True, wenn das Seitenformat (hoch/quer) nicht zum Blatt passt."""
    if not auto_rotate or w <= 0 or h <= 0:
        return False
    pw, ph = _page_px(printer)
    page_landscape = pw > ph * 1.05
    src_landscape = w > h * 1.05
    src_portrait = h > w * 1.05
    return (src_landscape and not page_landscape) or (src_portrait and page_landscape)


def _draw_image_fit(painter, printer, img, top=0):
    """Bild zentriert, seitenfüllend, in Streifen zeichnen (robuster bei großen Bildern).
    top: oben freigehaltener Bereich in Gerätepixeln (z. B. für den Header)."""
    pw, ph = _page_px(printer)
    ph = max(1, ph - top)
    iw, ih = img.width(), img.height()
    if iw <= 0 or ih <= 0:
        return
    scale = min(pw / iw, ph / ih)
    w = iw * scale
    h = ih * scale
    x = (pw - w) / 2.0
    y = top + (ph - h) / 2.0
    row = 0
    while row < ih:
        rows = min(_BAND_ROWS, ih - row)
        y0 = round(y + row * scale)
        y1 = round(y + (row + rows) * scale)
        if y1 > y0:
            painter.drawImage(QRectF(x, y0, w, y1 - y0), img, QRectF(0, row, iw, rows))
        row += rows


def _render_pdf_page(page, printer, rotate, grayscale):
    w_pt, h_pt = page.get_size()
    pw, ph = _page_px(printer)
    if rotate:
        pw, ph = ph, pw
    res = max(printer.resolution(), 72)
    dpi = min(res, _MAX_DPI)
    # nur so viele Pixel wie auf dem Blatt gebraucht werden (spart Speicher im Spooler)
    fit_dev = min(pw / w_pt, ph / h_pt)          # Gerätepixel pro Punkt
    scale = fit_dev * dpi / res
    scale = max(0.5, min(scale, _MAX_DPI / 72.0))
    bitmap = page.render(scale=scale, draw_annots=True, may_draw_forms=True,
                         grayscale=bool(grayscale))
    pil = bitmap.to_pil()
    if grayscale:
        pil = pil.convert('L')
        data = pil.tobytes('raw', 'L')
        qimg = QImage(data, pil.width, pil.height, pil.width, QImage.Format_Grayscale8).copy()
    else:
        pil = pil.convert('RGB')
        data = pil.tobytes('raw', 'RGB')
        qimg = QImage(data, pil.width, pil.height, pil.width * 3, QImage.Format_RGB888).copy()
    del pil, data, bitmap
    return qimg


def _read_image(path, grayscale):
    reader = QImageReader(path)
    reader.setAutoTransform(True)
    try:
        QImageReader.setAllocationLimit(2048)
    except Exception:
        pass
    img = reader.read()
    if img.isNull():
        raise RuntimeError(_('Bild konnte nicht gelesen werden: {datei}').format(datei=os.path.basename(path)))
    if grayscale:
        img = img.convertToFormat(QImage.Format_Grayscale8)
    return img


def _pil_to_qimage(im, grayscale):
    from PIL import Image as _PILImage
    if grayscale:
        im = im.convert('L')
        data = im.tobytes('raw', 'L')
        return QImage(data, im.width, im.height, im.width, QImage.Format_Grayscale8).copy()
    if im.mode in ('RGBA', 'LA', 'P'):
        bg = _PILImage.new('RGB', im.size, (255, 255, 255))
        rgba = im.convert('RGBA')
        bg.paste(rgba, mask=rgba.split()[-1])
        im = bg
    else:
        im = im.convert('RGB')
    data = im.tobytes('raw', 'RGB')
    return QImage(data, im.width, im.height, im.width * 3, QImage.Format_RGB888).copy()


def _read_images(path, ftype, grayscale):
    """Bilder einer Datei als Liste von Seiten (mehrseitige TIFF-Scans: alle Seiten)."""
    if ftype in ('JPEG', 'PNG'):
        return [_read_image(path, grayscale)]
    try:
        from PIL import Image as _PILImage, ImageOps as _ImageOps, ImageSequence as _ImageSequence
        with _PILImage.open(path) as im:
            frames = [_ImageOps.exif_transpose(f.copy()) for f in _ImageSequence.Iterator(im)]
            if ftype != 'TIFF':
                frames = frames[:1]          # GIF/WebP: nur das erste Bild
            return [_pil_to_qimage(f, grayscale) for f in frames]
    except Exception:
        return [_read_image(path, grayscale)]


def _draw_header(painter, printer, lines):
    """Header (Absender, Datum, Betreff …) oben auf die Seite; gibt die belegte Höhe zurück."""
    from PySide6.QtGui import QFont as _QFont, QFontMetricsF as _QFM, QPen as _QPen
    pw, _ph = _page_px(printer)
    f = _QFont('Segoe UI', 9)
    painter.save()
    painter.setFont(f)
    painter.setPen(Qt.black)
    fm = _QFM(painter.font(), printer)
    lh = fm.lineSpacing()
    y = 0.0
    for ln in lines:
        txt = fm.elidedText(ln, Qt.ElideRight, pw)
        painter.drawText(QRectF(0, y, pw, lh), int(Qt.AlignLeft | Qt.AlignVCenter), txt)
        y += lh
    y += lh * 0.35
    pen = _QPen(Qt.gray)
    pen.setWidthF(max(1.0, printer.resolution() / 150.0))
    painter.setPen(pen)
    painter.drawLine(0, int(y), int(pw), int(y))
    painter.restore()
    return int(y + lh * 0.6)


def print_files(printer, files, auto_rotate=True, grayscale=False, header=None):
    """files: Liste von (pfad, typ). Druckt alle in einem Druckauftrag.
    Gibt die Anzahl der gedruckten Seiten zurück."""
    import pypdfium2 as pdfium
    if len(files) == 1 and files[0][1] == 'MAIL':
        print_mail_html(printer, files[0][0], grayscale)
        return 1

    # Ausrichtung einmal vor dem Start festlegen, danach nicht mehr ändern
    if auto_rotate:
        printer.setPageOrientation(QPageLayout.Portrait)

    painter = QPainter()
    started = False
    printed = 0

    def next_page():
        nonlocal started
        if not started:
            if not painter.begin(printer):
                raise RuntimeError(_('Drucker konnte nicht gestartet werden.'))
            started = True
        else:
            if not printer.newPage():
                raise RuntimeError(_('Seite {n} konnte nicht an den Drucker übergeben werden.').format(n=printed + 1))

    first = [True]

    def draw(img, rotate):
        if rotate:
            img = img.transformed(_QTransform().rotate(-90))
        top = 0
        if header and first[0]:
            top = _draw_header(painter, printer, header)
        first[0] = False
        _draw_image_fit(painter, printer, img, top)

    try:
        for path, ftype in files:
            if ftype == 'PDF':
                pdf = pdfium.PdfDocument(path)
                try:
                    n = len(pdf)
                    if n <= 0:
                        raise RuntimeError(_('PDF ist leer oder beschädigt: {datei}').format(datei=os.path.basename(path)))
                    for i in range(n):
                        page = pdf[i]
                        try:
                            w_pt, h_pt = page.get_size()
                            rotate = _needs_rotation(printer, w_pt, h_pt, auto_rotate)
                            qimg = _render_pdf_page(page, printer, rotate, grayscale)
                        finally:
                            page.close()
                        next_page()
                        draw(qimg, rotate)
                        del qimg
                        printed += 1
                finally:
                    pdf.close()
            else:
                for img in _read_images(path, ftype, grayscale):
                    rotate = _needs_rotation(printer, img.width(), img.height(), auto_rotate)
                    next_page()
                    draw(img, rotate)
                    del img
                    printed += 1
    except BaseException:
        if started:
            try:
                painter.end()
            except Exception:
                pass
        raise
    if started and not painter.end():
        raise RuntimeError(_('Druckauftrag konnte nicht abgeschlossen werden.'))
    return printed


# ---------------------------------------------------------------- Cache ----

def _pdf_ok(path):
    try:
        import pypdfium2 as pdfium
        pdf = pdfium.PdfDocument(path)
        try:
            return len(pdf) > 0
        finally:
            pdf.close()
    except Exception:
        return False


def _image_ok(path):
    try:
        return QImageReader(path).canRead()
    except Exception:
        return False


def _cache_ok(path, ftype):
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        return False
    if ftype == 'PDF':
        return _pdf_ok(path)
    if ftype in ('JPEG', 'PNG'):
        return _image_ok(path)
    if ftype in ('TIFF', 'GIF', 'BMP', 'WEBP'):
        try:
            from PIL import Image as _PILImage
            with _PILImage.open(path) as im:
                im.verify()
            return True
        except Exception:
            return False
    return True


def _write_atomic(path, data):
    tmp = path + '.part'
    with open(tmp, 'wb') as f:
        f.write(data)
        f.flush()
        try:
            os.fsync(f.fileno())
        except Exception:
            pass
    os.replace(tmp, path)


def _fetch_files(self, items, progress):
    paths = []
    total = len(items)
    for i, a in enumerate(items, 1):
        if a.get('kind') == 'mail':
            folder = _mail_text_dir(self, a)
            p = os.path.join(folder, 'email.html')
            if not os.path.exists(p):
                if not self.gmail.connected:
                    raise RuntimeError(_('Bitte zuerst anmelden.'))
                progress(_('Lade E-Mail') + f' {i}/{total}: {a["subject"]}')
                m = self.gmail.get_message(a['msg_id'])
                build_mail_html(m, folder, lambda att_id, a=a: self.gmail.download_attachment(a['msg_id'], att_id))
            paths.append((p, 'MAIL'))
            continue

        p = self.local_path(a)
        ftype = a['type']
        if not _cache_ok(p, ftype):
            progress(_('Lade Anhang') + f' {i}/{total}: {a["filename"]}')
            data = None
            for attempt in range(3):
                if a.get('att_id'):
                    if not self.gmail.connected:
                        raise RuntimeError(_('Bitte zuerst anmelden.'))
                    try:
                        data = self.gmail.download_attachment(a['msg_id'], a['att_id'])
                    except Exception:
                        m = self.gmail.get_message(a['msg_id'])
                        fresh = [x for x in extract_attachments(m) if x['key'] == a['key']]
                        if not fresh or not fresh[0].get('att_id'):
                            raise
                        data = self.gmail.download_attachment(a['msg_id'], fresh[0]['att_id'])
                else:
                    data = base64.urlsafe_b64decode((a.get('inline_data') or '').encode('ascii'))
                _write_atomic(p, data or b'')
                if _cache_ok(p, ftype):
                    break
                # Inhalt unvollständig: Nachricht neu vom Server holen
                try:
                    cache = getattr(self.gmail, '_cache', None)
                    if hasattr(cache, 'clear'):
                        cache.clear()
                except Exception:
                    pass
                if not a.get('att_id'):
                    break
                _QThread.msleep(400)
        paths.append((p, ftype))
    return paths


MainWindow.fetch_files = _fetch_files


# ------------------------------------------------------------ Hauptfenster --

_orig_init = MainWindow.__init__


def _init(self, *args, **kwargs):
    _orig_init(self, *args, **kwargs)
    try:
        self.cb_duplex = QCheckBox(_('Beidseitig drucken'))
        self.cb_duplex.setToolTip(_('Aus: jede Seite wird auf ein eigenes Blatt gedruckt.\nAn: Vorder- und Rückseite werden bedruckt (falls der Drucker das kann).'))
        self.cb_duplex.setChecked(bool(self.settings.get('duplex', False)))
        lay = self.cb_dialog.parentWidget().layout()
        idx = lay.indexOf(self.cb_dialog)
        if idx < 0:
            lay.addWidget(self.cb_duplex)
        else:
            lay.insertWidget(idx, self.cb_duplex)
        self.cb_duplex.toggled.connect(lambda _v: self.save_settings())
    except Exception:
        traceback.print_exc()


MainWindow.__init__ = _init

_orig_save_settings = MainWindow.save_settings


def _save_settings(self, *args, **kwargs):
    cb = getattr(self, 'cb_duplex', None)
    if cb is not None:
        self.settings['duplex'] = cb.isChecked()
    return _orig_save_settings(self, *args, **kwargs)


MainWindow.save_settings = _save_settings


def _duplex_mode(self):
    cb = getattr(self, 'cb_duplex', None)
    return QPrinter.DuplexLongSide if (cb is not None and cb.isChecked()) else QPrinter.DuplexNone


def _new_printer(self, template=None):
    """Frischer QPrinter je Druckauftrag (mit den Einstellungen aus der Leiste
    bzw. aus dem Druckdialog)."""
    printer = QPrinter(QPrinter.HighResolution)
    if template is not None:
        printer.setPrinterName(template.printerName())
        printer.setCopyCount(template.copyCount())
        printer.setCollateCopies(template.collateCopies())
        printer.setColorMode(template.colorMode())
        printer.setDuplex(template.duplex())
        printer.setPageLayout(template.pageLayout())
    else:
        name = self.cmb_printer.currentText()
        if name in QPrinterInfo.availablePrinterNames():
            printer.setPrinterName(name)
        printer.setCopyCount(self.sp_copies.value())
        grayscale = self.cmb_color.currentIndex() == 0
        printer.setColorMode(QPrinter.GrayScale if grayscale else QPrinter.Color)
        printer.setDuplex(_duplex_mode(self))
    printer.setFullPage(False)
    return printer


def _on_print(self):
    if not self.check_license():
        return
    items = self.target_items()
    if not items:
        QMessageBox.information(self, APP_NAME, _('Bitte zuerst Anhänge anhaken (oder Zeilen markieren).'))
        return
    self.save_settings()

    def done(paths):
        template = None
        if self.cb_dialog.isChecked():
            template = _new_printer(self)
            dlg = QPrintDialog(template, self)
            dlg.setWindowTitle(_('{n} Anhang/Anhänge drucken').format(n=len(paths)))
            if dlg.exec() != QPrintDialog.Accepted:
                self.status(_('Drucken abgebrochen.'))
                return
        QApplication.setOverrideCursor(Qt.WaitCursor)
        ok = 0
        errors = []
        printer_name = ''
        _gedruckt39 = []
        try:
            for (p, t), a in zip(paths, items):
                self.status(_('Drucke {datei} …').format(datei=a['filename']))
                QApplication.processEvents()
                try:
                    printer = _new_printer(self, template)
                    printer_name = printer.printerName()
                    printer.setDocName(a['filename'])
                    print_files(printer, [(p, t)],
                                grayscale=_want_gray(self, template),
                                header=_header_lines(self, a))
                    _gedruckt39.append(((p, t), a))
                    del printer
                    self.state['printed'][a['key']] = datetime.now().strftime('%d.%m.%Y %H:%M')
                    ok += 1
                except Exception as e:
                    traceback.print_exc()
                    errors.append(f"{a['filename']}: {e}")
                # dem Windows-Spooler kurz Zeit geben, den Auftrag zu übernehmen
                QApplication.processEvents()
                _QThread.msleep(150)
        finally:
            QApplication.restoreOverrideCursor()
        self.save_state()
        self.check_all(False)
        self.refresh_table()
        try:
            _drop_mail_cache(self)
            QTimer.singleShot(500, _trim_memory)
        except Exception:
            pass
        self.status(_('{n} Anhang/Anhänge an „{drucker}“ gesendet.').format(n=ok, drucker=printer_name))
        try:
            if _gedruckt39 and self.settings.get('ablage_auto'):
                _ablage_speichern(self, _gedruckt39, auto=True)
        except Exception:
            traceback.print_exc()
        if errors:
            QMessageBox.warning(self, APP_NAME, _('Einige Dateien konnten nicht gedruckt werden:') + '\n\n' + '\n'.join(errors))

    self.run_bg(lambda progress: self.fetch_files(items, progress), done)


MainWindow.on_print = _on_print


# ===========================================================================
# Erweiterung 2.8 Ressourcen-Optimierung
# ===========================================================================
# ---------------------------------------------------------------------------
# PrintPilot Mail 2.8 – Ressourcen-Optimierung für Windows
#  * im Hintergrund (Fenster versteckt/minimiert, Autostart im Tray):
#      niedrigere Prozesspriorität, Windows-Effizienzmodus (EcoQoS),
#      Arbeitsspeicher wird an Windows zurückgegeben
#  * Tabelle wird im Hintergrund nicht jede Minute neu aufgebaut,
#    sondern erst beim Öffnen des Fensters
#  * Einstellungen/Status werden nur geschrieben, wenn sich etwas geändert hat
#  * höchstens 3 komplette E-Mails im Speicher (vorher bis zu 20)
# ---------------------------------------------------------------------------


import gc as _gc

_IS_WIN = sys.platform == 'win32'


def _win_background(on):
    """Prozess im Hintergrund sparsam laufen lassen (nur Windows)."""
    if not _IS_WIN:
        return
    try:
        import ctypes
        from ctypes import wintypes
        k32 = ctypes.WinDLL('kernel32', use_last_error=True)
        k32.GetCurrentProcess.restype = wintypes.HANDLE
        h = k32.GetCurrentProcess()
        k32.SetPriorityClass.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        k32.SetPriorityClass(h, 0x00004000 if on else 0x00000020)   # BELOW_NORMAL / NORMAL

        class _PPTS(ctypes.Structure):
            _fields_ = [('Version', wintypes.ULONG), ('ControlMask', wintypes.ULONG),
                        ('StateMask', wintypes.ULONG)]
        # ProcessPowerThrottling (4), EXECUTION_SPEED (1) -> EcoQoS (Windows 10 1709+/11)
        st = _PPTS(1, 0x1, 0x1 if on else 0x0)
        try:
            k32.SetProcessInformation.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
            k32.SetProcessInformation(h, 4, ctypes.byref(st), ctypes.sizeof(st))
        except Exception:
            pass
        if on:
            _gc.collect()
            k32.SetProcessWorkingSetSize.argtypes = [wintypes.HANDLE, ctypes.c_size_t, ctypes.c_size_t]
            k32.SetProcessWorkingSetSize(h, ctypes.c_size_t(-1).value, ctypes.c_size_t(-1).value)
    except Exception:
        pass


def _trim_memory():
    _gc.collect()
    if _IS_WIN:
        try:
            import ctypes
            from ctypes import wintypes
            k32 = ctypes.WinDLL('kernel32')
            k32.GetCurrentProcess.restype = wintypes.HANDLE
            k32.SetProcessWorkingSetSize.argtypes = [wintypes.HANDLE, ctypes.c_size_t, ctypes.c_size_t]
            k32.SetProcessWorkingSetSize(k32.GetCurrentProcess(), ctypes.c_size_t(-1).value, ctypes.c_size_t(-1).value)
        except Exception:
            pass


# ---- Dateien nur schreiben, wenn sich der Inhalt geändert hat --------------
_orig_save_json = save_json
_json_written = {}


def save_json(path, data):
    try:
        txt = json.dumps(data, sort_keys=True, ensure_ascii=False, default=str)
    except Exception:
        return _orig_save_json(path, data)
    if _json_written.get(path) == txt and os.path.exists(path):
        return None
    res = _orig_save_json(path, data)
    _json_written[path] = txt
    return res


# ---- E-Mail-Zwischenspeicher klein halten ----------------------------------
_MAIL_CACHE_MAX = 3
_orig_imap_fetch = ImapMail._fetch


def _imap_fetch(self, uid):
    res = _orig_imap_fetch(self, uid)
    cache = getattr(self, '_cache', None)
    if isinstance(cache, dict):
        while len(cache) > _MAIL_CACHE_MAX:
            cache.pop(next(iter(cache)))
    return res


ImapMail._fetch = _imap_fetch

_orig_imap_get_messages = ImapMail.get_messages


def _imap_get_messages(self, *args, **kwargs):
    try:
        return _orig_imap_get_messages(self, *args, **kwargs)
    finally:
        cache = getattr(self, '_cache', None)
        if isinstance(cache, dict):
            cache.clear()


ImapMail.get_messages = _imap_get_messages


def _drop_mail_cache(win):
    cache = getattr(getattr(win, 'gmail', None), '_cache', None)
    if isinstance(cache, dict):
        cache.clear()


# ---- Hauptfenster: Hintergrundmodus ----------------------------------------
_orig_refresh_table = MainWindow.refresh_table


def _refresh_table(self, *args, **kwargs):
    if getattr(self, '_ppm_background', False) and not getattr(self, '_ppm_force_table', False):
        self._ppm_table_dirty = True
        return None
    self._ppm_table_dirty = False
    return _orig_refresh_table(self, *args, **kwargs)


MainWindow.refresh_table = _refresh_table


def _set_background(self, on):
    on = bool(on)
    if getattr(self, '_ppm_background', None) == on:
        return
    self._ppm_background = on
    if not on and getattr(self, '_ppm_table_dirty', False):
        self.refresh_table()
    _win_background(on)


def _is_background(self):
    return (not self.isVisible()) or self.isMinimized()


def _showEvent(self, event):
    QMainWindow.showEvent(self, event)
    _set_background(self, _is_background(self))


def _hideEvent(self, event):
    QMainWindow.hideEvent(self, event)
    _set_background(self, True)


def _changeEvent(self, event):
    QMainWindow.changeEvent(self, event)
    try:
        from PySide6.QtCore import QEvent
        if event.type() == QEvent.WindowStateChange:
            QTimer.singleShot(0, lambda: _set_background(self, _is_background(self)))
    except Exception:
        pass


MainWindow.showEvent = _showEvent
MainWindow.hideEvent = _hideEvent
MainWindow.changeEvent = _changeEvent

_orig_init_28 = MainWindow.__init__


def _init_28(self, *args, **kwargs):
    self._ppm_background = False
    self._ppm_table_dirty = False
    _orig_init_28(self, *args, **kwargs)
    # Autostart im Tray: Fenster wird nie gezeigt -> nach dem Start sparsam laufen
    QTimer.singleShot(4000, lambda: _set_background(self, _is_background(self)) if _is_background(self) else None)


MainWindow.__init__ = _init_28


# ===========================================================================
# Erweiterung 2.9 Microsoft-Konten
# ===========================================================================
# ---------------------------------------------------------------------------
# PrintPilot Mail 2.9 – Microsoft-Konten (Outlook.com, Hotmail, Live, MSN,
# Microsoft 365 / Exchange Online) über IMAP mit Microsoft-Anmeldung (OAuth 2.0)
#  * Anmeldung im Browser bei Microsoft, kein Passwort im Programm
#  * Zugriff nur lesend über IMAP (wie bei den anderen Anbietern)
#  * Refresh-Token wird mit Windows-Verschlüsselung (DPAPI) gespeichert
# ---------------------------------------------------------------------------


from PySide6.QtWidgets import QProgressDialog
import threading as _threading
import secrets as _secrets
import hashlib as _hashlib
import urllib.parse as _urlparse
import urllib.request as _urlrequest
import urllib.error as _urlerror

# Anwendungs-ID (Client-ID) aus der eigenen App-Registrierung bei Microsoft Entra.
# Kann auch über die Datei „ms_client_id.txt“ neben der exe oder im Datenordner
# gesetzt werden.
MS_CLIENT_ID = 'c9e9c639-a628-491e-8fe0-021666fae4f9'
MS_AUTHORITY = 'https://login.microsoftonline.com/common/oauth2/v2.0'
MS_IMAP_HOST = 'outlook.office365.com'
MS_IMAP_PORT = 993
MS_SCOPES = 'offline_access openid email profile https://outlook.office.com/IMAP.AccessAsUser.All'
MS_SENTINEL = 'msoauth:'
MS_LOGIN_TIMEOUT = 300
MS_LABEL = 'Microsoft: Outlook.com / Hotmail / Microsoft 365'
MS_DOMAINS = set('outlook.com outlook.de outlook.at outlook.fr outlook.it outlook.es '
                 'hotmail.com hotmail.de hotmail.fr hotmail.it hotmail.es hotmail.co.uk '
                 'live.com live.de live.at live.fr live.it live.nl msn.com passport.com'.split())

_MS_TR = {
    MS_LABEL: {'en': 'Microsoft: Outlook.com / Hotmail / Microsoft 365'},
    'Klicken Sie auf „Verbindung prüfen und speichern“. Danach öffnet sich der Browser mit der Anmeldeseite von Microsoft. Dort melden Sie sich an und erlauben PrintPilot den Lesezugriff auf das Postfach. Ein Passwort wird im Programm nicht gespeichert.\n\nFirmenkonten (Microsoft 365): Je nach Einstellung Ihrer Firma muss die IT einmalig zustimmen. IMAP muss für das Postfach erlaubt sein.': {
        'en': 'Click “Test connection and save”. Your browser will open Microsoft’s sign-in page. Sign in there and allow PrintPilot to read your mailbox. No password is stored in the program.\n\nWork accounts (Microsoft 365): depending on your company’s settings, your IT may need to approve once. IMAP must be allowed for the mailbox.'},
    'Bitte im Browser bei Microsoft anmelden …': {'en': 'Please sign in to Microsoft in your browser …'},
    'Anmeldung abgebrochen.': {'en': 'Sign-in cancelled.'},
    'Die Microsoft-Anmeldung ist in dieser Version noch nicht eingerichtet (Client-ID fehlt).': {
        'en': 'Microsoft sign-in is not set up in this version (client ID missing).'},
    'Die Microsoft-Anmeldung ist abgelaufen oder wurde widerrufen. Bitte unter „Konto“ neu anmelden.': {
        'en': 'The Microsoft sign-in has expired or was revoked. Please sign in again under “Account”.'},
    'Ihre Firma verlangt, dass ein Administrator PrintPilot einmalig freigibt. Bitte geben Sie Ihrer IT diesen Link:': {
        'en': 'Your organization requires an administrator to approve PrintPilot once. Please give your IT this link:'},
    'Microsoft hat die IMAP-Anmeldung abgelehnt. Prüfen Sie, ob IMAP für dieses Postfach erlaubt ist (Outlook.com: Einstellungen → E-Mail → Weiterleitung und IMAP; Microsoft 365: Ihre IT).': {
        'en': 'Microsoft rejected the IMAP sign-in. Check that IMAP is allowed for this mailbox (Outlook.com: Settings → Mail → Forwarding and IMAP; Microsoft 365: your IT).'},
    'Anmeldung erfolgreich': {'en': 'Signed in'},
    'Sie können dieses Fenster schließen und zu PrintPilot zurückkehren.': {
        'en': 'You can close this window and return to PrintPilot.'},
    'Anmeldung fehlgeschlagen': {'en': 'Sign-in failed'},
    'Keine Antwort von Microsoft innerhalb von 5 Minuten.': {'en': 'No response from Microsoft within 5 minutes.'},
    'Microsoft-Anmeldung fehlgeschlagen: {fehler}': {'en': 'Microsoft sign-in failed: {fehler}'},
}
try:
    for _de, _tr in _MS_TR.items():
        for _lang, _txt in _tr.items():
            sprachen.TR.setdefault(_lang, {})[_de] = _txt
except Exception:
    pass

# Hinweis beim „Anderen Anbieter“ korrigieren (Outlook geht jetzt über Microsoft)
try:
    for _i, _p in enumerate(PROVIDERS):
        if 'Outlook.com/Hotmail' in _p[3]:
            PROVIDERS[_i] = (_p[0], _p[1], _p[2],
                             'Server und Port finden Sie in der Hilfe Ihres E-Mail-Anbieters (Stichwort „IMAP-Server“). '
                             'Für Outlook.com, Hotmail und Microsoft 365 bitte oben „Microsoft“ wählen.', _p[4])
except Exception:
    pass


class MsAuthError(RuntimeError):
    pass


def ms_client_id():
    if MS_CLIENT_ID:
        return MS_CLIENT_ID
    for d in (app_dir, data_dir):
        try:
            p = os.path.join(d(), 'ms_client_id.txt')
            if os.path.exists(p):
                v = open(p, encoding='utf-8').read().strip()
                if v:
                    return v
        except Exception:
            pass
    return ''


def _ms_post(url, fields):
    data = _urlparse.urlencode(fields).encode('ascii')
    req = _urlrequest.Request(url, data=data, headers={
        'Content-Type': 'application/x-www-form-urlencoded', 'Accept': 'application/json'})
    try:
        with _urlrequest.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode('utf-8'))
    except _urlerror.HTTPError as e:
        try:
            body = json.loads(e.read().decode('utf-8', 'replace'))
        except Exception:
            body = {'error': f'http_{e.code}', 'error_description': str(e)}
        return body
    except (_urlerror.URLError, OSError) as e:
        raise MsAuthError(_('Server {server} nicht erreichbar ({fehler}).').format(
            server='login.microsoftonline.com', fehler=e))


def _ms_admin_consent_url():
    return ('https://login.microsoftonline.com/organizations/adminconsent?client_id='
            + _urlparse.quote(ms_client_id()))


def _ms_raise_for(resp):
    err = resp.get('error')
    if not err:
        return
    desc = resp.get('error_description') or err
    codes = resp.get('error_codes') or []
    if err == 'invalid_grant' and not any(c in (65001, 90094, 90095) for c in codes):
        raise MsAuthError(_('Die Microsoft-Anmeldung ist abgelaufen oder wurde widerrufen. Bitte unter „Konto“ neu anmelden.'))
    if any(c in (65001, 90094, 90095) for c in codes) or 'AADSTS65001' in desc or 'AADSTS90094' in desc:
        raise MsAuthError(_('Ihre Firma verlangt, dass ein Administrator PrintPilot einmalig freigibt. Bitte geben Sie Ihrer IT diesen Link:')
                          + '\n\n' + _ms_admin_consent_url())
    raise MsAuthError(_('Microsoft-Anmeldung fehlgeschlagen: {fehler}').format(fehler=desc.splitlines()[0]))


def _jwt_claims(token):
    try:
        part = token.split('.')[1]
        part += '=' * (-len(part) % 4)
        return json.loads(base64.urlsafe_b64decode(part.encode('ascii')).decode('utf-8'))
    except Exception:
        return {}


def _ms_result_page(ok, text):
    title = _('Anmeldung erfolgreich') if ok else _('Anmeldung fehlgeschlagen')
    color = '#1a7f37' if ok else '#b42318'
    import html as _html
    return ('<!doctype html><html><head><meta charset="utf-8"><title>PrintPilot Mail</title></head>'
            '<body style="font-family:Segoe UI,Arial,sans-serif;margin:15vh auto;max-width:520px;text-align:center">'
            f'<h2 style="color:{color}">{_html.escape(title)}</h2><p>{_html.escape(text)}</p></body></html>').encode('utf-8')


class _MsLoopback:
    """Kleiner Empfänger für die Rückleitung von Microsoft (nur 127.0.0.1/::1)."""

    def __init__(self, state):
        import socket as _socket
        self.state = state
        self.result = None
        self.done = _threading.Event()
        self.socks = []
        s4 = _socket.socket(_socket.AF_INET, _socket.SOCK_STREAM)
        s4.bind(('127.0.0.1', 0))
        s4.listen(8)
        self.port = s4.getsockname()[1]
        self.socks.append(s4)
        try:
            s6 = _socket.socket(_socket.AF_INET6, _socket.SOCK_STREAM)
            try:
                s6.setsockopt(_socket.IPPROTO_IPV6, _socket.IPV6_V6ONLY, 1)
            except Exception:
                pass
            s6.bind(('::1', self.port))
            s6.listen(8)
            self.socks.append(s6)
        except Exception:
            pass
        for s in self.socks:
            s.settimeout(0.5)
            _threading.Thread(target=self._serve, args=(s,), daemon=True).start()

    @property
    def redirect_uri(self):
        return f'http://localhost:{self.port}'

    def _serve(self, sock):
        while not self.done.is_set():
            try:
                conn, _addr = sock.accept()
            except OSError:
                continue
            try:
                conn.settimeout(10)
                data = b''
                while b'\r\n\r\n' not in data and len(data) < 65536:
                    chunk = conn.recv(4096)
                    if not chunk:
                        break
                    data += chunk
                line = data.split(b'\r\n', 1)[0].decode('latin-1')
                parts = line.split(' ')
                path = parts[1] if len(parts) > 1 else '/'
                q = _urlparse.parse_qs(_urlparse.urlsplit(path).query)
                if 'code' not in q and 'error' not in q:
                    conn.sendall(b'HTTP/1.1 404 Not Found\r\nContent-Length: 0\r\nConnection: close\r\n\r\n')
                    continue
                if q.get('state', [''])[0] != self.state:
                    body = _ms_result_page(False, 'state mismatch')
                    ok = False
                    res = {'error': 'state_mismatch'}
                elif 'error' in q:
                    desc = q.get('error_description', [q['error'][0]])[0]
                    body = _ms_result_page(False, desc.splitlines()[0])
                    res = {'error': q['error'][0], 'error_description': desc}
                else:
                    body = _ms_result_page(True, _('Sie können dieses Fenster schließen und zu PrintPilot zurückkehren.'))
                    res = {'code': q['code'][0]}
                conn.sendall(b'HTTP/1.1 200 OK\r\nContent-Type: text/html; charset=utf-8\r\n'
                             + f'Content-Length: {len(body)}\r\nConnection: close\r\n\r\n'.encode('ascii') + body)
                if self.result is None:
                    self.result = res
                    self.done.set()
            except Exception:
                pass
            finally:
                try:
                    conn.close()
                except Exception:
                    pass

    def close(self):
        self.done.set()
        for s in self.socks:
            try:
                s.close()
            except Exception:
                pass


def ms_interactive_login(parent=None, login_hint=''):
    """Öffnet die Microsoft-Anmeldung im Browser. Rückgabe: dict(email, refresh_token)."""
    cid = ms_client_id()
    if not cid:
        raise MsAuthError(_('Die Microsoft-Anmeldung ist in dieser Version noch nicht eingerichtet (Client-ID fehlt).'))
    verifier = _secrets.token_urlsafe(64)[:96]
    challenge = base64.urlsafe_b64encode(_hashlib.sha256(verifier.encode('ascii')).digest()).decode('ascii').rstrip('=')
    state = _secrets.token_urlsafe(24)
    lb = _MsLoopback(state)
    try:
        params = {
            'client_id': cid, 'response_type': 'code', 'redirect_uri': lb.redirect_uri,
            'response_mode': 'query', 'scope': MS_SCOPES, 'state': state,
            'code_challenge': challenge, 'code_challenge_method': 'S256',
            'prompt': 'select_account',
        }
        if login_hint:
            params['login_hint'] = login_hint
        url = MS_AUTHORITY + '/authorize?' + _urlparse.urlencode(params)
        QDesktopServices.openUrl(QUrl(url))

        dlg = QProgressDialog(_('Bitte im Browser bei Microsoft anmelden …'), _('Abbrechen'), 0, 0, parent)
        dlg.setWindowTitle(APP_NAME)
        dlg.setWindowModality(Qt.WindowModal)
        dlg.setMinimumDuration(0)
        dlg.show()
        t0 = time.time()
        while not lb.done.is_set():
            QApplication.processEvents()
            if dlg.wasCanceled():
                raise MsAuthError(_('Anmeldung abgebrochen.'))
            if time.time() - t0 > MS_LOGIN_TIMEOUT:
                raise MsAuthError(_('Keine Antwort von Microsoft innerhalb von 5 Minuten.'))
            lb.done.wait(0.05)
        dlg.close()
        res = lb.result or {}
    finally:
        lb.close()
    _ms_raise_for(res)
    tok = _ms_post(MS_AUTHORITY + '/token', {
        'client_id': cid, 'grant_type': 'authorization_code', 'code': res['code'],
        'redirect_uri': lb.redirect_uri, 'code_verifier': verifier, 'scope': MS_SCOPES})
    _ms_raise_for(tok)
    claims = _jwt_claims(tok.get('id_token', ''))
    email = (claims.get('email') or claims.get('preferred_username') or login_hint or '').strip()
    if not tok.get('refresh_token') or not tok.get('access_token'):
        raise MsAuthError(_('Microsoft-Anmeldung fehlgeschlagen: {fehler}').format(fehler='no token'))
    return {'email': email, 'refresh_token': tok['refresh_token'], 'access_token': tok['access_token'],
            'expires': time.time() + int(tok.get('expires_in', 3600))}


_ms_token_lock = _threading.Lock()
_ms_token_cache = {}


def ms_access_token(user):
    """Gültiges Access-Token für das gespeicherte Microsoft-Konto (erneuert bei Bedarf)."""
    with _ms_token_lock:
        c = _ms_token_cache.get(user)
        if c and c['expires'] - 120 > time.time():
            return c['token']
        acc = load_json(ACCOUNT_FILE(), {})
        rt = unprotect_secret(acc.get('ms_refresh') or '')
        if not rt:
            raise MsAuthError(_('Die Microsoft-Anmeldung ist abgelaufen oder wurde widerrufen. Bitte unter „Konto“ neu anmelden.'))
        tok = _ms_post(MS_AUTHORITY + '/token', {
            'client_id': ms_client_id(), 'grant_type': 'refresh_token', 'refresh_token': rt, 'scope': MS_SCOPES})
        _ms_raise_for(tok)
        if tok.get('refresh_token') and tok['refresh_token'] != rt:
            acc['ms_refresh'] = protect_secret(tok['refresh_token'])
            save_json(ACCOUNT_FILE(), acc)
        _ms_token_cache[user] = {'token': tok['access_token'],
                                 'expires': time.time() + int(tok.get('expires_in', 3600))}
        return tok['access_token']


def _ms_imap_open(host, port, user, token, folder):
    try:
        conn = imaplib.IMAP4_SSL(host, int(port), timeout=30)
    except (socket.gaierror, OSError) as e:
        raise RuntimeError(_('Server {server} nicht erreichbar ({fehler}).').format(server=f'{host}:{port}', fehler=e))
    auth = f'user={user}\x01auth=Bearer {token}\x01\x01'.encode('utf-8')
    try:
        conn.authenticate('XOAUTH2', lambda _c: auth)
    except imaplib.IMAP4.error as e:
        try:
            conn.shutdown()
        except Exception:
            pass
        detail = e.args[0].decode('utf-8', 'replace') if e.args and isinstance(e.args[0], bytes) else str(e)
        raise RuntimeError(_('Microsoft hat die IMAP-Anmeldung abgelehnt. Prüfen Sie, ob IMAP für dieses Postfach erlaubt ist (Outlook.com: Einstellungen → E-Mail → Weiterleitung und IMAP; Microsoft 365: Ihre IT).')
                           + f'\n\n(Server: {detail})')
    return conn


_orig_imap_connect = ImapMail.connect


def _imap_connect(self, host, port, user, password, folder='INBOX'):
    if password != MS_SENTINEL:
        return _orig_imap_connect(self, host, port, user, password, folder)
    self.close()
    token = ms_access_token(user)
    conn = _ms_imap_open(host, port, user, token, folder)
    typ, data = conn.select(_imap_quote(folder), readonly=True)
    if typ != 'OK':
        try:
            conn.logout()
        except Exception:
            pass
        raise RuntimeError(_('Ordner „{ordner}“ nicht gefunden.').format(ordner=folder))
    typ, data = conn.response('UIDVALIDITY')
    self.uidvalidity = data[0].decode() if data and data[0] else '0'
    self.conn = conn
    self.email = user
    self.folder = folder
    self.login_data = (host, port, user, password, folder)


ImapMail.connect = _imap_connect

_orig_imap_cmd = ImapMail._cmd


def _imap_cmd(self, fn, *args):
    # Microsoft beendet IMAP-Sitzungen nach Ablauf des Tokens (ca. 1 Std.) -> neu verbinden
    try:
        return _orig_imap_cmd(self, fn, *args)
    except imaplib.IMAP4.error as e:
        ld = getattr(self, 'login_data', None)
        if not ld or ld[3] != MS_SENTINEL:
            raise
        msg = (e.args[0].decode('utf-8', 'replace') if e.args and isinstance(e.args[0], bytes) else str(e)).lower()
        if 'expired' not in msg and 'session' not in msg and 'auth' not in msg:
            raise
        _ms_token_cache.pop(ld[2], None)
        self.connect(*ld)
        return fn(self.conn)(*args)


ImapMail._cmd = _imap_cmd

_orig_imap_logout = ImapMail.logout


def _imap_logout(self):
    _orig_imap_logout(self)
    try:
        acc = load_json(ACCOUNT_FILE(), {})
        if acc.pop('ms_refresh', None) is not None:
            save_json(ACCOUNT_FILE(), acc)
        _ms_token_cache.clear()
    except Exception:
        pass


ImapMail.logout = _imap_logout


# ---- Konto-Dialog ------------------------------------------------------------

def _ms_index(self):
    return getattr(self, '_ms_idx', -1)


def _is_ms(self):
    return self.cmb.currentIndex() == _ms_index(self)


_orig_acc_init = AccountDialog.__init__


def _acc_init(self, *args, **kwargs):
    _orig_acc_init(self, *args, **kwargs)
    try:
        self.cmb.blockSignals(True)
        self._ms_idx = next((i for i, p in enumerate(PROVIDERS) if p[0] == MS_LABEL), -1)
        if self._ms_idx < 0:
            self.cmb.addItem(_(MS_LABEL))
            self._ms_idx = self.cmb.count() - 1
        acc = load_json(ACCOUNT_FILE(), {})
        if acc.get('auth') == 'microsoft':
            self.cmb.setCurrentIndex(self._ms_idx)
        self.cmb.blockSignals(False)
        if _is_ms(self):
            _acc_on_provider(self)
    except Exception:
        traceback.print_exc()


AccountDialog.__init__ = _acc_init

_orig_acc_on_provider = AccountDialog.on_provider


def _acc_on_provider(self, *args, **kwargs):
    if not _is_ms(self):
        for w in (self.ed_pw, self.ed_host, self.sp_port):
            w.setEnabled(True)
        return _orig_acc_on_provider(self, *args, **kwargs)
    # Microsoft: nur E-Mail-Adresse (optional) und Ordner
    for w in (self.ed_user, self.ed_folder):
        w.setVisible(True)
        lbl = self.form.labelForField(w)
        if lbl is not None:
            lbl.setVisible(True)
    for w in (self.ed_pw, self.ed_host, self.sp_port, self.btn_cred):
        w.setVisible(False)
        lbl = self.form.labelForField(w)
        if lbl is not None:
            lbl.setVisible(False)
    self.ed_user.setReadOnly(False)
    self.hint.setText(_('Klicken Sie auf „Verbindung prüfen und speichern“. Danach öffnet sich der Browser mit der Anmeldeseite von Microsoft. Dort melden Sie sich an und erlauben PrintPilot den Lesezugriff auf das Postfach. Ein Passwort wird im Programm nicht gespeichert.\n\nFirmenkonten (Microsoft 365): Je nach Einstellung Ihrer Firma muss die IT einmalig zustimmen. IMAP muss für das Postfach erlaubt sein.'))
    return None


AccountDialog.on_provider = _acc_on_provider
_orig_acc_is_api = AccountDialog.is_api
AccountDialog.is_api = lambda self: (not _is_ms(self)) and _orig_acc_is_api(self)

_orig_acc_on_user_done = AccountDialog.on_user_done


def _acc_on_user_done(self, *args, **kwargs):
    try:
        dom = self.ed_user.text().strip().rsplit('@', 1)[-1].lower()
        if dom in MS_DOMAINS:
            self.cmb.setCurrentIndex(_ms_index(self))
            return None
    except Exception:
        pass
    return _orig_acc_on_user_done(self, *args, **kwargs)


AccountDialog.on_user_done = _acc_on_user_done

_orig_acc_on_ok = AccountDialog.on_ok


def _acc_on_ok(self, *args, **kwargs):
    if not _is_ms(self):
        return _orig_acc_on_ok(self, *args, **kwargs)
    hint = self.ed_user.text().strip()
    folder = self.ed_folder.text().strip() or 'INBOX'
    try:
        res = ms_interactive_login(self, hint)
    except MsAuthError as e:
        box = QMessageBox(QMessageBox.Warning, APP_NAME, str(e), QMessageBox.Ok, self)
        box.setTextInteractionFlags(Qt.TextSelectableByMouse)
        box.exec()
        return None
    email = res['email'] or hint
    acc = {'mode': 'imap', 'auth': 'microsoft', 'host': MS_IMAP_HOST, 'port': MS_IMAP_PORT,
           'user': email, 'password': protect_secret(MS_SENTINEL), 'folder': folder,
           'ms_refresh': protect_secret(res['refresh_token'])}
    QApplication.setOverrideCursor(Qt.WaitCursor)
    try:
        conn = _ms_imap_open(MS_IMAP_HOST, MS_IMAP_PORT, email, res['access_token'], folder)
        typ, _d = conn.select(_imap_quote(folder), readonly=True)
        try:
            conn.logout()
        except Exception:
            pass
        if typ != 'OK':
            raise RuntimeError(_('Ordner „{ordner}“ nicht gefunden.').format(ordner=folder))
    except Exception as e:
        QApplication.restoreOverrideCursor()
        QMessageBox.warning(self, APP_NAME, str(e))
        return None
    QApplication.restoreOverrideCursor()
    _ms_token_cache[(ACCOUNT_FILE(), email)] = {'token': res['access_token'], 'expires': res['expires']}
    save_json(ACCOUNT_FILE(), acc)
    self.result_account = acc
    self.accept()
    return None


AccountDialog.on_ok = _acc_on_ok


# ===========================================================================
# Erweiterung 3.0 Mehrere Konten, helles Design
# ===========================================================================
# ---------------------------------------------------------------------------
# PrintPilot Mail 3.0
#  * bis zu drei E-Mail-Konten, alle Anhänge in einer Liste
#  * helles Design wirklich hell (weiß)
#  * Lizenzanzeige klein in der Fußzeile
# ---------------------------------------------------------------------------


MAX_ACCOUNTS = 3
_ORIG_ACCOUNT_FILE = ACCOUNT_FILE
_EXTRA_PREFIX = {2: 'k2_', 3: 'k3_'}

_MULTI_TR = {
    'E-Mail-Konten …': {'en': 'Email accounts …'},
    'E-Mail-Konten': {'en': 'Email accounts'},
    'Konto {n}': {'en': 'Account {n}'},
    'Hauptkonto': {'en': 'Main account'},
    'nicht eingerichtet': {'en': 'not set up'},
    'Einrichten …': {'en': 'Set up …'},
    'Ändern …': {'en': 'Change …'},
    'Entfernen': {'en': 'Remove'},
    'Schließen': {'en': 'Close'},
    'Konto {n} wirklich entfernen? Die Anhänge dieses Kontos verschwinden aus der Liste.': {
        'en': 'Really remove account {n}? Its attachments will disappear from the list.'},
    'Bis zu drei Postfächer können verknüpft werden. Die Anhänge aller Konten erscheinen gemeinsam in der Liste.': {
        'en': 'Up to three mailboxes can be linked. Attachments from all accounts appear together in the list.'},
    'Bitte zuerst das Hauptkonto einrichten.': {'en': 'Please set up the main account first.'},
    'Konto {n}: {fehler}': {'en': 'Account {n}: {fehler}'},
    'Fehler': {'en': 'Error'},
    'verbunden': {'en': 'connected'},
}
try:
    for _de, _tr in _MULTI_TR.items():
        for _lang, _txt in _tr.items():
            sprachen.TR.setdefault(_lang, {})[_de] = _txt
except Exception:
    pass


def account_file_n(n):
    if n == 1:
        return _ORIG_ACCOUNT_FILE()
    base = _ORIG_ACCOUNT_FILE()
    root, ext = os.path.splitext(base)
    return f'{root}{n}{ext or ".json"}'


# ---- Konto-Datei pro Backend statt global ----------------------------------

def _imap_account(self):
    return load_json(getattr(self, 'acc_file', None) or _ORIG_ACCOUNT_FILE(), {})


ImapMail.account = _imap_account


def _imap_logout_n(self):
    self.close()
    self.email = None
    f = getattr(self, 'acc_file', None) or _ORIG_ACCOUNT_FILE()
    acc = load_json(f, {})
    acc.pop('password', None)
    acc.pop('ms_refresh', None)
    save_json(f, acc)
    try:
        _ms_token_cache.clear()
    except Exception:
        pass


ImapMail.logout = _imap_logout_n


def ms_access_token(user, acc_file=None):
    acc_file = acc_file or _ORIG_ACCOUNT_FILE()
    key = (acc_file, user)
    with _ms_token_lock:
        c = _ms_token_cache.get(key)
        if c and c['expires'] - 120 > time.time():
            return c['token']
        acc = load_json(acc_file, {})
        rt = unprotect_secret(acc.get('ms_refresh') or '')
        if not rt:
            raise MsAuthError(_('Die Microsoft-Anmeldung ist abgelaufen oder wurde widerrufen. Bitte unter „Konto“ neu anmelden.'))
        tok = _ms_post(MS_AUTHORITY + '/token', {
            'client_id': ms_client_id(), 'grant_type': 'refresh_token', 'refresh_token': rt, 'scope': MS_SCOPES})
        _ms_raise_for(tok)
        if tok.get('refresh_token') and tok['refresh_token'] != rt:
            acc['ms_refresh'] = protect_secret(tok['refresh_token'])
            save_json(acc_file, acc)
        _ms_token_cache[key] = {'token': tok['access_token'],
                                'expires': time.time() + int(tok.get('expires_in', 3600))}
        return tok['access_token']


def _imap_connect_n(self, host, port, user, password, folder='INBOX'):
    if password != MS_SENTINEL:
        return _orig_imap_connect(self, host, port, user, password, folder)
    self.close()
    token = ms_access_token(user, getattr(self, 'acc_file', None))
    conn = _ms_imap_open(host, port, user, token, folder)
    typ, data = conn.select(_imap_quote(folder), readonly=True)
    if typ != 'OK':
        try:
            conn.logout()
        except Exception:
            pass
        raise RuntimeError(_('Ordner „{ordner}“ nicht gefunden.').format(ordner=folder))
    typ, data = conn.response('UIDVALIDITY')
    self.uidvalidity = data[0].decode() if data and data[0] else '0'
    self.conn = conn
    self.email = user
    self.folder = folder
    self.login_data = (host, port, user, password, folder)


ImapMail.connect = _imap_connect_n


def _imap_cmd_n(self, fn, *args):
    try:
        return _orig_imap_cmd(self, fn, *args)
    except imaplib.IMAP4.error as e:
        ld = getattr(self, 'login_data', None)
        if not ld or ld[3] != MS_SENTINEL:
            raise
        msg = (e.args[0].decode('utf-8', 'replace') if e.args and isinstance(e.args[0], bytes) else str(e)).lower()
        if 'expired' not in msg and 'session' not in msg and 'auth' not in msg:
            raise
        _ms_token_cache.pop((getattr(self, 'acc_file', None) or _ORIG_ACCOUNT_FILE(), ld[2]), None)
        self.connect(*ld)
        return fn(self.conn)(*args)


ImapMail._cmd = _imap_cmd_n


class ExtraImapMail(ImapMail):
    def __init__(self, n):
        super().__init__()
        self.n = n
        self.acc_file = account_file_n(n)
        self.prefix = _EXTRA_PREFIX[n]


def _extra_configured(n):
    acc = load_json(account_file_n(n), {})
    return bool(acc.get('mode') == 'imap' and acc.get('host') and acc.get('user') and acc.get('password'))


class MultiBackend:
    """Hauptkonto + bis zu zwei weitere IMAP-/Microsoft-Konten hinter einer Schnittstelle."""

    def __init__(self, primary):
        self.primary = primary
        self.extras = [ExtraImapMail(n) for n in range(2, MAX_ACCOUNTS + 1) if _extra_configured(n)]
        self.errors = {}
        self._last_ids = {}

    def __getattr__(self, name):
        return getattr(self.primary, name)

    # -- Verbindung --
    @property
    def connected(self):
        return self.primary.connected

    @property
    def email(self):
        return self.primary.email

    def login(self, *args, **kwargs):
        res = self.primary.login(*args, **kwargs)
        for b in self.extras:
            try:
                b.login(False)
                self.errors.pop(b.n, None)
            except Exception as e:
                self.errors[b.n] = str(e)
        return res

    def close(self):
        for b in [self.primary] + self.extras:
            try:
                b.close()
            except Exception:
                pass

    def logout(self, *args, **kwargs):
        for b in self.extras:
            try:
                b.close()
            except Exception:
                pass
        return self.primary.logout(*args, **kwargs)

    def drop_caches(self):
        for b in [self.primary] + self.extras:
            c = getattr(b, '_cache', None)
            if isinstance(c, dict):
                c.clear()

    # -- Routing --
    def _route(self, mid):
        for b in self.extras:
            if isinstance(mid, str) and mid.startswith(b.prefix):
                return b, mid[len(b.prefix):]
        return self.primary, mid

    def _tag(self, b, msg):
        if b is not self.primary and isinstance(msg, dict) and 'id' in msg:
            msg = dict(msg)
            msg['id'] = b.prefix + str(msg['id'])
        return msg

    def list_message_ids(self, *args, **kwargs):
        ids = list(self.primary.list_message_ids(*args, **kwargs))
        for b in self.extras:
            try:
                if not b.connected:
                    b.login(False)
                sub = [b.prefix + str(i) for i in b.list_message_ids(*args, **kwargs)]
                self._last_ids[b.n] = sub
                self.errors.pop(b.n, None)
            except Exception as e:
                traceback.print_exc()
                self.errors[b.n] = str(e)
                sub = self._last_ids.get(b.n)
                if sub is None:
                    # bisher bekannte Mails dieses Kontos nicht aus der Liste werfen
                    try:
                        st = load_json(STATE_FILE(), {})
                        sub = [k for k in st.get('messages', {}) if str(k).startswith(b.prefix)]
                    except Exception:
                        sub = []
            ids.extend(sub)
        return ids

    def get_messages(self, ids, *args, **kwargs):
        groups = {}
        for mid in ids:
            b, raw = self._route(mid)
            groups.setdefault(id(b), (b, []))[1].append(raw)
        out = {}
        for b, raws in groups.values():
            try:
                res = b.get_messages(raws, *args, **kwargs)
            except Exception as e:
                if b is self.primary:
                    raise
                self.errors[b.n] = str(e)
                continue
            for k, m in res.items():
                key = k if b is self.primary else b.prefix + str(k)
                out[key] = self._tag(b, m)
        return out

    def get_message(self, mid, *args, **kwargs):
        b, raw = self._route(mid)
        return self._tag(b, b.get_message(raw, *args, **kwargs))

    def download_attachment(self, mid, att_id, *args, **kwargs):
        b, raw = self._route(mid)
        if b is not self.primary and not b.connected:
            b.login(False)
        return b.download_attachment(raw, att_id, *args, **kwargs)

    def account_labels(self):
        out = []
        for b in [self.primary] + self.extras:
            out.append(getattr(b, 'email', None) or '')
        return [x for x in out if x]


_orig_make_backend = make_backend


def make_backend():
    return MultiBackend(_orig_make_backend())


def _drop_mail_cache(win):
    g = getattr(win, 'gmail', None)
    if hasattr(g, 'drop_caches'):
        g.drop_caches()
        return
    cache = getattr(g, '_cache', None)
    if isinstance(cache, dict):
        cache.clear()


# ---- Kontenverwaltung ---------------------------------------------------------

def _edit_extra_account(win, n):
    """Konto-Dialog für Konto 2/3 öffnen (nutzt dafür eine eigene Konto-Datei)."""
    g = globals()
    try:
        win.timer.stop()
    except Exception:
        pass
    g['ACCOUNT_FILE'] = lambda: account_file_n(n)
    try:
        dlg = AccountDialog(win)
        dlg.setWindowTitle(f'{APP_NAME} – ' + _('Konto {n}').format(n=n))
        try:
            item = dlg.cmb.model().item(len(PROVIDERS))      # Gmail-API nur fürs Hauptkonto
            if item is not None:
                item.setEnabled(False)
            if dlg.cmb.currentIndex() == len(PROVIDERS):
                dlg.cmb.setCurrentIndex(0)
        except Exception:
            pass
        ok = dlg.exec() == QDialog.Accepted
    finally:
        g['ACCOUNT_FILE'] = _ORIG_ACCOUNT_FILE
    return ok


def _reconnect(win):
    try:
        win.timer.stop()
    except Exception:
        pass
    try:
        if win.gmail is not None and hasattr(win.gmail, 'close'):
            win.gmail.close()
    except Exception:
        pass
    win.gmail = make_backend()
    win.update_buttons()
    acc = load_json(_ORIG_ACCOUNT_FILE(), {})
    if not (acc.get('mode') == 'gmail_api' or acc.get('host')):
        try:
            win.update_timer()
        except Exception:
            pass
        return
    win.status(_('Verbinde mit {server} …').format(server=acc.get('host') or 'Gmail'))
    win.run_bg(lambda progress=None: win.gmail.login(False), win.after_login)


class AccountsDialog(QDialog):
    def __init__(self, win):
        super().__init__(win)
        self.win = win
        self.changed = False
        self.setWindowTitle(APP_NAME + ' – ' + _('E-Mail-Konten'))
        self.setMinimumWidth(560)
        lay = QVBoxLayout(self)
        info = QLabel(_('Bis zu drei Postfächer können verknüpft werden. Die Anhänge aller Konten erscheinen gemeinsam in der Liste.'))
        info.setWordWrap(True)
        lay.addWidget(info)
        from PySide6.QtWidgets import QGridLayout
        self.grid = QGridLayout()
        self.grid.setColumnStretch(1, 1)
        lay.addLayout(self.grid)
        self.rows = {}
        for n in range(1, MAX_ACCOUNTS + 1):
            lbl = QLabel()
            lbl.setTextInteractionFlags(Qt.TextSelectableByMouse)
            lbl.setWordWrap(True)
            lbl.setMinimumWidth(300)
            btn = QPushButton()
            btn.clicked.connect(lambda _c=False, n=n: self.on_edit(n))
            r = n - 1
            title = _('Hauptkonto') if n == 1 else _('Konto {n}').format(n=n)
            self.grid.addWidget(QLabel(title + ':'), r, 0, Qt.AlignTop)
            self.grid.addWidget(lbl, r, 1)
            self.grid.addWidget(btn, r, 2, Qt.AlignTop)
            rm = QPushButton(_('Entfernen'))
            if n > 1:
                rm.clicked.connect(lambda _c=False, n=n: self.on_remove(n))
            else:
                sp = rm.sizePolicy()
                sp.setRetainSizeWhenHidden(True)
                rm.setSizePolicy(sp)
                rm.hide()
            self.grid.addWidget(rm, r, 3, Qt.AlignTop)
            self.rows[n] = (lbl, btn, rm)
        bb = QDialogButtonBox()
        close = bb.addButton(_('Schließen'), QDialogButtonBox.RejectRole)
        bb.rejected.connect(self.accept)
        lay.addWidget(bb)
        self.refresh()

    def refresh(self):
        errs = getattr(getattr(self.win, 'gmail', None), 'errors', {}) or {}
        for n, (lbl, btn, rm) in self.rows.items():
            acc = load_json(account_file_n(n), {})
            if n == 1:
                addr = acc.get('user') or (getattr(self.win.gmail, 'email', None) if self.win.gmail else None) or ''
                if acc.get('mode') == 'gmail_api' and not addr:
                    addr = 'Gmail (Google-Anmeldung)'
                ok = bool(addr)
            else:
                ok = _extra_configured(n)
                addr = acc.get('user', '') if ok else ''
            text = addr if ok else '<i>' + _('nicht eingerichtet') + '</i>'
            if acc.get('auth') == 'microsoft' and ok:
                text += '  <span style="color:gray">(Microsoft)</span>'
            if n in errs and ok:
                text += '<br><span style="color:#b42318">' + _('Fehler') + ': ' + errs[n][:160] + '</span>'
            lbl.setText(text)
            btn.setText(_('Ändern …') if ok else _('Einrichten …'))
            if n > 1:
                rm.setEnabled(ok)
            if n > 1:
                btn.setEnabled(bool(load_json(account_file_n(1), {}).get('mode') or self.win.gmail and self.win.gmail.connected))

    def on_edit(self, n):
        if n == 1:
            self.win.on_account()
            self.refresh()
            return
        if _edit_extra_account(self.win, n):
            self.changed = True
            _reconnect(self.win)
        else:
            try:
                self.win.update_timer()
            except Exception:
                pass
        self.refresh()

    def on_remove(self, n):
        if QMessageBox.question(self, APP_NAME, _('Konto {n} wirklich entfernen? Die Anhänge dieses Kontos verschwinden aus der Liste.').format(n=n)) != QMessageBox.Yes:
            return
        try:
            os.remove(account_file_n(n))
        except FileNotFoundError:
            pass
        except Exception as e:
            QMessageBox.warning(self, APP_NAME, str(e))
            return
        try:
            _json_written.pop(account_file_n(n), None)
        except Exception:
            pass
        # Einträge dieses Kontos aus dem Zwischenspeicher entfernen
        try:
            pre = _EXTRA_PREFIX[n]
            msgs = self.win.state.get('messages', {})
            for k in [k for k in msgs if str(k).startswith(pre)]:
                msgs.pop(k, None)
            self.win.save_state()
            self.win.load_cached_items()
        except Exception:
            traceback.print_exc()
        self.changed = True
        _reconnect(self.win)
        self.refresh()


def _on_accounts(self):
    if getattr(self, 'busy', False):
        return
    AccountsDialog(self).exec()


MainWindow.on_accounts = _on_accounts

_orig_after_login = MainWindow.after_login


def _after_login(self, *args, **kwargs):
    res = _orig_after_login(self, *args, **kwargs)
    try:
        g = self.gmail
        if isinstance(g, MultiBackend) and g.extras:
            labels = g.account_labels()
            if len(labels) > 1:
                self.lbl_account.setText(' · '.join(labels))
            if g.errors:
                self.status(' | '.join(_('Konto {n}: {fehler}').format(n=n, fehler=e.splitlines()[0])
                                       for n, e in sorted(g.errors.items())))
    except Exception:
        traceback.print_exc()
    return res


MainWindow.after_login = _after_login


# ---- Helles Design ------------------------------------------------------------

def light_palette():
    p = QPalette()
    white = QColor(255, 255, 255)
    text = QColor(31, 35, 40)
    p.setColor(QPalette.Window, QColor(255, 255, 255))
    p.setColor(QPalette.WindowText, text)
    p.setColor(QPalette.Base, white)
    p.setColor(QPalette.AlternateBase, QColor(246, 248, 250))
    p.setColor(QPalette.ToolTipBase, white)
    p.setColor(QPalette.ToolTipText, text)
    p.setColor(QPalette.Text, text)
    p.setColor(QPalette.Button, QColor(246, 247, 249))
    p.setColor(QPalette.ButtonText, text)
    p.setColor(QPalette.BrightText, QColor(200, 30, 30))
    p.setColor(QPalette.Light, white)
    p.setColor(QPalette.Midlight, QColor(238, 240, 243))
    p.setColor(QPalette.Mid, QColor(208, 213, 219))
    p.setColor(QPalette.Dark, QColor(160, 167, 175))
    p.setColor(QPalette.Shadow, QColor(120, 126, 134))
    p.setColor(QPalette.Link, QColor(9, 105, 218))
    p.setColor(QPalette.Highlight, QColor(25, 118, 210))
    p.setColor(QPalette.HighlightedText, white)
    p.setColor(QPalette.PlaceholderText, QColor(140, 147, 156))
    for role in (QPalette.WindowText, QPalette.Text, QPalette.ButtonText):
        p.setColor(QPalette.Disabled, role, QColor(160, 165, 172))
    p.setColor(QPalette.Disabled, QPalette.Button, QColor(243, 244, 246))
    p.setColor(QPalette.Disabled, QPalette.Base, QColor(248, 249, 250))
    return p


_orig_apply_appearance = apply_appearance


def apply_appearance(app, settings):
    res = _orig_apply_appearance(app, settings)
    try:
        theme = settings.get('theme', 'light')
        dark = theme == 'dark' or (theme == 'system' and system_is_dark())
        if not dark:
            app.setPalette(light_palette())
    except Exception:
        traceback.print_exc()
    return res


# ---- Hauptfenster: Lizenz in die Fußzeile, Menüpunkt Konten ------------------------

_orig_init_30 = MainWindow.__init__


def _init_30(self, *args, **kwargs):
    _orig_init_30(self, *args, **kwargs)
    # Lizenzanzeige klein unten rechts
    try:
        lbl, btn = self.lbl_license, self.btn_license
        for w in (lbl, btn):
            par = w.parentWidget()
            if par is not None and par.layout() is not None:
                par.layout().removeWidget(w)
        f = lbl.font()
        f.setPointSizeF(max(7.0, f.pointSizeF() * 0.85))
        lbl.setFont(f)
        btn.setFont(f)
        btn.setFlat(True)
        btn.setCursor(Qt.PointingHandCursor)
        btn.setStyleSheet('QPushButton { padding: 0px 6px; text-decoration: underline; }')
        sb = self.statusBar()
        sb.addPermanentWidget(lbl)
        sb.addPermanentWidget(btn)
        lbl.show()
        btn.show()
    except Exception:
        traceback.print_exc()
    # Knopf oben rechts öffnet die Kontenverwaltung
    try:
        for b in self.findChildren(QPushButton):
            if b.text() == _('E-Mail-Konto einrichten …'):
                b.setText(_('E-Mail-Konten …'))
                try:
                    b.clicked.disconnect()
                except Exception:
                    pass
                b.clicked.connect(self.on_accounts)
    except Exception:
        traceback.print_exc()
    # Menüpunkt „E-Mail-Konten …“ unter „Datei“
    try:
        for act in self.menuBar().actions():
            m = act.menu()
            if m is None:
                continue
            acts = m.actions()
            for i, a in enumerate(acts):
                if a.text() == _('E-Mail-Konto einrichten …'):
                    na = QAction(_('E-Mail-Konten …'), self)
                    na.triggered.connect(self.on_accounts)
                    before = acts[i + 1] if i + 1 < len(acts) else None
                    if before is not None:
                        m.insertAction(before, na)
                    else:
                        m.addAction(na)
                    raise StopIteration
    except StopIteration:
        pass
    except Exception:
        traceback.print_exc()


MainWindow.__init__ = _init_30


_orig_status_30 = MainWindow.status


def _status_30(self, text, *args, **kwargs):
    try:
        g = getattr(self, 'gmail', None)
        errs = getattr(g, 'errors', None) if isinstance(g, MultiBackend) else None
        pre = _('Aktualisiert um {zeit} – {n} Anhänge in der Liste.').split('{')[0]
        if errs and isinstance(text, str) and pre and text.startswith(pre):
            text += '  ⚠ ' + ' | '.join(_('Konto {n}: {fehler}').format(n=n, fehler=e.splitlines()[0][:80])
                                        for n, e in sorted(errs.items()))
    except Exception:
        pass
    return _orig_status_30(self, text, *args, **kwargs)


MainWindow.status = _status_30


# ===========================================================================
# Erweiterung 3.1 Oberfläche
# ===========================================================================
# ---------------------------------------------------------------------------
# PrintPilot Mail 3.1
#  * Druckknopf „Markierte drucken“ als deutlicher blauer Hauptknopf (hell + dunkel)
#  * Farben werden beim Wechsel des Designs neu angewendet
#  * Spalte „Konto“, Spalten per Ziehen verschiebbar (Reihenfolge wird gespeichert)
#  * Anbieterliste nach Verbreitung sortiert, Microsoft direkt nach Gmail
#  * Lizenz-Link in der Fußzeile mit gutem Kontrast
# ---------------------------------------------------------------------------


import weakref as _weakref

_V31_TR = {
    'Markierte drucken': {'en': 'Print checked', 'pt': 'Imprimir assinalados', 'ru': 'Печать отмеченных', 'tr': 'İşaretlileri yazdır', 'fr': 'Imprimer la sélection', 'es': 'Imprimir marcados',
                          'it': 'Stampa selezionati', 'nl': 'Aangevinkte afdrukken', 'pl': 'Drukuj zaznaczone'},
    'Konto': {'en': 'Account', 'fr': 'Compte', 'es': 'Cuenta', 'it': 'Account', 'nl': 'Account', 'pl': 'Konto'},
    'Spalten lassen sich mit der Maus verschieben.': {'en': 'Columns can be rearranged by dragging.'},
}
try:
    for _de, _tr in _V31_TR.items():
        for _lang, _txt in _tr.items():
            sprachen.TR.setdefault(_lang, {})[_de] = _txt
except Exception:
    pass


# ---- Anbieterliste nach Verbreitung ---------------------------------------------

_MS_PROVIDER = (MS_LABEL, MS_IMAP_HOST, MS_IMAP_PORT,
                'Anmeldung im Browser bei Microsoft.', ' '.join(sorted(MS_DOMAINS)))

_PROVIDER_ORDER = [
    'Gmail / Google Workspace', MS_LABEL, 'GMX', 'WEB.DE', 'T-Online / Telekom', 'Yahoo Mail',
    'iCloud Mail', 'IONOS (1&1)', 'freenet', 'Vodafone / Arcor', 'AOL Mail', 'mail.de', 'Posteo',
    'mailbox.org', 'STRATO', 'mail.com', 'A1 (Österreich)', 'Bluewin / Swisscom', 'Proton Mail (Bridge)',
    'Zoho Mail (EU)', 'Zoho Mail', 'Fastmail', '1blu', 'Hetzner', 'Hostinger',
    'Orange', 'Free', 'SFR', 'La Poste', 'Libero', 'Virgilio', 'KPN', 'Ziggo',
    'WP Poczta', 'Onet Poczta', 'Interia', 'o2.pl', 'Seznam', 'Yandex Mail', 'Mail.ru',
]


def _reorder_providers():
    items = list(PROVIDERS)
    if not any(p[0] == MS_LABEL for p in items):
        items.append(_MS_PROVIDER)
    rank = {name: i for i, name in enumerate(_PROVIDER_ORDER)}
    other = [p for p in items if p[1] == '' and p[0].startswith('Anderer')]
    rest = [p for p in items if p not in other]
    rest.sort(key=lambda p: rank.get(p[0], len(rank)))
    PROVIDERS[:] = rest + other


try:
    _reorder_providers()
except Exception:
    traceback.print_exc()


# ---- Farben: Druckknopf + Lizenz-Link, neu anwenden bei Designwechsel ----------------

_MAIN_WINDOWS = _weakref.WeakSet()


def _is_dark_now():
    try:
        return QApplication.instance().palette().window().color().lightness() < 128
    except Exception:
        return False


_PRIMARY_QSS = (
    'QPushButton { font-weight: bold; padding: 6px 16px; color: #ffffff; background: #1a73e8;'
    ' border: 1px solid #1666cf; border-radius: 4px; }'
    'QPushButton:hover { background: #1666cf; }'
    'QPushButton:pressed { background: #0f52a8; }'
    'QPushButton:disabled { color: %s; background: %s; border-color: %s; }'
)


def _restyle(win):
    dark = _is_dark_now()
    try:
        # wie die übrigen Knöpfe, nur fett – Farben kommen aus dem aktuellen Design
        win.btn_print.setPalette(QApplication.instance().palette())
        win.btn_print.setStyleSheet('font-weight: bold; padding: 6px 14px;')
    except Exception:
        pass
    link = '#8ab4f8' if dark else '#0b57d0'
    try:
        win.btn_license.setStyleSheet(
            'QPushButton { padding: 0px 6px; border: none; background: transparent; text-decoration: underline;'
            f' color: {link}; }}'
            f'QPushButton:hover {{ color: {"#aecbfa" if dark else "#0842a0"}; }}')
    except Exception:
        pass
    try:
        win.update_license_label()
    except Exception:
        pass


def _repolish_all():
    app = QApplication.instance()
    if app is None:
        return
    for w in app.allWidgets():
        try:
            ss = w.styleSheet()
            if ss:
                w.setStyleSheet(ss)          # Widgets mit eigenem Stil übernehmen die neue Palette
        except Exception:
            pass
    for win in list(_MAIN_WINDOWS):
        _restyle(win)


_apply_appearance_30 = apply_appearance


def apply_appearance(app, settings):
    res = _apply_appearance_30(app, settings)
    try:
        _repolish_all()
    except Exception:
        traceback.print_exc()
    return res


# ---- Spalte „Konto“ -------------------------------------------------------------

def _account_col(win):
    return getattr(win, '_konto_col', None)


def _account_names():
    names = {}
    for n in range(1, MAX_ACCOUNTS + 1):
        acc = load_json(account_file_n(n), {})
        names[n] = acc.get('user') or ''
    return names


def _account_of(msg_id, names, primary_email=''):
    mid = str(msg_id or '')
    for n, pre in _EXTRA_PREFIX.items():
        if mid.startswith(pre):
            return names.get(n) or _('Konto {n}').format(n=n)
    return names.get(1) or primary_email or _('Hauptkonto')


_refresh_table_30 = MainWindow.refresh_table


def _refresh_table_31(self, *args, **kwargs):
    res = _refresh_table_30(self, *args, **kwargs)
    col = _account_col(self)
    if col is None or getattr(self, '_ppm_table_dirty', False):
        return res
    try:
        names = _account_names()
        prim = getattr(getattr(self, 'gmail', None), 'email', '') or ''
        printed = self.state.get('printed', {})
        items = getattr(self, 'items', []) or []
        for r in range(self.table.rowCount()):
            a = items[r] if r < len(items) else {}
            txt = _account_of(a.get('msg_id'), names, prim)
            it = QTableWidgetItem(txt)
            it.setToolTip(txt)
            it.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            if a.get('key') in printed:
                it.setForeground(Qt.gray)
            self.table.setItem(r, col, it)
    except Exception:
        traceback.print_exc()
    return res


MainWindow.refresh_table = _refresh_table_31


# ---- Einstellungen: Spaltenanordnung speichern ---------------------------------------

_save_settings_30 = MainWindow.save_settings


def _save_settings_31(self, *args, **kwargs):
    try:
        hh = self.table.horizontalHeader()
        self.settings['header_state'] = bytes(hh.saveState().toBase64()).decode('ascii')
    except Exception:
        pass
    return _save_settings_30(self, *args, **kwargs)


MainWindow.save_settings = _save_settings_31

_init_31_orig = MainWindow.__init__


def _init_31(self, *args, **kwargs):
    _init_31_orig(self, *args, **kwargs)
    _MAIN_WINDOWS.add(self)
    # Druckknopf umbenennen
    try:
        self.btn_print.setText(_('Markierte drucken'))
    except Exception:
        pass
    # Spalte „Konto“ anhängen, Spalten verschiebbar machen
    try:
        t = self.table
        col = t.columnCount()
        t.setColumnCount(col + 1)
        t.setHorizontalHeaderItem(col, QTableWidgetItem(_('Konto')))
        self._konto_col = col
        hh = t.horizontalHeader()
        hh.setSectionsMovable(True)
        hh.setFirstSectionMovable(False)
        hh.setSectionResizeMode(col, QHeaderView.Interactive)
        t.setColumnWidth(col, 170)
        hh.setToolTip(_('Spalten lassen sich mit der Maus verschieben.'))
        hh.sectionMoved.connect(lambda *_a: QTimer.singleShot(0, self.save_settings))
        _refresh_table_31(self)
    except Exception:
        traceback.print_exc()
    _restyle(self)


MainWindow.__init__ = _init_31


# ===========================================================================
# Erweiterung 3.1 Updates über GitHub
# ===========================================================================
# ---------------------------------------------------------------------------
# Updates über GitHub-Releases (n0va49/anhang-drucker)
#  * „? → Nach Updates suchen …“ und automatische Prüfung (höchstens 1× pro Tag)
#  * lädt die passende Datei (Ordner-Version als zip oder Einzeldatei-exe),
#    prüft die SHA-256-Prüfsumme, ersetzt das Programm nach dem Beenden und
#    startet es neu
# ---------------------------------------------------------------------------

UPDATE_REPO = 'n0va49/anhang-drucker'
UPDATE_API = f'https://api.github.com/repos/{UPDATE_REPO}/releases/latest'
UPDATE_PAGE = f'https://github.com/{UPDATE_REPO}/releases/latest'
UPDATE_ASSET_ZIP = 'PrintPilotMail-win64.zip'
UPDATE_ASSET_EXE = 'PrintPilotMail.exe'
UPDATE_CHECK_INTERVAL = 24 * 3600

import re as _re
import zipfile as _zipfile
import tempfile as _tempfile

_UPD_TR = {
    'Nach Updates suchen …': {'en': 'Check for updates …'},
    'Automatisch nach Updates suchen': {'en': 'Check for updates automatically'},
    'Sie haben die neueste Version ({version}).': {'en': 'You have the latest version ({version}).'},
    'Version {neu} ist verfügbar (installiert: {alt}).': {'en': 'Version {neu} is available (installed: {alt}).'},
    'Jetzt installieren? Das Programm wird dazu kurz beendet und danach neu gestartet.': {
        'en': 'Install now? The program will close briefly and restart afterwards.'},
    'Installieren': {'en': 'Install'},
    'Später': {'en': 'Later'},
    'Diese Version überspringen': {'en': 'Skip this version'},
    'Update wird geladen …': {'en': 'Downloading update …'},
    'Update konnte nicht geladen werden: {fehler}': {'en': 'Update could not be downloaded: {fehler}'},
    'Prüfsumme stimmt nicht – Update verworfen.': {'en': 'Checksum mismatch – update discarded.'},
    'Für diese Version gibt es keine passende Datei im Release.': {'en': 'The release has no matching file for this version.'},
    'Update-Prüfung fehlgeschlagen: {fehler}': {'en': 'Update check failed: {fehler}'},
    'Neue Version {version} verfügbar – „?“ → „Nach Updates suchen …“': {
        'en': 'New version {version} available – “?” → “Check for updates …”'},
    'Neuerungen': {'en': 'What’s new'},
}
try:
    for _de, _tr in _UPD_TR.items():
        for _lang, _txt in _tr.items():
            sprachen.TR.setdefault(_lang, {})[_de] = _txt
except Exception:
    pass


def _version_tuple(v):
    nums = _re.findall(r'\d+', str(v or ''))
    return tuple(int(x) for x in nums[:4]) or (0,)


def _http_get(url, timeout=20, accept='application/vnd.github+json'):
    req = _urlrequest.Request(url, headers={'User-Agent': f'PrintPilotMail/{APP_VERSION}', 'Accept': accept})
    return _urlrequest.urlopen(req, timeout=timeout)


def fetch_latest_release():
    with _http_get(UPDATE_API) as r:
        rel = json.loads(r.read().decode('utf-8'))
    tag = rel.get('tag_name') or ''
    return {
        'version': tag.lstrip('vV') or rel.get('name', ''),
        'notes': (rel.get('body') or '').strip(),
        'url': rel.get('html_url') or UPDATE_PAGE,
        'assets': {a.get('name'): a for a in rel.get('assets', [])},
    }


def _install_mode():
    """'onedir' (Ordner mit _internal), 'onefile' (eine exe) oder None (Quelltext)."""
    if not getattr(sys, 'frozen', False):
        return None
    exe_dir = os.path.dirname(sys.executable)
    meipass = getattr(sys, '_MEIPASS', '') or ''
    if os.path.normcase(os.path.abspath(meipass)).startswith(os.path.normcase(os.path.join(exe_dir, '_internal'))):
        return 'onedir'
    return 'onefile'


def _dir_writable(d):
    try:
        fd, p = _tempfile.mkstemp(prefix='.ppm_w_', dir=d)
        os.close(fd)
        os.remove(p)
        return True
    except Exception:
        return False


def _download(url, dest, progress=None, expected_sha256=None):
    h = _hashlib.sha256()
    with _http_get(url, timeout=60, accept='application/octet-stream') as r:
        total = int(r.headers.get('Content-Length') or 0)
        done = 0
        with open(dest, 'wb') as f:
            while True:
                chunk = r.read(256 * 1024)
                if not chunk:
                    break
                f.write(chunk)
                h.update(chunk)
                done += len(chunk)
                if progress:
                    if progress(done, total) is False:
                        raise MsAuthError(_('Anmeldung abgebrochen.'))
    if expected_sha256 and h.hexdigest().lower() != expected_sha256.lower():
        try:
            os.remove(dest)
        except Exception:
            pass
        raise RuntimeError(_('Prüfsumme stimmt nicht – Update verworfen.'))


def _write_cmd(path, lines):
    with open(path, 'w', encoding='utf-8', errors='replace', newline='') as f:
        f.write('\r\n'.join(lines) + '\r\n')


def _launch_installer(cmd_path, elevate):
    if os.name != 'nt':
        return
    import ctypes
    verb = 'runas' if elevate else 'open'
    rc = ctypes.windll.shell32.ShellExecuteW(None, verb, 'cmd.exe', f'/c "{cmd_path}"', None, 0)
    if rc <= 32:
        raise RuntimeError(f'ShellExecute {rc}')


def prepare_update(info, progress=None):
    """Lädt das Update und legt ein Installationsskript an. Gibt (cmd_pfad, admin_nötig) zurück."""
    mode = _install_mode()
    exe = sys.executable
    app = os.path.dirname(exe)
    pid = os.getpid()
    work = _tempfile.mkdtemp(prefix='PrintPilotMail_update_')
    name = UPDATE_ASSET_ZIP if mode == 'onedir' else UPDATE_ASSET_EXE
    asset = info['assets'].get(name)
    if asset is None and mode == 'onedir':
        asset = info['assets'].get(UPDATE_ASSET_EXE)
        name = UPDATE_ASSET_EXE
        mode = 'onefile'
    if asset is None:
        raise RuntimeError(_('Für diese Version gibt es keine passende Datei im Release.'))
    digest = (asset.get('digest') or '')
    sha = digest.split(':', 1)[1] if digest.lower().startswith('sha256:') else None
    dl = os.path.join(work, name)
    _download(asset['browser_download_url'], dl, progress, sha)

    wait = [
        '@echo off', 'chcp 65001 >nul',
        # Variablen der alten Einzeldatei-Instanz nicht an die neue Version vererben
        'set "_MEIPASS2="', 'set "_PYI_APPLICATION_HOME_DIR="', 'set "_PYI_ARCHIVE_FILE="',
        'set "_PYI_PARENT_PROCESS_LEVEL="', 'set "_PYI_SPLASH_IPC="', 'set "PYINSTALLER_RESET_ENVIRONMENT=1"',
        ':warte',
        f'tasklist /NH /FI "PID eq {pid}" 2>nul | find " {pid} " >nul && (ping -n 2 127.0.0.1 >nul & goto warte)',
    ]
    if mode == 'onedir':
        src = os.path.join(work, 'neu')
        with _zipfile.ZipFile(dl) as z:
            z.extractall(src)
        # Inhalt liegt im zip in einem Ordner „PrintPilotMail“ oder direkt
        entries = os.listdir(src)
        if len(entries) == 1 and os.path.isdir(os.path.join(src, entries[0])):
            src = os.path.join(src, entries[0])
        new_exe = next((os.path.join(src, f) for f in os.listdir(src) if f.lower().endswith('.exe')), None)
        if not new_exe or not os.path.isdir(os.path.join(src, '_internal')):
            raise RuntimeError(_('Für diese Version gibt es keine passende Datei im Release.'))
        lines = wait + [
            f'robocopy "{os.path.join(src, "_internal")}" "{os.path.join(app, "_internal")}" /E /R:5 /W:1 /NFL /NDL /NJH /NJS >nul',
            'if %ERRORLEVEL% GEQ 8 goto fehler',
            ':kopiere',
            f'copy /Y "{new_exe}" "{exe}" >nul || (ping -n 2 127.0.0.1 >nul & goto kopiere)',
            f'start "" "{exe}"',
            f'rmdir /S /Q "{work}"',
            'exit /b 0',
            ':fehler',
            f'start "" "{exe}"',
            'exit /b 1',
        ]
    else:
        lines = wait + [
            ':kopiere',
            f'copy /Y "{dl}" "{exe}" >nul || (ping -n 2 127.0.0.1 >nul & goto kopiere)',
            f'start "" "{exe}"',
            f'rmdir /S /Q "{work}"',
        ]
    cmd = os.path.join(_tempfile.gettempdir(), f'PrintPilotMail_update_{pid}.cmd')
    _write_cmd(cmd, lines)
    return cmd, not _dir_writable(app)


def _update_dialog(win, info):
    box = QMessageBox(win)
    box.setWindowTitle(APP_NAME)
    box.setIcon(QMessageBox.Information)
    box.setText(_('Version {neu} ist verfügbar (installiert: {alt}).').format(neu=info['version'], alt=APP_VERSION))
    box.setInformativeText(_('Jetzt installieren? Das Programm wird dazu kurz beendet und danach neu gestartet.'))
    if info['notes']:
        box.setDetailedText(info['notes'][:4000])
    b_inst = box.addButton(_('Installieren'), QMessageBox.AcceptRole)
    b_skip = box.addButton(_('Diese Version überspringen'), QMessageBox.DestructiveRole)
    box.addButton(_('Später'), QMessageBox.RejectRole)
    box.setDefaultButton(b_inst)
    box.exec()
    if box.clickedButton() is b_inst:
        return 'install'
    if box.clickedButton() is b_skip:
        return 'skip'
    return 'later'


def _do_install(win, info):
    if _install_mode() is None:
        QDesktopServices.openUrl(QUrl(info['url']))
        return
    dlg = QProgressDialog(_('Update wird geladen …'), _('Abbrechen'), 0, 100, win)
    dlg.setWindowTitle(APP_NAME)
    dlg.setWindowModality(Qt.WindowModal)
    dlg.setMinimumDuration(0)
    dlg.setValue(0)
    state = {'done': 0, 'total': 0, 'cancel': False, 'result': None, 'error': None}

    def prog(done, total):
        state['done'], state['total'] = done, total
        return not state['cancel']

    def job():
        try:
            state['result'] = prepare_update(info, prog)
        except Exception as e:
            state['error'] = e

    t = _threading.Thread(target=job, daemon=True)
    t.start()
    while t.is_alive():
        QApplication.processEvents()
        if dlg.wasCanceled():
            state['cancel'] = True
        if state['total']:
            dlg.setValue(int(state['done'] * 100 / state['total']))
        t.join(0.05)
    dlg.close()
    if state['cancel']:
        return
    if state['error'] is not None:
        QMessageBox.warning(win, APP_NAME, _('Update konnte nicht geladen werden: {fehler}').format(fehler=state['error']))
        return
    cmd, elevate = state['result']
    try:
        win.save_settings()
        win.save_state()
    except Exception:
        pass
    try:
        _pyi_umgebung_bereinigen()
        _launch_installer(cmd, elevate)
    except Exception as e:
        QMessageBox.warning(win, APP_NAME, _('Update konnte nicht geladen werden: {fehler}').format(fehler=e))
        return
    win.quit_app()


def _check_updates(self, silent=False):
    if getattr(self, '_ppm_update_running', False):
        return
    self._ppm_update_running = True
    res = {}

    def job():
        try:
            res['info'] = fetch_latest_release()
        except Exception as e:
            res['error'] = e

    def finish():
        self._ppm_update_running = False
        self.settings['update_last_check'] = int(time.time())
        try:
            self.save_settings()
        except Exception:
            pass
        if 'error' in res:
            if not silent:
                QMessageBox.warning(self, APP_NAME, _('Update-Prüfung fehlgeschlagen: {fehler}').format(fehler=res['error']))
            return
        info = res['info']
        newer = _version_tuple(info['version']) > _version_tuple(APP_VERSION)
        if not newer:
            if not silent:
                QMessageBox.information(self, APP_NAME, _('Sie haben die neueste Version ({version}).').format(version=APP_VERSION))
            return
        if silent and self.settings.get('update_skip') == info['version']:
            return
        if silent and not self.isVisible():
            # im Tray: nur Hinweis, nichts installieren
            try:
                if self.tray:
                    self.tray.showMessage(APP_NAME, _('Neue Version {version} verfügbar – „?“ → „Nach Updates suchen …“').format(version=info['version']), app_icon(), 10000)
            except Exception:
                pass
            return
        choice = _update_dialog(self, info)
        if choice == 'skip':
            self.settings['update_skip'] = info['version']
            self.save_settings()
        elif choice == 'install':
            _do_install(self, info)

    t = _threading.Thread(target=job, daemon=True)
    t.start()

    def poll():
        if t.is_alive():
            QTimer.singleShot(200, poll)
        else:
            finish()
    QTimer.singleShot(200, poll)


MainWindow.check_updates = _check_updates

_init_upd_orig = MainWindow.__init__


def _init_upd(self, *args, **kwargs):
    _init_upd_orig(self, *args, **kwargs)
    try:
        m_help = None
        for act in self.menuBar().actions():
            if act.text().replace('&', '') == '?':
                m_help = act.menu()
        if m_help is not None and not store_modus.ist_store():  # Store-Version: Updates über den Store
            acts = m_help.actions()
            about = acts[-1] if acts else None
            a_chk = QAction(_('Nach Updates suchen …'), self)
            a_chk.triggered.connect(lambda: self.check_updates(False))
            a_auto = QAction(_('Automatisch nach Updates suchen'), self)
            a_auto.setCheckable(True)
            a_auto.setChecked(bool(self.settings.get('update_auto', True)))

            def _toggle(v):
                self.settings['update_auto'] = bool(v)
                self.save_settings()
            a_auto.toggled.connect(_toggle)
            if about is not None:
                m_help.insertAction(about, a_chk)
                m_help.insertAction(about, a_auto)
                m_help.insertSeparator(about)
            else:
                m_help.addAction(a_chk)
                m_help.addAction(a_auto)
    except Exception:
        traceback.print_exc()
    try:
        if (self.settings.get('update_auto', True) and _install_mode() is not None
                and not store_modus.ist_store()):
            last = int(self.settings.get('update_last_check') or 0)
            if time.time() - last > UPDATE_CHECK_INTERVAL:
                QTimer.singleShot(15000, lambda: self.check_updates(True))
    except Exception:
        traceback.print_exc()


MainWindow.__init__ = _init_upd


# ===========================================================================
# Erweiterung 3.3 Seiten, Zeilenklick, Rahmen, Übersetzungen
# ===========================================================================
# ---------------------------------------------------------------------------
# PrintPilot Mail 3.3
#  * Spalte „Seiten“ (zwischen „Anhänge“ und „Typ“), Seitensumme über der Liste
#  * Klick auf eine Zeile setzt/entfernt das Häkchen
#  * Tabelle mit geschlossenem Rahmen auch im hellen Design
#  * Übersetzungen der neuen Bedienelemente
# ---------------------------------------------------------------------------

_V33_TR = {
    'Seiten': {'en': 'Pages', 'fr': 'Pages', 'es': 'Páginas', 'it': 'Pagine', 'pt': 'Páginas', 'nl': "Pagina's",
               'pl': 'Strony', 'ru': 'Страниц', 'tr': 'Sayfa'},
    '{n} Seiten gesamt': {'en': '{n} pages in total', 'fr': '{n} pages au total', 'es': '{n} páginas en total',
                          'it': '{n} pagine in totale', 'pt': '{n} páginas no total', 'nl': "{n} pagina's in totaal",
                          'pl': 'łącznie {n} stron', 'ru': 'всего страниц: {n}', 'tr': 'toplam {n} sayfa'},
    'davon {n} markiert': {'en': '{n} of them checked', 'fr': 'dont {n} cochées', 'es': '{n} de ellas marcadas',
                           'it': 'di cui {n} selezionate', 'pt': '{n} delas assinaladas', 'nl': 'waarvan {n} aangevinkt',
                           'pl': 'w tym {n} zaznaczonych', 'ru': 'из них отмечено {n}', 'tr': '{n} tanesi işaretli'},
    'Seitenzahl noch unbekannt – „E-Mails jetzt abrufen“ ermittelt sie.': {
        'en': 'Page count not known yet – “Check emails now” determines it.'},
    # Kontenverwaltung, Microsoft, Updates usw. (Deutsch → übrige Sprachen)
    'E-Mail-Konten …': {'fr': 'Comptes e-mail …', 'es': 'Cuentas de correo …', 'it': 'Account e-mail …',
                        'pt': 'Contas de e-mail …', 'nl': 'E-mailaccounts …', 'pl': 'Konta e-mail …',
                        'ru': 'Почтовые ящики …', 'tr': 'E-posta hesapları …'},
    'E-Mail-Konten': {'fr': 'Comptes e-mail', 'es': 'Cuentas de correo', 'it': 'Account e-mail',
                      'pt': 'Contas de e-mail', 'nl': 'E-mailaccounts', 'pl': 'Konta e-mail',
                      'ru': 'Почтовые ящики', 'tr': 'E-posta hesapları'},
    'Konto {n}': {'fr': 'Compte {n}', 'es': 'Cuenta {n}', 'it': 'Account {n}', 'pt': 'Conta {n}',
                  'nl': 'Account {n}', 'pl': 'Konto {n}', 'ru': 'Ящик {n}', 'tr': 'Hesap {n}'},
    'Konto': {'ru': 'Ящик', 'tr': 'Hesap', 'pt': 'Conta'},
    'Hauptkonto': {'fr': 'Compte principal', 'es': 'Cuenta principal', 'it': 'Account principale',
                   'pt': 'Conta principal', 'nl': 'Hoofdaccount', 'pl': 'Konto główne', 'ru': 'Основной ящик',
                   'tr': 'Ana hesap'},
    'nicht eingerichtet': {'fr': 'non configuré', 'es': 'sin configurar', 'it': 'non configurato',
                           'pt': 'não configurada', 'nl': 'niet ingesteld', 'pl': 'nieskonfigurowane',
                           'ru': 'не настроен', 'tr': 'ayarlanmadı'},
    'Einrichten …': {'fr': 'Configurer …', 'es': 'Configurar …', 'it': 'Configura …', 'pt': 'Configurar …',
                     'nl': 'Instellen …', 'pl': 'Skonfiguruj …', 'ru': 'Настроить …', 'tr': 'Ayarla …'},
    'Ändern …': {'fr': 'Modifier …', 'es': 'Cambiar …', 'it': 'Modifica …', 'pt': 'Alterar …',
                 'nl': 'Wijzigen …', 'pl': 'Zmień …', 'ru': 'Изменить …', 'tr': 'Değiştir …'},
    'Entfernen': {'fr': 'Supprimer', 'es': 'Quitar', 'it': 'Rimuovi', 'pt': 'Remover', 'nl': 'Verwijderen',
                  'pl': 'Usuń', 'ru': 'Удалить', 'tr': 'Kaldır'},
    'Bis zu drei Postfächer können verknüpft werden. Die Anhänge aller Konten erscheinen gemeinsam in der Liste.': {
        'fr': 'Jusqu’à trois boîtes aux lettres peuvent être reliées. Les pièces jointes de tous les comptes apparaissent ensemble dans la liste.',
        'es': 'Se pueden vincular hasta tres buzones. Los adjuntos de todas las cuentas aparecen juntos en la lista.',
        'it': 'Si possono collegare fino a tre caselle. Gli allegati di tutti gli account compaiono insieme nella lista.',
        'pt': 'Podem ser ligadas até três caixas de correio. Os anexos de todas as contas aparecem juntos na lista.',
        'nl': 'Er kunnen tot drie mailboxen worden gekoppeld. De bijlagen van alle accounts staan samen in de lijst.',
        'pl': 'Można połączyć do trzech skrzynek. Załączniki ze wszystkich kont pojawiają się razem na liście.',
        'ru': 'Можно подключить до трёх почтовых ящиков. Вложения из всех ящиков отображаются в одном списке.',
        'tr': 'En fazla üç posta kutusu bağlanabilir. Tüm hesapların ekleri listede birlikte görünür.'},
    'Konto {n} wirklich entfernen? Die Anhänge dieses Kontos verschwinden aus der Liste.': {
        'fr': 'Supprimer vraiment le compte {n} ? Ses pièces jointes disparaîtront de la liste.',
        'es': '¿Quitar la cuenta {n}? Sus adjuntos desaparecerán de la lista.',
        'it': 'Rimuovere davvero l’account {n}? I suoi allegati spariranno dalla lista.',
        'pt': 'Remover mesmo a conta {n}? Os anexos desta conta desaparecem da lista.',
        'nl': 'Account {n} echt verwijderen? De bijlagen van dit account verdwijnen uit de lijst.',
        'pl': 'Na pewno usunąć konto {n}? Jego załączniki znikną z listy.',
        'ru': 'Удалить ящик {n}? Его вложения исчезнут из списка.',
        'tr': 'Hesap {n} gerçekten kaldırılsın mı? Bu hesabın ekleri listeden kaybolur.'},
    'Konto {n}: {fehler}': {'fr': 'Compte {n} : {fehler}', 'es': 'Cuenta {n}: {fehler}', 'it': 'Account {n}: {fehler}',
                            'pt': 'Conta {n}: {fehler}', 'nl': 'Account {n}: {fehler}', 'pl': 'Konto {n}: {fehler}',
                            'ru': 'Ящик {n}: {fehler}', 'tr': 'Hesap {n}: {fehler}'},
    'Fehler': {'fr': 'Erreur', 'es': 'Error', 'it': 'Errore', 'pt': 'Erro', 'nl': 'Fout', 'pl': 'Błąd',
               'ru': 'Ошибка', 'tr': 'Hata'},
    'Beidseitig drucken': {'pt': 'Frente e verso'},
    'Nach Updates suchen …': {'fr': 'Rechercher des mises à jour …', 'es': 'Buscar actualizaciones …',
                              'it': 'Cerca aggiornamenti …', 'pt': 'Procurar atualizações …',
                              'nl': 'Naar updates zoeken …', 'pl': 'Sprawdź aktualizacje …',
                              'ru': 'Проверить обновления …', 'tr': 'Güncellemeleri denetle …'},
    'Automatisch nach Updates suchen': {'fr': 'Rechercher automatiquement les mises à jour',
                                        'es': 'Buscar actualizaciones automáticamente',
                                        'it': 'Cerca aggiornamenti automaticamente',
                                        'pt': 'Procurar atualizações automaticamente',
                                        'nl': 'Automatisch naar updates zoeken',
                                        'pl': 'Automatycznie sprawdzaj aktualizacje',
                                        'ru': 'Проверять обновления автоматически',
                                        'tr': 'Güncellemeleri otomatik denetle'},
    'Installieren': {'fr': 'Installer', 'es': 'Instalar', 'it': 'Installa', 'pt': 'Instalar', 'nl': 'Installeren',
                     'pl': 'Zainstaluj', 'ru': 'Установить', 'tr': 'Yükle'},
    'Später': {'fr': 'Plus tard', 'es': 'Más tarde', 'it': 'Più tardi', 'pt': 'Mais tarde', 'nl': 'Later',
               'pl': 'Później', 'ru': 'Позже', 'tr': 'Sonra'},
    'Diese Version überspringen': {'fr': 'Ignorer cette version', 'es': 'Omitir esta versión',
                                   'it': 'Salta questa versione', 'pt': 'Ignorar esta versão',
                                   'nl': 'Deze versie overslaan', 'pl': 'Pomiń tę wersję',
                                   'ru': 'Пропустить эту версию', 'tr': 'Bu sürümü atla'},
    'Version {neu} ist verfügbar (installiert: {alt}).': {
        'fr': 'La version {neu} est disponible (installée : {alt}).',
        'es': 'La versión {neu} está disponible (instalada: {alt}).',
        'it': 'È disponibile la versione {neu} (installata: {alt}).',
        'pt': 'A versão {neu} está disponível (instalada: {alt}).',
        'nl': 'Versie {neu} is beschikbaar (geïnstalleerd: {alt}).',
        'pl': 'Dostępna jest wersja {neu} (zainstalowana: {alt}).',
        'ru': 'Доступна версия {neu} (установлена: {alt}).',
        'tr': 'Sürüm {neu} mevcut (yüklü: {alt}).'},
    'Jetzt installieren? Das Programm wird dazu kurz beendet und danach neu gestartet.': {
        'fr': 'Installer maintenant ? Le programme se ferme brièvement puis redémarre.',
        'es': '¿Instalar ahora? El programa se cerrará un momento y se reiniciará.',
        'it': 'Installare ora? Il programma si chiude brevemente e poi si riavvia.',
        'pt': 'Instalar agora? O programa fecha-se brevemente e depois reinicia.',
        'nl': 'Nu installeren? Het programma sluit kort af en start daarna opnieuw.',
        'pl': 'Zainstalować teraz? Program na chwilę się zamknie i uruchomi ponownie.',
        'ru': 'Установить сейчас? Программа ненадолго закроется и запустится снова.',
        'tr': 'Şimdi yüklensin mi? Program kısa süre kapanıp yeniden başlar.'},
    'Sie haben die neueste Version ({version}).': {
        'fr': 'Vous avez la dernière version ({version}).', 'es': 'Tiene la versión más reciente ({version}).',
        'it': 'Avete la versione più recente ({version}).', 'pt': 'Tem a versão mais recente ({version}).',
        'nl': 'U hebt de nieuwste versie ({version}).', 'pl': 'Masz najnowszą wersję ({version}).',
        'ru': 'У вас последняя версия ({version}).', 'tr': 'En yeni sürüme sahipsiniz ({version}).'},
    'Update wird geladen …': {'fr': 'Téléchargement de la mise à jour …', 'es': 'Descargando actualización …',
                              'it': 'Download dell’aggiornamento …', 'pt': 'A descarregar atualização …',
                              'nl': 'Update wordt gedownload …', 'pl': 'Pobieranie aktualizacji …',
                              'ru': 'Загрузка обновления …', 'tr': 'Güncelleme indiriliyor …'},
    MS_LABEL: {'fr': MS_LABEL, 'es': MS_LABEL, 'it': MS_LABEL, 'pt': MS_LABEL, 'nl': MS_LABEL, 'pl': MS_LABEL,
               'ru': MS_LABEL, 'tr': MS_LABEL},
    'Bitte im Browser bei Microsoft anmelden …': {
        'fr': 'Veuillez vous connecter à Microsoft dans le navigateur …',
        'es': 'Inicie sesión en Microsoft en el navegador …', 'it': 'Accedete a Microsoft nel browser …',
        'pt': 'Inicie sessão na Microsoft no navegador …', 'nl': 'Meld u in de browser aan bij Microsoft …',
        'pl': 'Zaloguj się do Microsoft w przeglądarce …', 'ru': 'Войдите в Microsoft в браузере …',
        'tr': 'Lütfen tarayıcıda Microsoft’a giriş yapın …'},
}
try:
    for _de, _tr in _V33_TR.items():
        for _lang, _txt in _tr.items():
            sprachen.TR.setdefault(_lang, {}).setdefault(_de, _txt)
except Exception:
    pass


# ---- Seitenzahl beim Abrufen ermitteln (ohne zusätzliche Downloads) ----------------

def _count_pdf_pages(data):
    try:
        import pypdfium2 as pdfium
        pdf = pdfium.PdfDocument(data)
        try:
            return len(pdf)
        finally:
            pdf.close()
    except Exception:
        return None


_mime_to_payload_orig = mime_to_payload


def mime_to_payload(part, part_id='0'):
    node = _mime_to_payload_orig(part, part_id)
    try:
        body = node.get('body') or {}
        if body.get('attachmentId') and not node.get('parts'):
            mime = (node.get('mimeType') or '').lower()
            fname = (node.get('filename') or '').lower()
            if mime == 'application/pdf' or fname.endswith('.pdf'):
                n = _count_pdf_pages(part.get_payload(decode=True) or b'')
                if n:
                    node['pages'] = n
            elif mime.startswith('image/'):
                node['pages'] = 1
    except Exception:
        pass
    return node


_extract_attachments_orig = extract_attachments


def extract_attachments(msg):
    atts = _extract_attachments_orig(msg)
    try:
        pages = {}
        for p in walk_parts(msg.get('payload') or {}):
            if p.get('pages'):
                pages[p.get('partId')] = p['pages']
        for a in atts:
            if a.get('att_id') in pages:
                a['pages'] = pages[a['att_id']]
            elif a.get('type') in ('JPEG', 'PNG'):
                a['pages'] = 1
    except Exception:
        pass
    return atts


def _pages_of(win, a):
    """Seitenzahl eines Listeneintrags: aus den Metadaten oder aus der Datei im Zwischenspeicher."""
    if a.get('kind') == 'mail':
        return None
    if a.get('type') in ('JPEG', 'PNG'):
        return 1
    if a.get('pages'):
        return int(a['pages'])
    cache = win.state.setdefault('pages', {})
    key = a.get('key')
    if key in cache:
        return cache[key]
    try:
        p = win.local_path(a)
        if os.path.exists(p) and os.path.getsize(p) > 0:
            import pypdfium2 as pdfium
            pdf = pdfium.PdfDocument(p)
            try:
                n = len(pdf)
            finally:
                pdf.close()
            cache[key] = n
            return n
    except Exception:
        pass
    return None


# ---- Tabelle -------------------------------------------------------------------

_HEADER_COLS = 11
_W_PAGES = 55
_W_PRINTED = 108


def _pages_col(win):
    return getattr(win, '_seiten_col', None)


def _update_count_label(win):
    try:
        rows = win.table.rowCount()
        items = getattr(win, 'items', []) or []
        total = checked = n_checked = 0
        for r in range(min(rows, len(items))):
            n = getattr(win, '_row_pages', {}).get(r) or 0
            total += n
            it = win.table.item(r, 0)
            if it is not None and it.checkState() == Qt.Checked:
                checked += n
                n_checked += 1
        base = getattr(win, '_count_base', None) or win.lbl_count.text().split('  ·  ')[0]
        win._count_base = base
        txt = base + '  ·  ' + _('{n} Seiten gesamt').format(n=total)
        if n_checked:
            txt += ', ' + _('davon {n} markiert').format(n=checked)
        win.lbl_count.setText(txt)
    except Exception:
        pass


_refresh_table_32 = MainWindow.refresh_table


def _refresh_table_33(self, *args, **kwargs):
    res = _refresh_table_32(self, *args, **kwargs)
    col = _pages_col(self)
    if col is None or getattr(self, '_ppm_table_dirty', False):
        return res
    try:
        self._count_base = self.lbl_count.text()
        self._row_pages = {}
        printed = self.state.get('printed', {})
        items = getattr(self, 'items', []) or []
        self.table.blockSignals(True)
        for r in range(self.table.rowCount()):
            a = items[r] if r < len(items) else {}
            n = _pages_of(self, a)
            self._row_pages[r] = n or 0
            it = QTableWidgetItem('' if n is None else str(n))
            it.setTextAlignment(Qt.AlignCenter)
            it.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            if n is None and a.get('kind') != 'mail':
                it.setText('?')
                it.setToolTip(_('Seitenzahl noch unbekannt – „E-Mails jetzt abrufen“ ermittelt sie.'))
            if a.get('key') in printed:
                it.setForeground(Qt.gray)
            self.table.setItem(r, col, it)
            for c in (6, 7):            # Typ und Größe zentriert
                cell = self.table.item(r, c)
                if cell is not None:
                    cell.setTextAlignment(Qt.AlignCenter)
        self.table.blockSignals(False)
        _update_count_label(self)
    except Exception:
        self.table.blockSignals(False)
        traceback.print_exc()
    return res


MainWindow.refresh_table = _refresh_table_33

_save_settings_32 = MainWindow.save_settings


def _save_settings_33(self, *args, **kwargs):
    try:
        self.settings['header_cols'] = self.table.columnCount()
    except Exception:
        pass
    return _save_settings_32(self, *args, **kwargs)


MainWindow.save_settings = _save_settings_33


def _table_frame_style(win):
    dark = _is_dark_now()
    border = '#4a4d52' if dark else '#c8cdd3'
    try:
        win.table.setStyleSheet(f'QTableWidget {{ border: 1px solid {border}; }}')
    except Exception:
        pass


_restyle_32 = _restyle


def _restyle(win):
    _restyle_32(win)
    _table_frame_style(win)


_init_33_orig = MainWindow.__init__


def _init_33(self, *args, **kwargs):
    _init_33_orig(self, *args, **kwargs)
    t = self.table
    hh = t.horizontalHeader()
    # Spalte „Seiten“
    try:
        col = t.columnCount()
        t.setColumnCount(col + 1)
        t.setHorizontalHeaderItem(col, QTableWidgetItem(_('Seiten')))
        self._seiten_col = col
        hh.setSectionResizeMode(col, QHeaderView.Interactive)
        state = self.settings.get('header_state')
        if state and int(self.settings.get('header_cols') or 0) == t.columnCount():
            hh.restoreState(QByteArray.fromBase64(state.encode('ascii')))
            hh.setSectionsMovable(True)
            hh.setFirstSectionMovable(False)
        else:
            # neu: direkt hinter „Anhänge“ (Spalte 5) einordnen, Breiten anpassen
            hh.moveSection(hh.visualIndex(col), hh.visualIndex(5) + 1)
            t.setColumnWidth(col, _W_PAGES)
            t.setColumnWidth(8, _W_PRINTED)
        _refresh_table_33(self)
    except Exception:
        traceback.print_exc()
    # Klick auf die Zeile setzt/entfernt das Häkchen
    try:
        self._press_state = None

        def pressed(index):
            it = t.item(index.row(), 0)
            mods = QApplication.keyboardModifiers()
            if it is None or mods & (Qt.ControlModifier | Qt.ShiftModifier):
                self._press_state = None
            else:
                self._press_state = (index.row(), it.checkState())

        def clicked(index):
            ps, self._press_state = self._press_state, None
            if ps is None or ps[0] != index.row():
                return
            it = t.item(index.row(), 0)
            if it is not None and it.checkState() == ps[1]:
                it.setCheckState(Qt.Unchecked if ps[1] == Qt.Checked else Qt.Checked)

        t.pressed.connect(pressed)
        t.clicked.connect(clicked)
        t.itemChanged.connect(lambda item: _update_count_label(self) if item.column() == 0 else None)
    except Exception:
        traceback.print_exc()
    _table_frame_style(self)


MainWindow.__init__ = _init_33


# ---------------------------------------------------------------------------
# Bilder im E-Mail-Text zuverlässig als Anhang übernehmen
#  * auch Bilder, die als data:-Bild direkt im HTML stecken (z. B. Webmail)
#  * Erkennung „Foto statt Logo“ über die Bildgröße in Pixeln, nicht nur Dateigröße
#  * auch in E-Mails, die zusätzlich echte Anhänge haben
#  * E-Mails an sich selbst werden nicht mehr ausgefiltert
# ---------------------------------------------------------------------------

import re as _re33
from PySide6.QtCore import QBuffer as _QBuffer, QIODevice as _QIODevice

_DATA_IMG_RE = _re33.compile(rb'data:image/(png|jpe?g);base64,([A-Za-z0-9+/=\s]+)', _re33.I)
_HTML_BIG = 20000          # HTML-Teile ab dieser Größe können eingebettete Bilder enthalten
_PIC_MIN_SIDE = 150        # kleinere Seite in Pixeln, ab der ein Bild als Foto gilt
_PIC_MIN_BYTES = 4000


def _img_dims(data):
    """Pixelgröße eines Bildes (liest nur den Dateikopf)."""
    try:
        import io as _io
        from PIL import Image as _PILImage
        with _PILImage.open(_io.BytesIO(data)) as im:
            return im.size[0], im.size[1]
    except Exception:
        pass
    try:
        img = QImage.fromData(data)
        if not img.isNull():
            return img.width(), img.height()
    except Exception:
        pass
    return None, None


def _is_picture(a):
    w, h = a.get('w'), a.get('h')
    size = a.get('size') or 0
    if w and h:
        return min(w, h) >= _PIC_MIN_SIDE and size >= _PIC_MIN_BYTES
    return size >= MIN_TEXT_IMAGE


_mime_to_payload_33 = mime_to_payload


def mime_to_payload(part, part_id='0'):
    node = _mime_to_payload_33(part, part_id)
    try:
        if node.get('parts'):
            return node
        mime = (node.get('mimeType') or '').lower()
        body = node.get('body') or {}
        if mime.startswith('image/') and body.get('attachmentId'):
            w, h = _img_dims(part.get_payload(decode=True) or b'')
            if w:
                node['w'], node['h'] = w, h
        elif mime == 'text/html':
            raw = part.get_payload(decode=True) or b''
            found = []
            for i, m in enumerate(_DATA_IMG_RE.finditer(raw)):
                try:
                    data = base64.b64decode(_re33.sub(rb'\s+', b'', m.group(2)))
                except Exception:
                    continue
                w, h = _img_dims(data)
                found.append({'i': i, 'mime': 'image/png' if m.group(1).lower() == b'png' else 'image/jpeg',
                              'size': len(data), 'w': w, 'h': h})
            if found:
                node['data_images'] = found
    except Exception:
        traceback.print_exc()
    return node


_extract_attachments_33 = extract_attachments


def extract_attachments(msg):
    atts = _extract_attachments_33(msg)
    try:
        nodes = {p.get('partId'): p for p in walk_parts(msg.get('payload') or {})}
        for a in atts:
            n = nodes.get(a.get('att_id'))
            if n is not None and n.get('w'):
                a['w'], a['h'] = n['w'], n['h']
        if atts:
            base = dict(atts[0])
        else:
            base = None
        sender_raw = header(msg, 'From')
        name, addr = parseaddr(sender_raw)
        for pid, n in nodes.items():
            for d in n.get('data_images') or []:
                ext = 'png' if d['mime'] == 'image/png' else 'jpg'
                fname = f'bild_{pid}_{d["i"] + 1}.{ext}'
                try:
                    ts = int(msg.get('internalDate', '0')) / 1000.0
                except ValueError:
                    ts = 0
                if not ts:
                    try:
                        ts = parsedate_to_datetime(header(msg, 'Date')).timestamp()
                    except Exception:
                        ts = 0
                atts.append({
                    'key': f"{msg['id']}:{pid}#img{d['i']}:{fname}",
                    'msg_id': msg['id'], 'thread_id': msg.get('threadId'),
                    'att_id': f'{pid}#img{d["i"]}', 'inline_data': None,
                    'filename': fname, 'type': 'PNG' if ext == 'png' else 'JPEG',
                    'size': d['size'], 'w': d['w'], 'h': d['h'], 'inline': True, 'pages': 1,
                    'sender_name': name or addr, 'sender_addr': addr,
                    'subject': header(msg, 'Subject') or '(kein Betreff)', 'ts': ts,
                    'to': header(msg, 'To'), 'cc': header(msg, 'Cc'), 'date': header(msg, 'Date'),
                })
    except Exception:
        traceback.print_exc()
    return atts


def _data_image_from_message(m, att_id):
    pid, _sep, idx = att_id.partition('#img')
    idx = int(idx or 0)
    for p in walk_parts(m.get('payload') or {}):
        if p.get('partId') == pid:
            data = (p.get('body') or {}).get('data')
            if not data:
                break
            html = base64.urlsafe_b64decode(data.encode('ascii'))
            for i, mm in enumerate(_DATA_IMG_RE.finditer(html)):
                if i == idx:
                    return base64.b64decode(_re33.sub(rb'\s+', b'', mm.group(2)))
    raise RuntimeError(_('E-Mail nicht mehr auf dem Server gefunden.'))


_multi_download_33 = MultiBackend.download_attachment


def _multi_download(self, mid, att_id, *args, **kwargs):
    if isinstance(att_id, str) and '#img' in att_id:
        b, raw = self._route(mid)
        if b is not self.primary and not b.connected:
            b.login(False)
        return _data_image_from_message(b.get_message(raw), att_id)
    return _multi_download_33(self, mid, att_id, *args, **kwargs)


MultiBackend.download_attachment = _multi_download


# IMAP: auch E-Mails mit großem HTML-Teil lesen (eingebettete data:-Bilder)
_HTML_BS_RE = _re33.compile(r'\("text" "html" (?:\([^)]*\)|nil) (?:nil|"[^"]*") (?:nil|"[^"]*") (?:nil|"[^"]*") (\d+)')


def _imap_get_messages_33(self, ids, progress=None):
    import re
    results = {}
    uid_map = {self._uid(m): m for m in ids}
    uids = list(uid_map)
    wanted = []
    for i in range(0, len(uids), 100):
        chunk = uids[i:i + 100]
        typ, data = self._cmd(lambda c: c.uid, 'FETCH', ','.join(chunk), '(UID BODYSTRUCTURE)')
        records = []
        for item in data or []:
            piece = (item[0] + b' ' + item[1]) if isinstance(item, tuple) else (item or b'')
            if re.match(rb'\d+ \(', piece) or not records:
                records.append(piece)
            else:
                records[-1] += piece
        for rec in records:
            txt = rec.decode('utf-8', 'replace')
            m = re.search(r'UID (\d+)', txt)
            if not m:
                continue
            uid = m.group(1)
            mid = uid_map.get(uid, self._mid(uid))
            low = txt.lower()
            big_html = any(int(s) >= _HTML_BIG for s in _HTML_BS_RE.findall(low))
            if big_html or any(k in low for k in INTERESTING_BS):
                wanted.append(uid)
            else:
                results[mid] = {'id': mid, 'payload': {'headers': []}}
    for n, uid in enumerate(wanted, 1):
        mid = uid_map.get(uid, self._mid(uid))
        try:
            results[mid] = self.get_message(mid)
        except Exception:
            traceback.print_exc()
        if progress:
            progress(n, len(wanted))
    try:
        if isinstance(self._cache, dict):
            self._cache.clear()
    except Exception:
        pass
    return results


ImapMail.get_messages = _imap_get_messages_33


# Liste aufbauen: Fotos aus dem Text immer übernehmen, Logos weglassen
def _load_cached_items_33(self):
    days = self.sp_days.value()
    cutoff = time.time() - days * 86400
    items = []
    with_header = self.cb_header.isChecked()
    for mid, atts in self.state['messages'].items():
        real = [a for a in atts if not a.get('inline') or a['type'] == 'PDF']
        pics = [a for a in atts if a.get('inline') and a['type'] != 'PDF' and _is_picture(a)]
        if real or not atts:
            cand = list(real) + [dict(a, from_text=True, count=len(pics)) for a in pics]
            # übrige eingebettete Bilder (Logos) bleiben drin, werden aber per Kästchen ausgeblendet
            cand += [a for a in atts if a not in real and a not in pics]
        else:
            if not pics:
                continue
            if with_header:
                a0 = pics[0]
                cand = [dict(a0, key=f'{mid}:mail', kind='mail', type='E-Mail',
                             filename=_('Ganze E-Mail mit Kopffeld ({n} Bilder)').format(n=len(pics)),
                             size=sum(x.get('size') or 0 for x in pics), count=len(pics),
                             att_id=None, inline=False)]
            else:
                cand = [dict(a, from_text=True, count=len(pics)) for a in pics]
        for a in cand:
            if a['ts'] >= cutoff and a['key'] not in self.state['hidden']:
                items.append(a)
    items.sort(key=lambda a: a['ts'], reverse=True)
    self.all_items = items
    self.refresh_table()


MainWindow.load_cached_items = _load_cached_items_33


# E-Mails an sich selbst nicht mehr ausfiltern (z. B. Fotos vom Handy an die eigene Adresse)
MultiBackend._hide_email = False
_multi_email_prop = MultiBackend.email


def _multi_email(self):
    if getattr(self, '_hide_email', False):
        return ''
    return _multi_email_prop.fget(self)


MultiBackend.email = property(_multi_email)
_on_refresh_32 = MainWindow.on_refresh


def _on_refresh_33(self, *args, **kwargs):
    g = getattr(self, 'gmail', None)
    multi = isinstance(g, MultiBackend)
    if multi:
        g._hide_email = True
    try:
        return _on_refresh_32(self, *args, **kwargs)
    finally:
        if multi:
            g._hide_email = False


MainWindow.on_refresh = _on_refresh_33


# ===========================================================================
# Erweiterung 3.4 Verlinkte Bilder im E-Mail-Text
# ===========================================================================
# ---------------------------------------------------------------------------
# PrintPilot Mail 3.4 – verlinkte Bilder im E-Mail-Text
#  Wird ein Bild aus dem Browser kopiert und in eine E-Mail eingefügt, enthält
#  die E-Mail oft nur einen Link (<img src="https://…">). Solche Bilder lädt das
#  Programm jetzt herunter und übernimmt sie als Anhang.
#  * nicht bei Newslettern (Kopfzeile List-Unsubscribe) und nicht bei mehr als
#    5 verlinkten Bildern
#  * Zählpixel und Logos fallen über die Bildgröße heraus
#  * abschaltbar in den Einstellungen: „Verlinkte Bilder aus dem E-Mail-Text laden“
# ---------------------------------------------------------------------------

_REMOTE_MAX_IMAGES = 5
_REMOTE_MAX_BYTES = 15 * 1024 * 1024
_REMOTE_HTML_MAX = 60000        # nur „normale“ E-Mails, keine riesigen Newsletter
_REMOTE_ENABLED = [True]
_IMG_TAG_RE = _re33.compile(r'<img\b[^>]*>', _re33.I)
_SRC_RE = _re33.compile(r'\bsrc\s*=\s*["\']?(https?://[^"\'\s>]+)', _re33.I)
_WH_RE = _re33.compile(r'\b(width|height)\s*=\s*["\']?(\d+)', _re33.I)

_V34_TR = {
    'Verlinkte Bilder aus dem E-Mail-Text laden': {
        'en': 'Load linked images from the email text', 'fr': 'Charger les images liées dans le texte',
        'es': 'Cargar imágenes enlazadas del texto', 'it': 'Carica le immagini collegate nel testo',
        'pt': 'Carregar imagens ligadas no texto', 'nl': 'Gekoppelde afbeeldingen uit de tekst laden',
        'pl': 'Wczytuj obrazy z linków w treści', 'ru': 'Загружать изображения по ссылкам из текста',
        'tr': 'Metindeki bağlantılı resimleri yükle'},
    'Bilder, die in der E-Mail nur als Link stehen (z. B. aus dem Browser kopiert), werden heruntergeladen und als Anhang übernommen. Dabei erfährt der Server des Bildes, dass die E-Mail abgerufen wurde.': {
        'en': 'Images that appear in the email only as a link (e.g. copied from a browser) are downloaded and added as attachments. The image’s server learns that the email was retrieved.'},
}
try:
    for _de, _tr in _V34_TR.items():
        for _lang, _txt in _tr.items():
            sprachen.TR.setdefault(_lang, {}).setdefault(_de, _txt)
except Exception:
    pass


def _http_image(url):
    req = _urlrequest.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) PrintPilotMail',
                                            'Accept': 'image/jpeg,image/png,image/*;q=0.8'})
    with _urlrequest.urlopen(req, timeout=12) as r:
        data = r.read(_REMOTE_MAX_BYTES + 1)
    if len(data) > _REMOTE_MAX_BYTES:
        raise RuntimeError('zu groß')
    if data[:3] == b'\xff\xd8\xff':
        return data, 'JPEG'
    if data[:8] == b'\x89PNG\r\n\x1a\n':
        return data, 'PNG'
    # anderes Format (z. B. WebP/GIF): wenn Qt es lesen kann, als PNG umwandeln
    img = QImage.fromData(data)
    if img.isNull():
        raise RuntimeError('kein JPEG/PNG')
    ba = QByteArray()
    buf = _QBuffer(ba)
    buf.open(_QIODevice.WriteOnly)
    img.save(buf, 'PNG')
    buf.close()
    return bytes(ba), 'PNG'


def _remote_name(url, i, ftype):
    base = os.path.basename(_urlparse.urlsplit(url).path) or f'bild_{i + 1}'
    base = _urlparse.unquote(base)
    stem = os.path.splitext(base)[0] or f'bild_{i + 1}'
    stem = safe_filename(stem)[:60] if 'safe_filename' in globals() else stem[:60]
    return f'{stem}.{"png" if ftype == "PNG" else "jpg"}'


def _html_parts(msg):
    for p in walk_parts(msg.get('payload') or {}):
        if (p.get('mimeType') or '').lower() == 'text/html':
            data = (p.get('body') or {}).get('data')
            if data:
                try:
                    yield p, base64.urlsafe_b64decode(data.encode('ascii')).decode('utf-8', 'replace')
                except Exception:
                    pass


def _remote_image_atts(msg, existing):
    if not _REMOTE_ENABLED[0]:
        return []
    if header(msg, 'List-Unsubscribe'):
        return []
    if any(a.get('type') in ('JPEG', 'PNG') for a in existing):
        return []            # Bilder sind schon eingebettet
    urls = []
    for p, html in _html_parts(msg):
        if len(html) > _REMOTE_HTML_MAX:
            continue
        for tag in _IMG_TAG_RE.findall(html):
            m = _SRC_RE.search(tag)
            if not m:
                continue
            dims = {k.lower(): int(v) for k, v in _WH_RE.findall(tag)}
            if dims and min(dims.values()) < 50:
                continue      # Zählpixel / Symbol
            url = m.group(1).replace('&amp;', '&')
            if url not in urls:
                urls.append(url)
    if not urls or len(urls) > _REMOTE_MAX_IMAGES:
        return []
    sender_raw = header(msg, 'From')
    name, addr = parseaddr(sender_raw)
    try:
        ts = int(msg.get('internalDate', '0')) / 1000.0
    except ValueError:
        ts = 0
    if not ts:
        try:
            ts = parsedate_to_datetime(header(msg, 'Date')).timestamp()
        except Exception:
            ts = 0
    out = []
    for i, url in enumerate(urls):
        try:
            data, ftype = _http_image(url)
        except Exception:
            continue
        w, h = _img_dims(data)
        fname = _remote_name(url, i, ftype)
        out.append({
            'key': f"{msg['id']}:url{i}:{fname}", 'msg_id': msg['id'], 'thread_id': msg.get('threadId'),
            'att_id': '#url:' + url, 'inline_data': None, 'filename': fname, 'type': ftype,
            'size': len(data), 'w': w, 'h': h, 'inline': True, 'pages': 1, 'remote': True,
            'sender_name': name or addr, 'sender_addr': addr,
            'subject': header(msg, 'Subject') or '(kein Betreff)', 'ts': ts,
            'to': header(msg, 'To'), 'cc': header(msg, 'Cc'), 'date': header(msg, 'Date'),
        })
    return out


_extract_attachments_34 = extract_attachments


def extract_attachments(msg):
    atts = _extract_attachments_34(msg)
    try:
        if not any(a.get('type') == 'PDF' for a in atts):
            atts += _remote_image_atts(msg, atts)
    except Exception:
        traceback.print_exc()
    return atts


_multi_download_34 = MultiBackend.download_attachment


def _multi_download_v34(self, mid, att_id, *args, **kwargs):
    if isinstance(att_id, str) and att_id.startswith('#url:'):
        return _http_image(att_id[5:])[0]
    return _multi_download_34(self, mid, att_id, *args, **kwargs)


MultiBackend.download_attachment = _multi_download_v34


# IMAP: kleine Text-E-Mails ohne Anhang ebenfalls lesen (sie können Bild-Links enthalten)
_TEXT_HTML_SIZE_RE = _HTML_BS_RE


def _imap_get_messages_34(self, ids, progress=None):
    import re
    results = {}
    uid_map = {self._uid(m): m for m in ids}
    uids = list(uid_map)
    wanted = []
    for i in range(0, len(uids), 100):
        chunk = uids[i:i + 100]
        typ, data = self._cmd(lambda c: c.uid, 'FETCH', ','.join(chunk),
                              '(UID BODYSTRUCTURE BODY.PEEK[HEADER.FIELDS (LIST-UNSUBSCRIBE)])')
        records = []
        for item in data or []:
            piece = (item[0] + b' ' + item[1]) if isinstance(item, tuple) else (item or b'')
            if re.match(rb'\d+ \(', piece) or not records:
                records.append(piece)
            else:
                records[-1] += piece
        for rec in records:
            txt = rec.decode('utf-8', 'replace')
            m = re.search(r'UID (\d+)', txt)
            if not m:
                continue
            uid = m.group(1)
            mid = uid_map.get(uid, self._mid(uid))
            low = txt.lower()
            sizes = [int(s) for s in _HTML_BS_RE.findall(low)]
            newsletter = 'list-unsubscribe:' in low
            interesting = any(k in low for k in INTERESTING_BS)
            big_html = any(s >= _HTML_BIG for s in sizes)
            small_html = (_REMOTE_ENABLED[0] and not newsletter and sizes and max(sizes) <= _REMOTE_HTML_MAX
                          and _HTML_SIZE_HAS_IMG(low))
            if interesting or big_html or small_html:
                wanted.append(uid)
            else:
                results[mid] = {'id': mid, 'payload': {'headers': []}}
    for n, uid in enumerate(wanted, 1):
        mid = uid_map.get(uid, self._mid(uid))
        try:
            results[mid] = self.get_message(mid)
        except Exception:
            traceback.print_exc()
        if progress:
            progress(n, len(wanted))
    try:
        if isinstance(self._cache, dict):
            self._cache.clear()
    except Exception:
        pass
    return results


def _HTML_SIZE_HAS_IMG(low):
    # BODYSTRUCTURE verrät nicht, ob <img> im Text steht – darum jede kleine HTML-E-Mail lesen
    return True


ImapMail.get_messages = _imap_get_messages_34


# Menüpunkt zum Abschalten
_init_34_orig = MainWindow.__init__


def _init_34(self, *args, **kwargs):
    _REMOTE_ENABLED[0] = bool(self.settings.get('remote_images', True)) if hasattr(self, 'settings') else True
    _init_34_orig(self, *args, **kwargs)
    _REMOTE_ENABLED[0] = bool(self.settings.get('remote_images', True))


MainWindow.__init__ = _init_34


# ===========================================================================
# Erweiterung 3.5 Weitere Formate, Optionen in den Einstellungen
# ===========================================================================
# ---------------------------------------------------------------------------
# PrintPilot Mail 3.5
#  * weitere gängige Formate: TIFF (auch mehrseitige Scans), GIF, BMP, WebP
#  * Listen- und Druckoptionen in den Einstellungen statt in der Suchleiste
#  * „Eingebettete Bilder/Logos ausblenden“ aufgeteilt in
#    „Logos und Symbole ausblenden“ und „Bilder aus dem E-Mail-Text ausblenden“
#  * Zähltext über der Liste entfernt
# ---------------------------------------------------------------------------

_NEW_TYPES = {
    '.tif': 'TIFF', '.tiff': 'TIFF', '.gif': 'GIF', '.bmp': 'BMP', '.webp': 'WEBP',
}
_NEW_MIMES = {
    'image/tiff': 'TIFF', 'image/tif': 'TIFF', 'image/gif': 'GIF', 'image/bmp': 'BMP',
    'image/x-ms-bmp': 'BMP', 'image/x-bmp': 'BMP', 'image/webp': 'WEBP',
}
ALLOWED_EXT.update(_NEW_TYPES)
ALLOWED_MIME.update(_NEW_MIMES)
INTERESTING_BS = tuple(INTERESTING_BS) + (
    '"image" "tiff"', '"image" "gif"', '"image" "bmp"', '"image" "x-ms-bmp"', '"image" "webp"',
    '.tif"', '.tiff"', '.gif"', '.bmp"', '.webp"')
_ALL_TYPES = ('PDF', 'JPEG', 'PNG', 'TIFF', 'GIF', 'BMP', 'WEBP')
_IMAGE_TYPES = ('JPEG', 'PNG', 'TIFF', 'GIF', 'BMP', 'WEBP')

_V35_TR = {
    'Liste und Drucken': {'en': 'List and printing', 'fr': 'Liste et impression', 'es': 'Lista e impresión',
                          'it': 'Elenco e stampa', 'pt': 'Lista e impressão', 'nl': 'Lijst en afdrukken',
                          'pl': 'Lista i drukowanie', 'ru': 'Список и печать', 'tr': 'Liste ve yazdırma'},
    'Logos und Symbole ausblenden': {'en': 'Hide logos and icons', 'fr': 'Masquer logos et icônes',
                                     'es': 'Ocultar logotipos e iconos', 'it': 'Nascondi loghi e icone',
                                     'pt': 'Ocultar logótipos e ícones', 'nl': "Logo's en pictogrammen verbergen",
                                     'pl': 'Ukryj logo i ikony', 'ru': 'Скрывать логотипы и значки',
                                     'tr': 'Logoları ve simgeleri gizle'},
    'Kleine eingebettete Bilder wie Firmenlogos, Signaturen und Symbole nicht in der Liste zeigen.': {
        'en': 'Do not list small embedded images such as company logos, signatures and icons.'},
    'Bilder aus dem E-Mail-Text ausblenden': {'en': 'Hide images from the email text',
                                              'fr': 'Masquer les images du texte', 'es': 'Ocultar imágenes del texto',
                                              'it': 'Nascondi le immagini del testo', 'pt': 'Ocultar imagens do texto',
                                              'nl': 'Afbeeldingen uit de tekst verbergen',
                                              'pl': 'Ukryj obrazy z treści', 'ru': 'Скрывать изображения из текста',
                                              'tr': 'Metindeki resimleri gizle'},
    'Fotos und Bilder, die im Text einer E-Mail stehen (nicht als Anhang), nicht als Anhang in der Liste zeigen.': {
        'en': 'Do not list photos and images placed in the text of an email (not attached).'},
    'TIFF': {}, 'GIF': {}, 'BMP': {}, 'WEBP': {},
}
try:
    for _de, _tr in _V35_TR.items():
        for _lang, _txt in _tr.items():
            sprachen.TR.setdefault(_lang, {}).setdefault(_de, _txt)
except Exception:
    pass


# ---- Seiten und Pixelgröße auch für die neuen Bildformate ----------------------

def _pil_info(data):
    try:
        from PIL import Image as _PILImage
        with _PILImage.open(io.BytesIO(data)) as im:
            n = getattr(im, 'n_frames', 1) if (im.format or '').upper() == 'TIFF' else 1
            return im.size[0], im.size[1], n
    except Exception:
        return None, None, None


import io  # noqa: E402

_mime_to_payload_35 = mime_to_payload


def mime_to_payload(part, part_id='0'):
    node = _mime_to_payload_35(part, part_id)
    try:
        mime = (node.get('mimeType') or '').lower()
        fname = (node.get('filename') or '').lower()
        if not node.get('parts') and (node.get('body') or {}).get('attachmentId') and \
                (mime in ('image/tiff', 'image/tif') or fname.endswith(('.tif', '.tiff'))):
            w, h, n = _pil_info(part.get_payload(decode=True) or b'')
            if n:
                node['pages'] = n
                node['w'], node['h'] = w, h
    except Exception:
        pass
    return node


_extract_attachments_35 = extract_attachments


def extract_attachments(msg):
    atts = _extract_attachments_35(msg)
    try:
        nodes = {p.get('partId'): p for p in walk_parts(msg.get('payload') or {})}
        for a in atts:
            n = nodes.get(a.get('att_id'))
            if n is not None and a.get('type') == 'TIFF' and n.get('pages'):
                a['pages'] = n['pages']
    except Exception:
        pass
    return atts


_pages_of_34 = _pages_of


def _pages_of(win, a):
    if a.get('type') == 'TIFF':
        if a.get('pages'):
            return int(a['pages'])
        try:
            p = win.local_path(a)
            if os.path.exists(p):
                from PIL import Image as _PILImage
                with _PILImage.open(p) as im:
                    return getattr(im, 'n_frames', 1)
        except Exception:
            pass
        return None
    if a.get('type') in _IMAGE_TYPES:
        return 1
    return _pages_of_34(win, a)


# ---- Liste: Bilder aus dem Text getrennt von Logos ausblenden -------------------

_load_cached_items_34 = MainWindow.load_cached_items


def _load_cached_items_35(self):
    if not self.settings.get('hide_text_images', False):
        return _load_cached_items_34(self)
    # wie oben, aber ohne Bilder aus dem Text
    days = self.sp_days.value()
    cutoff = time.time() - days * 86400
    items = []
    for mid, atts in self.state['messages'].items():
        real = [a for a in atts if not a.get('inline') or a['type'] == 'PDF']
        logos = [a for a in atts if a.get('inline') and a['type'] != 'PDF' and not _is_picture(a)]
        cand = real + logos if real else []
        for a in cand:
            if a['ts'] >= cutoff and a['key'] not in self.state['hidden']:
                items.append(a)
    items.sort(key=lambda a: a['ts'], reverse=True)
    self.all_items = items
    self.refresh_table()


MainWindow.load_cached_items = _load_cached_items_35


# Zähltext über der Liste weglassen
def _update_count_label(win):
    try:
        win.lbl_count.hide()
    except Exception:
        pass


# ---- Einstellungen: Listen- und Druckoptionen ----------------------------------

_settings_init_orig = SettingsDialog.__init__


def _settings_init(self, parent, settings):
    _settings_init_orig(self, parent, settings)
    self._ppm_main = parent if isinstance(parent, MainWindow) else None
    try:
        lay = self.layout()
        g = QGroupBox(_('Liste und Drucken'))
        v = QVBoxLayout(g)
        self.cb_s_printed = QCheckBox(_('Gedruckte ausblenden'))
        self.cb_s_printed.setChecked(bool(settings.get('hide_printed', False)))
        self.cb_s_logos = QCheckBox(_('Logos und Symbole ausblenden'))
        self.cb_s_logos.setToolTip(_('Kleine eingebettete Bilder wie Firmenlogos, Signaturen und Symbole nicht in der Liste zeigen.'))
        self.cb_s_logos.setChecked(bool(settings.get('hide_inline', True)))
        self.cb_s_textimgs = QCheckBox(_('Bilder aus dem E-Mail-Text ausblenden'))
        self.cb_s_textimgs.setToolTip(_('Fotos und Bilder, die im Text einer E-Mail stehen (nicht als Anhang), nicht als Anhang in der Liste zeigen.'))
        self.cb_s_textimgs.setChecked(bool(settings.get('hide_text_images', False)))
        self.cb_s_remote = QCheckBox(_('Verlinkte Bilder aus dem E-Mail-Text laden'))
        self.cb_s_remote.setToolTip(_('Bilder, die in der E-Mail nur als Link stehen (z. B. aus dem Browser kopiert), werden heruntergeladen und als Anhang übernommen. Dabei erfährt der Server des Bildes, dass die E-Mail abgerufen wurde.'))
        self.cb_s_remote.setChecked(bool(settings.get('remote_images', True)))
        self.cb_s_textimgs.toggled.connect(lambda on: self.cb_s_remote.setEnabled(not on))
        self.cb_s_remote.setEnabled(not self.cb_s_textimgs.isChecked())
        for w in (self.cb_s_printed, self.cb_s_logos, self.cb_s_textimgs, self.cb_s_remote):
            v.addWidget(w)
        idx = max(0, lay.count() - 1)          # vor die Knöpfe Speichern/Abbrechen
        lay.insertWidget(idx, g)
    except Exception:
        traceback.print_exc()


SettingsDialog.__init__ = _settings_init

_settings_ok_orig = SettingsDialog.on_ok


def _settings_ok(self):
    s = self.settings
    try:
        s['hide_printed'] = self.cb_s_printed.isChecked()
        s['hide_inline'] = self.cb_s_logos.isChecked()
        s['hide_text_images'] = self.cb_s_textimgs.isChecked()
        s['remote_images'] = self.cb_s_remote.isChecked()
        _REMOTE_ENABLED[0] = s['remote_images']
        win = self._ppm_main
        if win is not None:
            for cb, val in ((win.cb_hide_printed, s['hide_printed']), (win.cb_hide_inline, s['hide_inline'])):
                cb.blockSignals(True)
                cb.setChecked(val)
                cb.blockSignals(False)
    except Exception:
        traceback.print_exc()
    res = _settings_ok_orig(self)
    try:
        if self._ppm_main is not None:
            self._ppm_main.load_cached_items()
    except Exception:
        traceback.print_exc()
    return res


SettingsDialog.on_ok = _settings_ok


# ---- Hauptfenster: Suchleiste aufräumen, neue Dateitypen -------------------------

_init_35_orig = MainWindow.__init__


def _init_35(self, *args, **kwargs):
    _init_35_orig(self, *args, **kwargs)
    try:
        bar = self.cb_types['PNG'].parentWidget().layout()
        # Optionen wandern in die Einstellungen (die Kästchen bleiben unsichtbar als Speicher)
        for w in (self.cb_hide_printed, self.cb_hide_inline, self.cb_header):
            bar.removeWidget(w)
            w.hide()
        pos = bar.indexOf(self.cb_types['PNG']) + 1
        for t in ('TIFF', 'GIF', 'BMP', 'WEBP'):
            cb = QCheckBox(t)
            cb.setChecked(bool(self.settings.get('type_' + t, True)))
            cb.stateChanged.connect(self.refresh_table)
            self.cb_types[t] = cb
            bar.insertWidget(pos, cb)
            pos += 1
        self.lbl_count.hide()
        self.refresh_table()
    except Exception:
        traceback.print_exc()


MainWindow.__init__ = _init_35


_http_image_34 = _http_image


def _http_image(url):
    try:
        return _http_image_34(url)
    except RuntimeError as e:
        if 'JPEG/PNG' not in str(e):
            raise
    # WebP/GIF/BMP/TIFF über Pillow in PNG umwandeln
    req = _urlrequest.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) PrintPilotMail'})
    with _urlrequest.urlopen(req, timeout=12) as r:
        data = r.read(_REMOTE_MAX_BYTES + 1)
    from PIL import Image as _PILImage
    with _PILImage.open(io.BytesIO(data)) as im:
        im = im.convert('RGBA' if im.mode in ('RGBA', 'LA', 'P') else 'RGB')
        out = io.BytesIO()
        im.save(out, 'PNG')
    return out.getvalue(), 'PNG'


# ---- „Header mitdrucken“ in der Druckleiste --------------------------------------
_V35B_TR = {
    'Header mitdrucken': {'en': 'Print header', 'fr': 'Imprimer l’en-tête', 'es': 'Imprimir encabezado',
                          'it': 'Stampa intestazione', 'pt': 'Imprimir cabeçalho', 'nl': 'Header afdrukken',
                          'pl': 'Drukuj nagłówek', 'ru': 'Печатать заголовок', 'tr': 'Başlığı yazdır'},
    'Druckt über jedem markierten Anhang Absender, Empfänger, Datum, Betreff und Dateiname der E-Mail.': {
        'en': 'Prints sender, recipient, date, subject and file name of the email above each checked attachment.'},
    'Von': {'en': 'From', 'fr': 'De', 'es': 'De', 'it': 'Da', 'pt': 'De', 'nl': 'Van', 'pl': 'Od', 'ru': 'От', 'tr': 'Kimden'},
    'An': {'en': 'To', 'fr': 'À', 'es': 'Para', 'it': 'A', 'pt': 'Para', 'nl': 'Aan', 'pl': 'Do', 'ru': 'Кому', 'tr': 'Kime'},
    'Datum': {}, 'Betreff': {}, 'Datei': {},
}
try:
    for _de, _tr in _V35B_TR.items():
        for _lang, _txt in _tr.items():
            sprachen.TR.setdefault(_lang, {}).setdefault(_de, _txt)
except Exception:
    pass


def _header_lines(win, a):
    cb = getattr(win, 'cb_header_print', None)
    if cb is None or not cb.isChecked():
        return None
    sender = a.get('sender_name') or ''
    if a.get('sender_addr') and a.get('sender_addr') not in sender:
        sender = f"{sender} <{a['sender_addr']}>" if sender else a['sender_addr']
    date = a.get('date') or ''
    try:
        if a.get('ts'):
            date = datetime.fromtimestamp(a['ts']).strftime('%d.%m.%Y %H:%M')
    except Exception:
        pass
    lines = [f"{_('Von')}: {sender}"]
    if a.get('to'):
        lines.append(f"{_('An')}: {a['to']}")
    lines.append(f"{_('Datum')}: {date}")
    lines.append(f"{_('Betreff')}: {a.get('subject') or ''}")
    lines.append(f"{_('Datei')}: {a.get('filename') or ''}")
    return lines


_init_35b_orig = MainWindow.__init__


def _init_35b(self, *args, **kwargs):
    _init_35b_orig(self, *args, **kwargs)
    try:
        # alte Funktion „ganze E-Mail als Dokument“ abgeschaltet
        self.cb_header.blockSignals(True)
        self.cb_header.setChecked(False)
        self.cb_header.blockSignals(False)
        self.cb_header_print = QCheckBox(_('Header mitdrucken'))
        self.cb_header_print.setToolTip(_('Druckt über jedem markierten Anhang Absender, Empfänger, Datum, Betreff und Dateiname der E-Mail.'))
        self.cb_header_print.setChecked(bool(self.settings.get('print_header_block', False)))
        lay = self.cb_dialog.parentWidget().layout()
        lay.insertWidget(lay.indexOf(self.cb_dialog), self.cb_header_print)
        self.cb_header_print.toggled.connect(lambda _v: self.save_settings())
        self.load_cached_items()
    except Exception:
        traceback.print_exc()


MainWindow.__init__ = _init_35b

_save_settings_35 = MainWindow.save_settings


def _save_settings_35b(self, *args, **kwargs):
    cb = getattr(self, 'cb_header_print', None)
    if cb is not None:
        self.settings['print_header_block'] = cb.isChecked()
    return _save_settings_35(self, *args, **kwargs)


MainWindow.save_settings = _save_settings_35b


# ---- 3.6: signierte Lizenzschlüssel (Ed25519) ---------------------------------
_V36_TR = {
    'Der Lizenzschlüssel ist unvollständig oder hat ein altes Format. Bitte den kompletten Schlüssel aus Ihrer E-Mail einfügen.': {
        'en': 'The license key is incomplete or in an old format. Please paste the complete key from your email.',
        'fr': 'La clé de licence est incomplète ou dans un ancien format. Veuillez coller la clé complète de votre e-mail.',
        'es': 'La clave de licencia está incompleta o tiene un formato antiguo. Pegue la clave completa de su correo.',
        'it': 'La chiave di licenza è incompleta o in un vecchio formato. Incolla la chiave completa dalla tua e-mail.',
        'pt': 'A chave de licença está incompleta ou num formato antigo. Cole a chave completa do seu e-mail.',
        'nl': 'De licentiesleutel is onvolledig of heeft een oud formaat. Plak de volledige sleutel uit uw e-mail.',
        'pl': 'Klucz licencyjny jest niekompletny lub ma stary format. Wklej pełny klucz z wiadomości e-mail.',
        'ru': 'Лицензионный ключ неполный или в старом формате. Вставьте полный ключ из письма.',
        'tr': 'Lisans anahtarı eksik veya eski biçimde. Lütfen e-postanızdaki anahtarın tamamını yapıştırın.'},
    'Lizenzschlüssel hier einfügen (Strg+V)': {
        'en': 'Paste license key here (Ctrl+V)', 'fr': 'Collez la clé de licence ici (Ctrl+V)',
        'es': 'Pegue aquí la clave de licencia (Ctrl+V)', 'it': 'Incolla qui la chiave di licenza (Ctrl+V)',
        'pt': 'Cole aqui a chave de licença (Ctrl+V)', 'nl': 'Plak hier de licentiesleutel (Ctrl+V)',
        'pl': 'Wklej tutaj klucz licencyjny (Ctrl+V)', 'ru': 'Вставьте сюда лицензионный ключ (Ctrl+V)',
        'tr': 'Lisans anahtarını buraya yapıştırın (Ctrl+V)'},
}
try:
    for _de, _tr in _V36_TR.items():
        for _lang, _txt in _tr.items():
            sprachen.TR.setdefault(_lang, {}).setdefault(_de, _txt)
except Exception:
    pass

_lic_dlg_init_36 = LicenseDialog.__init__


def _lic_dlg_init_36b(self, *args, **kwargs):
    _lic_dlg_init_36(self, *args, **kwargs)
    try:
        self.ed.setPlaceholderText(_('Lizenzschlüssel hier einfügen (Strg+V)'))
        self.setMinimumWidth(max(self.minimumWidth(), 620))
    except Exception:
        pass


LicenseDialog.__init__ = _lic_dlg_init_36b


# ===========================================================================
# Erweiterung 3.7 Online-Aktivierung (Einzelplatz 1 PC, Büro bis 5 PCs)
# ===========================================================================
# ---- 3.7: Online-Aktivierung (Einzelplatz 1 PC, Büro bis 5 PCs) -----------------
#
# Beim Eingeben des Schlüssels meldet sich das Programm einmal beim Lizenzserver
# und danach etwa alle 30 Tage im Hintergrund. Übertragen werden nur der
# Schlüssel, eine anonyme Gerätekennung (SHA-256-Hash) und eine Zufallszahl.
# Der Server antwortet mit einer Ed25519-Signatur, die das Programm mit dem
# eingebauten öffentlichen Schlüssel prüft. Ohne Internet läuft das Programm
# 45 Tage weiter (Kulanz), danach ist zum Drucken eine Bestätigung nötig.
import copy as _copy37
import hashlib as _hl37
import secrets as _sec37
import uuid as _uuid37
import platform as _platform37
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey as _EdPub37

AKTIVIERUNG_URL = os.environ.get('PPM_AKTIVIERUNG_URL') or 'https://printpilot-mail.de/lizenz/aktivieren.php'
AKT_PRUEFEN_TAGE = 30      # so oft wird im Hintergrund nachgefragt
AKT_KULANZ_TAGE = 45       # so lange läuft das Programm ohne erfolgreiche Bestätigung
AKT_WIEDERHOLEN_STD = 6    # Abstand zwischen Versuchen, solange die Bestätigung aussteht
_AKT_HART = ('limit', 'gesperrt', 'ungueltig')

_V37_TR = {
    'Diese Lizenz ist bereits auf der erlaubten Anzahl an PCs aktiv ({n}). Geben Sie sie auf einem anderen PC frei (Menü „Lizenz“ → „Lizenz auf diesem PC freigeben …“) oder wenden Sie sich an den Support.': {
        'en': 'This license is already active on the permitted number of PCs ({n}). Release it on another PC (menu “License” → “Release license on this PC …”) or contact support.',
        'fr': 'Cette licence est déjà active sur le nombre de PC autorisé ({n}). Libérez-la sur un autre PC (menu « Licence » → « Libérer la licence sur ce PC … ») ou contactez le support.',
        'es': 'Esta licencia ya está activa en el número permitido de PC ({n}). Libérela en otro PC (menú «Licencia» → «Liberar la licencia en este PC …») o contacte con el soporte.',
        'it': 'Questa licenza è già attiva sul numero consentito di PC ({n}). Liberala su un altro PC (menu «Licenza» → «Libera la licenza su questo PC …») o contatta l’assistenza.',
        'pt': 'Esta licença já está ativa no número permitido de PCs ({n}). Liberte-a noutro PC (menu «Licença» → «Libertar licença neste PC …») ou contacte o suporte.',
        'nl': 'Deze licentie is al actief op het toegestane aantal pc’s ({n}). Geef haar vrij op een andere pc (menu “Licentie” → “Licentie op deze pc vrijgeven …”) of neem contact op met support.',
        'pl': 'Ta licencja jest już aktywna na dozwolonej liczbie komputerów ({n}). Zwolnij ją na innym komputerze (menu „Licencja” → „Zwolnij licencję na tym komputerze …”) lub skontaktuj się z pomocą.',
        'ru': 'Эта лицензия уже активна на допустимом числе ПК ({n}). Освободите её на другом ПК (меню «Лицензия» → «Освободить лицензию на этом ПК …») или обратитесь в поддержку.',
        'tr': 'Bu lisans izin verilen sayıda bilgisayarda zaten etkin ({n}). Başka bir bilgisayarda serbest bırakın (menü “Lisans” → “Lisansı bu bilgisayarda serbest bırak …”) veya destekle iletişime geçin.'},
    'Diese Lizenz ist gesperrt, zum Beispiel nach einer Rückerstattung. Bitte wenden Sie sich an den Support.': {
        'en': 'This license has been blocked, for example after a refund. Please contact support.',
        'fr': 'Cette licence est bloquée, par exemple après un remboursement. Veuillez contacter le support.',
        'es': 'Esta licencia está bloqueada, por ejemplo tras un reembolso. Contacte con el soporte.',
        'it': 'Questa licenza è bloccata, ad esempio dopo un rimborso. Contatta l’assistenza.',
        'pt': 'Esta licença está bloqueada, por exemplo após um reembolso. Contacte o suporte.',
        'nl': 'Deze licentie is geblokkeerd, bijvoorbeeld na een terugbetaling. Neem contact op met support.',
        'pl': 'Ta licencja jest zablokowana, np. po zwrocie płatności. Skontaktuj się z pomocą.',
        'ru': 'Эта лицензия заблокирована, например после возврата денег. Обратитесь в поддержку.',
        'tr': 'Bu lisans engellendi (ör. bir iadeden sonra). Lütfen destekle iletişime geçin.'},
    'Dieser Lizenzschlüssel ist ungültig.': {
        'en': 'This license key is invalid.', 'fr': 'Cette clé de licence n’est pas valide.',
        'es': 'Esta clave de licencia no es válida.', 'it': 'Questa chiave di licenza non è valida.',
        'pt': 'Esta chave de licença é inválida.', 'nl': 'Deze licentiesleutel is ongeldig.',
        'pl': 'Ten klucz licencyjny jest nieprawidłowy.', 'ru': 'Этот лицензионный ключ недействителен.',
        'tr': 'Bu lisans anahtarı geçersiz.'},
    'Die Lizenz konnte seit längerer Zeit nicht online bestätigt werden. Bitte stellen Sie eine Internetverbindung her und starten Sie das Programm neu.': {
        'en': 'The license could not be confirmed online for a long time. Please connect to the internet and restart the program.',
        'fr': 'La licence n’a pas pu être confirmée en ligne depuis longtemps. Connectez-vous à Internet et redémarrez le programme.',
        'es': 'La licencia no se ha podido confirmar en línea desde hace tiempo. Conéctese a Internet y reinicie el programa.',
        'it': 'Da tempo non è stato possibile confermare la licenza online. Connettiti a Internet e riavvia il programma.',
        'pt': 'Há muito tempo que não foi possível confirmar a licença online. Ligue-se à Internet e reinicie o programa.',
        'nl': 'De licentie kon al lange tijd niet online worden bevestigd. Maak verbinding met internet en start het programma opnieuw.',
        'pl': 'Od dłuższego czasu nie udało się potwierdzić licencji online. Połącz się z internetem i uruchom program ponownie.',
        'ru': 'Лицензию давно не удаётся подтвердить онлайн. Подключитесь к интернету и перезапустите программу.',
        'tr': 'Lisans uzun süredir çevrimiçi doğrulanamadı. Lütfen internete bağlanın ve programı yeniden başlatın.'},
    'Die Lizenz wird online bestätigt, sobald eine Internetverbindung besteht. Bis dahin können Sie normal weiterarbeiten.': {
        'en': 'The license will be confirmed online as soon as an internet connection is available. Until then you can keep working as usual.',
        'fr': 'La licence sera confirmée en ligne dès qu’une connexion Internet sera disponible. D’ici là, vous pouvez travailler normalement.',
        'es': 'La licencia se confirmará en línea en cuanto haya conexión a Internet. Mientras tanto puede seguir trabajando con normalidad.',
        'it': 'La licenza verrà confermata online non appena sarà disponibile una connessione Internet. Nel frattempo puoi lavorare normalmente.',
        'pt': 'A licença será confirmada online assim que houver ligação à Internet. Até lá pode continuar a trabalhar normalmente.',
        'nl': 'De licentie wordt online bevestigd zodra er een internetverbinding is. Tot die tijd kunt u gewoon verder werken.',
        'pl': 'Licencja zostanie potwierdzona online, gdy tylko będzie połączenie z internetem. Do tego czasu możesz normalnie pracować.',
        'ru': 'Лицензия будет подтверждена онлайн, как только появится подключение к интернету. До тех пор можно работать как обычно.',
        'tr': 'Lisans, internet bağlantısı olur olmaz çevrimiçi doğrulanacaktır. O zamana kadar normal şekilde çalışabilirsiniz.'},
    'Lizenz auf diesem PC freigeben …': {
        'en': 'Release license on this PC …', 'fr': 'Libérer la licence sur ce PC …',
        'es': 'Liberar la licencia en este PC …', 'it': 'Libera la licenza su questo PC …',
        'pt': 'Libertar licença neste PC …', 'nl': 'Licentie op deze pc vrijgeven …',
        'pl': 'Zwolnij licencję na tym komputerze …', 'ru': 'Освободить лицензию на этом ПК …',
        'tr': 'Lisansı bu bilgisayarda serbest bırak …'},
    'Soll die Lizenz auf diesem PC freigegeben werden?\n\nDanach können Sie sie auf einem anderen PC aktivieren. Auf diesem PC ist zum Drucken dann wieder ein Lizenzschlüssel nötig.': {
        'en': 'Release the license on this PC?\n\nYou can then activate it on another PC. This PC will need a license key again to print.',
        'fr': 'Libérer la licence sur ce PC ?\n\nVous pourrez ensuite l’activer sur un autre PC. Ce PC aura de nouveau besoin d’une clé de licence pour imprimer.',
        'es': '¿Liberar la licencia en este PC?\n\nDespués podrá activarla en otro PC. Este PC volverá a necesitar una clave de licencia para imprimir.',
        'it': 'Liberare la licenza su questo PC?\n\nPotrai poi attivarla su un altro PC. Questo PC avrà di nuovo bisogno di una chiave di licenza per stampare.',
        'pt': 'Libertar a licença neste PC?\n\nDepois pode ativá-la noutro PC. Este PC voltará a precisar de uma chave de licença para imprimir.',
        'nl': 'Licentie op deze pc vrijgeven?\n\nDaarna kunt u haar op een andere pc activeren. Deze pc heeft dan weer een licentiesleutel nodig om af te drukken.',
        'pl': 'Zwolnić licencję na tym komputerze?\n\nPotem możesz aktywować ją na innym komputerze. Ten komputer będzie znów potrzebował klucza licencyjnego do drukowania.',
        'ru': 'Освободить лицензию на этом ПК?\n\nПосле этого её можно активировать на другом ПК. Для печати на этом ПК снова понадобится лицензионный ключ.',
        'tr': 'Lisans bu bilgisayarda serbest bırakılsın mı?\n\nArdından başka bir bilgisayarda etkinleştirebilirsiniz. Bu bilgisayar yazdırmak için yeniden bir lisans anahtarına ihtiyaç duyar.'},
    'Die Lizenz wurde auf diesem PC freigegeben.': {
        'en': 'The license has been released on this PC.', 'fr': 'La licence a été libérée sur ce PC.',
        'es': 'La licencia se ha liberado en este PC.', 'it': 'La licenza è stata liberata su questo PC.',
        'pt': 'A licença foi libertada neste PC.', 'nl': 'De licentie is op deze pc vrijgegeven.',
        'pl': 'Licencja została zwolniona na tym komputerze.', 'ru': 'Лицензия на этом ПК освобождена.',
        'tr': 'Lisans bu bilgisayarda serbest bırakıldı.'},
    'Die Lizenz konnte nicht freigegeben werden: {fehler}': {
        'en': 'The license could not be released: {fehler}', 'fr': 'La licence n’a pas pu être libérée : {fehler}',
        'es': 'No se pudo liberar la licencia: {fehler}', 'it': 'Impossibile liberare la licenza: {fehler}',
        'pt': 'Não foi possível libertar a licença: {fehler}', 'nl': 'De licentie kon niet worden vrijgegeven: {fehler}',
        'pl': 'Nie udało się zwolnić licencji: {fehler}', 'ru': 'Не удалось освободить лицензию: {fehler}',
        'tr': 'Lisans serbest bırakılamadı: {fehler}'},
    'Auf diesem PC ist keine Lizenz eingetragen.': {
        'en': 'No license is registered on this PC.', 'fr': 'Aucune licence n’est enregistrée sur ce PC.',
        'es': 'No hay ninguna licencia registrada en este PC.', 'it': 'Su questo PC non è registrata alcuna licenza.',
        'pt': 'Não há nenhuma licença registada neste PC.', 'nl': 'Op deze pc is geen licentie geregistreerd.',
        'pl': 'Na tym komputerze nie zarejestrowano licencji.', 'ru': 'На этом ПК лицензия не зарегистрирована.',
        'tr': 'Bu bilgisayarda kayıtlı lisans yok.'},
    'Lizenz auf zu vielen PCs aktiv': {
        'en': 'License active on too many PCs', 'fr': 'Licence active sur trop de PC',
        'es': 'Licencia activa en demasiados PC', 'it': 'Licenza attiva su troppi PC',
        'pt': 'Licença ativa em demasiados PCs', 'nl': 'Licentie actief op te veel pc’s',
        'pl': 'Licencja aktywna na zbyt wielu komputerach', 'ru': 'Лицензия активна на слишком многих ПК',
        'tr': 'Lisans çok fazla bilgisayarda etkin'},
    'Lizenz gesperrt': {
        'en': 'License blocked', 'fr': 'Licence bloquée', 'es': 'Licencia bloqueada', 'it': 'Licenza bloccata',
        'pt': 'Licença bloqueada', 'nl': 'Licentie geblokkeerd', 'pl': 'Licencja zablokowana',
        'ru': 'Лицензия заблокирована', 'tr': 'Lisans engellendi'},
    'Lizenz ungültig': {
        'en': 'License invalid', 'fr': 'Licence non valide', 'es': 'Licencia no válida', 'it': 'Licenza non valida',
        'pt': 'Licença inválida', 'nl': 'Licentie ongeldig', 'pl': 'Licencja nieprawidłowa',
        'ru': 'Лицензия недействительна', 'tr': 'Lisans geçersiz'},
    'Lizenz nicht bestätigt': {
        'en': 'License not confirmed', 'fr': 'Licence non confirmée', 'es': 'Licencia no confirmada',
        'it': 'Licenza non confermata', 'pt': 'Licença não confirmada', 'nl': 'Licentie niet bevestigd',
        'pl': 'Licencja niepotwierdzona', 'ru': 'Лицензия не подтверждена', 'tr': 'Lisans doğrulanmadı'},
    'Aktiv auf {belegt} von {plaetze} PCs.': {
        'en': 'Active on {belegt} of {plaetze} PCs.', 'fr': 'Active sur {belegt} PC sur {plaetze}.',
        'es': 'Activa en {belegt} de {plaetze} PC.', 'it': 'Attiva su {belegt} di {plaetze} PC.',
        'pt': 'Ativa em {belegt} de {plaetze} PCs.', 'nl': 'Actief op {belegt} van {plaetze} pc’s.',
        'pl': 'Aktywna na {belegt} z {plaetze} komputerów.', 'ru': 'Активна на {belegt} из {plaetze} ПК.',
        'tr': '{plaetze} bilgisayarın {belegt} tanesinde etkin.'},
    'Die Antwort des Lizenzservers ist ungültig.': {
        'en': 'The license server’s response is invalid.', 'fr': 'La réponse du serveur de licences n’est pas valide.',
        'es': 'La respuesta del servidor de licencias no es válida.', 'it': 'La risposta del server delle licenze non è valida.',
        'pt': 'A resposta do servidor de licenças é inválida.', 'nl': 'Het antwoord van de licentieserver is ongeldig.',
        'pl': 'Odpowiedź serwera licencji jest nieprawidłowa.', 'ru': 'Ответ сервера лицензий недействителен.',
        'tr': 'Lisans sunucusunun yanıtı geçersiz.'},
    'Die Lizenz wird beim Aktivieren einmal online bestätigt und gilt für die gekaufte Anzahl an PCs.': {
        'en': 'The license is confirmed online once when you activate it and is valid for the number of PCs purchased.',
        'fr': 'La licence est confirmée une fois en ligne lors de l’activation et vaut pour le nombre de PC acheté.',
        'es': 'La licencia se confirma una vez en línea al activarla y es válida para el número de PC adquirido.',
        'it': 'La licenza viene confermata online una volta all’attivazione e vale per il numero di PC acquistato.',
        'pt': 'A licença é confirmada online uma vez ao ativá-la e é válida para o número de PCs comprado.',
        'nl': 'De licentie wordt bij het activeren eenmalig online bevestigd en geldt voor het gekochte aantal pc’s.',
        'pl': 'Licencja jest jednorazowo potwierdzana online przy aktywacji i obowiązuje dla zakupionej liczby komputerów.',
        'ru': 'Лицензия один раз подтверждается онлайн при активации и действует для купленного числа ПК.',
        'tr': 'Lisans etkinleştirilirken bir kez çevrimiçi doğrulanır ve satın alınan bilgisayar sayısı için geçerlidir.'},
}
try:
    for _de, _tr in _V37_TR.items():
        for _lang, _txt in _tr.items():
            sprachen.TR.setdefault(_lang, {}).setdefault(_de, _txt)
except Exception:
    pass


def geraete_kennung():
    """Anonyme, stabile Kennung dieses PCs (Hash, lässt keinen Rückschluss auf den Rechner zu)."""
    roh = ''
    if os.name == 'nt':
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\Microsoft\Cryptography', 0,
                                winreg.KEY_READ | getattr(winreg, 'KEY_WOW64_64KEY', 0)) as k:
                roh = str(winreg.QueryValueEx(k, 'MachineGuid')[0])
        except Exception:
            roh = ''
    if not roh:
        roh = f'{_uuid37.getnode():012x}|{_platform37.node()}'
    return _hl37.sha256(('PrintPilotMail-Geraet|' + roh).encode('utf-8')).hexdigest()[:32]


class AktivierungsFehler(Exception):
    """Server nicht erreichbar oder Antwort unbrauchbar (keine Aussage über die Lizenz)."""


def aktivierung_anfrage(key, aktion='aktivieren', timeout=12):
    geraet = geraete_kennung()
    nonce = _sec37.token_hex(16)
    body = json.dumps({'key': lizenz.normalisieren(key), 'geraet': geraet, 'nonce': nonce,
                       'aktion': aktion, 'version': APP_VERSION}).encode('utf-8')
    req = _urlrequest.Request(AKTIVIERUNG_URL, data=body, method='POST',
                              headers={'Content-Type': 'application/json',
                                       'User-Agent': f'PrintPilotMail/{APP_VERSION}'})
    try:
        with _urlrequest.urlopen(req, timeout=timeout) as r:
            data = json.loads(r.read(65536).decode('utf-8'))
    except Exception as e:  # Netzwerk, HTTP-Fehler, kaputtes JSON
        raise AktivierungsFehler(str(e) or e.__class__.__name__)
    status = str(data.get('status') or '')
    if status in ('', 'fehler'):
        raise AktivierungsFehler(str(data.get('meldung') or 'Serverfehler'))
    try:
        serial = int(data.get('serial') or 0)
        msg = f'PrintPilotMail-Aktivierung|{serial}|{geraet}|{nonce}|{status}'.encode('utf-8')
        _EdPub37.from_public_bytes(lizenz.PUBLIC_KEY).verify(base64.b64decode(data.get('sig') or ''), msg)
    except Exception:
        raise AktivierungsFehler(_('Die Antwort des Lizenzservers ist ungültig.'))
    data['geraet'] = geraet
    return data


def _akt_meldung(status, plaetze=None):
    if status == 'limit':
        return _('Diese Lizenz ist bereits auf der erlaubten Anzahl an PCs aktiv ({n}). Geben Sie sie auf einem '
                 'anderen PC frei (Menü „Lizenz“ → „Lizenz auf diesem PC freigeben …“) oder wenden Sie sich an '
                 'den Support.').format(n=plaetze or '?')
    if status == 'gesperrt':
        return _('Diese Lizenz ist gesperrt, zum Beispiel nach einer Rückerstattung. Bitte wenden Sie sich an den Support.')
    if status == 'ungueltig':
        return _('Dieser Lizenzschlüssel ist ungültig.')
    return _('Die Lizenz konnte seit längerer Zeit nicht online bestätigt werden. Bitte stellen Sie eine '
             'Internetverbindung her und starten Sie das Programm neu.')


# ---- LicenseState erweitern ---------------------------------------------------
def _lic_akt(self):
    """Aktivierungsdaten für den aktuellen Schlüssel und diesen PC (neu angelegt, wenn sie nicht passen)."""
    key = self.data.get('key')
    geraet = getattr(self, '_geraet37', None) or geraete_kennung()
    self._geraet37 = geraet
    a = self.data.get('aktivierung')
    if not isinstance(a, dict) or a.get('key') != key or a.get('geraet') != geraet:
        a = {'key': key, 'geraet': geraet, 'seit': int(time.time())}
        self.data['aktivierung'] = a
        save_json(LICENSE_FILE(), self.data)
    return a


def _lic_akt_zustand(self):
    """'keine' | 'ok' | 'ausstehend' | 'limit' | 'gesperrt' | 'ungueltig' | 'unbestaetigt'"""
    if not self.serial:
        return 'keine'
    a = self._akt()
    if a.get('status') in _AKT_HART:
        return a['status']
    ref = int(a.get('zuletzt_ok') or a.get('seit') or 0)
    if time.time() - ref < AKT_KULANZ_TAGE * 86400:
        return 'ok' if a.get('zuletzt_ok') else 'ausstehend'
    return 'unbestaetigt'


def _lic_akt_ergebnis(self, data):
    """Serverantwort übernehmen (nur für den aktuellen Schlüssel)."""
    a = self._akt()
    st = data.get('status')
    if st == 'ok':
        a.update(status='ok', zuletzt_ok=int(time.time()))
    elif st in _AKT_HART:
        a['status'] = st
    if data.get('plaetze'):
        a['plaetze'], a['belegt'] = int(data.get('plaetze') or 0), int(data.get('belegt') or 0)
    a['letzter_versuch'] = int(time.time())
    save_json(LICENSE_FILE(), self.data)


def _lic_akt_noetig(self):
    """Soll jetzt im Hintergrund nachgefragt werden?"""
    if not self.serial or self.expired:
        return False
    a = self._akt()
    if a.get('status') == 'ungueltig':
        return False
    jetzt = time.time()
    if jetzt - int(a.get('letzter_versuch') or 0) < AKT_WIEDERHOLEN_STD * 3600:
        return False
    if a.get('status') in ('limit', 'gesperrt'):   # vielleicht inzwischen freigegeben/entsperrt
        return True
    return not a.get('zuletzt_ok') or jetzt - int(a['zuletzt_ok']) > AKT_PRUEFEN_TAGE * 86400


LicenseState._akt = _lic_akt
LicenseState.akt_zustand = _lic_akt_zustand
LicenseState.akt_ergebnis = _lic_akt_ergebnis
LicenseState.akt_noetig = _lic_akt_noetig

_lic_licensed_37 = LicenseState.licensed.fget
_lic_may_print_37 = LicenseState.may_print.fget
_lic_label_37 = LicenseState.label
_lic_activate_37 = LicenseState.activate


def _lic_licensed(self):
    return _lic_licensed_37(self) and self.akt_zustand() in ('ok', 'ausstehend')


def _lic_may_print(self):
    if self.serial and not self.expired and self.akt_zustand() not in ('ok', 'ausstehend'):
        return self.trial_left > 0
    return _lic_may_print_37(self)


def _lic_label(self):
    if self.serial and not self.expired:
        z = self.akt_zustand()
        if z in _AKT_HART or z == 'unbestaetigt':
            return {'limit': _('Lizenz auf zu vielen PCs aktiv'), 'gesperrt': _('Lizenz gesperrt'),
                    'ungueltig': _('Lizenz ungültig')}.get(z, _('Lizenz nicht bestätigt'))
    return _lic_label_37(self)


def _lic_activate(self, key, name=''):
    """Wie bisher prüfen und speichern, dann online bestätigen.
    Bei Limit/Sperre wird der vorherige Zustand wiederhergestellt."""
    vorher = _copy37.deepcopy(self.data), self.serial, self.expires
    serial = _lic_activate_37(self, key, name)
    self.akt_hinweis = ''
    try:
        data = aktivierung_anfrage(self.data['key'])
    except AktivierungsFehler:
        self.akt_hinweis = _('Die Lizenz wird online bestätigt, sobald eine Internetverbindung besteht. '
                             'Bis dahin können Sie normal weiterarbeiten.')
        self._akt()
        return serial
    if data.get('status') != 'ok':
        self.data, self.serial, self.expires = vorher
        save_json(LICENSE_FILE(), self.data)
        raise lizenz.LizenzFehler(_akt_meldung(data.get('status'), data.get('plaetze')))
    self.akt_ergebnis(data)
    return serial


LicenseState.licensed = property(_lic_licensed)
LicenseState.may_print = property(_lic_may_print)
LicenseState.label = _lic_label
LicenseState.activate = _lic_activate


# ---- Lizenzdialog: Hinweis auf Aktivierung, Anzahl PCs, Ergebnis -------------------
_lic_dlg_init_37 = LicenseDialog.__init__


def _lic_dlg_init_37b(self, parent, lic, *args, **kwargs):
    _lic_dlg_init_37(self, parent, lic, *args, **kwargs)
    try:
        teile = [_('Die Lizenz wird beim Aktivieren einmal online bestätigt und gilt für die gekaufte Anzahl an PCs.')]
        z = lic.akt_zustand()
        a = lic.data.get('aktivierung') or {}
        if z == 'ok' and a.get('plaetze'):
            teile.append(_('Aktiv auf {belegt} von {plaetze} PCs.').format(belegt=a.get('belegt', 1), plaetze=a['plaetze']))
        elif z == 'ausstehend':
            teile.append(_('Die Lizenz wird online bestätigt, sobald eine Internetverbindung besteht. '
                           'Bis dahin können Sie normal weiterarbeiten.'))
        elif z in _AKT_HART or z == 'unbestaetigt':
            teile.append(_akt_meldung(z, a.get('plaetze')))
        import html as _h37
        info = self.layout().itemAt(0).widget()
        farbe = ' style="color:#c62828;"' if (z in _AKT_HART or z == 'unbestaetigt') else ''
        block = f'<span{farbe}>' + '<br>'.join(_h37.escape(t) for t in teile) + '</span><br><br>'
        txt = info.text()
        marke = _("Lizenzschlüssel hier einfügen:")
        i = txt.rfind(marke)
        info.setText(txt[:i] + block + txt[i:] if i >= 0 else txt + '<br><br>' + block)
    except Exception:
        traceback.print_exc()


def _lic_dlg_on_ok_37(self):
    QApplication.setOverrideCursor(Qt.WaitCursor)
    try:
        self.lic.activate(self.ed.text(), self.ed_name.text())
    except lizenz.LizenzFehler as e:
        QApplication.restoreOverrideCursor()
        QMessageBox.warning(self, APP_NAME, _(str(e)))
        return
    QApplication.restoreOverrideCursor()
    text = _("Vielen Dank! {app} ist jetzt lizenziert.").format(app=APP_NAME) + "\n\n" + self.lic.label()
    if getattr(self.lic, 'akt_hinweis', ''):
        text += "\n\n" + self.lic.akt_hinweis
    QMessageBox.information(self, APP_NAME, text)
    self.accept()


LicenseDialog.__init__ = _lic_dlg_init_37b
LicenseDialog.on_ok = _lic_dlg_on_ok_37


# ---- Hauptfenster: Prüfung im Hintergrund, Menüpunkt „freigeben“ -----------------
_build_menus_37 = MainWindow.build_menus


def _build_menus_37b(self, *args, **kwargs):
    _build_menus_37(self, *args, **kwargs)
    try:
        for act in self.menuBar().actions():
            m = act.menu()
            if m is not None and act.text() == _("&Lizenz"):
                m.addSeparator()
                a = m.addAction(_('Lizenz auf diesem PC freigeben …'))
                a.triggered.connect(self.on_license_release)
                break
    except Exception:
        traceback.print_exc()


def _on_license_release(self):
    lic = self.lic
    if not lic.serial:
        QMessageBox.information(self, APP_NAME, _('Auf diesem PC ist keine Lizenz eingetragen.'))
        return
    if QMessageBox.question(self, APP_NAME, _('Soll die Lizenz auf diesem PC freigegeben werden?\n\nDanach können '
                                              'Sie sie auf einem anderen PC aktivieren. Auf diesem PC ist zum Drucken '
                                              'dann wieder ein Lizenzschlüssel nötig.')) != QMessageBox.Yes:
        return
    QApplication.setOverrideCursor(Qt.WaitCursor)
    try:
        data = aktivierung_anfrage(lic.data.get('key'), aktion='freigeben')
        fehler = None if data.get('status') in ('freigegeben', 'ungueltig') else data.get('status')
    except AktivierungsFehler as e:
        fehler = str(e)
    QApplication.restoreOverrideCursor()
    if fehler:
        QMessageBox.warning(self, APP_NAME, _('Die Lizenz konnte nicht freigegeben werden: {fehler}').format(fehler=fehler))
        return
    for k in ('key', 'aktivierung'):
        lic.data.pop(k, None)
    save_json(LICENSE_FILE(), lic.data)
    lic.serial, lic.expires = None, None
    self.update_license_label()
    QMessageBox.information(self, APP_NAME, _('Die Lizenz wurde auf diesem PC freigegeben.'))


def _akt_pruefen(self):
    lic = self.lic
    if getattr(self, '_akt_laeuft', False) or not lic.akt_noetig():
        return
    self._akt_laeuft = True
    key = lic.data.get('key')
    vorher = lic.akt_zustand()

    def job(progress=None):
        try:
            return ('ok', aktivierung_anfrage(key))
        except AktivierungsFehler as e:
            return ('fehler', str(e))

    def fertig(res):
        self._akt_laeuft = False
        if lic.data.get('key') != key:      # inzwischen anderer Schlüssel eingegeben
            return
        art, wert = res
        if art == 'ok':
            lic.akt_ergebnis(wert)
        else:
            lic._akt()['letzter_versuch'] = int(time.time())
            save_json(LICENSE_FILE(), lic.data)
        jetzt = lic.akt_zustand()
        self.update_license_label()
        if jetzt != vorher and (jetzt in _AKT_HART or jetzt == 'unbestaetigt'):
            a = lic.data.get('aktivierung') or {}
            QMessageBox.warning(self, APP_NAME, _akt_meldung(jetzt, a.get('plaetze')))

    def fehler(msg):
        self._akt_laeuft = False

    w = Worker(job)
    w.signals.done.connect(fertig)
    w.signals.error.connect(fehler)
    self._akt_worker = w
    self.pool.start(w)


MainWindow.build_menus = _build_menus_37b
MainWindow.on_license_release = _on_license_release
MainWindow.akt_pruefen = _akt_pruefen

_init_37 = MainWindow.__init__


def _init_37b(self, *args, **kwargs):
    _init_37(self, *args, **kwargs)
    try:
        QTimer.singleShot(5000, self.akt_pruefen)
        self._akt_timer = QTimer(self)
        self._akt_timer.timeout.connect(self.akt_pruefen)
        self._akt_timer.start(60 * 60 * 1000)        # stündlich schauen, ob eine Prüfung fällig ist
    except Exception:
        traceback.print_exc()


MainWindow.__init__ = _init_37b


# ===========================================================================
# PrintPilot Mail 3.8 – E-Rechnungen (XRechnung, UBL und CII/ZUGFeRD-XML)
#  * XML-Anhänge, die eine E-Rechnung sind, erscheinen als Typ „XRechnung“
#  * Drucken und Öffnen zeigen eine lesbare Rechnung (A4) statt XML-Code,
#    eingebettete PDF-Anlagen werden direkt dahinter gedruckt
#  * Speichern legt weiterhin die originale XML-Datei ab (rechtlich maßgeblich)
# ---------------------------------------------------------------------------
import e_rechnung as _er  # noqa: E402

XR = 'XRechnung'
ALLOWED_EXT['.xml'] = XR
ALLOWED_MIME.update({'application/xml': XR, 'text/xml': XR})
INTERESTING_BS = tuple(INTERESTING_BS) + ('"application" "xml"', '"text" "xml"', '.xml"')
_ALL_TYPES = tuple(_ALL_TYPES) + (XR,)

_V38_TR = {
    'E-Rechnung': {'en': 'E-invoice', 'fr': 'Facture électronique', 'es': 'Factura electrónica',
                   'it': 'Fattura elettronica', 'pt': 'Fatura eletrónica', 'nl': 'E-factuur',
                   'pl': 'E-faktura', 'ru': 'Электронный счёт', 'tr': 'E-fatura'},
    'E-Rechnungen (XRechnung, ZUGFeRD-XML) anzeigen': {
        'en': 'Show e-invoices (XRechnung, ZUGFeRD XML)', 'fr': 'Afficher les factures électroniques (XRechnung, XML ZUGFeRD)',
        'es': 'Mostrar facturas electrónicas (XRechnung, XML ZUGFeRD)', 'it': 'Mostra fatture elettroniche (XRechnung, XML ZUGFeRD)',
        'pt': 'Mostrar faturas eletrónicas (XRechnung, XML ZUGFeRD)', 'nl': 'E-facturen tonen (XRechnung, ZUGFeRD-XML)',
        'pl': 'Pokaż e-faktury (XRechnung, ZUGFeRD XML)', 'ru': 'Показывать электронные счета (XRechnung, ZUGFeRD XML)',
        'tr': 'E-faturaları göster (XRechnung, ZUGFeRD XML)'},
    '{datei} ist keine lesbare E-Rechnung: {fehler}': {
        'en': '{datei} is not a readable e-invoice: {fehler}', 'fr': "{datei} n'est pas une facture électronique lisible : {fehler}",
        'es': '{datei} no es una factura electrónica legible: {fehler}', 'it': '{datei} non è una fattura elettronica leggibile: {fehler}',
        'pt': '{datei} não é uma fatura eletrónica legível: {fehler}', 'nl': '{datei} is geen leesbare e-factuur: {fehler}',
        'pl': '{datei} nie jest czytelną e-fakturą: {fehler}', 'ru': '{datei} не является читаемым электронным счётом: {fehler}',
        'tr': '{datei} okunabilir bir e-fatura değil: {fehler}'},
}
try:
    for _de, _tr in _V38_TR.items():
        for _lang, _txt in _tr.items():
            sprachen.TR.setdefault(_lang, {}).setdefault(_de, _txt)
except Exception:
    pass


def _xr_pdf(path):
    """Lesbare PDF zu einer gespeicherten E-Rechnung (wird bei Bedarf neu erzeugt)."""
    pdf = _lesbar_path(path)
    try:
        if os.path.exists(pdf) and os.path.getmtime(pdf) >= os.path.getmtime(path) and _pdf_ok(pdf):
            return pdf
    except OSError:
        pass
    with open(path, 'rb') as f:
        data = f.read()
    try:
        _er.als_pdf(data, pdf, quelle=os.path.basename(path).split('_', 1)[-1])
    except _er.KeineERechnung as e:
        raise RuntimeError(_('{datei} ist keine lesbare E-Rechnung: {fehler}')
                           .format(datei=os.path.basename(path).split('_', 1)[-1], fehler=e))
    return pdf


# ---- Beim Abrufen: nur XML-Dateien zeigen, die wirklich E-Rechnungen sind ------

_mime_to_payload_37 = mime_to_payload


def mime_to_payload(part, part_id='0'):
    node = _mime_to_payload_37(part, part_id)
    try:
        if not node.get('parts') and (node.get('body') or {}).get('attachmentId'):
            mime = (node.get('mimeType') or '').lower()
            fname = (node.get('filename') or '').lower()
            if mime in ('application/xml', 'text/xml') or fname.endswith('.xml'):
                node['xr'] = _er.ist_e_rechnung(part.get_payload(decode=True) or b'')
    except Exception:
        pass
    return node


_extract_attachments_37 = extract_attachments


def extract_attachments(msg):
    atts = _extract_attachments_37(msg)
    try:
        nodes = {p.get('partId'): p for p in walk_parts(msg.get('payload') or {})}
        out = []
        for a in atts:
            if a.get('type') == XR:
                n = nodes.get(a.get('att_id'))
                if n is not None and n.get('xr') is False:
                    continue
                a['inline'] = False
            out.append(a)
        return out
    except Exception:
        return atts


# ---- Zwischenspeicher, Seitenzahl, Drucken, Öffnen ------------------------------

_cache_ok_37 = _cache_ok


def _cache_ok(path, ftype):
    if ftype == XR:
        try:
            if not os.path.exists(path) or os.path.getsize(path) == 0:
                return False
            with open(path, 'rb') as f:
                return _er.ist_e_rechnung(f.read())
        except Exception:
            return False
    return _cache_ok_37(path, ftype)


_pages_of_37 = _pages_of


def _pages_of(win, a):
    if a.get('type') == XR:
        try:
            p = _lesbar_path(win.local_path(a))
            if os.path.exists(p):
                import pypdfium2 as pdfium
                pdf = pdfium.PdfDocument(p)
                try:
                    return len(pdf)
                finally:
                    pdf.close()
        except Exception:
            pass
        return None
    return _pages_of_37(win, a)


_print_files_37 = print_files


def print_files(printer, files, auto_rotate=True, grayscale=False, header=None):
    files = [(_xr_pdf(p), 'PDF') if t == XR else (p, t) for p, t in files]
    return _print_files_37(printer, files, auto_rotate=auto_rotate, grayscale=grayscale, header=header)


def _on_open_38(self, *_a):
    items = self.target_items(prefer_checked=False)[:5]
    if not items:
        return

    def done(paths):
        for p, t in paths:
            if t == XR:
                try:
                    p = _xr_pdf(p)
                except Exception as e:
                    QMessageBox.warning(self, APP_NAME, str(e))
                    continue
            QDesktopServices.openUrl(QUrl.fromLocalFile(p))

    self.run_bg(lambda progress: self.fetch_files(items, progress), done)


MainWindow.on_open = _on_open_38


# ---- Filter-Kästchen „E-Rechnung“ ------------------------------------------------

_init_38_orig = MainWindow.__init__


def _init_38(self, *args, **kwargs):
    _init_38_orig(self, *args, **kwargs)
    try:
        if XR not in self.cb_types:
            last = self.cb_types.get('WEBP') or self.cb_types.get('PNG')
            bar = last.parentWidget().layout()
            cb = QCheckBox(_('E-Rechnung'))
            cb.setToolTip(_('E-Rechnungen (XRechnung, ZUGFeRD-XML) anzeigen'))
            cb.setChecked(bool(self.settings.get('type_' + XR, True)))
            cb.stateChanged.connect(self.refresh_table)
            self.cb_types[XR] = cb
            bar.insertWidget(bar.indexOf(last) + 1, cb)
        self.refresh_table()
    except Exception:
        traceback.print_exc()


MainWindow.__init__ = _init_38


# ---- Selbsttest: E-Rechnung lesbar drucken ----------------------------------------

_XR_TEST = """<?xml version="1.0" encoding="UTF-8"?>
<ubl:Invoice xmlns:ubl="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2"
 xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"
 xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">
<cbc:CustomizationID>urn:cen.eu:en16931:2017#compliant#urn:xeinkauf.de:kosit:xrechnung_3.0</cbc:CustomizationID>
<cbc:ID>TEST-1</cbc:ID><cbc:IssueDate>2026-01-15</cbc:IssueDate><cbc:InvoiceTypeCode>380</cbc:InvoiceTypeCode>
<cbc:DocumentCurrencyCode>EUR</cbc:DocumentCurrencyCode><cbc:BuyerReference>04011000-12345-03</cbc:BuyerReference>
<cac:AccountingSupplierParty><cac:Party><cac:PostalAddress><cbc:StreetName>Teststr. 1</cbc:StreetName>
<cbc:CityName>Berlin</cbc:CityName><cbc:PostalZone>10115</cbc:PostalZone><cac:Country><cbc:IdentificationCode>DE</cbc:IdentificationCode></cac:Country></cac:PostalAddress>
<cac:PartyLegalEntity><cbc:RegistrationName>Muster GmbH äöü</cbc:RegistrationName></cac:PartyLegalEntity></cac:Party></cac:AccountingSupplierParty>
<cac:AccountingCustomerParty><cac:Party><cac:PostalAddress><cbc:CityName>Hamburg</cbc:CityName><cbc:PostalZone>20095</cbc:PostalZone>
<cac:Country><cbc:IdentificationCode>DE</cbc:IdentificationCode></cac:Country></cac:PostalAddress>
<cac:PartyLegalEntity><cbc:RegistrationName>Kunde KG</cbc:RegistrationName></cac:PartyLegalEntity></cac:Party></cac:AccountingCustomerParty>
<cac:PaymentMeans><cbc:PaymentMeansCode>58</cbc:PaymentMeansCode><cac:PayeeFinancialAccount><cbc:ID>DE02120300000000202051</cbc:ID></cac:PayeeFinancialAccount></cac:PaymentMeans>
<cac:TaxTotal><cbc:TaxAmount currencyID="EUR">19.00</cbc:TaxAmount><cac:TaxSubtotal><cbc:TaxableAmount currencyID="EUR">100.00</cbc:TaxableAmount>
<cbc:TaxAmount currencyID="EUR">19.00</cbc:TaxAmount><cac:TaxCategory><cbc:ID>S</cbc:ID><cbc:Percent>19</cbc:Percent><cac:TaxScheme><cbc:ID>VAT</cbc:ID></cac:TaxScheme></cac:TaxCategory></cac:TaxSubtotal></cac:TaxTotal>
<cac:LegalMonetaryTotal><cbc:LineExtensionAmount currencyID="EUR">100.00</cbc:LineExtensionAmount><cbc:TaxExclusiveAmount currencyID="EUR">100.00</cbc:TaxExclusiveAmount>
<cbc:TaxInclusiveAmount currencyID="EUR">119.00</cbc:TaxInclusiveAmount><cbc:PayableAmount currencyID="EUR">119.00</cbc:PayableAmount></cac:LegalMonetaryTotal>
<cac:InvoiceLine><cbc:ID>1</cbc:ID><cbc:InvoicedQuantity unitCode="HUR">2</cbc:InvoicedQuantity><cbc:LineExtensionAmount currencyID="EUR">100.00</cbc:LineExtensionAmount>
<cac:Item><cbc:Name>Beratung</cbc:Name><cac:ClassifiedTaxCategory><cbc:ID>S</cbc:ID><cbc:Percent>19</cbc:Percent><cac:TaxScheme><cbc:ID>VAT</cbc:ID></cac:TaxScheme></cac:ClassifiedTaxCategory></cac:Item>
<cac:Price><cbc:PriceAmount currencyID="EUR">50.00</cbc:PriceAmount></cac:Price></cac:InvoiceLine>
</ubl:Invoice>"""

_selftest_37 = selftest


def selftest(out_dir):
    _selftest_37(out_dir)
    zeile = ''
    try:
        import pypdfium2 as pdfium
        xp = os.path.join(out_dir, '1_rechnung.xml')
        with open(xp, 'w', encoding='utf-8') as f:
            f.write(_XR_TEST)
        pr = QPrinter(QPrinter.HighResolution)
        pr.setOutputFormat(QPrinter.PdfFormat)
        pr.setOutputFileName(os.path.join(out_dir, 'xrechnung.pdf'))
        print_files(pr, [(xp, XR)], grayscale=True, header=['Test'])
        n = len(pdfium.PdfDocument(os.path.join(out_dir, 'xrechnung.pdf')))
        zeile = 'xrechnung ok, seiten=%d' % n
    except Exception:
        zeile = 'xrechnung FEHLER\n' + traceback.format_exc()
    with open(os.path.join(out_dir, 'selbsttest.txt'), 'a', encoding='utf-8') as f:
        f.write('\n' + zeile)


# ===========================================================================
# PrintPilot Mail 3.9
#  * Farbdruck: Farbe/Schwarzweiß wird zuverlässig an den Druckertreiber
#    übergeben (direkter Windows-Druck, Treiber übernimmt die Einstellung)
#  * Zwischenspeicher „anhaenge“: lesbare Ordnernamen (Datum Absender – Betreff)
#    und Originaldateinamen; Ordner werden erst angelegt, wenn eine Datei
#    gespeichert wird; leere Ordner werden aufgeräumt
#  * Dateiablage: Anhänge geordnet (Jahr/Absender …) in einen Ablageordner
#    speichern, auf Wunsch automatisch nach dem Drucken
# ===========================================================================
import re as _re39
import tempfile as _tempfile39
import threading as _threading39
from PySide6.QtCore import QRect as _QRect39, QStandardPaths as _QStdPaths39

_V39_TR = {
    'In Ablage speichern': {
        'en': 'Save to archive', 'fr': 'Classer dans les archives', 'es': 'Guardar en el archivo',
        'it': "Salva nell'archivio", 'pt': 'Guardar no arquivo', 'nl': 'Opslaan in archief',
        'pl': 'Zapisz w archiwum', 'ru': 'Сохранить в архив', 'tr': 'Arşive kaydet'},
    'Speichert die angehakten Anhänge geordnet in Ihrem Ablageordner (Einstellungen → Dateiablage).': {
        'en': 'Saves the ticked attachments, sorted, to your archive folder (Settings → File archive).',
        'fr': 'Enregistre les pièces jointes cochées, classées, dans votre dossier d\'archives (Paramètres → Archivage).',
        'es': 'Guarda los adjuntos marcados, ordenados, en su carpeta de archivo (Configuración → Archivo de documentos).',
        'it': 'Salva gli allegati selezionati, ordinati, nella cartella di archivio (Impostazioni → Archivio file).',
        'pt': 'Guarda os anexos marcados, organizados, na sua pasta de arquivo (Definições → Arquivo de ficheiros).',
        'nl': 'Slaat de aangevinkte bijlagen geordend op in uw archiefmap (Instellingen → Bestandsarchief).',
        'pl': 'Zapisuje zaznaczone załączniki, uporządkowane, w folderze archiwum (Ustawienia → Archiwum plików).',
        'ru': 'Сохраняет отмеченные вложения по папкам в архив (Настройки → Архив файлов).',
        'tr': 'İşaretli ekleri düzenli şekilde arşiv klasörünüze kaydeder (Ayarlar → Dosya arşivi).'},
    'Ablageordner öffnen': {
        'en': 'Open archive folder', 'fr': 'Ouvrir le dossier d\'archives', 'es': 'Abrir carpeta de archivo',
        'it': 'Apri cartella di archivio', 'pt': 'Abrir pasta de arquivo', 'nl': 'Archiefmap openen',
        'pl': 'Otwórz folder archiwum', 'ru': 'Открыть папку архива', 'tr': 'Arşiv klasörünü aç'},
    'Dateiablage': {
        'en': 'File archive', 'fr': 'Archivage', 'es': 'Archivo de documentos', 'it': 'Archivio file',
        'pt': 'Arquivo de ficheiros', 'nl': 'Bestandsarchief', 'pl': 'Archiwum plików', 'ru': 'Архив файлов',
        'tr': 'Dosya arşivi'},
    'Ablageordner:': {
        'en': 'Archive folder:', 'fr': 'Dossier d\'archives :', 'es': 'Carpeta de archivo:', 'it': 'Cartella di archivio:',
        'pt': 'Pasta de arquivo:', 'nl': 'Archiefmap:', 'pl': 'Folder archiwum:', 'ru': 'Папка архива:',
        'tr': 'Arşiv klasörü:'},
    'Ordner wählen …': {
        'en': 'Choose folder …', 'fr': 'Choisir un dossier …', 'es': 'Elegir carpeta …', 'it': 'Scegli cartella …',
        'pt': 'Escolher pasta …', 'nl': 'Map kiezen …', 'pl': 'Wybierz folder …', 'ru': 'Выбрать папку …',
        'tr': 'Klasör seç …'},
    'Ordnerstruktur:': {
        'en': 'Folder structure:', 'fr': 'Structure des dossiers :', 'es': 'Estructura de carpetas:',
        'it': 'Struttura cartelle:', 'pt': 'Estrutura de pastas:', 'nl': 'Mapstructuur:', 'pl': 'Struktura folderów:',
        'ru': 'Структура папок:', 'tr': 'Klasör yapısı:'},
    'Jahr / Absender': {
        'en': 'Year / sender', 'fr': 'Année / expéditeur', 'es': 'Año / remitente', 'it': 'Anno / mittente',
        'pt': 'Ano / remetente', 'nl': 'Jaar / afzender', 'pl': 'Rok / nadawca', 'ru': 'Год / отправитель',
        'tr': 'Yıl / gönderen'},
    'Absender': {
        'en': 'Sender', 'fr': 'Expéditeur', 'es': 'Remitente', 'it': 'Mittente', 'pt': 'Remetente', 'nl': 'Afzender',
        'pl': 'Nadawca', 'ru': 'Отправитель', 'tr': 'Gönderen'},
    'Jahr / Monat': {
        'en': 'Year / month', 'fr': 'Année / mois', 'es': 'Año / mes', 'it': 'Anno / mese', 'pt': 'Ano / mês',
        'nl': 'Jaar / maand', 'pl': 'Rok / miesiąc', 'ru': 'Год / месяц', 'tr': 'Yıl / ay'},
    'Alles in einem Ordner': {
        'en': 'Everything in one folder', 'fr': 'Tout dans un seul dossier', 'es': 'Todo en una carpeta',
        'it': 'Tutto in una cartella', 'pt': 'Tudo numa pasta', 'nl': 'Alles in één map', 'pl': 'Wszystko w jednym folderze',
        'ru': 'Всё в одной папке', 'tr': 'Hepsi tek klasörde'},
    'Nach dem Drucken automatisch ablegen': {
        'en': 'Archive automatically after printing', 'fr': 'Archiver automatiquement après l\'impression',
        'es': 'Archivar automáticamente después de imprimir', 'it': 'Archivia automaticamente dopo la stampa',
        'pt': 'Arquivar automaticamente após imprimir', 'nl': 'Na het afdrukken automatisch archiveren',
        'pl': 'Archiwizuj automatycznie po wydruku', 'ru': 'Автоматически сохранять в архив после печати',
        'tr': 'Yazdırdıktan sonra otomatik arşivle'},
    'Dateinamen beginnen mit dem Datum der E-Mail, z. B. „2026-12-20 Rechnung.pdf“. E-Rechnungen werden zusätzlich als lesbare PDF abgelegt.': {
        'en': 'File names start with the e-mail date, e.g. “2026-12-20 Invoice.pdf”. E-invoices are also archived as a readable PDF.',
        'fr': 'Les noms de fichiers commencent par la date de l\'e-mail, p. ex. « 2026-12-20 Facture.pdf ». Les factures électroniques sont aussi archivées en PDF lisible.',
        'es': 'Los nombres de archivo empiezan con la fecha del correo, p. ej. «2026-12-20 Factura.pdf». Las facturas electrónicas se archivan además como PDF legible.',
        'it': 'I nomi dei file iniziano con la data dell\'e-mail, ad es. «2026-12-20 Fattura.pdf». Le fatture elettroniche vengono archiviate anche come PDF leggibile.',
        'pt': 'Os nomes dos ficheiros começam com a data do e-mail, p. ex. «2026-12-20 Fatura.pdf». As faturas eletrónicas são também arquivadas como PDF legível.',
        'nl': 'Bestandsnamen beginnen met de datum van de e-mail, bijv. „2026-12-20 Factuur.pdf”. E-facturen worden ook als leesbare PDF gearchiveerd.',
        'pl': 'Nazwy plików zaczynają się od daty e-maila, np. „2026-12-20 Faktura.pdf”. E-faktury są dodatkowo archiwizowane jako czytelny PDF.',
        'ru': 'Имена файлов начинаются с даты письма, например «2026-12-20 Счёт.pdf». Электронные счета дополнительно сохраняются как читаемый PDF.',
        'tr': 'Dosya adları e-postanın tarihiyle başlar, ör. “2026-12-20 Fatura.pdf”. E-faturalar ayrıca okunabilir PDF olarak arşivlenir.'},
    'Ablageordner wählen': {
        'en': 'Choose archive folder', 'fr': 'Choisir le dossier d\'archives', 'es': 'Elegir carpeta de archivo',
        'it': 'Scegli cartella di archivio', 'pt': 'Escolher pasta de arquivo', 'nl': 'Archiefmap kiezen',
        'pl': 'Wybierz folder archiwum', 'ru': 'Выберите папку архива', 'tr': 'Arşiv klasörünü seçin'},
    '{n} Datei(en) abgelegt in {ordner}': {
        'en': '{n} file(s) archived in {ordner}', 'fr': '{n} fichier(s) archivé(s) dans {ordner}',
        'es': '{n} archivo(s) archivado(s) en {ordner}', 'it': '{n} file archiviato/i in {ordner}',
        'pt': '{n} ficheiro(s) arquivado(s) em {ordner}', 'nl': '{n} bestand(en) gearchiveerd in {ordner}',
        'pl': 'Zarchiwizowano {n} plik(ów) w {ordner}', 'ru': 'Сохранено в архив файлов: {n} ({ordner})',
        'tr': '{n} dosya {ordner} içine arşivlendi'},
    'Bereits in der Ablage: {n}': {
        'en': 'Already archived: {n}', 'fr': 'Déjà archivé(s) : {n}', 'es': 'Ya archivados: {n}',
        'it': 'Già archiviati: {n}', 'pt': 'Já arquivados: {n}', 'nl': 'Al gearchiveerd: {n}',
        'pl': 'Już w archiwum: {n}', 'ru': 'Уже в архиве: {n}', 'tr': 'Zaten arşivde: {n}'},
    'Einige Dateien konnten nicht abgelegt werden:': {
        'en': 'Some files could not be archived:', 'fr': 'Certains fichiers n\'ont pas pu être archivés :',
        'es': 'Algunos archivos no se pudieron archivar:', 'it': 'Alcuni file non sono stati archiviati:',
        'pt': 'Alguns ficheiros não puderam ser arquivados:', 'nl': 'Sommige bestanden konden niet worden gearchiveerd:',
        'pl': 'Niektórych plików nie udało się zarchiwizować:', 'ru': 'Некоторые файлы не удалось сохранить в архив:',
        'tr': 'Bazı dosyalar arşivlenemedi:'},
    'Abgelegt: {pfad}': {
        'en': 'Archived: {pfad}', 'fr': 'Archivé : {pfad}', 'es': 'Archivado: {pfad}', 'it': 'Archiviato: {pfad}',
        'pt': 'Arquivado: {pfad}', 'nl': 'Gearchiveerd: {pfad}', 'pl': 'Zarchiwizowano: {pfad}', 'ru': 'В архиве: {pfad}',
        'tr': 'Arşivlendi: {pfad}'},
    'E-Mail-Text': {
        'en': 'E-mail text', 'fr': 'Texte de l\'e-mail', 'es': 'Texto del correo', 'it': 'Testo e-mail',
        'pt': 'Texto do e-mail', 'nl': 'E-mailtekst', 'pl': 'Treść e-maila', 'ru': 'Текст письма', 'tr': 'E-posta metni'},
    'Unbekannt': {
        'en': 'Unknown', 'fr': 'Inconnu', 'es': 'Desconocido', 'it': 'Sconosciuto', 'pt': 'Desconhecido',
        'nl': 'Onbekend', 'pl': 'Nieznany', 'ru': 'Неизвестно', 'tr': 'Bilinmiyor'},
    'lesbar': {
        'en': 'readable', 'fr': 'lisible', 'es': 'legible', 'it': 'leggibile', 'pt': 'legível', 'nl': 'leesbaar',
        'pl': 'czytelny', 'ru': 'читаемый', 'tr': 'okunabilir'},
    'PrintPilot Mail Ablage': {
        'en': 'PrintPilot Mail archive', 'fr': 'Archives PrintPilot Mail', 'es': 'Archivo PrintPilot Mail',
        'it': 'Archivio PrintPilot Mail', 'pt': 'Arquivo PrintPilot Mail', 'nl': 'PrintPilot Mail-archief',
        'pl': 'Archiwum PrintPilot Mail', 'ru': 'Архив PrintPilot Mail', 'tr': 'PrintPilot Mail arşivi'},
}
try:
    for _de, _tr in _V39_TR.items():
        for _lang, _txt in _tr.items():
            sprachen.TR.setdefault(_lang, {}).setdefault(_de, _txt)
except Exception:
    pass


_V39_MANUAL = {
    'de': ['„In Ablage speichern“ legt die angehakten Anhänge in Ihrem Ablageordner ab – geordnet nach Jahr und Absender (änderbar unter Einstellungen → Dateiablage).',
           'Dateinamen beginnen mit dem Datum der E-Mail. E-Rechnungen werden zusätzlich als lesbare PDF abgelegt. Schon abgelegte Dateien werden nicht doppelt gespeichert.',
           'Auf Wunsch legt PrintPilot Mail jeden gedruckten Anhang automatisch ab. „Datei → Ablageordner öffnen“ zeigt den Ordner.'],
    'en': ['“Save to archive” stores the ticked attachments in your archive folder – sorted by year and sender (changeable under Settings → File archive).',
           'File names start with the e-mail date. E-invoices are also archived as a readable PDF. Files already archived are not saved twice.',
           'Optionally, PrintPilot Mail archives every printed attachment automatically. “File → Open archive folder” shows the folder.'],
    'fr': ['« Classer dans les archives » enregistre les pièces jointes cochées dans votre dossier d\'archives – classées par année et expéditeur (modifiable dans Paramètres → Archivage).',
           'Les noms de fichiers commencent par la date de l\'e-mail. Les factures électroniques sont aussi archivées en PDF lisible. Les fichiers déjà archivés ne sont pas enregistrés deux fois.',
           'Si vous le souhaitez, PrintPilot Mail archive automatiquement chaque pièce jointe imprimée. « Fichier → Ouvrir le dossier d\'archives » affiche le dossier.'],
    'es': ['«Guardar en el archivo» guarda los adjuntos marcados en su carpeta de archivo, ordenados por año y remitente (se puede cambiar en Configuración → Archivo de documentos).',
           'Los nombres de archivo empiezan con la fecha del correo. Las facturas electrónicas se archivan además como PDF legible. Los archivos ya archivados no se guardan dos veces.',
           'Si lo desea, PrintPilot Mail archiva automáticamente cada adjunto impreso. «Archivo → Abrir carpeta de archivo» muestra la carpeta.'],
    'it': ['«Salva nell\'archivio» salva gli allegati selezionati nella cartella di archivio, ordinati per anno e mittente (modificabile in Impostazioni → Archivio file).',
           'I nomi dei file iniziano con la data dell\'e-mail. Le fatture elettroniche vengono archiviate anche come PDF leggibile. I file già archiviati non vengono salvati due volte.',
           'Se desiderato, PrintPilot Mail archivia automaticamente ogni allegato stampato. «File → Apri cartella di archivio» mostra la cartella.'],
    'pt': ['«Guardar no arquivo» guarda os anexos marcados na sua pasta de arquivo, organizados por ano e remetente (alterável em Definições → Arquivo de ficheiros).',
           'Os nomes dos ficheiros começam com a data do e-mail. As faturas eletrónicas são também arquivadas como PDF legível. Ficheiros já arquivados não são guardados duas vezes.',
           'Se desejar, o PrintPilot Mail arquiva automaticamente cada anexo impresso. «Ficheiro → Abrir pasta de arquivo» mostra a pasta.'],
    'nl': ['„Opslaan in archief” zet de aangevinkte bijlagen in uw archiefmap – geordend op jaar en afzender (te wijzigen via Instellingen → Bestandsarchief).',
           'Bestandsnamen beginnen met de datum van de e-mail. E-facturen worden ook als leesbare PDF gearchiveerd. Al gearchiveerde bestanden worden niet dubbel opgeslagen.',
           'Desgewenst archiveert PrintPilot Mail elke afgedrukte bijlage automatisch. „Bestand → Archiefmap openen” toont de map.'],
    'pl': ['„Zapisz w archiwum” zapisuje zaznaczone załączniki w folderze archiwum – według roku i nadawcy (do zmiany w Ustawienia → Archiwum plików).',
           'Nazwy plików zaczynają się od daty e-maila. E-faktury są dodatkowo archiwizowane jako czytelny PDF. Pliki już zarchiwizowane nie są zapisywane ponownie.',
           'Na życzenie PrintPilot Mail automatycznie archiwizuje każdy wydrukowany załącznik. „Plik → Otwórz folder archiwum” pokazuje folder.'],
    'ru': ['«Сохранить в архив» сохраняет отмеченные вложения в папку архива — по годам и отправителям (настраивается в Настройки → Архив файлов).',
           'Имена файлов начинаются с даты письма. Электронные счета дополнительно сохраняются как читаемый PDF. Уже сохранённые файлы повторно не сохраняются.',
           'По желанию PrintPilot Mail автоматически сохраняет в архив каждое напечатанное вложение. «Файл → Открыть папку архива» показывает папку.'],
    'tr': ['“Arşive kaydet”, işaretli ekleri arşiv klasörünüze yıla ve gönderene göre kaydeder (Ayarlar → Dosya arşivi bölümünden değiştirilebilir).',
           'Dosya adları e-postanın tarihiyle başlar. E-faturalar ayrıca okunabilir PDF olarak arşivlenir. Zaten arşivlenmiş dosyalar iki kez kaydedilmez.',
           'İsterseniz PrintPilot Mail yazdırılan her eki otomatik olarak arşivler. “Dosya → Arşiv klasörünü aç” klasörü gösterir.'],
}
try:
    for _l, _b in _V39_MANUAL.items():
        if _l in sprachen.MANUAL:
            _head = _V39_TR['Dateiablage'].get(_l, 'Dateiablage')
            sprachen.MANUAL[_l].append((_head, _b))
except Exception:
    traceback.print_exc()


# ---------------------------------------------------------------------------
# Zwischenspeicher „anhaenge“: lesbare Namen, Ordner erst bei Bedarf
# ---------------------------------------------------------------------------

def cache_dir():
    """Ordner für zwischengespeicherte Anhänge (wird erst beim Speichern angelegt)."""
    return os.path.join(data_dir(), 'anhaenge')


_write_atomic_38 = _write_atomic


def _write_atomic(path, data):
    _idx_save()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    return _write_atomic_38(path, data)


_build_mail_html_38 = build_mail_html


def build_mail_html(m, folder, *args, **kwargs):
    _idx_save()
    return _build_mail_html_38(m, folder, *args, **kwargs)


_IDX_LOCK = _threading39.RLock()
_IDX = [None]
_WIN_RESERVED = {'CON', 'PRN', 'AUX', 'NUL'} | {f'COM{i}' for i in range(1, 10)} | {f'LPT{i}' for i in range(1, 10)}


def _idx_file():
    return os.path.join(cache_dir(), 'zuordnung.json')


def _idx():
    with _IDX_LOCK:
        if _IDX[0] is None:
            d = {}
            try:
                with open(_idx_file(), 'r', encoding='utf-8') as f:
                    d = json.load(f) or {}
            except Exception:
                d = {}
            if not isinstance(d.get('ordner'), dict):
                d['ordner'] = {}
            if not isinstance(d.get('dateien'), dict):
                d['dateien'] = {}
            d['_dirty'] = False
            _IDX[0] = d
        return _IDX[0]


def _idx_save():
    """Zuordnung speichern – immer bevor eine Datei in den Zwischenspeicher geschrieben wird."""
    with _IDX_LOCK:
        d = _idx()
        if not d.get('_dirty'):
            return
        try:
            os.makedirs(cache_dir(), exist_ok=True)
            data = {'hinweis': 'Zuordnung der E-Mails zu den Ordnern (von PrintPilot Mail verwaltet)',
                    'ordner': d['ordner'], 'dateien': d['dateien']}
            tmp = _idx_file() + '.part'
            with open(tmp, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=0)
            os.replace(tmp, _idx_file())
            d['_dirty'] = False
        except Exception:
            traceback.print_exc()


def _clean_name(s, n):
    s = _re39.sub(r'\s+', ' ', str(s or '')).strip()
    s = ''.join('_' if (c in '<>:"/\\|?*' or ord(c) < 32) else c for c in s)
    s = s.strip(' "\'')
    if len(s) > n:
        s = s[:n].rstrip()
    s = s.rstrip(' .')
    if s.split('.')[0].upper() in _WIN_RESERVED:
        s = '_' + s
    return s


def _mail_dt(a):
    try:
        if a.get('ts'):
            return datetime.fromtimestamp(float(a['ts']))
    except Exception:
        pass
    try:
        if a.get('date'):
            return parsedate_to_datetime(a['date']).astimezone()
    except Exception:
        pass
    return None


def _sender_of(a):
    name = (a.get('sender_name') or '').strip().strip('"\'')
    return name or (a.get('sender_addr') or '').strip()


def _mail_folder(a):
    """Ordnername einer E-Mail im Zwischenspeicher: „2026-12-20 Absender - Betreff“."""
    mid = str(a.get('msg_id') or '')
    with _IDX_LOCK:
        ix = _idx()
        name = ix['ordner'].get(mid)
        if name:
            return name
        dt = _mail_dt(a)
        teile = []
        if dt:
            teile.append(dt.strftime('%Y-%m-%d'))
        sender = _clean_name(_sender_of(a), 32)
        if sender:
            teile.append(sender)
        base = ' '.join(teile)
        subj = _clean_name(a.get('subject') or '', 40)
        if subj:
            base = f'{base} - {subj}' if base else subj
        base = _clean_name(base, 72) or 'E-Mail'
        used = {v.lower() for v in ix['ordner'].values()}
        name, n = base, 2
        while name.lower() in used or os.path.exists(os.path.join(cache_dir(), name)):
            name = f'{base} ({n})'
            n += 1
        ix['ordner'][mid] = name
        ix['_dirty'] = True
        return name


def _file_name_in(folder, key, filename):
    ix = _idx()
    pre = folder + '/'
    used = {v[len(pre):].lower() for k, v in ix['dateien'].items() if k != key and v.startswith(pre)}
    stem, ext = os.path.splitext(_clean_name(filename, 120) or 'Anhang')
    ext = ext[:12]
    stem = stem[:max(8, 80 - len(ext))].rstrip(' .') or 'Anhang'
    name, n = stem + ext, 2
    while name.lower() in used or name.lower() == 'zuordnung.json':
        name = f'{stem} ({n}){ext}'
        n += 1
    return name


def _old_local_path(a):
    part = a['key'].split(':')[1].replace('.', '_') if ':' in a['key'] else 'x'
    return os.path.join(cache_dir(), a['msg_id'], f"{part}_{safe_filename(a['filename'])}")


def _remove_if_empty(folder):
    try:
        if os.path.isdir(folder) and not os.listdir(folder):
            os.rmdir(folder)
    except OSError:
        pass


def _local_path_39(self, a):
    key = a['key']
    with _IDX_LOCK:
        ix = _idx()
        rel = ix['dateien'].get(key)
        if not rel:
            folder = _mail_folder(a)
            rel = folder + '/' + _file_name_in(folder, key, a.get('filename') or '')
            ix['dateien'][key] = rel
            ix['_dirty'] = True
    new = os.path.join(cache_dir(), *rel.split('/'))
    # Datei aus dem alten Zwischenspeicher (Ordner = Nachrichten-ID) übernehmen
    try:
        old = _old_local_path(a)
        if old != new and os.path.exists(old):
            if not os.path.exists(new):
                _idx_save()
                os.makedirs(os.path.dirname(new), exist_ok=True)
                os.replace(old, new)
            else:
                os.remove(old)
            for extra in (old + '.lesbar.pdf',):
                if os.path.exists(extra):
                    os.remove(extra)
            _remove_if_empty(os.path.dirname(old))
    except OSError:
        pass
    return new


MainWindow.local_path = _local_path_39


def _mail_text_dir(win, a):
    folder = os.path.join(cache_dir(), _mail_folder(a), _('E-Mail-Text'))
    old = os.path.join(cache_dir(), str(a.get('msg_id') or ''), 'email')
    try:
        if os.path.isdir(old) and not os.path.exists(folder):
            _idx_save()
            os.makedirs(os.path.dirname(folder), exist_ok=True)
            os.replace(old, folder)
            _remove_if_empty(os.path.dirname(old))
    except OSError:
        pass
    return folder


def _lesbar_path(path):
    stem, _ext = os.path.splitext(path)
    return f"{stem} ({_('lesbar')}).pdf"


def _cleanup_cache_dirs():
    """Leere Ordner im Zwischenspeicher entfernen (z. B. aus früheren Versionen)."""
    root = cache_dir()
    if not os.path.isdir(root):
        return
    for dirpath, dirnames, filenames in os.walk(root, topdown=False):
        if dirpath != root:
            _remove_if_empty(dirpath)
        else:
            for fn in filenames:
                if fn.endswith('.part'):
                    try:
                        os.remove(os.path.join(root, fn))
                    except OSError:
                        pass


_on_delete_38 = MainWindow.on_delete


def _on_delete_39(self, *args, **kwargs):
    res = _on_delete_38(self, *args, **kwargs)
    try:
        _cleanup_cache_dirs()
    except Exception:
        pass
    return res


MainWindow.on_delete = _on_delete_39


# ---------------------------------------------------------------------------
# Drucken: Farbe zuverlässig, direkter Windows-Druck
# ---------------------------------------------------------------------------

def _want_gray(win, template=None):
    """Schwarzweiß drucken? Aus dem Druckdialog (falls benutzt), sonst aus der Druckleiste."""
    if template is not None:
        return template.colorMode() == QPrinter.GrayScale
    cmb = getattr(win, 'cmb_color', None)
    return cmb is None or cmb.currentIndex() == 0


class _Canvas39:
    """Stellvertreter für den Drucker beim Aufbau einer Seite als Bild."""

    def __init__(self, w, h, res):
        self.w, self.h, self.res = w, h, res

    def pageRect(self, *_a):
        return _QRect39(0, 0, self.w, self.h)

    def resolution(self):
        return self.res


def _draw_header_dev(painter, dev, pw, lines, res):
    from PySide6.QtGui import QFontMetricsF as _QFM, QPen as _QPen
    f = QFont('Segoe UI', 9)
    painter.save()
    painter.setFont(f)
    painter.setPen(Qt.black)
    fm = _QFM(painter.font(), dev)
    lh = fm.lineSpacing()
    y = 0.0
    for ln in lines:
        txt = fm.elidedText(ln, Qt.ElideRight, pw)
        painter.drawText(QRectF(0, y, pw, lh), int(Qt.AlignLeft | Qt.AlignVCenter), txt)
        y += lh
    y += lh * 0.35
    pen = _QPen(Qt.gray)
    pen.setWidthF(max(1.0, res / 150.0))
    painter.setPen(pen)
    painter.drawLine(0, int(y), int(pw), int(y))
    painter.restore()
    return int(y + lh * 0.6)


def _mail_to_pdf(path, grayscale):
    """E-Mail-Text (HTML) für den direkten Druck als vorübergehende PDF aufbereiten."""
    from PySide6.QtGui import QPdfWriter, QPageSize
    fd, out = _tempfile39.mkstemp(prefix='ppm-mail-', suffix='.pdf')
    os.close(fd)
    w = QPdfWriter(out)
    w.setResolution(300)
    w.setPageSize(QPageSize(QPageSize.A4))
    print_mail_html(w, path, grayscale)
    del w
    return out


def _gdi_ok(printer):
    if os.name != 'nt' or os.environ.get('PPM_QT_DRUCK'):
        return False
    try:
        return (printer.outputFormat() == QPrinter.NativeFormat and not printer.outputFileName()
                and bool(printer.printerName()))
    except Exception:
        return False


def _gdi_print_files(job, files, auto_rotate=True, grayscale=False, header=None):
    import pypdfium2 as pdfium
    res = min(job.dpi_x, _MAX_DPI)
    cw = max(1, round(job.width * res / job.dpi_x))
    ch = max(1, round(job.height * res / job.dpi_y))
    cv = _Canvas39(cw, ch, res)
    dpm = int(round(res / 0.0254))

    temp = []
    prepared = []
    for p, t in files:
        if t == XR:
            prepared.append((_xr_pdf(p), 'PDF'))
        elif t == 'MAIL':
            q = _mail_to_pdf(p, grayscale)
            temp.append(q)
            prepared.append((q, 'PDF'))
        else:
            prepared.append((p, t))

    def sources():
        for path, ftype in prepared:
            if ftype == 'PDF':
                pdf = pdfium.PdfDocument(path)
                try:
                    n = len(pdf)
                    if n <= 0:
                        raise RuntimeError(_('PDF ist leer oder beschädigt: {datei}').format(datei=os.path.basename(path)))
                    for i in range(n):
                        page = pdf[i]
                        try:
                            w_pt, h_pt = page.get_size()
                            rot = _needs_rotation(cv, w_pt, h_pt, auto_rotate)
                            img = _render_pdf_page(page, cv, rot, grayscale)
                        finally:
                            page.close()
                        yield img, rot
                finally:
                    pdf.close()
            else:
                for img in _read_images(path, ftype, grayscale):
                    yield img, _needs_rotation(cv, img.width(), img.height(), auto_rotate)

    def compose(img, rot, with_header):
        if rot:
            img = img.transformed(_QTransform().rotate(-90))
        page = QImage(cw, ch, QImage.Format_RGB32)
        page.setDotsPerMeterX(dpm)
        page.setDotsPerMeterY(dpm)
        page.fill(Qt.white)
        pt = QPainter(page)
        try:
            pt.setRenderHint(QPainter.SmoothPixmapTransform, True)
            pt.setRenderHint(QPainter.Antialiasing, True)
            top = _draw_header_dev(pt, page, cw, header, res) if with_header else 0
            _draw_image_fit(pt, cv, img, top)
        finally:
            pt.end()
        return page

    printed = 0
    try:
        job.start()
        for _copy in range(job.manual_copies):
            first = True
            for img, rot in sources():
                page = compose(img, rot, bool(header) and first)
                del img
                first = False
                job.page(page)
                del page
                printed += 1
        if printed == 0:
            raise RuntimeError(_('PDF ist leer oder beschädigt: {datei}').format(datei=''))
        job.end()
    except BaseException:
        try:
            job.abort()
        except Exception:
            pass
        raise
    finally:
        for q in temp:
            try:
                os.remove(q)
            except OSError:
                pass
    return printed // max(1, job.manual_copies)


_print_files_38 = print_files


def print_files(printer, files, auto_rotate=True, grayscale=False, header=None):
    if _gdi_ok(printer):
        job = None
        try:
            import windruck as _wd
            job = _wd.Job(printer.printerName(), printer.docName(), printer.copyCount(),
                          printer.collateCopies(), not grayscale,
                          printer.duplex() not in (QPrinter.DuplexNone,), None).open()
        except Exception:
            traceback.print_exc()          # Treiber/GDI nicht nutzbar → Druck über Qt
            job = None
        if job is not None:
            return _gdi_print_files(job, files, auto_rotate, grayscale, header)
    if not grayscale:
        try:
            printer.setColorMode(QPrinter.Color)
        except Exception:
            pass
    return _print_files_38(printer, files, auto_rotate=auto_rotate, grayscale=grayscale, header=header)


# ---------------------------------------------------------------------------
# Dateiablage
# ---------------------------------------------------------------------------
_ABLAGE_MODI = (('jahr_absender', 'Jahr / Absender'), ('absender', 'Absender'),
                ('jahr_monat', 'Jahr / Monat'), ('flach', 'Alles in einem Ordner'))


def _ablage_default():
    docs = ''
    try:
        docs = _QStdPaths39.writableLocation(_QStdPaths39.DocumentsLocation)
    except Exception:
        pass
    docs = docs or os.path.expanduser('~')
    return os.path.join(docs, _('PrintPilot Mail Ablage'))


def _ablage_root(settings):
    return settings.get('ablage_ordner') or _ablage_default()


def _ablage_zielordner(settings, a):
    root = _ablage_root(settings)
    dt = _mail_dt(a) or datetime.now()
    sender = _clean_name(_sender_of(a), 60) or _('Unbekannt')
    mode = settings.get('ablage_modus') or 'jahr_absender'
    if mode == 'absender':
        return os.path.join(root, sender)
    if mode == 'jahr_monat':
        return os.path.join(root, dt.strftime('%Y'), dt.strftime('%Y-%m'))
    if mode == 'flach':
        return root
    return os.path.join(root, dt.strftime('%Y'), sender)


def _same_file(a, b):
    try:
        if os.path.getsize(a) != os.path.getsize(b):
            return False
        with open(a, 'rb') as fa, open(b, 'rb') as fb:
            while True:
                x, y = fa.read(1 << 20), fb.read(1 << 20)
                if x != y:
                    return False
                if not x:
                    return True
    except OSError:
        return False


def _ablage_ziel_datei(folder, name, src):
    """Freier Dateiname im Zielordner; gibt (pfad, schon_vorhanden) zurück."""
    stem, ext = os.path.splitext(name)
    dest, n = os.path.join(folder, name), 2
    while os.path.exists(dest):
        if src and _same_file(src, dest):
            return dest, True
        dest = os.path.join(folder, f'{stem} ({n}){ext}')
        n += 1
    return dest, False


def _ablage_speichern(win, pairs, auto=False):
    """pairs: Liste von ((pfad, typ), eintrag) – Dateien liegen schon im Zwischenspeicher."""
    s = win.settings
    filed = win.state.setdefault('abgelegt', {})
    neu, schon, errors, ordner = 0, 0, [], set()
    for (p, t), a in pairs:
        try:
            prev = filed.get(a['key'])
            if prev and os.path.exists(prev):
                schon += 1
                continue
            folder = _ablage_zielordner(s, a)
            dt = _mail_dt(a)
            prefix = dt.strftime('%Y-%m-%d') + ' ' if dt else ''
            if t == 'MAIL':
                name = _clean_name(prefix + 'E-Mail ' + (a.get('subject') or ''), 110) + '.pdf'
                os.makedirs(folder, exist_ok=True)
                dest, exists = _ablage_ziel_datei(folder, name, None)
                pr = QPrinter(QPrinter.HighResolution)
                pr.setOutputFormat(QPrinter.PdfFormat)
                pr.setOutputFileName(dest)
                print_mail_html(pr, p)
                del pr
            else:
                fname = _clean_name(a.get('filename') or os.path.basename(p), 110) or 'Anhang'
                os.makedirs(folder, exist_ok=True)
                dest, exists = _ablage_ziel_datei(folder, prefix + fname, p)
                if exists:
                    filed[a['key']] = dest
                    schon += 1
                    continue
                shutil.copyfile(p, dest)
                if t == XR:
                    try:
                        lp = _xr_pdf(p)
                        stem = os.path.splitext(dest)[0]
                        ldest, lexists = _ablage_ziel_datei(folder, os.path.basename(f"{stem} ({_('lesbar')}).pdf"), lp)
                        if not lexists:
                            shutil.copyfile(lp, ldest)
                    except Exception:
                        traceback.print_exc()
            filed[a['key']] = dest
            ordner.add(folder)
            neu += 1
        except Exception as e:
            traceback.print_exc()
            errors.append(f"{a.get('filename') or a.get('subject')}: {e}")
    win.save_state()
    root = _ablage_root(s)
    if neu or not schon:
        msg = _('{n} Datei(en) abgelegt in {ordner}').format(n=neu, ordner=root)
        if schon:
            msg += ' · ' + _('Bereits in der Ablage: {n}').format(n=schon)
    else:
        msg = _('Bereits in der Ablage: {n}').format(n=schon) + ' – ' + root
    if auto:
        win.status(win.statusBar().currentMessage() + ' · ' + msg if win.statusBar().currentMessage() else msg)
    else:
        win.status(msg)
    if errors:
        QMessageBox.warning(win, APP_NAME, _('Einige Dateien konnten nicht abgelegt werden:') + '\n\n' + '\n'.join(errors[:15]))
    try:
        win.refresh_table()
    except Exception:
        pass
    return neu


def _on_ablage(self):
    if not self.check_license():
        return
    items = self.target_items()
    if not items:
        QMessageBox.information(self, APP_NAME, _('Bitte zuerst Anhänge anhaken (oder Zeilen markieren).'))
        return

    def done(paths):
        _ablage_speichern(self, list(zip(paths, items)))

    self.run_bg(lambda progress: self.fetch_files(items, progress), done)


def _open_ablage(self):
    root = _ablage_root(self.settings)
    os.makedirs(root, exist_ok=True)
    QDesktopServices.openUrl(QUrl.fromLocalFile(root))


MainWindow.on_ablage = _on_ablage
MainWindow.open_ablage = _open_ablage

_init_39_orig = MainWindow.__init__


def _init_39(self, *args, **kwargs):
    _init_39_orig(self, *args, **kwargs)
    try:
        self.btn_ablage = QPushButton(_('In Ablage speichern'))
        self.btn_ablage.setToolTip(_('Speichert die angehakten Anhänge geordnet in Ihrem Ablageordner (Einstellungen → Dateiablage).'))
        self.btn_ablage.clicked.connect(self.on_ablage)
        lay = self.btn_print.parentWidget().layout()
        lay.insertWidget(lay.indexOf(self.btn_print), self.btn_ablage)
        act = QAction(_('In Ablage speichern'), self.table)
        act.triggered.connect(self.on_ablage)
        acts = self.table.actions()
        before = acts[3] if len(acts) > 3 else None
        if before is not None:
            self.table.insertAction(before, act)
        else:
            self.table.addAction(act)
        for m in self.menuBar().actions():
            menu = m.menu()
            if menu is None:
                continue
            items = menu.actions()
            if m.text() == _('&Datei'):
                a = QAction(_('Ablageordner öffnen'), menu)
                a.triggered.connect(self.open_ablage)
                sep = next((x for x in items if x.isSeparator()), None)
                menu.insertAction(sep, a) if sep is not None else menu.addAction(a)
                break
    except Exception:
        traceback.print_exc()
    try:
        _cleanup_cache_dirs()
    except Exception:
        pass


MainWindow.__init__ = _init_39

_settings_init_38 = SettingsDialog.__init__


def _settings_init_39(self, parent, settings):
    _settings_init_38(self, parent, settings)
    try:
        lay = self.layout()
        g = QGroupBox(_('Dateiablage'))
        gv = QVBoxLayout(g)
        f = QFormLayout()
        gv.addLayout(f)
        row = QHBoxLayout()
        self.ed_ablage = QLineEdit(_ablage_root(settings))
        btn = QPushButton(_('Ordner wählen …'))

        def pick():
            d = QFileDialog.getExistingDirectory(self, _('Ablageordner wählen'), self.ed_ablage.text() or os.path.expanduser('~'))
            if d:
                self.ed_ablage.setText(os.path.normpath(d))
        btn.clicked.connect(pick)
        row.addWidget(self.ed_ablage, 1)
        row.addWidget(btn)
        f.addRow(_('Ablageordner:'), row)
        self.cmb_ablage = QComboBox()
        for key, label in _ABLAGE_MODI:
            self.cmb_ablage.addItem(_(label), key)
        self.cmb_ablage.setCurrentIndex(max(0, self.cmb_ablage.findData(settings.get('ablage_modus') or 'jahr_absender')))
        f.addRow(_('Ordnerstruktur:'), self.cmb_ablage)
        self.cb_ablage_auto = QCheckBox(_('Nach dem Drucken automatisch ablegen'))
        self.cb_ablage_auto.setChecked(bool(settings.get('ablage_auto', False)))
        f.addRow('', self.cb_ablage_auto)
        hint = QLabel(_('Dateinamen beginnen mit dem Datum der E-Mail, z. B. „2026-12-20 Rechnung.pdf“. E-Rechnungen werden zusätzlich als lesbare PDF abgelegt.'))
        hint.setWordWrap(True)
        hint.setStyleSheet('color: gray;')
        gv.addWidget(hint)
        lay.insertWidget(max(0, lay.count() - 1), g)
        self.adjustSize()
    except Exception:
        traceback.print_exc()


SettingsDialog.__init__ = _settings_init_39

_settings_ok_38 = SettingsDialog.on_ok


def _settings_ok_39(self):
    try:
        s = self.settings
        txt = (self.ed_ablage.text() or '').strip()
        s['ablage_ordner'] = '' if (not txt or os.path.normpath(txt) == os.path.normpath(_ablage_default())) else txt
        s['ablage_modus'] = self.cmb_ablage.currentData()
        s['ablage_auto'] = self.cb_ablage_auto.isChecked()
    except Exception:
        traceback.print_exc()
    return _settings_ok_38(self)


SettingsDialog.on_ok = _settings_ok_39


# ---- Selbsttest 3.9: Farbe bleibt erhalten, Zwischenspeicher-Namen -------------

def _farbtest_pdf(pdf_path):
    import pypdfium2 as pdfium
    pdf = pdfium.PdfDocument(pdf_path)
    try:
        img = pdf[0].render(scale=0.5).to_pil().convert('RGB')
    finally:
        pdf.close()
    w, h = img.size
    best = 0
    for y in range(0, h, max(1, h // 60)):
        for x in range(0, w, max(1, w // 60)):
            r, g, b = img.getpixel((x, y))
            best = max(best, r - max(g, b))
    return best


_selftest_38 = selftest


def selftest(out_dir):
    _selftest_38(out_dir)
    zeilen = []
    try:
        from PIL import Image
        bild = os.path.join(out_dir, 'farbe.png')
        Image.new('RGB', (600, 400), (220, 20, 20)).save(bild)
        for gray in (False, True):
            pr = QPrinter(QPrinter.HighResolution)
            pr.setOutputFormat(QPrinter.PdfFormat)
            out = os.path.join(out_dir, 'farbe_%s.pdf' % ('sw' if gray else 'farbe'))
            pr.setOutputFileName(out)
            print_files(pr, [(bild, 'PNG')], grayscale=gray)
            rot = _farbtest_pdf(out)
            if (rot > 100) != (not gray):
                raise RuntimeError('farbwert %d bei grayscale=%s' % (rot, gray))
        zeilen.append('farbe ok')
    except Exception:
        zeilen.append('farbe FEHLER\n' + traceback.format_exc())
    if os.name == 'nt':
        try:
            name = 'Microsoft Print to PDF'
            if name in QPrinterInfo.availablePrinterNames():
                import windruck as _wd
                dm, _c = _wd.devmode(name, 1, True, True, False)
                ergebnis = []
                for gray in (False, True):
                    out = os.path.join(out_dir, 'gdi_%s.pdf' % ('sw' if gray else 'farbe'))
                    job = _wd.Job(name, 'Farbtest', 1, True, not gray, False, out).open()
                    _gdi_print_files(job, [(bild, 'PNG')], grayscale=gray, header=['Farbtest'])
                    last = -1
                    for _i in range(60):
                        size = os.path.getsize(out) if os.path.exists(out) else 0
                        if size > 0 and size == last:
                            break
                        last = size
                        time.sleep(0.5)
                    rot = _farbtest_pdf(out)
                    ergebnis.append(rot)
                    if (rot > 100) != (not gray):
                        raise RuntimeError('gdi farbwert %d bei grayscale=%s' % (rot, gray))
                zeilen.append('windruck ok, farbe=%d sw=%d dmcolor=%d' % (ergebnis[0], ergebnis[1], _wd.color_mode_of(dm)))
            else:
                zeilen.append('windruck übersprungen (kein PDF-Drucker)')
        except Exception:
            zeilen.append('windruck FEHLER\n' + traceback.format_exc())
    try:
        a = {'key': 'k2_imap-1-77:1', 'msg_id': 'k2_imap-1-77', 'filename': 'Rechnung 12/2026.pdf',
             'sender_name': 'Elektro Weber GmbH', 'subject': 'Ihre Rechnung: Dezember', 'ts': 1797800000}
        b = dict(a, key='k2_imap-1-77:2')
        class _W:
            pass
        pa = _local_path_39(_W(), a)
        pb = _local_path_39(_W(), b)
        folder = os.path.basename(os.path.dirname(pa))
        if not folder.endswith('Elektro Weber GmbH - Ihre Rechnung_ Dezember') or pa == pb \
                or os.path.basename(pa) != 'Rechnung 12_2026.pdf' or os.path.exists(os.path.dirname(pa)):
            raise RuntimeError('%s | %s' % (pa, pb))
        zeilen.append('ordner ok, ' + folder)
    except Exception:
        zeilen.append('ordner FEHLER\n' + traceback.format_exc())
    with open(os.path.join(out_dir, 'selbsttest.txt'), 'a', encoding='utf-8') as f:
        f.write('\n' + '\n'.join(zeilen))



# ===========================================================================
# PrintPilot Mail 3.9.1 – Tabelle
#  * kein bläulicher Fokus-Rahmen mehr auf einzelnen Zellen nach dem Klicken
#  * Auswahl-Kästchen gut sichtbar (vor allem im dunklen Design)
# ===========================================================================
from PySide6.QtWidgets import QStyledItemDelegate as _QStyledItemDelegate, QStyle as _QStyle, QStyleOptionViewItem as _QSOVI
from PySide6.QtGui import QPen as _QPen391, QPainterPath as _QPainterPath391
from PySide6.QtWidgets import QProxyStyle
from PySide6.QtCore import QPointF


def _draw_check391(painter, rect, state, palette, enabled=True):
    """Gut sichtbares Auswahl-Kästchen (hell und dunkel). state: Qt.CheckState."""
    dark = palette.base().color().lightness() < 128 or palette.window().color().lightness() < 128
    # Kästchen samt Rand vollständig innerhalb des vorgesehenen Bereichs zeichnen
    # (sonst wird es bei Windows-Skalierung 125 %/150 % am Rand abgeschnitten)
    pen_w = 1.6
    rf = QRectF(rect)
    avail = min(rf.width(), rf.height())
    size = max(8.0, min(17.0, avail - pen_w - 1.0))
    cx, cy = rf.x() + rf.width() / 2.0, rf.y() + rf.height() / 2.0
    r = QRectF(cx - size / 2.0, cy - size / 2.0, size, size)
    blue = QColor('#1a73e8')
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing, True)
    if not enabled:
        painter.setOpacity(0.45)
    if state != Qt.Unchecked:
        painter.setPen(_QPen391(blue, 1.2))
        painter.setBrush(blue)
    else:
        painter.setPen(_QPen391(QColor('#b0b8c4') if dark else QColor('#6b7280'), pen_w))
        painter.setBrush(QColor('#2b2f36') if dark else QColor('#ffffff'))
    painter.drawRoundedRect(r, 3, 3)
    if state != Qt.Unchecked:
        pen = _QPen391(QColor('#ffffff'), max(1.8, size / 8))
        pen.setCapStyle(Qt.RoundCap)
        pen.setJoinStyle(Qt.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        if state == Qt.PartiallyChecked:
            painter.drawLine(QPointF(r.left() + r.width() * 0.28, r.center().y()),
                             QPointF(r.right() - r.width() * 0.28, r.center().y()))
        else:
            path = _QPainterPath391()
            path.moveTo(r.left() + r.width() * 0.22, r.top() + r.height() * 0.52)
            path.lineTo(r.left() + r.width() * 0.42, r.top() + r.height() * 0.72)
            path.lineTo(r.left() + r.width() * 0.78, r.top() + r.height() * 0.30)
            painter.drawPath(path)
    painter.restore()


class _TableDelegate391(_QStyledItemDelegate):
    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)
        option.state &= ~_QStyle.State_HasFocus

    def paint(self, painter, option, index):
        opt = _QSOVI(option)
        self.initStyleOption(opt, index)
        if not (opt.features & _QSOVI.HasCheckIndicator):
            return super().paint(painter, option, index)
        widget = opt.widget
        style = widget.style() if widget is not None else QApplication.style()
        box = style.subElementRect(_QStyle.SE_ItemViewItemCheckIndicator, opt, widget)
        state = opt.checkState
        opt.features &= ~_QSOVI.HasCheckIndicator
        style.drawControl(_QStyle.CE_ItemViewItem, opt, painter, widget)
        _draw_check391(painter, box, state, opt.palette, bool(opt.state & _QStyle.State_Enabled))


class _CheckStyle391(QProxyStyle):
    """Fusion mit gut sichtbaren Kästchen für alle Checkboxen und Menü-Häkchen."""

    def pixelMetric(self, metric, option=None, widget=None):
        if metric in (_QStyle.PM_IndicatorWidth, _QStyle.PM_IndicatorHeight):
            return 18
        return super().pixelMetric(metric, option, widget)

    def drawPrimitive(self, element, option, painter, widget=None):
        if element in (_QStyle.PE_IndicatorCheckBox, _QStyle.PE_IndicatorItemViewItemCheck):
            st = option.state
            state = (Qt.PartiallyChecked if st & _QStyle.State_NoChange else
                     Qt.Checked if st & _QStyle.State_On else Qt.Unchecked)
            _draw_check391(painter, option.rect, state, option.palette, bool(st & _QStyle.State_Enabled))
            if st & _QStyle.State_HasFocus and widget is not None and element == _QStyle.PE_IndicatorCheckBox:
                pass
            return
        return super().drawPrimitive(element, option, painter, widget)


_apply_appearance_391 = apply_appearance


def apply_appearance(app, settings):
    res = _apply_appearance_391(app, settings)
    try:
        if not isinstance(app.style(), _CheckStyle391):
            app.setStyle(_CheckStyle391('Fusion'))
    except Exception:
        traceback.print_exc()
    return res


_init_391_orig = MainWindow.__init__


def _init_391(self, *args, **kwargs):
    _init_391_orig(self, *args, **kwargs)
    try:
        self._table_delegate = _TableDelegate391(self.table)
        self.table.setItemDelegate(self._table_delegate)
    except Exception:
        traceback.print_exc()


MainWindow.__init__ = _init_391


# ===========================================================================
# PrintPilot Mail 3.9.1 – Bedienung
#  1 Farbwahl (Farbe/Schwarzweiß) wird gespeichert
#  2 einheitliche Begriffe: „Aus Liste entfernen“, „Angehakte drucken“
#  3 Tastenkürzel: Strg+P, F5, Strg+F, Leertaste
#  4 Druckleiste: selten benutzte Optionen im Menü „Optionen ▾“
#  5 Menü „Datei“: ein Eintrag „E-Mail-Konten verwalten …“
#  6 Spalte „Konto“ nur bei mehreren Postfächern
#  7 Hinweistext bei leerer Liste
#  8 Rückfrage vor großen Druckaufträgen
# ===========================================================================
from PySide6.QtWidgets import QToolButton as _QToolButton391

_V391_TR = {
    'Optionen': {'en': 'Options', 'fr': 'Options', 'es': 'Opciones', 'it': 'Opzioni', 'pt': 'Opções', 'nl': 'Opties',
                 'pl': 'Opcje', 'ru': 'Параметры', 'tr': 'Seçenekler'},
    'Weitere Druckoptionen': {'en': 'More print options', 'fr': "Autres options d'impression", 'es': 'Más opciones de impresión',
                              'it': 'Altre opzioni di stampa', 'pt': 'Mais opções de impressão', 'nl': 'Meer afdrukopties',
                              'pl': 'Więcej opcji drukowania', 'ru': 'Другие параметры печати', 'tr': 'Diğer yazdırma seçenekleri'},
    'E-Mail-Konten verwalten …': {'en': 'Manage e-mail accounts …', 'fr': 'Gérer les comptes e-mail …',
                                  'es': 'Administrar cuentas de correo …', 'it': 'Gestisci account e-mail …',
                                  'pt': 'Gerir contas de e-mail …', 'nl': 'E-mailaccounts beheren …',
                                  'pl': 'Zarządzaj kontami e-mail …', 'ru': 'Управление почтовыми ящиками …',
                                  'tr': 'E-posta hesaplarını yönet …'},
    'Strg': {'en': 'Ctrl', 'fr': 'Ctrl', 'es': 'Ctrl', 'it': 'Ctrl', 'pt': 'Ctrl', 'nl': 'Ctrl', 'pl': 'Ctrl', 'ru': 'Ctrl', 'tr': 'Ctrl'},
    'Noch kein E-Mail-Konto verbunden.\nOben rechts auf „Anmelden“ oder „E-Mail-Konten …“ klicken.': {
        'en': 'No e-mail account connected yet.\nClick “Sign in” or “Email accounts …” at the top right.',
        'fr': "Aucun compte e-mail connecté.\nCliquez en haut à droite sur « Se connecter » ou « Comptes e-mail … ».",
        'es': 'Todavía no hay ninguna cuenta de correo conectada.\nHaga clic arriba a la derecha en «Iniciar sesión» o «Cuentas de correo …».',
        'it': 'Nessun account e-mail collegato.\nFare clic in alto a destra su «Accedi» o «Account e-mail …».',
        'pt': 'Ainda não há nenhuma conta de e-mail ligada.\nClique em cima à direita em «Iniciar sessão» ou «Contas de e-mail …».',
        'nl': 'Nog geen e-mailaccount gekoppeld.\nKlik rechtsboven op „Aanmelden” of „E-mailaccounts …”.',
        'pl': 'Nie połączono jeszcze konta e-mail.\nKliknij w prawym górnym rogu „Zaloguj” lub „Konta e-mail …”.',
        'ru': 'Почтовый ящик ещё не подключён.\nНажмите справа вверху «Войти» или «Почтовые ящики …».',
        'tr': 'Henüz bağlı e-posta hesabı yok.\nSağ üstte “Giriş yap” veya “E-posta hesapları …” düğmesine tıklayın.'},
    'Keine Anhänge im gewählten Zeitraum.\nZeitraum vergrößern oder E-Mails jetzt abrufen (F5).': {
        'en': 'No attachments in the selected period.\nExtend the period or fetch e-mails now (F5).',
        'fr': 'Aucune pièce jointe sur la période choisie.\nAllongez la période ou relevez les e-mails maintenant (F5).',
        'es': 'No hay adjuntos en el periodo elegido.\nAmplíe el periodo o recupere los correos ahora (F5).',
        'it': 'Nessun allegato nel periodo scelto.\nAmpliare il periodo o scaricare ora le e-mail (F5).',
        'pt': 'Não há anexos no período escolhido.\nAlargue o período ou obtenha os e-mails agora (F5).',
        'nl': 'Geen bijlagen in de gekozen periode.\nVergroot de periode of haal de e-mails nu op (F5).',
        'pl': 'Brak załączników w wybranym okresie.\nWydłuż okres lub pobierz e-maile teraz (F5).',
        'ru': 'За выбранный период вложений нет.\nУвеличьте период или получите письма сейчас (F5).',
        'tr': 'Seçilen dönemde ek yok.\nDönemi uzatın veya e-postaları şimdi alın (F5).'},
    'Keine Anhänge passen zu Suche und Filter.\nSuchfeld leeren oder weitere Dateitypen anhaken.': {
        'en': 'No attachments match the search and filters.\nClear the search box or tick more file types.',
        'fr': 'Aucune pièce jointe ne correspond à la recherche et aux filtres.\nVidez le champ de recherche ou cochez d\'autres types de fichiers.',
        'es': 'Ningún adjunto coincide con la búsqueda y los filtros.\nVacíe el campo de búsqueda o marque más tipos de archivo.',
        'it': 'Nessun allegato corrisponde alla ricerca e ai filtri.\nSvuotare il campo di ricerca o selezionare altri tipi di file.',
        'pt': 'Nenhum anexo corresponde à pesquisa e aos filtros.\nLimpe o campo de pesquisa ou marque mais tipos de ficheiro.',
        'nl': 'Geen bijlagen passen bij zoekopdracht en filters.\nMaak het zoekveld leeg of vink meer bestandstypen aan.',
        'pl': 'Żaden załącznik nie pasuje do wyszukiwania i filtrów.\nWyczyść pole wyszukiwania lub zaznacz więcej typów plików.',
        'ru': 'Нет вложений, подходящих под поиск и фильтры.\nОчистите поле поиска или отметьте больше типов файлов.',
        'tr': 'Arama ve filtrelerle eşleşen ek yok.\nArama kutusunu temizleyin veya daha fazla dosya türü işaretleyin.'},
    'Wirklich {n} Anhänge mit insgesamt {seiten} Seiten drucken?': {
        'en': 'Really print {n} attachments with {seiten} pages in total?',
        'fr': 'Vraiment imprimer {n} pièces jointes, soit {seiten} pages au total ?',
        'es': '¿Imprimir realmente {n} adjuntos con {seiten} páginas en total?',
        'it': 'Stampare davvero {n} allegati per un totale di {seiten} pagine?',
        'pt': 'Imprimir mesmo {n} anexos com {seiten} páginas no total?',
        'nl': 'Echt {n} bijlagen met in totaal {seiten} pagina\'s afdrukken?',
        'pl': 'Na pewno wydrukować {n} załączników, łącznie {seiten} stron?',
        'ru': 'Действительно напечатать вложения ({n}), всего страниц: {seiten}?',
        'tr': 'Toplam {seiten} sayfalık {n} ek gerçekten yazdırılsın mı?'},
    'Wirklich {n} Anhänge mit mindestens {seiten} Seiten drucken?': {
        'en': 'Really print {n} attachments with at least {seiten} pages?',
        'fr': 'Vraiment imprimer {n} pièces jointes, soit au moins {seiten} pages ?',
        'es': '¿Imprimir realmente {n} adjuntos con al menos {seiten} páginas?',
        'it': 'Stampare davvero {n} allegati con almeno {seiten} pagine?',
        'pt': 'Imprimir mesmo {n} anexos com pelo menos {seiten} páginas?',
        'nl': 'Echt {n} bijlagen met minstens {seiten} pagina\'s afdrukken?',
        'pl': 'Na pewno wydrukować {n} załączników, co najmniej {seiten} stron?',
        'ru': 'Действительно напечатать вложения ({n}), не менее {seiten} страниц?',
        'tr': 'En az {seiten} sayfalık {n} ek gerçekten yazdırılsın mı?'},
    'Tastenkürzel': {'en': 'Keyboard shortcuts', 'fr': 'Raccourcis clavier', 'es': 'Atajos de teclado', 'it': 'Scorciatoie da tastiera',
                     'pt': 'Atalhos de teclado', 'nl': 'Sneltoetsen', 'pl': 'Skróty klawiaturowe', 'ru': 'Сочетания клавиш', 'tr': 'Klavye kısayolları'},
}
try:
    for _de, _tr in _V391_TR.items():
        for _lang, _txt in _tr.items():
            sprachen.TR.setdefault(_lang, {}).setdefault(_de, _txt)
except Exception:
    pass

_V391_MANUAL = {
    'de': ['Strg+P: angehakte Anhänge drucken · F5: E-Mails abrufen · Strg+F: Suchfeld',
           'Leertaste: markierte Zeilen an- bzw. abhaken · Entf: aus der Liste entfernen · F1: diese Anleitung'],
    'en': ['Ctrl+P: print ticked attachments · F5: fetch e-mails · Ctrl+F: search box',
           'Space: tick or untick the selected rows · Del: remove from the list · F1: this manual'],
    'fr': ['Ctrl+P : imprimer les pièces jointes cochées · F5 : relever les e-mails · Ctrl+F : champ de recherche',
           'Espace : cocher ou décocher les lignes sélectionnées · Suppr : retirer de la liste · F1 : ce mode d\'emploi'],
    'es': ['Ctrl+P: imprimir los adjuntos marcados · F5: recuperar correos · Ctrl+F: campo de búsqueda',
           'Espacio: marcar o desmarcar las filas seleccionadas · Supr: quitar de la lista · F1: este manual'],
    'it': ['Ctrl+P: stampa gli allegati selezionati · F5: scarica le e-mail · Ctrl+F: campo di ricerca',
           'Spazio: seleziona o deseleziona le righe evidenziate · Canc: rimuovi dall\'elenco · F1: questo manuale'],
    'pt': ['Ctrl+P: imprimir os anexos marcados · F5: obter e-mails · Ctrl+F: campo de pesquisa',
           'Espaço: marcar ou desmarcar as linhas selecionadas · Del: remover da lista · F1: este manual'],
    'nl': ['Ctrl+P: aangevinkte bijlagen afdrukken · F5: e-mails ophalen · Ctrl+F: zoekveld',
           'Spatie: geselecteerde rijen aan- of uitvinken · Del: uit de lijst verwijderen · F1: deze handleiding'],
    'pl': ['Ctrl+P: drukuj zaznaczone załączniki · F5: pobierz e-maile · Ctrl+F: pole wyszukiwania',
           'Spacja: zaznacz lub odznacz wybrane wiersze · Del: usuń z listy · F1: ta instrukcja'],
    'ru': ['Ctrl+P: напечатать отмеченные вложения · F5: получить письма · Ctrl+F: поле поиска',
           'Пробел: отметить или снять отметку у выделенных строк · Del: убрать из списка · F1: это руководство'],
    'tr': ['Ctrl+P: işaretli ekleri yazdır · F5: e-postaları al · Ctrl+F: arama kutusu',
           'Boşluk: seçili satırları işaretle veya işareti kaldır · Del: listeden kaldır · F1: bu kılavuz'],
}
try:
    for _l, _b in _V391_MANUAL.items():
        if _l in sprachen.MANUAL:
            sprachen.MANUAL[_l].append((_V391_TR['Tastenkürzel'].get(_l, 'Tastenkürzel'), _b))
except Exception:
    traceback.print_exc()

_BIG_PAGES = 30
_BIG_ITEMS = 20


def _key_text(seq):
    return seq.replace('Ctrl', _('Strg'))


def _with_key(widget, seq):
    tip = widget.toolTip() or widget.text().replace('&', '')
    if seq not in tip and _key_text(seq) not in tip:
        widget.setToolTip(f'{tip} ({_key_text(seq)})')


def _multi_accounts():
    try:
        return any(_extra_configured(n) for n in range(2, MAX_ACCOUNTS + 1))
    except Exception:
        return False


def _update_konto_col(win):
    col = getattr(win, '_konto_col', None)
    if col is None:
        return
    try:
        win.table.setColumnHidden(col, not _multi_accounts())
    except Exception:
        pass


def _update_empty_hint(win):
    lbl = getattr(win, '_empty_hint', None)
    if lbl is None:
        return
    t = win.table
    if t.rowCount() > 0:
        lbl.hide()
        return
    g = getattr(win, 'gmail', None)
    connected = bool(g is not None and getattr(g, 'connected', False))
    if not connected and not getattr(win, 'all_items', None):
        txt = _('Noch kein E-Mail-Konto verbunden.\nOben rechts auf „Anmelden“ oder „E-Mail-Konten …“ klicken.')
    elif getattr(win, 'all_items', None):
        txt = _('Keine Anhänge passen zu Suche und Filter.\nSuchfeld leeren oder weitere Dateitypen anhaken.')
    else:
        txt = _('Keine Anhänge im gewählten Zeitraum.\nZeitraum vergrößern oder E-Mails jetzt abrufen (F5).')
    lbl.setText(txt)
    pal = lbl.palette()
    pal.setColor(QPalette.WindowText, t.palette().color(QPalette.PlaceholderText))
    lbl.setPalette(pal)
    vp = t.viewport()
    lbl.setGeometry(0, 0, vp.width(), vp.height())
    lbl.show()
    lbl.raise_()


_refresh_table_391_prev = MainWindow.refresh_table


def _refresh_table_391(self, *args, **kwargs):
    res = _refresh_table_391_prev(self, *args, **kwargs)
    try:
        _update_konto_col(self)
        _update_empty_hint(self)
        _fit_type_col(self)
    except Exception:
        traceback.print_exc()
    return res


MainWindow.refresh_table = _refresh_table_391


class _ViewportWatcher(QObject):
    def __init__(self, win):
        super().__init__(win)
        self.win = win

    def eventFilter(self, obj, ev):
        if ev.type() == ev.Type.Resize:
            QTimer.singleShot(0, lambda: _update_empty_hint(self.win))
        return False


def _toggle_selected(win):
    t = win.table
    rows = sorted({i.row() for i in t.selectedIndexes()})
    if not rows and t.currentRow() >= 0:
        rows = [t.currentRow()]
    its = [t.item(r, 0) for r in rows if t.item(r, 0) is not None]
    if not its:
        return
    new = Qt.Unchecked if all(it.checkState() == Qt.Checked for it in its) else Qt.Checked
    for it in its:
        it.setCheckState(new)


def _refresh_shortcut(win):
    b = getattr(win, 'btn_refresh', None)
    if b is None or b.isEnabled():
        win.on_refresh()


_on_print_391_prev = MainWindow.on_print


def _on_print_391(self, *args, **kwargs):
    try:
        items = self.target_items()
        if len(items) > 1:
            total, unknown = 0, False
            for a in items:
                n = None
                try:
                    n = _pages_of(self, a)
                except Exception:
                    n = None
                if n:
                    total += int(n)
                else:
                    total += 1
                    unknown = True
            if total >= _BIG_PAGES or len(items) >= _BIG_ITEMS:
                txt = (_('Wirklich {n} Anhänge mit mindestens {seiten} Seiten drucken?') if unknown
                       else _('Wirklich {n} Anhänge mit insgesamt {seiten} Seiten drucken?')).format(n=len(items), seiten=total)
                if QMessageBox.question(self, APP_NAME, txt, QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
                    self.status(_('Drucken abgebrochen.'))
                    return
    except Exception:
        traceback.print_exc()
    return _on_print_391_prev(self, *args, **kwargs)


MainWindow.on_print = _on_print_391

_save_settings_391_prev = MainWindow.save_settings


def _save_settings_391(self, *args, **kwargs):
    cmb = getattr(self, 'cmb_color', None)
    if cmb is not None:
        self.settings['druck_farbe'] = cmb.currentIndex()
    return _save_settings_391_prev(self, *args, **kwargs)


MainWindow.save_settings = _save_settings_391

_init_391b_orig = MainWindow.__init__


def _init_391b(self, *args, **kwargs):
    _init_391b_orig(self, *args, **kwargs)
    # 1 Farbwahl merken
    try:
        idx = int(self.settings.get('druck_farbe', 0) or 0)
        self.cmb_color.setCurrentIndex(idx if idx in (0, 1) else 0)
        self.cmb_color.currentIndexChanged.connect(lambda _i: self.save_settings())
    except Exception:
        traceback.print_exc()
    # 2 Begriffe
    try:
        self.btn_delete.setText(_('Aus Liste entfernen'))
        self.btn_print.setText(_('Angehakte drucken'))
        for act in self.table.actions():
            if act.text() == _('Aus Liste entfernen'):
                try:
                    act.triggered.disconnect()
                except Exception:
                    pass
                act.triggered.connect(lambda _c=False: self.on_delete(prefer_selection=True))
    except Exception:
        traceback.print_exc()
    # 3 Tastenkürzel
    try:
        sc = QShortcut(QKeySequence('Ctrl+P'), self)
        sc.activated.connect(self.on_print)
        _with_key(self.btn_print, 'Ctrl+P')
        sc = QShortcut(QKeySequence(Qt.Key_F5), self)
        sc.activated.connect(lambda: _refresh_shortcut(self))
        _with_key(self.btn_refresh, 'F5')
        sc = QShortcut(QKeySequence('Ctrl+F'), self)
        sc.activated.connect(lambda: (self.ed_search.setFocus(), self.ed_search.selectAll()))
        self.ed_search.setPlaceholderText(self.ed_search.placeholderText().rstrip(' .…') + f' … ({_key_text("Ctrl+F")})'
                                          if self.ed_search.placeholderText() else '')
        sc = QShortcut(QKeySequence(Qt.Key_Space), self.table)
        sc.setContext(Qt.WidgetWithChildrenShortcut)
        sc.activated.connect(lambda: _toggle_selected(self))
    except Exception:
        traceback.print_exc()
    # 4 Optionen-Menü in der Druckleiste
    try:
        lay = self.btn_print.parentWidget().layout()
        btn = QPushButton(_('Optionen') + ' ▾')
        btn.setToolTip(_('Weitere Druckoptionen'))
        menu = QMenu(btn)
        for cb in (getattr(self, 'cb_header_print', None), self.cb_dialog):
            if cb is None:
                continue
            a = QAction(cb.text(), menu)
            a.setCheckable(True)
            a.setChecked(cb.isChecked())
            a.setToolTip(cb.toolTip())
            a.toggled.connect(cb.setChecked)
            cb.toggled.connect(a.setChecked)
            menu.addAction(a)
            cb.hide()
        menu.setToolTipsVisible(True)
        btn.clicked.connect(lambda _c=False, b=btn, m=menu: m.exec(b.mapToGlobal(b.rect().bottomLeft())))
        self.btn_options = btn
        self.menu_options = menu
        anchor = getattr(self, 'btn_ablage', None) or self.btn_print
        lay.insertWidget(lay.indexOf(anchor), btn)
    except Exception:
        traceback.print_exc()
    # 5 Menü „Datei“: ein Eintrag für die Konten
    try:
        for m in self.menuBar().actions():
            menu = m.menu()
            if menu is None or m.text() != _('&Datei'):
                continue
            for a in list(menu.actions()):
                if a.text() == _('E-Mail-Konto einrichten …'):
                    menu.removeAction(a)
                elif a.text() == _('E-Mail-Konten …'):
                    a.setText(_('E-Mail-Konten verwalten …'))
    except Exception:
        traceback.print_exc()
    # 6 + 7 Spalte „Konto“, Hinweis bei leerer Liste
    try:
        lbl = QLabel(self.table.viewport())
        lbl.setAlignment(Qt.AlignCenter)
        lbl.setWordWrap(True)
        lbl.setStyleSheet('font-size: 11pt; background: transparent;')
        lbl.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self._empty_hint = lbl
        self._vp_watch = _ViewportWatcher(self)
        self.table.viewport().installEventFilter(self._vp_watch)
        _update_konto_col(self)
        _update_empty_hint(self)
    except Exception:
        traceback.print_exc()


MainWindow.__init__ = _init_391b


def _fit_type_col(win):
    """Spalte „Typ“ breit genug für „XRechnung“ (sonst „XRech…“)."""
    try:
        t = win.table
        for c in range(t.columnCount()):
            h = t.horizontalHeaderItem(c)
            if h is not None and h.text() == _('Typ'):
                need = t.fontMetrics().horizontalAdvance(_(XR)) + 22
                if t.columnWidth(c) < need:
                    t.setColumnWidth(c, need)
                break
    except Exception:
        pass


# ---- 3.9.2: Darstellung ------------------------------------------------------------
#  * Kästchen werden auch bei Windows-Skalierung (125 %, 150 % …) vollständig gezeigt
#  * Lizenzfenster ohne große Lücke, Kontenfenster sauber ausgerichtet
#  * Bedienungsanleitung nennt den Knopf „Angehakte drucken“

def _fix_manual_392():
    try:
        for lang, secs in sprachen.MANUAL.items():
            alt = sprachen.TR.get(lang, {}).get('Markierte drucken', 'Markierte drucken') if lang != 'de' else 'Markierte drucken'
            neu = sprachen.TR.get(lang, {}).get('Angehakte drucken', 'Angehakte drucken') if lang != 'de' else 'Angehakte drucken'
            if not alt or alt == neu:
                continue
            for i, (head, bullets) in enumerate(secs):
                secs[i] = (head, [b.replace(alt, neu) for b in bullets])
    except Exception:
        traceback.print_exc()


_fix_manual_392()
try:
    for _i, (_h, _b) in enumerate(sprachen.MANUAL.get('de', [])):
        sprachen.MANUAL['de'][_i] = (_h, [x.replace(
            'Zum Markieren genügt ein Klick auf die Zeile, Sie müssen nicht genau ins Kästchen treffen. Ein zweiter Klick hebt die Markierung wieder auf. „Alle auswählen“ markiert alle Einträge.',
            'Zum Anhaken genügt ein Klick auf die Zeile, Sie müssen nicht genau ins Kästchen treffen. Ein zweiter Klick nimmt den Haken wieder weg. „Alle auswählen“ hakt alle Einträge an.') for x in _b])
except Exception:
    traceback.print_exc()

_lic_dlg_init_391 = LicenseDialog.__init__


def _lic_dlg_init_392(self, *args, **kwargs):
    _lic_dlg_init_391(self, *args, **kwargs)
    try:
        lay = self.layout()
        lay.insertStretch(max(0, lay.count() - 1), 1)
    except Exception:
        traceback.print_exc()


LicenseDialog.__init__ = _lic_dlg_init_392

_accounts_init_391 = AccountsDialog.__init__


def _accounts_init_392(self, *args, **kwargs):
    _accounts_init_391(self, *args, **kwargs)
    try:
        g = self.grid
        for i in range(g.count()):
            it = g.itemAt(i)
            wdg = it.widget() if it is not None else None
            if isinstance(wdg, (QLabel, QPushButton)):
                g.setAlignment(wdg, Qt.AlignVCenter)
    except Exception:
        traceback.print_exc()


AccountsDialog.__init__ = _accounts_init_392


# ---- 3.9.5: Spalte „Betreff“ in der Breite veränderbar -------------------------------
#  Bisher war „Betreff“ auf „Strecken“ gestellt und ließ sich nicht mit der Maus
#  ziehen. Jetzt sind alle Spalten frei einstellbar; die letzte sichtbare Spalte
#  füllt den restlichen Platz, damit rechts keine Lücke bleibt.

_COL_BETREFF = 3
_W_BETREFF = 300


def _fix_header_395(win):
    t = win.table
    hh = t.horizontalHeader()
    w = t.columnWidth(_COL_BETREFF)
    hh.setSectionResizeMode(_COL_BETREFF, QHeaderView.Interactive)
    for c in range(t.columnCount()):
        if c != 0 and hh.sectionResizeMode(c) == QHeaderView.Stretch:
            hh.setSectionResizeMode(c, QHeaderView.Interactive)
    hh.setStretchLastSection(True)
    hh.setMinimumSectionSize(max(hh.minimumSectionSize(), 40))
    if w < 120 or w > 900:
        w = _W_BETREFF
    t.setColumnWidth(_COL_BETREFF, w)


_init_395_prev = MainWindow.__init__


def _init_395(self, *args, **kwargs):
    _init_395_prev(self, *args, **kwargs)
    try:
        _fix_header_395(self)
        self._hdr_save_timer = QTimer(self)
        self._hdr_save_timer.setSingleShot(True)
        self._hdr_save_timer.setInterval(600)
        self._hdr_save_timer.timeout.connect(self.save_settings)
        self.table.horizontalHeader().sectionResized.connect(
            lambda *_a: self._hdr_save_timer.start())
    except Exception:
        traceback.print_exc()


MainWindow.__init__ = _init_395


# ---- 3.9.5: „Abmelden“ trennt alle E-Mail-Konten vollständig --------------------------
#  Bisher wurde nur das Passwort gelöscht; Adresse und Server blieben stehen, und unter
#  „E-Mail-Konten“ erschien das Hauptkonto weiter als eingerichtet.

_V395_TR = {
    'Wirklich abmelden?\n\nAlle E-Mail-Konten werden getrennt und die gespeicherten Zugangsdaten gelöscht. Die Anhang-Liste und bereits abgelegte Dateien bleiben erhalten.': {
        'en': 'Really sign out?\n\nAll e-mail accounts will be disconnected and the saved credentials deleted. The attachment list and files already filed are kept.',
        'fr': 'Vraiment se déconnecter ?\n\nTous les comptes e-mail seront déconnectés et les identifiants enregistrés supprimés. La liste des pièces jointes et les fichiers déjà classés sont conservés.',
        'es': '¿Cerrar sesión de verdad?\n\nSe desconectarán todas las cuentas de correo y se borrarán las credenciales guardadas. La lista de adjuntos y los archivos ya archivados se conservan.',
        'it': 'Disconnettersi davvero?\n\nTutti gli account e-mail verranno scollegati e le credenziali salvate eliminate. L\'elenco degli allegati e i file già archiviati restano.',
        'pt': 'Terminar sessão mesmo?\n\nTodas as contas de e-mail serão desligadas e as credenciais guardadas eliminadas. A lista de anexos e os ficheiros já arquivados mantêm-se.',
        'nl': 'Echt afmelden?\n\nAlle e-mailaccounts worden losgekoppeld en de opgeslagen inloggegevens verwijderd. De bijlagenlijst en al gearchiveerde bestanden blijven bewaard.',
        'pl': 'Na pewno wylogować?\n\nWszystkie konta e-mail zostaną odłączone, a zapisane dane logowania usunięte. Lista załączników i już zarchiwizowane pliki pozostaną.',
        'ru': 'Действительно выйти?\n\nВсе почтовые учётные записи будут отключены, а сохранённые данные для входа удалены. Список вложений и уже сохранённые файлы останутся.',
        'tr': 'Gerçekten oturum kapatılsın mı?\n\nTüm e-posta hesaplarının bağlantısı kesilir ve kayıtlı giriş bilgileri silinir. Ek listesi ve arşivlenmiş dosyalar korunur.'},
    'Abgemeldet. Alle E-Mail-Konten wurden getrennt.': {
        'en': 'Signed out. All e-mail accounts have been disconnected.',
        'fr': 'Déconnecté. Tous les comptes e-mail ont été déconnectés.',
        'es': 'Sesión cerrada. Se han desconectado todas las cuentas de correo.',
        'it': 'Disconnesso. Tutti gli account e-mail sono stati scollegati.',
        'pt': 'Sessão terminada. Todas as contas de e-mail foram desligadas.',
        'nl': 'Afgemeld. Alle e-mailaccounts zijn losgekoppeld.',
        'pl': 'Wylogowano. Wszystkie konta e-mail zostały odłączone.',
        'ru': 'Выход выполнен. Все почтовые учётные записи отключены.',
        'tr': 'Oturum kapatıldı. Tüm e-posta hesaplarının bağlantısı kesildi.'},
}
try:
    for _de, _tr in _V395_TR.items():
        for _lang, _txt in _tr.items():
            sprachen.TR.setdefault(_lang, {}).setdefault(_de, _txt)
except Exception:
    pass


def _disconnect_all_accounts_395(win):
    g = getattr(win, 'gmail', None)
    if g is not None:
        for b in [getattr(g, 'primary', g)] + list(getattr(g, 'extras', []) or []):
            try:
                b.close()
            except Exception:
                pass
            for attr, val in (('email', None), ('service', None)):
                if hasattr(b, attr):
                    try:
                        setattr(b, attr, val)
                    except Exception:
                        pass
        if hasattr(g, 'extras'):
            g.extras = []
        if hasattr(g, 'errors'):
            g.errors = {}
    files = [account_file_n(n) for n in range(1, MAX_ACCOUNTS + 1)] + [TOKEN_FILE()]
    for f in files:
        try:
            os.remove(f)
        except FileNotFoundError:
            pass
        except Exception:
            traceback.print_exc()
    try:
        _ms_token_cache.clear()
    except Exception:
        pass


def _on_logout_395(self):
    if QMessageBox.question(self, APP_NAME, _('Wirklich abmelden?\n\nAlle E-Mail-Konten werden getrennt und die gespeicherten Zugangsdaten gelöscht. Die Anhang-Liste und bereits abgelegte Dateien bleiben erhalten.')) != QMessageBox.Yes:
        return
    try:
        self.timer.stop()
    except Exception:
        pass
    _disconnect_all_accounts_395(self)
    self.lbl_account.setText(_("Nicht angemeldet"))
    self.status(_('Abgemeldet. Alle E-Mail-Konten wurden getrennt.'))
    try:
        self.update_buttons()
        _update_konto_col(self)
        _update_empty_hint(self)
    except Exception:
        traceback.print_exc()


MainWindow.on_logout = _on_logout_395


# ---- 3.9.5: Erklärung zu „Druckdialog anzeigen“ ------------------------------------

_TIP_DIALOG_395 = ('Öffnet vor jedem Druck das Druckfenster von Windows. Dort können Sie z. B. Seitenbereich, '
                   'Papierfach, Papierformat oder Druckqualität einstellen.\n'
                   'Ohne Haken wird sofort mit Drucker, Kopien, Farbe und Beidseitig aus der Leiste unten gedruckt.')
_V395_TR[_TIP_DIALOG_395] = {
    'en': 'Opens the Windows print dialog before every print job. There you can set e.g. page range, paper tray, paper size or print quality.\nUnticked, printing starts right away with the printer, copies, colour and duplex settings from the bar below.',
    'fr': "Ouvre la fenêtre d'impression de Windows avant chaque impression. Vous pouvez y régler p. ex. les pages, le bac, le format du papier ou la qualité.\nSans coche, l'impression démarre aussitôt avec l'imprimante, les copies, la couleur et le recto verso de la barre ci-dessous.",
    'es': 'Abre el cuadro de impresión de Windows antes de cada impresión. Allí puede ajustar, p. ej., el intervalo de páginas, la bandeja, el tamaño del papel o la calidad.\nSin marcar, se imprime de inmediato con la impresora, las copias, el color y la impresión a doble cara de la barra inferior.',
    'it': 'Apre la finestra di stampa di Windows prima di ogni stampa. Lì si possono impostare ad es. intervallo di pagine, cassetto, formato carta o qualità.\nSenza spunta si stampa subito con stampante, copie, colore e fronte/retro della barra in basso.',
    'pt': 'Abre a janela de impressão do Windows antes de cada impressão. Aí pode definir, p. ex., intervalo de páginas, tabuleiro, formato do papel ou qualidade.\nSem visto, imprime logo com a impressora, cópias, cor e frente e verso da barra abaixo.',
    'nl': 'Opent vóór elke afdruk het afdrukvenster van Windows. Daar kunt u bijv. paginabereik, papierlade, papierformaat of afdrukkwaliteit instellen.\nZonder vinkje wordt direct afgedrukt met printer, kopieën, kleur en dubbelzijdig uit de balk hieronder.',
    'pl': 'Przed każdym drukowaniem otwiera okno drukowania systemu Windows. Można tam ustawić np. zakres stron, podajnik, format papieru lub jakość.\nBez zaznaczenia drukowanie rusza od razu z drukarką, kopiami, kolorem i dwustronnością z paska poniżej.',
    'ru': 'Перед каждой печатью открывает окно печати Windows. Там можно задать, например, диапазон страниц, лоток, формат бумаги или качество.\nБез отметки печать начинается сразу с принтером, копиями, цветом и двусторонней печатью из панели ниже.',
    'tr': 'Her yazdırmadan önce Windows yazdırma penceresini açar. Orada ör. sayfa aralığı, kâğıt tepsisi, kâğıt boyutu veya baskı kalitesi ayarlanabilir.\nİşaretsizse, aşağıdaki çubuktaki yazıcı, kopya, renk ve çift taraflı ayarlarıyla hemen yazdırılır.',
}
try:
    for _lang, _txt in _V395_TR[_TIP_DIALOG_395].items():
        sprachen.TR.setdefault(_lang, {}).setdefault(_TIP_DIALOG_395, _txt)
except Exception:
    pass


_init_395b_prev = MainWindow.__init__


def _init_395b(self, *args, **kwargs):
    _init_395b_prev(self, *args, **kwargs)
    try:
        tip = _(_TIP_DIALOG_395)
        self.cb_dialog.setToolTip(tip)
        m = getattr(self, 'menu_options', None)
        if m is not None:
            for a in m.actions():
                if a.text() == self.cb_dialog.text():
                    a.setToolTip(tip)
                    a.setStatusTip(tip)
    except Exception:
        traceback.print_exc()


MainWindow.__init__ = _init_395b

# ===========================================================================
# 3.10: Ausrichtung (Automatisch / Hochformat / Querformat), schlankere
#       Druckleiste („Drucken“), Copyshop-Erweiterung (Aufträge vom Handy
#       über PrintPilot Upload)
# ===========================================================================
import hashlib as _hl310
import re as _re310
import urllib.parse as _up310
import urllib.request as _ur310
import urllib.error as _ue310

_AUSRICHTUNGEN = (('auto', 'Automatisch'), ('hoch', 'Hochformat'), ('quer', 'Querformat'))
_ORIENT_310 = {}                      # 'next': Ausrichtung für den nächsten print_files-Aufruf

_TIP_ORIENT_310 = ('Automatisch: Jede Seite wird so gedreht, dass sie das Blatt am besten ausfüllt.\n'
                   'Hochformat / Querformat: Das Blatt wird immer in dieser Ausrichtung bedruckt.')
_TIP_PRINT_310 = 'Druckt alle angehakten Anhänge (oder die markierten Zeilen).'


_V310_TR = {
    'en': {
        'API-Schlüssel:': 'API key:',
        'Abgelaufen': 'Expired',
        'Aufträge, die Kunden per QR-Code vom Handy gesendet haben': 'Jobs that customers sent from their phone via QR code',
        'Ausrichtung:': 'Orientation:',
        'Automatisch': 'Automatic',
        'Beidseitig': 'Double-sided',
        'Bitte eine gültige https-Adresse eingeben.': 'Please enter a valid https address.',
        'Bitte zuerst einen Auftrag mit vorhandenen Dateien auswählen.': 'Please select a job whose files are still available first.',
        'Copyshop': 'Copy shop',
        'Copyshop – Aufträge vom Handy': 'Copy shop – jobs from phones',
        'Copyshop-Auftrag {nummer} gedruckt ({seiten} Seiten).': 'Copy shop job {nummer} printed ({seiten} pages).',
        'Copyshop-Auftrag {nummer} konnte nicht gedruckt werden.': 'Copy shop job {nummer} could not be printed.',
        'Copyshop-Auftrag {nummer} konnte nicht gedruckt werden:': 'Copy shop job {nummer} could not be printed:',
        'Copyshop-Auftrag {nummer}: drucke {datei} …': 'Copy shop job {nummer}: printing {datei} …',
        'Copyshop-Aufträge …': 'Copy shop jobs …',
        'Copyshop-Erweiterung': 'Copy shop extension',
        'Copyshop-Erweiterung einschalten': 'Enable copy shop extension',
        'Datei ist zu groß.': 'File is too large.',
        'Dateien': 'Files',
        'Dateien gelöscht': 'Files deleted',
        'Der API-Schlüssel beginnt mit „ppu_“. Sie finden ihn im Shop-Bereich der Web-Anwendung unter Einstellungen.': 'The API key starts with “ppu_”. You will find it in the shop area of the web app under Settings.',
        'Druck wurde unterbrochen.': 'Printing was interrupted.',
        'Druckaufträge, die Kunden per QR-Code vom Handy senden (PrintPilot Upload), erscheinen in einem eigenen Fenster und werden mit den Einstellungen des Kunden gedruckt.': 'Print jobs that customers send from their phone via QR code (PrintPilot Upload) appear in a separate window and are printed with the customer’s settings.',
        'Druckeinstellungen': 'Print settings',
        'Druckt die markierten Aufträge mit den Einstellungen des Kunden.': 'Prints the selected jobs with the customer’s settings.',
        'Eingang': 'Received',
        'Einseitig': 'Single-sided',
        'Fehler': 'Error',
        'Hochformat': 'Portrait',
        'Jetzt abrufen': 'Check now',
        'Keine Verbindung:': 'No connection:',
        'Keine gültige Lizenz – bitte Lizenz prüfen.': 'No valid licence – please check your licence.',
        'Kundendateien werden {n} Minuten nach dem Druck auch auf diesem PC gelöscht – sofort, wenn der Kunde sie löscht.': 'Customer files are also deleted from this PC {n} minutes after printing – immediately if the customer deletes them.',
        'Neu': 'New',
        'Neue Aufträge automatisch drucken': 'Print new jobs automatically',
        'Neuer Copyshop-Auftrag: {nummern}': 'New copy shop job: {nummern}',
        'Noch keine Zugangsdaten eingetragen: Einstellungen → Copyshop-Erweiterung.': 'No access data entered yet: Settings → Copy shop extension.',
        'Prüfsumme stimmt nicht – Datei wurde unvollständig übertragen.': 'Checksum mismatch – the file was transferred incompletely.',
        'Querformat': 'Landscape',
        'Seiten': 'Pages',
        'Server-Adresse oder API-Schlüssel ungültig.': 'Server address or API key invalid.',
        'Server-Adresse:': 'Server address:',
        'Status': 'Status',
        'Unerwartete Antwort vom Server.': 'Unexpected response from the server.',
        'Verbinde …': 'Connecting …',
        'Verbindung fehlgeschlagen:': 'Connection failed:',
        'Verbindung testen': 'Test connection',
        'Verbunden mit „{name}“ · zuletzt geprüft {zeit}': 'Connected to “{name}” · last checked {zeit}',
        'Verbunden mit „{name}“.': 'Connected to “{name}”.',
        'Vom Kunden gelöscht': 'Deleted by customer',
        'Wird gedruckt': 'Printing',
        'gespeichert – zum Ändern neu eingeben': 'saved – enter again to change',
        '{n} Auftrag/Aufträge wurden noch nicht gedruckt. Trotzdem aus der Liste entfernen und die Dateien auf diesem PC löschen?': '{n} job(s) have not been printed yet. Remove them from the list anyway and delete the files on this PC?',
        '{n} gedruckt': '{n} printed',
        'Automatisch: Jede Seite wird so gedreht, dass sie das Blatt am besten ausfüllt.\nHochformat / Querformat: Das Blatt wird immer in dieser Ausrichtung bedruckt.': 'Automatic: each page is rotated so that it fills the sheet best.\nPortrait / Landscape: the sheet is always printed in this orientation.',
        'Druckt alle angehakten Anhänge (oder die markierten Zeilen).': 'Prints all ticked attachments (or the selected rows).',
    },
    'fr': {
        'API-Schlüssel:': 'Clé API :',
        'Abgelaufen': 'Expiré',
        'Aufträge, die Kunden per QR-Code vom Handy gesendet haben': 'Commandes envoyées par les clients depuis leur téléphone via QR code',
        'Ausrichtung:': 'Orientation :',
        'Automatisch': 'Automatique',
        'Beidseitig': 'Recto verso',
        'Bitte eine gültige https-Adresse eingeben.': 'Veuillez saisir une adresse https valide.',
        'Bitte zuerst einen Auftrag mit vorhandenen Dateien auswählen.': 'Veuillez d’abord sélectionner une commande dont les fichiers sont encore disponibles.',
        'Copyshop': 'Copyshop',
        'Copyshop – Aufträge vom Handy': 'Copyshop – commandes depuis le téléphone',
        'Copyshop-Auftrag {nummer} gedruckt ({seiten} Seiten).': 'Commande {nummer} imprimée ({seiten} pages).',
        'Copyshop-Auftrag {nummer} konnte nicht gedruckt werden.': 'La commande {nummer} n’a pas pu être imprimée.',
        'Copyshop-Auftrag {nummer} konnte nicht gedruckt werden:': 'La commande {nummer} n’a pas pu être imprimée :',
        'Copyshop-Auftrag {nummer}: drucke {datei} …': 'Commande {nummer} : impression de {datei} …',
        'Copyshop-Aufträge …': 'Commandes Copyshop …',
        'Copyshop-Erweiterung': 'Extension Copyshop',
        'Copyshop-Erweiterung einschalten': 'Activer l’extension Copyshop',
        'Datei ist zu groß.': 'Le fichier est trop volumineux.',
        'Dateien': 'Fichiers',
        'Dateien gelöscht': 'Fichiers supprimés',
        'Der API-Schlüssel beginnt mit „ppu_“. Sie finden ihn im Shop-Bereich der Web-Anwendung unter Einstellungen.': 'La clé API commence par « ppu_ ». Vous la trouverez dans l’espace boutique de l’application web, sous Paramètres.',
        'Druck wurde unterbrochen.': 'L’impression a été interrompue.',
        'Druckaufträge, die Kunden per QR-Code vom Handy senden (PrintPilot Upload), erscheinen in einem eigenen Fenster und werden mit den Einstellungen des Kunden gedruckt.': 'Les travaux d’impression que les clients envoient depuis leur téléphone via QR code (PrintPilot Upload) apparaissent dans une fenêtre séparée et sont imprimés avec les réglages du client.',
        'Druckeinstellungen': 'Réglages d’impression',
        'Druckt die markierten Aufträge mit den Einstellungen des Kunden.': 'Imprime les commandes sélectionnées avec les réglages du client.',
        'Eingang': 'Reçue',
        'Einseitig': 'Recto',
        'Fehler': 'Erreur',
        'Hochformat': 'Portrait',
        'Jetzt abrufen': 'Vérifier maintenant',
        'Keine Verbindung:': 'Pas de connexion :',
        'Keine gültige Lizenz – bitte Lizenz prüfen.': 'Aucune licence valide – veuillez vérifier la licence.',
        'Kundendateien werden {n} Minuten nach dem Druck auch auf diesem PC gelöscht – sofort, wenn der Kunde sie löscht.': 'Les fichiers des clients sont aussi supprimés de ce PC {n} minutes après l’impression – immédiatement si le client les supprime.',
        'Neu': 'Nouveau',
        'Neue Aufträge automatisch drucken': 'Imprimer automatiquement les nouvelles commandes',
        'Neuer Copyshop-Auftrag: {nummern}': 'Nouvelle commande Copyshop : {nummern}',
        'Noch keine Zugangsdaten eingetragen: Einstellungen → Copyshop-Erweiterung.': 'Aucun identifiant saisi : Paramètres → Extension Copyshop.',
        'Prüfsumme stimmt nicht – Datei wurde unvollständig übertragen.': 'Somme de contrôle incorrecte – le fichier a été transmis de façon incomplète.',
        'Querformat': 'Paysage',
        'Seiten': 'Pages',
        'Server-Adresse oder API-Schlüssel ungültig.': 'Adresse du serveur ou clé API invalide.',
        'Server-Adresse:': 'Adresse du serveur :',
        'Status': 'Statut',
        'Unerwartete Antwort vom Server.': 'Réponse inattendue du serveur.',
        'Verbinde …': 'Connexion …',
        'Verbindung fehlgeschlagen:': 'Échec de la connexion :',
        'Verbindung testen': 'Tester la connexion',
        'Verbunden mit „{name}“ · zuletzt geprüft {zeit}': 'Connecté à « {name} » · dernière vérification {zeit}',
        'Verbunden mit „{name}“.': 'Connecté à « {name} ».',
        'Vom Kunden gelöscht': 'Supprimée par le client',
        'Wird gedruckt': 'Impression en cours',
        'gespeichert – zum Ändern neu eingeben': 'enregistrée – saisir à nouveau pour modifier',
        '{n} Auftrag/Aufträge wurden noch nicht gedruckt. Trotzdem aus der Liste entfernen und die Dateien auf diesem PC löschen?': '{n} commande(s) n’ont pas encore été imprimées. Les retirer quand même de la liste et supprimer les fichiers sur ce PC ?',
        '{n} gedruckt': '{n} imprimées',
        'Automatisch: Jede Seite wird so gedreht, dass sie das Blatt am besten ausfüllt.\nHochformat / Querformat: Das Blatt wird immer in dieser Ausrichtung bedruckt.': 'Automatique : chaque page est tournée pour remplir au mieux la feuille.\nPortrait / Paysage : la feuille est toujours imprimée dans cette orientation.',
        'Druckt alle angehakten Anhänge (oder die markierten Zeilen).': 'Imprime toutes les pièces jointes cochées (ou les lignes sélectionnées).',
    },
    'es': {
        'API-Schlüssel:': 'Clave API:',
        'Abgelaufen': 'Caducado',
        'Aufträge, die Kunden per QR-Code vom Handy gesendet haben': 'Pedidos que los clientes enviaron desde el móvil mediante código QR',
        'Ausrichtung:': 'Orientación:',
        'Automatisch': 'Automática',
        'Beidseitig': 'Doble cara',
        'Bitte eine gültige https-Adresse eingeben.': 'Introduzca una dirección https válida.',
        'Bitte zuerst einen Auftrag mit vorhandenen Dateien auswählen.': 'Seleccione primero un pedido cuyos archivos sigan disponibles.',
        'Copyshop': 'Copistería',
        'Copyshop – Aufträge vom Handy': 'Copistería – pedidos desde el móvil',
        'Copyshop-Auftrag {nummer} gedruckt ({seiten} Seiten).': 'Pedido {nummer} impreso ({seiten} páginas).',
        'Copyshop-Auftrag {nummer} konnte nicht gedruckt werden.': 'No se pudo imprimir el pedido {nummer}.',
        'Copyshop-Auftrag {nummer} konnte nicht gedruckt werden:': 'No se pudo imprimir el pedido {nummer}:',
        'Copyshop-Auftrag {nummer}: drucke {datei} …': 'Pedido {nummer}: imprimiendo {datei} …',
        'Copyshop-Aufträge …': 'Pedidos de copistería …',
        'Copyshop-Erweiterung': 'Extensión de copistería',
        'Copyshop-Erweiterung einschalten': 'Activar la extensión de copistería',
        'Datei ist zu groß.': 'El archivo es demasiado grande.',
        'Dateien': 'Archivos',
        'Dateien gelöscht': 'Archivos eliminados',
        'Der API-Schlüssel beginnt mit „ppu_“. Sie finden ihn im Shop-Bereich der Web-Anwendung unter Einstellungen.': 'La clave API empieza por «ppu_». La encontrará en el área de la tienda de la aplicación web, en Ajustes.',
        'Druck wurde unterbrochen.': 'La impresión se interrumpió.',
        'Druckaufträge, die Kunden per QR-Code vom Handy senden (PrintPilot Upload), erscheinen in einem eigenen Fenster und werden mit den Einstellungen des Kunden gedruckt.': 'Los trabajos que los clientes envían desde el móvil mediante código QR (PrintPilot Upload) aparecen en una ventana propia y se imprimen con los ajustes del cliente.',
        'Druckeinstellungen': 'Ajustes de impresión',
        'Druckt die markierten Aufträge mit den Einstellungen des Kunden.': 'Imprime los pedidos seleccionados con los ajustes del cliente.',
        'Eingang': 'Recibido',
        'Einseitig': 'Una cara',
        'Fehler': 'Error',
        'Hochformat': 'Vertical',
        'Jetzt abrufen': 'Consultar ahora',
        'Keine Verbindung:': 'Sin conexión:',
        'Keine gültige Lizenz – bitte Lizenz prüfen.': 'No hay licencia válida; compruebe la licencia.',
        'Kundendateien werden {n} Minuten nach dem Druck auch auf diesem PC gelöscht – sofort, wenn der Kunde sie löscht.': 'Los archivos de los clientes también se eliminan de este PC {n} minutos después de imprimir, y de inmediato si el cliente los elimina.',
        'Neu': 'Nuevo',
        'Neue Aufträge automatisch drucken': 'Imprimir automáticamente los pedidos nuevos',
        'Neuer Copyshop-Auftrag: {nummern}': 'Nuevo pedido de copistería: {nummern}',
        'Noch keine Zugangsdaten eingetragen: Einstellungen → Copyshop-Erweiterung.': 'Aún no hay datos de acceso: Ajustes → Extensión de copistería.',
        'Prüfsumme stimmt nicht – Datei wurde unvollständig übertragen.': 'La suma de comprobación no coincide: el archivo se transfirió incompleto.',
        'Querformat': 'Horizontal',
        'Seiten': 'Páginas',
        'Server-Adresse oder API-Schlüssel ungültig.': 'Dirección del servidor o clave API no válida.',
        'Server-Adresse:': 'Dirección del servidor:',
        'Status': 'Estado',
        'Unerwartete Antwort vom Server.': 'Respuesta inesperada del servidor.',
        'Verbinde …': 'Conectando …',
        'Verbindung fehlgeschlagen:': 'Error de conexión:',
        'Verbindung testen': 'Probar conexión',
        'Verbunden mit „{name}“ · zuletzt geprüft {zeit}': 'Conectado a «{name}» · última consulta {zeit}',
        'Verbunden mit „{name}“.': 'Conectado a «{name}».',
        'Vom Kunden gelöscht': 'Eliminado por el cliente',
        'Wird gedruckt': 'Imprimiendo',
        'gespeichert – zum Ändern neu eingeben': 'guardada; vuelva a introducirla para cambiarla',
        '{n} Auftrag/Aufträge wurden noch nicht gedruckt. Trotzdem aus der Liste entfernen und die Dateien auf diesem PC löschen?': '{n} pedido(s) aún no se han impreso. ¿Quitarlos de todos modos de la lista y eliminar los archivos de este PC?',
        '{n} gedruckt': '{n} impresas',
        'Automatisch: Jede Seite wird so gedreht, dass sie das Blatt am besten ausfüllt.\nHochformat / Querformat: Das Blatt wird immer in dieser Ausrichtung bedruckt.': 'Automática: cada página se gira para que llene mejor la hoja.\nVertical / Horizontal: la hoja se imprime siempre con esta orientación.',
        'Druckt alle angehakten Anhänge (oder die markierten Zeilen).': 'Imprime todos los adjuntos marcados (o las filas seleccionadas).',
    },
    'it': {
        'API-Schlüssel:': 'Chiave API:',
        'Abgelaufen': 'Scaduto',
        'Aufträge, die Kunden per QR-Code vom Handy gesendet haben': 'Ordini inviati dai clienti dal telefono tramite codice QR',
        'Ausrichtung:': 'Orientamento:',
        'Automatisch': 'Automatico',
        'Beidseitig': 'Fronte/retro',
        'Bitte eine gültige https-Adresse eingeben.': 'Inserire un indirizzo https valido.',
        'Bitte zuerst einen Auftrag mit vorhandenen Dateien auswählen.': 'Selezionare prima un ordine i cui file sono ancora disponibili.',
        'Copyshop': 'Copisteria',
        'Copyshop – Aufträge vom Handy': 'Copisteria – ordini dal telefono',
        'Copyshop-Auftrag {nummer} gedruckt ({seiten} Seiten).': 'Ordine {nummer} stampato ({seiten} pagine).',
        'Copyshop-Auftrag {nummer} konnte nicht gedruckt werden.': 'Impossibile stampare l’ordine {nummer}.',
        'Copyshop-Auftrag {nummer} konnte nicht gedruckt werden:': 'Impossibile stampare l’ordine {nummer}:',
        'Copyshop-Auftrag {nummer}: drucke {datei} …': 'Ordine {nummer}: stampa di {datei} …',
        'Copyshop-Aufträge …': 'Ordini copisteria …',
        'Copyshop-Erweiterung': 'Estensione copisteria',
        'Copyshop-Erweiterung einschalten': 'Attiva estensione copisteria',
        'Datei ist zu groß.': 'Il file è troppo grande.',
        'Dateien': 'File',
        'Dateien gelöscht': 'File eliminati',
        'Der API-Schlüssel beginnt mit „ppu_“. Sie finden ihn im Shop-Bereich der Web-Anwendung unter Einstellungen.': 'La chiave API inizia con «ppu_». La trovate nell’area negozio dell’applicazione web, in Impostazioni.',
        'Druck wurde unterbrochen.': 'La stampa è stata interrotta.',
        'Druckaufträge, die Kunden per QR-Code vom Handy senden (PrintPilot Upload), erscheinen in einem eigenen Fenster und werden mit den Einstellungen des Kunden gedruckt.': 'I lavori di stampa che i clienti inviano dal telefono tramite codice QR (PrintPilot Upload) compaiono in una finestra separata e vengono stampati con le impostazioni del cliente.',
        'Druckeinstellungen': 'Impostazioni di stampa',
        'Druckt die markierten Aufträge mit den Einstellungen des Kunden.': 'Stampa gli ordini selezionati con le impostazioni del cliente.',
        'Eingang': 'Ricevuto',
        'Einseitig': 'Solo fronte',
        'Fehler': 'Errore',
        'Hochformat': 'Verticale',
        'Jetzt abrufen': 'Controlla ora',
        'Keine Verbindung:': 'Nessuna connessione:',
        'Keine gültige Lizenz – bitte Lizenz prüfen.': 'Nessuna licenza valida – controllare la licenza.',
        'Kundendateien werden {n} Minuten nach dem Druck auch auf diesem PC gelöscht – sofort, wenn der Kunde sie löscht.': 'I file dei clienti vengono eliminati anche da questo PC {n} minuti dopo la stampa – subito, se il cliente li elimina.',
        'Neu': 'Nuovo',
        'Neue Aufträge automatisch drucken': 'Stampa automaticamente i nuovi ordini',
        'Neuer Copyshop-Auftrag: {nummern}': 'Nuovo ordine copisteria: {nummern}',
        'Noch keine Zugangsdaten eingetragen: Einstellungen → Copyshop-Erweiterung.': 'Nessun dato di accesso inserito: Impostazioni → Estensione copisteria.',
        'Prüfsumme stimmt nicht – Datei wurde unvollständig übertragen.': 'Checksum errato – il file è stato trasferito in modo incompleto.',
        'Querformat': 'Orizzontale',
        'Seiten': 'Pagine',
        'Server-Adresse oder API-Schlüssel ungültig.': 'Indirizzo del server o chiave API non validi.',
        'Server-Adresse:': 'Indirizzo del server:',
        'Status': 'Stato',
        'Unerwartete Antwort vom Server.': 'Risposta inattesa dal server.',
        'Verbinde …': 'Connessione …',
        'Verbindung fehlgeschlagen:': 'Connessione non riuscita:',
        'Verbindung testen': 'Prova connessione',
        'Verbunden mit „{name}“ · zuletzt geprüft {zeit}': 'Connesso a «{name}» · ultimo controllo {zeit}',
        'Verbunden mit „{name}“.': 'Connesso a «{name}».',
        'Vom Kunden gelöscht': 'Eliminato dal cliente',
        'Wird gedruckt': 'In stampa',
        'gespeichert – zum Ändern neu eingeben': 'salvata – reinserire per modificarla',
        '{n} Auftrag/Aufträge wurden noch nicht gedruckt. Trotzdem aus der Liste entfernen und die Dateien auf diesem PC löschen?': '{n} ordine/i non sono ancora stati stampati. Rimuoverli comunque dall’elenco ed eliminare i file su questo PC?',
        '{n} gedruckt': '{n} stampate',
        'Automatisch: Jede Seite wird so gedreht, dass sie das Blatt am besten ausfüllt.\nHochformat / Querformat: Das Blatt wird immer in dieser Ausrichtung bedruckt.': 'Automatico: ogni pagina viene ruotata in modo da riempire al meglio il foglio.\nVerticale / Orizzontale: il foglio viene sempre stampato con questo orientamento.',
        'Druckt alle angehakten Anhänge (oder die markierten Zeilen).': 'Stampa tutti gli allegati spuntati (o le righe selezionate).',
    },
    'pt': {
        'API-Schlüssel:': 'Chave API:',
        'Abgelaufen': 'Expirado',
        'Aufträge, die Kunden per QR-Code vom Handy gesendet haben': 'Pedidos que os clientes enviaram do telemóvel por código QR',
        'Ausrichtung:': 'Orientação:',
        'Automatisch': 'Automática',
        'Beidseitig': 'Frente e verso',
        'Bitte eine gültige https-Adresse eingeben.': 'Introduza um endereço https válido.',
        'Bitte zuerst einen Auftrag mit vorhandenen Dateien auswählen.': 'Selecione primeiro um pedido cujos ficheiros ainda estejam disponíveis.',
        'Copyshop': 'Reprografia',
        'Copyshop – Aufträge vom Handy': 'Reprografia – pedidos do telemóvel',
        'Copyshop-Auftrag {nummer} gedruckt ({seiten} Seiten).': 'Pedido {nummer} impresso ({seiten} páginas).',
        'Copyshop-Auftrag {nummer} konnte nicht gedruckt werden.': 'Não foi possível imprimir o pedido {nummer}.',
        'Copyshop-Auftrag {nummer} konnte nicht gedruckt werden:': 'Não foi possível imprimir o pedido {nummer}:',
        'Copyshop-Auftrag {nummer}: drucke {datei} …': 'Pedido {nummer}: a imprimir {datei} …',
        'Copyshop-Aufträge …': 'Pedidos da reprografia …',
        'Copyshop-Erweiterung': 'Extensão de reprografia',
        'Copyshop-Erweiterung einschalten': 'Ativar extensão de reprografia',
        'Datei ist zu groß.': 'O ficheiro é demasiado grande.',
        'Dateien': 'Ficheiros',
        'Dateien gelöscht': 'Ficheiros eliminados',
        'Der API-Schlüssel beginnt mit „ppu_“. Sie finden ihn im Shop-Bereich der Web-Anwendung unter Einstellungen.': 'A chave API começa por «ppu_». Encontra-a na área da loja da aplicação web, em Definições.',
        'Druck wurde unterbrochen.': 'A impressão foi interrompida.',
        'Druckaufträge, die Kunden per QR-Code vom Handy senden (PrintPilot Upload), erscheinen in einem eigenen Fenster und werden mit den Einstellungen des Kunden gedruckt.': 'Os trabalhos que os clientes enviam do telemóvel por código QR (PrintPilot Upload) aparecem numa janela própria e são impressos com as definições do cliente.',
        'Druckeinstellungen': 'Definições de impressão',
        'Druckt die markierten Aufträge mit den Einstellungen des Kunden.': 'Imprime os pedidos selecionados com as definições do cliente.',
        'Eingang': 'Recebido',
        'Einseitig': 'Só frente',
        'Fehler': 'Erro',
        'Hochformat': 'Vertical',
        'Jetzt abrufen': 'Verificar agora',
        'Keine Verbindung:': 'Sem ligação:',
        'Keine gültige Lizenz – bitte Lizenz prüfen.': 'Sem licença válida – verifique a licença.',
        'Kundendateien werden {n} Minuten nach dem Druck auch auf diesem PC gelöscht – sofort, wenn der Kunde sie löscht.': 'Os ficheiros dos clientes também são eliminados deste PC {n} minutos após a impressão – de imediato, se o cliente os eliminar.',
        'Neu': 'Novo',
        'Neue Aufträge automatisch drucken': 'Imprimir automaticamente pedidos novos',
        'Neuer Copyshop-Auftrag: {nummern}': 'Novo pedido da reprografia: {nummern}',
        'Noch keine Zugangsdaten eingetragen: Einstellungen → Copyshop-Erweiterung.': 'Ainda sem dados de acesso: Definições → Extensão de reprografia.',
        'Prüfsumme stimmt nicht – Datei wurde unvollständig übertragen.': 'A soma de verificação não coincide – o ficheiro foi transferido de forma incompleta.',
        'Querformat': 'Horizontal',
        'Seiten': 'Páginas',
        'Server-Adresse oder API-Schlüssel ungültig.': 'Endereço do servidor ou chave API inválidos.',
        'Server-Adresse:': 'Endereço do servidor:',
        'Status': 'Estado',
        'Unerwartete Antwort vom Server.': 'Resposta inesperada do servidor.',
        'Verbinde …': 'A ligar …',
        'Verbindung fehlgeschlagen:': 'Falha na ligação:',
        'Verbindung testen': 'Testar ligação',
        'Verbunden mit „{name}“ · zuletzt geprüft {zeit}': 'Ligado a «{name}» · última verificação {zeit}',
        'Verbunden mit „{name}“.': 'Ligado a «{name}».',
        'Vom Kunden gelöscht': 'Eliminado pelo cliente',
        'Wird gedruckt': 'A imprimir',
        'gespeichert – zum Ändern neu eingeben': 'guardada – introduza de novo para alterar',
        '{n} Auftrag/Aufträge wurden noch nicht gedruckt. Trotzdem aus der Liste entfernen und die Dateien auf diesem PC löschen?': '{n} pedido(s) ainda não foram impressos. Retirá-los mesmo assim da lista e eliminar os ficheiros neste PC?',
        '{n} gedruckt': '{n} impressas',
        'Automatisch: Jede Seite wird so gedreht, dass sie das Blatt am besten ausfüllt.\nHochformat / Querformat: Das Blatt wird immer in dieser Ausrichtung bedruckt.': 'Automática: cada página é rodada para preencher melhor a folha.\nVertical / Horizontal: a folha é sempre impressa nesta orientação.',
        'Druckt alle angehakten Anhänge (oder die markierten Zeilen).': 'Imprime todos os anexos assinalados (ou as linhas selecionadas).',
    },
    'nl': {
        'API-Schlüssel:': 'API-sleutel:',
        'Abgelaufen': 'Verlopen',
        'Aufträge, die Kunden per QR-Code vom Handy gesendet haben': 'Opdrachten die klanten via QR-code vanaf hun telefoon hebben gestuurd',
        'Ausrichtung:': 'Afdrukstand:',
        'Automatisch': 'Automatisch',
        'Beidseitig': 'Dubbelzijdig',
        'Bitte eine gültige https-Adresse eingeben.': 'Voer een geldig https-adres in.',
        'Bitte zuerst einen Auftrag mit vorhandenen Dateien auswählen.': 'Selecteer eerst een opdracht waarvan de bestanden nog beschikbaar zijn.',
        'Copyshop': 'Copyshop',
        'Copyshop – Aufträge vom Handy': 'Copyshop – opdrachten vanaf de telefoon',
        'Copyshop-Auftrag {nummer} gedruckt ({seiten} Seiten).': 'Opdracht {nummer} afgedrukt ({seiten} pagina’s).',
        'Copyshop-Auftrag {nummer} konnte nicht gedruckt werden.': 'Opdracht {nummer} kon niet worden afgedrukt.',
        'Copyshop-Auftrag {nummer} konnte nicht gedruckt werden:': 'Opdracht {nummer} kon niet worden afgedrukt:',
        'Copyshop-Auftrag {nummer}: drucke {datei} …': 'Opdracht {nummer}: {datei} wordt afgedrukt …',
        'Copyshop-Aufträge …': 'Copyshop-opdrachten …',
        'Copyshop-Erweiterung': 'Copyshop-uitbreiding',
        'Copyshop-Erweiterung einschalten': 'Copyshop-uitbreiding inschakelen',
        'Datei ist zu groß.': 'Bestand is te groot.',
        'Dateien': 'Bestanden',
        'Dateien gelöscht': 'Bestanden verwijderd',
        'Der API-Schlüssel beginnt mit „ppu_“. Sie finden ihn im Shop-Bereich der Web-Anwendung unter Einstellungen.': 'De API-sleutel begint met „ppu_”. U vindt hem in het winkelgedeelte van de webapp onder Instellingen.',
        'Druck wurde unterbrochen.': 'Het afdrukken is onderbroken.',
        'Druckaufträge, die Kunden per QR-Code vom Handy senden (PrintPilot Upload), erscheinen in einem eigenen Fenster und werden mit den Einstellungen des Kunden gedruckt.': 'Afdrukopdrachten die klanten via QR-code vanaf hun telefoon sturen (PrintPilot Upload), verschijnen in een apart venster en worden met de instellingen van de klant afgedrukt.',
        'Druckeinstellungen': 'Afdrukinstellingen',
        'Druckt die markierten Aufträge mit den Einstellungen des Kunden.': 'Drukt de geselecteerde opdrachten af met de instellingen van de klant.',
        'Eingang': 'Ontvangen',
        'Einseitig': 'Enkelzijdig',
        'Fehler': 'Fout',
        'Hochformat': 'Staand',
        'Jetzt abrufen': 'Nu ophalen',
        'Keine Verbindung:': 'Geen verbinding:',
        'Keine gültige Lizenz – bitte Lizenz prüfen.': 'Geen geldige licentie – controleer de licentie.',
        'Kundendateien werden {n} Minuten nach dem Druck auch auf diesem PC gelöscht – sofort, wenn der Kunde sie löscht.': 'Klantbestanden worden {n} minuten na het afdrukken ook van deze pc verwijderd – direct als de klant ze verwijdert.',
        'Neu': 'Nieuw',
        'Neue Aufträge automatisch drucken': 'Nieuwe opdrachten automatisch afdrukken',
        'Neuer Copyshop-Auftrag: {nummern}': 'Nieuwe copyshop-opdracht: {nummern}',
        'Noch keine Zugangsdaten eingetragen: Einstellungen → Copyshop-Erweiterung.': 'Nog geen toegangsgegevens ingevoerd: Instellingen → Copyshop-uitbreiding.',
        'Prüfsumme stimmt nicht – Datei wurde unvollständig übertragen.': 'Controlesom klopt niet – het bestand is onvolledig overgedragen.',
        'Querformat': 'Liggend',
        'Seiten': 'Pagina’s',
        'Server-Adresse oder API-Schlüssel ungültig.': 'Serveradres of API-sleutel ongeldig.',
        'Server-Adresse:': 'Serveradres:',
        'Status': 'Status',
        'Unerwartete Antwort vom Server.': 'Onverwacht antwoord van de server.',
        'Verbinde …': 'Verbinden …',
        'Verbindung fehlgeschlagen:': 'Verbinding mislukt:',
        'Verbindung testen': 'Verbinding testen',
        'Verbunden mit „{name}“ · zuletzt geprüft {zeit}': 'Verbonden met „{name}” · laatst gecontroleerd {zeit}',
        'Verbunden mit „{name}“.': 'Verbonden met „{name}”.',
        'Vom Kunden gelöscht': 'Door klant verwijderd',
        'Wird gedruckt': 'Wordt afgedrukt',
        'gespeichert – zum Ändern neu eingeben': 'opgeslagen – opnieuw invoeren om te wijzigen',
        '{n} Auftrag/Aufträge wurden noch nicht gedruckt. Trotzdem aus der Liste entfernen und die Dateien auf diesem PC löschen?': '{n} opdracht(en) zijn nog niet afgedrukt. Toch uit de lijst verwijderen en de bestanden op deze pc wissen?',
        '{n} gedruckt': '{n} afgedrukt',
        'Automatisch: Jede Seite wird so gedreht, dass sie das Blatt am besten ausfüllt.\nHochformat / Querformat: Das Blatt wird immer in dieser Ausrichtung bedruckt.': 'Automatisch: elke pagina wordt zo gedraaid dat ze het vel zo goed mogelijk vult.\nStaand / Liggend: het vel wordt altijd in deze stand bedrukt.',
        'Druckt alle angehakten Anhänge (oder die markierten Zeilen).': 'Drukt alle aangevinkte bijlagen af (of de geselecteerde rijen).',
    },
    'pl': {
        'API-Schlüssel:': 'Klucz API:',
        'Abgelaufen': 'Wygasło',
        'Aufträge, die Kunden per QR-Code vom Handy gesendet haben': 'Zlecenia wysłane przez klientów z telefonu za pomocą kodu QR',
        'Ausrichtung:': 'Orientacja:',
        'Automatisch': 'Automatycznie',
        'Beidseitig': 'Dwustronnie',
        'Bitte eine gültige https-Adresse eingeben.': 'Wpisz prawidłowy adres https.',
        'Bitte zuerst einen Auftrag mit vorhandenen Dateien auswählen.': 'Najpierw wybierz zlecenie, którego pliki są jeszcze dostępne.',
        'Copyshop': 'Punkt ksero',
        'Copyshop – Aufträge vom Handy': 'Punkt ksero – zlecenia z telefonu',
        'Copyshop-Auftrag {nummer} gedruckt ({seiten} Seiten).': 'Zlecenie {nummer} wydrukowane ({seiten} stron).',
        'Copyshop-Auftrag {nummer} konnte nicht gedruckt werden.': 'Nie udało się wydrukować zlecenia {nummer}.',
        'Copyshop-Auftrag {nummer} konnte nicht gedruckt werden:': 'Nie udało się wydrukować zlecenia {nummer}:',
        'Copyshop-Auftrag {nummer}: drucke {datei} …': 'Zlecenie {nummer}: drukowanie {datei} …',
        'Copyshop-Aufträge …': 'Zlecenia punktu ksero …',
        'Copyshop-Erweiterung': 'Rozszerzenie dla punktu ksero',
        'Copyshop-Erweiterung einschalten': 'Włącz rozszerzenie dla punktu ksero',
        'Datei ist zu groß.': 'Plik jest za duży.',
        'Dateien': 'Pliki',
        'Dateien gelöscht': 'Pliki usunięte',
        'Der API-Schlüssel beginnt mit „ppu_“. Sie finden ihn im Shop-Bereich der Web-Anwendung unter Einstellungen.': 'Klucz API zaczyna się od „ppu_”. Znajdziesz go w strefie sklepu aplikacji webowej, w Ustawieniach.',
        'Druck wurde unterbrochen.': 'Drukowanie zostało przerwane.',
        'Druckaufträge, die Kunden per QR-Code vom Handy senden (PrintPilot Upload), erscheinen in einem eigenen Fenster und werden mit den Einstellungen des Kunden gedruckt.': 'Zlecenia druku wysyłane przez klientów z telefonu za pomocą kodu QR (PrintPilot Upload) pojawiają się w osobnym oknie i są drukowane z ustawieniami klienta.',
        'Druckeinstellungen': 'Ustawienia druku',
        'Druckt die markierten Aufträge mit den Einstellungen des Kunden.': 'Drukuje zaznaczone zlecenia z ustawieniami klienta.',
        'Eingang': 'Odebrano',
        'Einseitig': 'Jednostronnie',
        'Fehler': 'Błąd',
        'Hochformat': 'Pionowo',
        'Jetzt abrufen': 'Pobierz teraz',
        'Keine Verbindung:': 'Brak połączenia:',
        'Keine gültige Lizenz – bitte Lizenz prüfen.': 'Brak ważnej licencji – sprawdź licencję.',
        'Kundendateien werden {n} Minuten nach dem Druck auch auf diesem PC gelöscht – sofort, wenn der Kunde sie löscht.': 'Pliki klientów są usuwane także z tego komputera {n} minut po wydruku – od razu, jeśli klient je usunie.',
        'Neu': 'Nowe',
        'Neue Aufträge automatisch drucken': 'Automatycznie drukuj nowe zlecenia',
        'Neuer Copyshop-Auftrag: {nummern}': 'Nowe zlecenie punktu ksero: {nummern}',
        'Noch keine Zugangsdaten eingetragen: Einstellungen → Copyshop-Erweiterung.': 'Nie wpisano jeszcze danych dostępu: Ustawienia → Rozszerzenie dla punktu ksero.',
        'Prüfsumme stimmt nicht – Datei wurde unvollständig übertragen.': 'Suma kontrolna się nie zgadza – plik został przesłany niekompletnie.',
        'Querformat': 'Poziomo',
        'Seiten': 'Strony',
        'Server-Adresse oder API-Schlüssel ungültig.': 'Nieprawidłowy adres serwera lub klucz API.',
        'Server-Adresse:': 'Adres serwera:',
        'Status': 'Status',
        'Unerwartete Antwort vom Server.': 'Nieoczekiwana odpowiedź serwera.',
        'Verbinde …': 'Łączenie …',
        'Verbindung fehlgeschlagen:': 'Połączenie nieudane:',
        'Verbindung testen': 'Testuj połączenie',
        'Verbunden mit „{name}“ · zuletzt geprüft {zeit}': 'Połączono z „{name}” · ostatnie sprawdzenie {zeit}',
        'Verbunden mit „{name}“.': 'Połączono z „{name}”.',
        'Vom Kunden gelöscht': 'Usunięte przez klienta',
        'Wird gedruckt': 'Drukowanie',
        'gespeichert – zum Ändern neu eingeben': 'zapisany – wpisz ponownie, aby zmienić',
        '{n} Auftrag/Aufträge wurden noch nicht gedruckt. Trotzdem aus der Liste entfernen und die Dateien auf diesem PC löschen?': '{n} zlecenie/zlecenia nie zostały jeszcze wydrukowane. Mimo to usunąć je z listy i skasować pliki na tym komputerze?',
        '{n} gedruckt': '{n} wydrukowano',
        'Automatisch: Jede Seite wird so gedreht, dass sie das Blatt am besten ausfüllt.\nHochformat / Querformat: Das Blatt wird immer in dieser Ausrichtung bedruckt.': 'Automatycznie: każda strona jest obracana tak, by jak najlepiej wypełnić arkusz.\nPionowo / Poziomo: arkusz jest zawsze drukowany w tej orientacji.',
        'Druckt alle angehakten Anhänge (oder die markierten Zeilen).': 'Drukuje wszystkie zaznaczone załączniki (lub wybrane wiersze).',
    },
    'ru': {
        'API-Schlüssel:': 'API-ключ:',
        'Abgelaufen': 'Истёк',
        'Aufträge, die Kunden per QR-Code vom Handy gesendet haben': 'Заказы, отправленные клиентами с телефона по QR-коду',
        'Ausrichtung:': 'Ориентация:',
        'Automatisch': 'Автоматически',
        'Beidseitig': 'Двусторонняя',
        'Bitte eine gültige https-Adresse eingeben.': 'Введите корректный адрес https.',
        'Bitte zuerst einen Auftrag mit vorhandenen Dateien auswählen.': 'Сначала выберите заказ, файлы которого ещё доступны.',
        'Copyshop': 'Копицентр',
        'Copyshop – Aufträge vom Handy': 'Копицентр – заказы с телефона',
        'Copyshop-Auftrag {nummer} gedruckt ({seiten} Seiten).': 'Заказ {nummer} напечатан ({seiten} стр.).',
        'Copyshop-Auftrag {nummer} konnte nicht gedruckt werden.': 'Не удалось напечатать заказ {nummer}.',
        'Copyshop-Auftrag {nummer} konnte nicht gedruckt werden:': 'Не удалось напечатать заказ {nummer}:',
        'Copyshop-Auftrag {nummer}: drucke {datei} …': 'Заказ {nummer}: печать {datei} …',
        'Copyshop-Aufträge …': 'Заказы копицентра …',
        'Copyshop-Erweiterung': 'Расширение для копицентра',
        'Copyshop-Erweiterung einschalten': 'Включить расширение для копицентра',
        'Datei ist zu groß.': 'Файл слишком большой.',
        'Dateien': 'Файлы',
        'Dateien gelöscht': 'Файлы удалены',
        'Der API-Schlüssel beginnt mit „ppu_“. Sie finden ihn im Shop-Bereich der Web-Anwendung unter Einstellungen.': 'API-ключ начинается с «ppu_». Он находится в разделе магазина веб-приложения, в настройках.',
        'Druck wurde unterbrochen.': 'Печать была прервана.',
        'Druckaufträge, die Kunden per QR-Code vom Handy senden (PrintPilot Upload), erscheinen in einem eigenen Fenster und werden mit den Einstellungen des Kunden gedruckt.': 'Задания печати, которые клиенты отправляют с телефона по QR-коду (PrintPilot Upload), появляются в отдельном окне и печатаются с настройками клиента.',
        'Druckeinstellungen': 'Настройки печати',
        'Druckt die markierten Aufträge mit den Einstellungen des Kunden.': 'Печатает выбранные заказы с настройками клиента.',
        'Eingang': 'Получен',
        'Einseitig': 'Односторонняя',
        'Fehler': 'Ошибка',
        'Hochformat': 'Книжная',
        'Jetzt abrufen': 'Проверить сейчас',
        'Keine Verbindung:': 'Нет соединения:',
        'Keine gültige Lizenz – bitte Lizenz prüfen.': 'Нет действующей лицензии – проверьте лицензию.',
        'Kundendateien werden {n} Minuten nach dem Druck auch auf diesem PC gelöscht – sofort, wenn der Kunde sie löscht.': 'Файлы клиентов удаляются и с этого ПК через {n} мин. после печати – сразу, если клиент их удалит.',
        'Neu': 'Новый',
        'Neue Aufträge automatisch drucken': 'Печатать новые заказы автоматически',
        'Neuer Copyshop-Auftrag: {nummern}': 'Новый заказ копицентра: {nummern}',
        'Noch keine Zugangsdaten eingetragen: Einstellungen → Copyshop-Erweiterung.': 'Данные доступа ещё не введены: Настройки → Расширение для копицентра.',
        'Prüfsumme stimmt nicht – Datei wurde unvollständig übertragen.': 'Контрольная сумма не совпадает – файл передан не полностью.',
        'Querformat': 'Альбомная',
        'Seiten': 'Страницы',
        'Server-Adresse oder API-Schlüssel ungültig.': 'Неверный адрес сервера или API-ключ.',
        'Server-Adresse:': 'Адрес сервера:',
        'Status': 'Статус',
        'Unerwartete Antwort vom Server.': 'Неожиданный ответ сервера.',
        'Verbinde …': 'Подключение …',
        'Verbindung fehlgeschlagen:': 'Ошибка подключения:',
        'Verbindung testen': 'Проверить соединение',
        'Verbunden mit „{name}“ · zuletzt geprüft {zeit}': 'Подключено к «{name}» · последняя проверка {zeit}',
        'Verbunden mit „{name}“.': 'Подключено к «{name}».',
        'Vom Kunden gelöscht': 'Удалён клиентом',
        'Wird gedruckt': 'Печатается',
        'gespeichert – zum Ändern neu eingeben': 'сохранён – введите снова, чтобы изменить',
        '{n} Auftrag/Aufträge wurden noch nicht gedruckt. Trotzdem aus der Liste entfernen und die Dateien auf diesem PC löschen?': 'Заказов, ещё не напечатанных: {n}. Всё равно убрать их из списка и удалить файлы на этом ПК?',
        '{n} gedruckt': 'напечатано: {n}',
        'Automatisch: Jede Seite wird so gedreht, dass sie das Blatt am besten ausfüllt.\nHochformat / Querformat: Das Blatt wird immer in dieser Ausrichtung bedruckt.': 'Автоматически: каждая страница поворачивается так, чтобы лучше заполнить лист.\nКнижная / Альбомная: лист всегда печатается в этой ориентации.',
        'Druckt alle angehakten Anhänge (oder die markierten Zeilen).': 'Печатает все отмеченные вложения (или выделенные строки).',
    },
    'tr': {
        'API-Schlüssel:': 'API anahtarı:',
        'Abgelaufen': 'Süresi doldu',
        'Aufträge, die Kunden per QR-Code vom Handy gesendet haben': 'Müşterilerin QR kodla telefondan gönderdiği siparişler',
        'Ausrichtung:': 'Yönlendirme:',
        'Automatisch': 'Otomatik',
        'Beidseitig': 'Çift taraflı',
        'Bitte eine gültige https-Adresse eingeben.': 'Lütfen geçerli bir https adresi girin.',
        'Bitte zuerst einen Auftrag mit vorhandenen Dateien auswählen.': 'Lütfen önce dosyaları hâlâ mevcut olan bir sipariş seçin.',
        'Copyshop': 'Fotokopici',
        'Copyshop – Aufträge vom Handy': 'Fotokopici – telefondan gelen siparişler',
        'Copyshop-Auftrag {nummer} gedruckt ({seiten} Seiten).': '{nummer} numaralı sipariş yazdırıldı ({seiten} sayfa).',
        'Copyshop-Auftrag {nummer} konnte nicht gedruckt werden.': '{nummer} numaralı sipariş yazdırılamadı.',
        'Copyshop-Auftrag {nummer} konnte nicht gedruckt werden:': '{nummer} numaralı sipariş yazdırılamadı:',
        'Copyshop-Auftrag {nummer}: drucke {datei} …': '{nummer} numaralı sipariş: {datei} yazdırılıyor …',
        'Copyshop-Aufträge …': 'Fotokopici siparişleri …',
        'Copyshop-Erweiterung': 'Fotokopici eklentisi',
        'Copyshop-Erweiterung einschalten': 'Fotokopici eklentisini aç',
        'Datei ist zu groß.': 'Dosya çok büyük.',
        'Dateien': 'Dosyalar',
        'Dateien gelöscht': 'Dosyalar silindi',
        'Der API-Schlüssel beginnt mit „ppu_“. Sie finden ihn im Shop-Bereich der Web-Anwendung unter Einstellungen.': 'API anahtarı „ppu_“ ile başlar. Web uygulamasının mağaza alanında, Ayarlar bölümünde bulabilirsiniz.',
        'Druck wurde unterbrochen.': 'Yazdırma kesildi.',
        'Druckaufträge, die Kunden per QR-Code vom Handy senden (PrintPilot Upload), erscheinen in einem eigenen Fenster und werden mit den Einstellungen des Kunden gedruckt.': 'Müşterilerin QR kodla telefondan gönderdiği yazdırma işleri (PrintPilot Upload) ayrı bir pencerede görünür ve müşterinin ayarlarıyla yazdırılır.',
        'Druckeinstellungen': 'Yazdırma ayarları',
        'Druckt die markierten Aufträge mit den Einstellungen des Kunden.': 'Seçili siparişleri müşterinin ayarlarıyla yazdırır.',
        'Eingang': 'Geliş',
        'Einseitig': 'Tek taraflı',
        'Fehler': 'Hata',
        'Hochformat': 'Dikey',
        'Jetzt abrufen': 'Şimdi kontrol et',
        'Keine Verbindung:': 'Bağlantı yok:',
        'Keine gültige Lizenz – bitte Lizenz prüfen.': 'Geçerli lisans yok – lütfen lisansı kontrol edin.',
        'Kundendateien werden {n} Minuten nach dem Druck auch auf diesem PC gelöscht – sofort, wenn der Kunde sie löscht.': 'Müşteri dosyaları yazdırmadan {n} dakika sonra bu bilgisayardan da silinir – müşteri silerse hemen.',
        'Neu': 'Yeni',
        'Neue Aufträge automatisch drucken': 'Yeni siparişleri otomatik yazdır',
        'Neuer Copyshop-Auftrag: {nummern}': 'Yeni fotokopici siparişi: {nummern}',
        'Noch keine Zugangsdaten eingetragen: Einstellungen → Copyshop-Erweiterung.': 'Henüz erişim bilgisi girilmedi: Ayarlar → Fotokopici eklentisi.',
        'Prüfsumme stimmt nicht – Datei wurde unvollständig übertragen.': 'Sağlama toplamı uyuşmuyor – dosya eksik aktarıldı.',
        'Querformat': 'Yatay',
        'Seiten': 'Sayfalar',
        'Server-Adresse oder API-Schlüssel ungültig.': 'Sunucu adresi veya API anahtarı geçersiz.',
        'Server-Adresse:': 'Sunucu adresi:',
        'Status': 'Durum',
        'Unerwartete Antwort vom Server.': 'Sunucudan beklenmeyen yanıt.',
        'Verbinde …': 'Bağlanıyor …',
        'Verbindung fehlgeschlagen:': 'Bağlantı başarısız:',
        'Verbindung testen': 'Bağlantıyı test et',
        'Verbunden mit „{name}“ · zuletzt geprüft {zeit}': '„{name}“ ile bağlı · son kontrol {zeit}',
        'Verbunden mit „{name}“.': '„{name}“ ile bağlandı.',
        'Vom Kunden gelöscht': 'Müşteri tarafından silindi',
        'Wird gedruckt': 'Yazdırılıyor',
        'gespeichert – zum Ändern neu eingeben': 'kayıtlı – değiştirmek için yeniden girin',
        '{n} Auftrag/Aufträge wurden noch nicht gedruckt. Trotzdem aus der Liste entfernen und die Dateien auf diesem PC löschen?': '{n} sipariş henüz yazdırılmadı. Yine de listeden kaldırılsın ve bu bilgisayardaki dosyalar silinsin mi?',
        '{n} gedruckt': '{n} yazdırıldı',
        'Automatisch: Jede Seite wird so gedreht, dass sie das Blatt am besten ausfüllt.\nHochformat / Querformat: Das Blatt wird immer in dieser Ausrichtung bedruckt.': 'Otomatik: Her sayfa, kâğıdı en iyi dolduracak şekilde döndürülür.\nDikey / Yatay: Kâğıt her zaman bu yönde yazdırılır.',
        'Druckt alle angehakten Anhänge (oder die markierten Zeilen).': 'İşaretli tüm ekleri (veya seçili satırları) yazdırır.',
    },
}
try:
    for _lang, _d in _V310_TR.items():
        for _k, _t in _d.items():
            sprachen.TR.setdefault(_lang, {}).setdefault(_k, _t)
except Exception:
    traceback.print_exc()


try:
        sprachen.TR.setdefault('en', {}).setdefault('Kundendateien werden {n} Minuten nach dem Hochladen gelöscht – auch auf diesem PC, und sofort, wenn der Kunde sie löscht. Bitte zeitnah drucken.', 'Customer files are deleted {n} minutes after upload – on this PC too, and immediately if the customer deletes them. Please print promptly.')
        sprachen.TR.setdefault('fr', {}).setdefault('Kundendateien werden {n} Minuten nach dem Hochladen gelöscht – auch auf diesem PC, und sofort, wenn der Kunde sie löscht. Bitte zeitnah drucken.', 'Les fichiers des clients sont supprimés {n} minutes après l’envoi – aussi sur ce PC, et immédiatement si le client les supprime. Veuillez imprimer rapidement.')
        sprachen.TR.setdefault('es', {}).setdefault('Kundendateien werden {n} Minuten nach dem Hochladen gelöscht – auch auf diesem PC, und sofort, wenn der Kunde sie löscht. Bitte zeitnah drucken.', 'Los archivos de los clientes se eliminan {n} minutos después de subirlos, también en este PC, y de inmediato si el cliente los elimina. Imprima sin demora.')
        sprachen.TR.setdefault('it', {}).setdefault('Kundendateien werden {n} Minuten nach dem Hochladen gelöscht – auch auf diesem PC, und sofort, wenn der Kunde sie löscht. Bitte zeitnah drucken.', 'I file dei clienti vengono eliminati {n} minuti dopo il caricamento – anche su questo PC, e subito se il cliente li elimina. Stampare tempestivamente.')
        sprachen.TR.setdefault('pt', {}).setdefault('Kundendateien werden {n} Minuten nach dem Hochladen gelöscht – auch auf diesem PC, und sofort, wenn der Kunde sie löscht. Bitte zeitnah drucken.', 'Os ficheiros dos clientes são eliminados {n} minutos após o envio – também neste PC, e de imediato se o cliente os eliminar. Imprima sem demora.')
        sprachen.TR.setdefault('nl', {}).setdefault('Kundendateien werden {n} Minuten nach dem Hochladen gelöscht – auch auf diesem PC, und sofort, wenn der Kunde sie löscht. Bitte zeitnah drucken.', 'Klantbestanden worden {n} minuten na het uploaden verwijderd – ook op deze pc, en direct als de klant ze verwijdert. Druk ze tijdig af.')
        sprachen.TR.setdefault('pl', {}).setdefault('Kundendateien werden {n} Minuten nach dem Hochladen gelöscht – auch auf diesem PC, und sofort, wenn der Kunde sie löscht. Bitte zeitnah drucken.', 'Pliki klientów są usuwane {n} minut po przesłaniu – także na tym komputerze, a od razu, jeśli klient je usunie. Drukuj bez zwłoki.')
        sprachen.TR.setdefault('ru', {}).setdefault('Kundendateien werden {n} Minuten nach dem Hochladen gelöscht – auch auf diesem PC, und sofort, wenn der Kunde sie löscht. Bitte zeitnah drucken.', 'Файлы клиентов удаляются через {n} мин. после загрузки – и на этом ПК, а сразу, если клиент их удалит. Печатайте без промедления.')
        sprachen.TR.setdefault('tr', {}).setdefault('Kundendateien werden {n} Minuten nach dem Hochladen gelöscht – auch auf diesem PC, und sofort, wenn der Kunde sie löscht. Bitte zeitnah drucken.', 'Müşteri dosyaları yüklendikten {n} dakika sonra silinir – bu bilgisayarda da; müşteri silerse hemen. Lütfen vakit kaybetmeden yazdırın.')
except Exception:
    traceback.print_exc()

try:
    sprachen.TR.setdefault('en', {}).setdefault('Je Datei verschieden ({n} Dateien)', 'Different per file ({n} files)')
    sprachen.TR.setdefault('fr', {}).setdefault('Je Datei verschieden ({n} Dateien)', 'Différents selon le fichier ({n} fichiers)')
    sprachen.TR.setdefault('es', {}).setdefault('Je Datei verschieden ({n} Dateien)', 'Distintos por archivo ({n} archivos)')
    sprachen.TR.setdefault('it', {}).setdefault('Je Datei verschieden ({n} Dateien)', 'Diversi per file ({n} file)')
    sprachen.TR.setdefault('pt', {}).setdefault('Je Datei verschieden ({n} Dateien)', 'Diferentes por ficheiro ({n} ficheiros)')
    sprachen.TR.setdefault('nl', {}).setdefault('Je Datei verschieden ({n} Dateien)', 'Per bestand verschillend ({n} bestanden)')
    sprachen.TR.setdefault('pl', {}).setdefault('Je Datei verschieden ({n} Dateien)', 'Różne dla każdego pliku ({n} plików)')
    sprachen.TR.setdefault('ru', {}).setdefault('Je Datei verschieden ({n} Dateien)', 'Разные для каждого файла (файлов: {n})')
    sprachen.TR.setdefault('tr', {}).setdefault('Je Datei verschieden ({n} Dateien)', 'Dosyaya göre farklı ({n} dosya)')
except Exception:
    traceback.print_exc()

try:
    sprachen.TR.setdefault('en', {}).setdefault('Die Dateien von Auftrag {nummer} sind auf diesem PC nicht mehr vorhanden (abgelaufen oder gelöscht). Bitte den Kunden, sie noch einmal zu senden.', 'The files of job {nummer} are no longer on this PC (expired or deleted). Please ask the customer to send them again.')
    sprachen.TR.setdefault('fr', {}).setdefault('Die Dateien von Auftrag {nummer} sind auf diesem PC nicht mehr vorhanden (abgelaufen oder gelöscht). Bitte den Kunden, sie noch einmal zu senden.', 'Les fichiers de la commande {nummer} ne sont plus sur ce PC (expirés ou supprimés). Demandez au client de les renvoyer.')
    sprachen.TR.setdefault('es', {}).setdefault('Die Dateien von Auftrag {nummer} sind auf diesem PC nicht mehr vorhanden (abgelaufen oder gelöscht). Bitte den Kunden, sie noch einmal zu senden.', 'Los archivos del pedido {nummer} ya no están en este PC (caducados o eliminados). Pida al cliente que los envíe de nuevo.')
    sprachen.TR.setdefault('it', {}).setdefault('Die Dateien von Auftrag {nummer} sind auf diesem PC nicht mehr vorhanden (abgelaufen oder gelöscht). Bitte den Kunden, sie noch einmal zu senden.', 'I file dell’ordine {nummer} non sono più su questo PC (scaduti o eliminati). Chiedere al cliente di inviarli di nuovo.')
    sprachen.TR.setdefault('pt', {}).setdefault('Die Dateien von Auftrag {nummer} sind auf diesem PC nicht mehr vorhanden (abgelaufen oder gelöscht). Bitte den Kunden, sie noch einmal zu senden.', 'Os ficheiros do pedido {nummer} já não estão neste PC (expirados ou eliminados). Peça ao cliente que os envie novamente.')
    sprachen.TR.setdefault('nl', {}).setdefault('Die Dateien von Auftrag {nummer} sind auf diesem PC nicht mehr vorhanden (abgelaufen oder gelöscht). Bitte den Kunden, sie noch einmal zu senden.', 'De bestanden van opdracht {nummer} staan niet meer op deze pc (verlopen of verwijderd). Vraag de klant ze opnieuw te sturen.')
    sprachen.TR.setdefault('pl', {}).setdefault('Die Dateien von Auftrag {nummer} sind auf diesem PC nicht mehr vorhanden (abgelaufen oder gelöscht). Bitte den Kunden, sie noch einmal zu senden.', 'Pliki zlecenia {nummer} nie są już na tym komputerze (wygasły lub zostały usunięte). Poproś klienta o ponowne wysłanie.')
    sprachen.TR.setdefault('ru', {}).setdefault('Die Dateien von Auftrag {nummer} sind auf diesem PC nicht mehr vorhanden (abgelaufen oder gelöscht). Bitte den Kunden, sie noch einmal zu senden.', 'Файлов заказа {nummer} больше нет на этом ПК (истекли или удалены). Попросите клиента отправить их снова.')
    sprachen.TR.setdefault('tr', {}).setdefault('Die Dateien von Auftrag {nummer} sind auf diesem PC nicht mehr vorhanden (abgelaufen oder gelöscht). Bitte den Kunden, sie noch einmal zu senden.', '{nummer} numaralı siparişin dosyaları artık bu bilgisayarda yok (süresi doldu veya silindi). Lütfen müşteriden tekrar göndermesini isteyin.')
    sprachen.TR.setdefault('en', {}).setdefault('PrintPilot Mail läuft bereits (Symbol im Infobereich neben der Uhr).', 'PrintPilot Mail is already running (icon in the notification area next to the clock).')
    sprachen.TR.setdefault('fr', {}).setdefault('PrintPilot Mail läuft bereits (Symbol im Infobereich neben der Uhr).', 'PrintPilot Mail est déjà ouvert (icône dans la zone de notification près de l’horloge).')
    sprachen.TR.setdefault('es', {}).setdefault('PrintPilot Mail läuft bereits (Symbol im Infobereich neben der Uhr).', 'PrintPilot Mail ya se está ejecutando (icono en el área de notificación junto al reloj).')
    sprachen.TR.setdefault('it', {}).setdefault('PrintPilot Mail läuft bereits (Symbol im Infobereich neben der Uhr).', 'PrintPilot Mail è già in esecuzione (icona nell’area di notifica accanto all’orologio).')
    sprachen.TR.setdefault('pt', {}).setdefault('PrintPilot Mail läuft bereits (Symbol im Infobereich neben der Uhr).', 'O PrintPilot Mail já está em execução (ícone na área de notificação junto ao relógio).')
    sprachen.TR.setdefault('nl', {}).setdefault('PrintPilot Mail läuft bereits (Symbol im Infobereich neben der Uhr).', 'PrintPilot Mail is al actief (pictogram in het systeemvak naast de klok).')
    sprachen.TR.setdefault('pl', {}).setdefault('PrintPilot Mail läuft bereits (Symbol im Infobereich neben der Uhr).', 'PrintPilot Mail już działa (ikona w obszarze powiadomień obok zegara).')
    sprachen.TR.setdefault('ru', {}).setdefault('PrintPilot Mail läuft bereits (Symbol im Infobereich neben der Uhr).', 'PrintPilot Mail уже запущен (значок в области уведомлений рядом с часами).')
    sprachen.TR.setdefault('tr', {}).setdefault('PrintPilot Mail läuft bereits (Symbol im Infobereich neben der Uhr).', 'PrintPilot Mail zaten çalışıyor (saatin yanındaki bildirim alanında simge).')
except Exception:
    traceback.print_exc()

try:
    sprachen.TR.setdefault('en', {}).setdefault('Wie Hauptfenster ({drucker})', 'Same as main window ({drucker})')
    sprachen.TR.setdefault('fr', {}).setdefault('Wie Hauptfenster ({drucker})', 'Comme la fenêtre principale ({drucker})')
    sprachen.TR.setdefault('es', {}).setdefault('Wie Hauptfenster ({drucker})', 'Igual que la ventana principal ({drucker})')
    sprachen.TR.setdefault('it', {}).setdefault('Wie Hauptfenster ({drucker})', 'Come la finestra principale ({drucker})')
    sprachen.TR.setdefault('pt', {}).setdefault('Wie Hauptfenster ({drucker})', 'Igual à janela principal ({drucker})')
    sprachen.TR.setdefault('nl', {}).setdefault('Wie Hauptfenster ({drucker})', 'Zoals hoofdvenster ({drucker})')
    sprachen.TR.setdefault('pl', {}).setdefault('Wie Hauptfenster ({drucker})', 'Jak w oknie głównym ({drucker})')
    sprachen.TR.setdefault('ru', {}).setdefault('Wie Hauptfenster ({drucker})', 'Как в главном окне ({drucker})')
    sprachen.TR.setdefault('tr', {}).setdefault('Wie Hauptfenster ({drucker})', 'Ana penceredeki gibi ({drucker})')
    sprachen.TR.setdefault('en', {}).setdefault('z. B.', 'e.g.')
    sprachen.TR.setdefault('fr', {}).setdefault('z. B.', 'p. ex.')
    sprachen.TR.setdefault('es', {}).setdefault('z. B.', 'p. ej.')
    sprachen.TR.setdefault('it', {}).setdefault('z. B.', 'ad es.')
    sprachen.TR.setdefault('pt', {}).setdefault('z. B.', 'p. ex.')
    sprachen.TR.setdefault('nl', {}).setdefault('z. B.', 'bijv.')
    sprachen.TR.setdefault('pl', {}).setdefault('z. B.', 'np.')
    sprachen.TR.setdefault('ru', {}).setdefault('z. B.', 'напр.')
    sprachen.TR.setdefault('tr', {}).setdefault('z. B.', 'ör.')
except Exception:
    traceback.print_exc()


def _ausrichtung(win):
    cmb = getattr(win, 'cmb_orient', None)
    v = cmb.currentData() if cmb is not None else None
    return v if v in ('auto', 'hoch', 'quer') else 'auto'


def print_files(printer, files, auto_rotate=True, grayscale=False, header=None, orientation=None, duplex=None):
    o = orientation or _ORIENT_310.pop('next', None) or 'auto'
    d = _ORIENT_310.pop('duplex', None)
    if duplex is None:
        duplex = d
    if duplex is None:
        duplex = printer.duplex() not in (QPrinter.DuplexNone,)
    _ORIENT_310['zuletzt'] = {'ausrichtung': o, 'duplex': bool(duplex)}     # für Tests/Fehlersuche
    if o in ('hoch', 'quer'):
        auto_rotate = False              # feste Ausrichtung: Inhalt nicht drehen, nur einpassen
        try:
            printer.setPageOrientation(QPageLayout.Landscape if o == 'quer' else QPageLayout.Portrait)
        except Exception:
            pass
    if _gdi_ok(printer):
        job = None
        try:
            import windruck as _wd
            job = _wd.Job(printer.printerName(), printer.docName(), printer.copyCount(),
                          printer.collateCopies(), not grayscale, bool(duplex), None,
                          landscape=(o == 'quer')).open()
        except Exception:
            traceback.print_exc()          # Treiber/GDI nicht nutzbar → Druck über Qt
            job = None
        if job is not None:
            return _gdi_print_files(job, files, auto_rotate, grayscale, header)
    if not grayscale:
        try:
            printer.setColorMode(QPrinter.Color)
        except Exception:
            pass
    return _print_files_38(printer, files, auto_rotate=auto_rotate, grayscale=grayscale, header=header)


_new_printer_39 = _new_printer


def _new_printer(self, template=None):
    pr = _new_printer_39(self, template)
    o = _ausrichtung(self)
    if template is not None:
        try:
            if template.pageLayout().orientation() == QPageLayout.Landscape:
                o = 'quer'
            elif o == 'quer':
                o = 'hoch'               # im Druckdialog auf Hochformat umgestellt
        except Exception:
            pass
    _ORIENT_310['next'] = o
    if template is not None:
        _ORIENT_310['duplex'] = template.duplex() not in (QPrinter.DuplexNone,)
    else:
        cbd = getattr(self, 'cb_duplex', None)
        _ORIENT_310['duplex'] = bool(cbd is not None and cbd.isChecked())
    if o in ('hoch', 'quer'):
        try:
            pr.setPageOrientation(QPageLayout.Landscape if o == 'quer' else QPageLayout.Portrait)
        except Exception:
            pass
    return pr


# ---------------------------------------------------------------------------
# Copyshop-Erweiterung: Verbindung zu PrintPilot Upload
# ---------------------------------------------------------------------------
CS_STANDARD_URL = 'https://printpilot-mail.de/druck/'
_CS_TYPEN = {'application/pdf': ('PDF', '.pdf'), 'image/jpeg': ('JPEG', '.jpg'), 'image/png': ('PNG', '.png')}
_CS_MAX_DATEI = 150 * 1024 * 1024


class CsFehler(Exception):
    def __init__(self, text, code=0, kennung=''):
        super().__init__(text)
        self.code, self.kennung = code, kennung


def cs_basis_url(text):
    """Server-Adresse prüfen und vereinheitlichen; None, wenn ungültig."""
    u = (text or '').strip()
    if not u:
        return None
    if '://' not in u:
        u = 'https://' + u
    p = _up310.urlsplit(u)
    lokal = p.hostname in ('localhost', '127.0.0.1', '::1')
    if p.scheme != 'https' and not (p.scheme == 'http' and lokal):
        return None
    if not p.hostname:
        return None
    pfad = p.path or '/'
    if pfad.lower().endswith('.php'):
        pfad = pfad.rsplit('/', 1)[0] + '/'
    if not pfad.endswith('/'):
        pfad += '/'
    return _up310.urlunsplit((p.scheme, p.netloc, pfad, '', ''))


def cs_key_ok(key):
    return bool(_re310.fullmatch(r'ppu_[a-f0-9]{48}', key or ''))


def cs_anfrage(basis, key, aktion, methode='GET', params=None, daten=None, roh=False, timeout=25):
    q = {'aktion': aktion}
    q.update(params or {})
    url = _up310.urljoin(basis, 'api.php') + '?' + _up310.urlencode(q)
    body = None
    if daten is not None:
        body = json.dumps(daten).encode('utf-8')
    elif methode == 'POST':
        body = b''
    req = _ur310.Request(url, data=body, method=methode, headers={
        'Authorization': 'Bearer ' + key, 'X-Api-Key': key,
        'Content-Type': 'application/json', 'Accept': 'application/json',
        'User-Agent': f'PrintPilotMail/{APP_VERSION}'})
    try:
        with _ur310.urlopen(req, timeout=timeout) as r:
            inhalt = r.read(_CS_MAX_DATEI + 1)
            if len(inhalt) > _CS_MAX_DATEI:
                raise CsFehler(_('Datei ist zu groß.'))
            if roh:
                return inhalt, dict(r.headers)
            data = json.loads(inhalt.decode('utf-8'))
    except _ue310.HTTPError as e:
        text, kennung = '', ''
        try:
            d = json.loads(e.read(65536).decode('utf-8'))
            text, kennung = str(d.get('meldung') or ''), str(d.get('fehler') or '')
        except Exception:
            pass
        raise CsFehler(text or f'HTTP {e.code}', e.code, kennung)
    except CsFehler:
        raise
    except Exception as e:
        raise CsFehler(str(getattr(e, 'reason', '') or e) or e.__class__.__name__)
    if not isinstance(data, dict) or not data.get('ok'):
        raise CsFehler(str((data or {}).get('meldung') or _('Unerwartete Antwort vom Server.')))
    return data


def cs_ordner():
    return os.path.join(data_dir(), 'copyshop')


def cs_dateien_loeschen(job):
    for f in job.get('dateien', []):
        p = f.get('pfad')
        if p and os.path.isfile(p):
            try:
                os.remove(p)
            except OSError:
                pass
    d = job.get('ordner')
    if d and os.path.isdir(d):
        shutil.rmtree(d, ignore_errors=True)
    job['dateien_weg'] = True


def cs_abruf(basis, key, bekannte, pruefen, ausstehend, progress=None):
    """Hintergrund: Status melden, neue Aufträge laden, Zustand alter Aufträge prüfen.
    bekannte: ids, die schon lokal liegen (nur noch „abgeholt“ melden)."""
    erg = {'neu': [], 'zustand': {}, 'gemeldet': [], 'info': None, 'meldefehler': []}
    for m in ausstehend:                       # Statusmeldungen zuerst
        try:
            cs_anfrage(basis, key, 'status', 'POST', {'id': m['id']},
                       {'status': m['status'], 'seiten': m.get('seiten'), 'meldung': m.get('meldung', '')})
            erg['gemeldet'].append(m)
        except CsFehler as e:
            if e.code in (404, 410):           # Auftrag weg → Meldung erledigt
                erg['gemeldet'].append(m)
                erg['zustand'][m['id']] = {'vom_kunden_geloescht': 'geloescht', 'abgelaufen': 'abgelaufen'}.get(e.kennung, 'weg')
            else:
                erg['meldefehler'].append(m)
    erg['info'] = cs_anfrage(basis, key, 'info', timeout=15)
    liste = cs_anfrage(basis, key, 'auftraege')
    for a in liste.get('auftraege', []):
        aid = str(a.get('id') or '')
        if not _re310.fullmatch(r'[a-f0-9]{24}', aid):
            continue
        if aid in bekannte:
            cs_anfrage(basis, key, 'abgeholt', 'POST', {'id': aid})
            continue
        ordner = os.path.join(cs_ordner(), aid)
        os.makedirs(ordner, exist_ok=True)
        dateien = []
        for d in a.get('dateien', []):
            typ = _CS_TYPEN.get(d.get('typ'))
            if not typ:
                continue
            inhalt, _h = cs_anfrage(basis, key, 'datei', params={'id': aid, 'nr': d.get('nr')}, roh=True, timeout=120)
            if _hl310.sha256(inhalt).hexdigest() != (d.get('sha256') or ''):
                raise CsFehler(_('Prüfsumme stimmt nicht – Datei wurde unvollständig übertragen.'))
            pfad = os.path.join(ordner, f"{int(d.get('nr') or 0)}{typ[1]}")
            with open(pfad, 'wb') as fh:
                fh.write(inhalt)
            dateien.append({'nr': d.get('nr'), 'name': str(d.get('name') or os.path.basename(pfad))[:120],
                            'typ': typ[0], 'pfad': pfad, 'seiten': d.get('seiten'),
                            'optionen': cs_optionen(d.get('optionen') or a.get('optionen') or {})})
        cs_anfrage(basis, key, 'abgeholt', 'POST', {'id': aid})
        o = a.get('optionen') or {}
        erg['neu'].append({
            'id': aid, 'nummer': str(a.get('nummer') or '?')[:8], 'erstellt': a.get('erstellt') or '',
            'eingang': datetime.now().isoformat(timespec='seconds'),
            'optionen': cs_optionen(o),
            'seiten_gesamt': a.get('seiten_gesamt'), 'dateien': dateien, 'ordner': ordner,
            'status': 'neu', 'dateien_weg': False})
    if pruefen:
        try:
            erg['zustand'].update(cs_anfrage(basis, key, 'zustand', params={'ids': ','.join(pruefen[:200])}).get('zustand') or {})
        except CsFehler as e:
            if e.code != 400:              # ältere Web-App ohne „zustand“: Abruf trotzdem erfolgreich
                raise
            erg['hinweis'] = 'zustand'
    return erg


def cs_optionen(o):
    """Druckeinstellungen vom Server prüfen und vereinheitlichen."""
    o = o if isinstance(o, dict) else {}
    try:
        kopien = max(1, min(99, int(o.get('kopien') or 1)))
    except (TypeError, ValueError):
        kopien = 1
    return {'kopien': kopien,
            'farbe': 'farbe' if o.get('farbe') == 'farbe' else 'sw',
            'seiten': 'beidseitig' if o.get('seiten') == 'beidseitig' else 'einseitig',
            'format': o.get('format') if o.get('format') in ('hoch', 'quer') else 'auto'}


def cs_datei_optionen(job, f):
    """Einstellungen einer Datei (ab Web-App 1.2 je Datei, sonst die des Auftrags)."""
    return f.get('optionen') or job.get('optionen') or cs_optionen({})


def cs_seiten_gesamt(job):
    s = 0
    for f in job.get('dateien', []):
        if not f.get('seiten'):
            return job.get('seiten_gesamt')
        s += int(f['seiten']) * int(cs_datei_optionen(job, f).get('kopien', 1))
    return s or job.get('seiten_gesamt')


def _cs_optionen_text(o):
    teile = [f"{int(o.get('kopien', 1))}×",
             _('Farbe') if o.get('farbe') == 'farbe' else _('Schwarzweiß'),
             _('Beidseitig') if o.get('seiten') == 'beidseitig' else _('Einseitig'),
             _(dict(_AUSRICHTUNGEN).get(o.get('format'), 'Automatisch'))]
    return ' · '.join(teile)


_CS_STATUS_TEXT = {'neu': 'Neu', 'druckt': 'Wird gedruckt', 'gedruckt': 'Gedruckt', 'fehler': 'Fehler',
                   'kunde_geloescht': 'Vom Kunden gelöscht', 'abgelaufen': 'Abgelaufen'}


class CopyshopWindow(QWidget):
    """Eigenes Fenster mit den Aufträgen, die Kunden per QR-Code vom Handy senden."""

    COLS = ('Nr.', 'Eingang', 'Dateien', 'Seiten', 'Druckeinstellungen', 'Status')

    def __init__(self, win):
        super().__init__(None, Qt.Window)        # eigenständig: unabhängig vom Hauptfenster minimierbar
        self.win = win
        self.setAttribute(Qt.WA_QuitOnClose, False)
        self.setWindowTitle(_('Copyshop – Aufträge vom Handy') + ' – ' + APP_NAME)
        try:
            self.setWindowIcon(app_icon())
        except Exception:
            pass
        self.resize(1000, 480)
        lay = QVBoxLayout(self)

        top = QHBoxLayout()
        self.lbl_verbindung = QLabel('')
        self.lbl_verbindung.setTextFormat(Qt.PlainText)      # Shop-Name kommt vom Server
        self.lbl_verbindung.setWordWrap(True)
        self.btn_abrufen = QPushButton(_('Jetzt abrufen'))
        self.btn_abrufen.clicked.connect(lambda: cs_tick(self.win, sofort=True))
        top.addWidget(self.lbl_verbindung, 1)
        top.addWidget(self.btn_abrufen)
        lay.addLayout(top)

        self.table = QTableWidget(0, len(self.COLS))
        self.table.setHorizontalHeaderLabels([_(c) for c in self.COLS])
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        hh = self.table.horizontalHeader()
        for c in range(len(self.COLS)):
            hh.setSectionResizeMode(c, QHeaderView.ResizeToContents)
        hh.setSectionResizeMode(2, QHeaderView.Stretch)
        hh.setDefaultAlignment(Qt.AlignCenter)
        self.table.setWordWrap(False)
        self.table.setShowGrid(False)
        self.table.verticalHeader().setDefaultSectionSize(max(30, self.table.fontMetrics().height() + 14))
        try:
            self.table.setItemDelegate(_TableDelegate391(self.table))     # kein blauer Fokus-Rahmen um einzelne Zellen
        except Exception:
            pass
        pal = self.table.palette()
        for grp in (QPalette.Active, QPalette.Inactive):                 # Auswahl sieht immer gleich aus
            pal.setColor(grp, QPalette.Highlight, QColor(31, 95, 214, 70))
            pal.setColor(grp, QPalette.HighlightedText, pal.color(QPalette.Active, QPalette.Text))
        self.table.setPalette(pal)
        self.table.setStyleSheet('QTableWidget { outline: 0; }')
        self.table.itemSelectionChanged.connect(self.knoepfe)
        sc = QShortcut(QKeySequence(Qt.Key_Delete), self.table)
        sc.setContext(Qt.WidgetWithChildrenShortcut)
        sc.activated.connect(self.entfernen)
        lay.addWidget(self.table, 1)

        unten = QHBoxLayout()
        unten.addWidget(QLabel(_('Drucker:')))
        self.cmb_drucker = QComboBox()
        self.cmb_drucker.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.cmb_drucker.setMinimumContentsLength(30)
        self.cmb_drucker.setMaximumWidth(self.cmb_drucker.fontMetrics().horizontalAdvance('M' * 26) + 40)
        self.drucker_fuellen()
        self.cmb_drucker.currentIndexChanged.connect(self._drucker_gewaehlt)
        try:
            win.cmb_printer.currentTextChanged.connect(lambda _t: self.drucker_fuellen())
        except Exception:
            pass
        unten.addWidget(self.cmb_drucker)
        self.cb_auto = QCheckBox(_('Neue Aufträge automatisch drucken'))
        self.cb_auto.setChecked(bool(win.settings.get('copyshop_auto', False)))
        self.cb_auto.toggled.connect(self._auto_gewaehlt)
        unten.addWidget(self.cb_auto)
        unten.addStretch(1)
        self.btn_entfernen = QPushButton(_('Aus Liste entfernen'))
        self.btn_entfernen.clicked.connect(self.entfernen)
        self.btn_drucken = QPushButton(_('Drucken'))
        self.btn_drucken.setStyleSheet('font-weight: bold; padding: 6px 18px;')
        self.btn_drucken.setToolTip(_('Druckt die markierten Aufträge mit den Einstellungen des Kunden.'))
        self.btn_drucken.clicked.connect(self.drucken)
        unten.addWidget(self.btn_entfernen)
        unten.addWidget(self.btn_drucken)
        lay.addLayout(unten)

        self.lbl_hinweis = QLabel('')
        self.lbl_hinweis.setWordWrap(True)
        self.lbl_hinweis.setStyleSheet('color: gray;')
        lay.addWidget(self.lbl_hinweis)
        self.aktualisieren()

    def drucker_fuellen(self):
        """Erster Eintrag folgt dem Drucker des Hauptfensters; andere Drucker sind wählbar."""
        c = self.cmb_drucker
        c.blockSignals(True)
        c.clear()
        haupt = self.win.cmb_printer.currentText()
        c.addItem(_('Wie Hauptfenster ({drucker})').format(drucker=haupt), '')
        for n in QPrinterInfo.availablePrinterNames():
            c.addItem(n, n)
        eigen = self.win.settings.get('copyshop_drucker_eigen') or ''
        i = c.findData(eigen) if eigen else 0
        c.setCurrentIndex(i if i >= 0 else 0)
        c.blockSignals(False)
        c.setToolTip(_('Drucker:') + ' ' + self.drucker_name())
        try:
            v = c.view()
            v.setMinimumWidth(max((c.fontMetrics().horizontalAdvance(c.itemText(k)) for k in range(c.count())), default=0) + 40)
        except Exception:
            pass

    def drucker_name(self):
        return self.cmb_drucker.currentData() or self.win.cmb_printer.currentText()

    def _drucker_gewaehlt(self, _i):
        self.win.settings['copyshop_drucker_eigen'] = self.cmb_drucker.currentData() or ''
        self.win.settings.pop('copyshop_drucker', None)
        save_json(SETTINGS_FILE(), self.win.settings)
        self.cmb_drucker.setToolTip(_('Drucker:') + ' ' + self.drucker_name())

    def _auto_gewaehlt(self, an):
        self.win.settings['copyshop_auto'] = bool(an)
        save_json(SETTINGS_FILE(), self.win.settings)
        if an:
            QTimer.singleShot(0, lambda: cs_auto_drucken(self.win))

    def gewaehlte(self):
        ids = {self.table.item(i.row(), 0).data(Qt.UserRole) for i in self.table.selectionModel().selectedRows()}
        return [j for j in self.win._cs_jobs if j['id'] in ids]

    def knoepfe(self):
        sel = self.gewaehlte()
        self.btn_drucken.setEnabled(any(not j.get('dateien_weg') for j in sel))
        self.btn_entfernen.setEnabled(bool(sel))

    def aktualisieren(self):
        w = self.win
        ids = {j['id'] for j in self.gewaehlte()}
        self.table.setRowCount(0)
        for j in w._cs_jobs:
            r = self.table.rowCount()
            self.table.insertRow(r)
            try:
                eingang = datetime.fromisoformat(j.get('eingang') or j.get('erstellt')).strftime('%d.%m. %H:%M')
            except Exception:
                eingang = ''
            namen = ', '.join(f.get('name', '') for f in j.get('dateien', []))
            if j.get('dateien_weg'):
                namen = _('Dateien gelöscht') + (f' ({namen})' if namen and j.get('status') != 'kunde_geloescht' else '')
            seiten = cs_seiten_gesamt(j)
            if j.get('seiten_gedruckt') is not None:
                seiten_txt = _('{n} gedruckt').format(n=j['seiten_gedruckt'])
            else:
                seiten_txt = str(seiten) if seiten else '–'
            status = _(_CS_STATUS_TEXT.get(j.get('status'), j.get('status') or ''))
            if j.get('status') == 'fehler' and j.get('fehler'):
                status += ': ' + j['fehler'][:80]
            je = [cs_datei_optionen(j, f) for f in j.get('dateien', [])] or [j.get('optionen', {})]
            gleich = all(x == je[0] for x in je)
            einst_txt = _cs_optionen_text(je[0]) if gleich else _('Je Datei verschieden ({n} Dateien)').format(n=len(je))
            einst_tip = '\n'.join(f"{f.get('name', '')}: {_cs_optionen_text(cs_datei_optionen(j, f))}" for f in j.get('dateien', []))
            werte = (j.get('nummer', ''), eingang, namen, seiten_txt, einst_txt, status)
            for c, v in enumerate(werte):
                it = QTableWidgetItem(v)
                if c == 0:
                    it.setData(Qt.UserRole, j['id'])
                    f = it.font()
                    f.setBold(True)
                    f.setPointSizeF(f.pointSizeF() * 1.25)
                    it.setFont(f)
                if c in (2, 4):
                    it.setToolTip(einst_tip or namen)
                if c in (1, 3):
                    it.setTextAlignment(Qt.AlignCenter)
                if j.get('dateien_weg'):
                    it.setForeground(Qt.gray)
                elif c == 5 and j.get('status') == 'neu':
                    f = it.font()
                    f.setBold(True)
                    it.setFont(f)
                self.table.setItem(r, c, it)
            if j['id'] in ids:
                self.table.selectRow(r)
        if not ids:
            for r, j in enumerate(w._cs_jobs):
                if j.get('status') in ('neu', 'fehler') and not j.get('dateien_weg'):
                    self.table.selectRow(r)
                    break
        minuten, ab = cs_loeschregel(w._cs_info)
        if ab == 'upload':
            self.lbl_hinweis.setText(_('Kundendateien werden {n} Minuten nach dem Hochladen gelöscht – auch auf diesem PC, und sofort, wenn der Kunde sie löscht. Bitte zeitnah drucken.').format(n=minuten))
        else:
            self.lbl_hinweis.setText(_('Kundendateien werden {n} Minuten nach dem Druck auch auf diesem PC gelöscht – sofort, wenn der Kunde sie löscht.').format(n=minuten))
        self.verbindung_zeigen()
        self.knoepfe()

    def verbindung_zeigen(self):
        w = self.win
        if not cs_konfiguriert(w.settings):
            t = _('Noch keine Zugangsdaten eingetragen: Einstellungen → Copyshop-Erweiterung.')
            farbe = '#b06000'
        elif w._cs_fehler:
            t = _('Keine Verbindung:') + ' ' + w._cs_fehler
            farbe = '#c62828'
        elif w._cs_zuletzt:
            name = ((w._cs_info or {}).get('shop') or {}).get('name') or ''
            t = _('Verbunden mit „{name}“ · zuletzt geprüft {zeit}').format(name=name, zeit=w._cs_zuletzt.strftime('%H:%M:%S'))
            farbe = '#2e7d32'
        else:
            t = _('Verbinde …')
            farbe = 'gray'
        self.lbl_verbindung.setText(t)
        self.lbl_verbindung.setStyleSheet(f'color: {farbe};')

    def drucken(self):
        jobs = [j for j in self.gewaehlte() if not j.get('dateien_weg')]
        if not jobs:
            QMessageBox.information(self, APP_NAME, _('Bitte zuerst einen Auftrag mit vorhandenen Dateien auswählen.'))
            return
        for j in jobs:
            if not cs_drucken(self.win, j, interaktiv=True, parent=self):
                break

    def entfernen(self):
        jobs = self.gewaehlte()
        if not jobs:
            return
        offen = [j for j in jobs if j.get('status') in ('neu', 'fehler') and not j.get('dateien_weg')]
        if offen and QMessageBox.question(
                self, APP_NAME, _('{n} Auftrag/Aufträge wurden noch nicht gedruckt. Trotzdem aus der Liste entfernen und die Dateien auf diesem PC löschen?').format(n=len(offen)),
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
            return
        for j in jobs:
            cs_dateien_loeschen(j)
            self.win._cs_jobs.remove(j)
        cs_speichern(self.win)
        cs_anzeige(self.win)

    def closeEvent(self, ev):
        ev.ignore()
        self.hide()          # Abruf läuft weiter; wieder öffnen über „Copyshop“


def cs_konfiguriert(settings):
    return bool(settings.get('copyshop_an') and cs_basis_url(settings.get('copyshop_url') or '')
                and settings.get('copyshop_key'))


def cs_zugang(settings):
    basis = cs_basis_url(settings.get('copyshop_url') or '')
    try:
        key = unprotect_secret(settings.get('copyshop_key') or '')
    except Exception:
        key = ''
    return basis, key


def cs_laden(win):
    win._cs_jobs = []
    data = load_json(os.path.join(cs_ordner(), 'auftraege.json'), {})
    for j in (data.get('auftraege') if isinstance(data, dict) else None) or []:
        if isinstance(j, dict) and j.get('id'):
            if j.get('status') == 'druckt':
                j['status'] = 'fehler'
                j['fehler'] = _('Druck wurde unterbrochen.')
            win._cs_jobs.append(j)
    win._cs_pending = list(data.get('ausstehend') or []) if isinstance(data, dict) else []


def cs_speichern(win):
    try:
        os.makedirs(cs_ordner(), exist_ok=True)
        save_json(os.path.join(cs_ordner(), 'auftraege.json'),
                  {'auftraege': win._cs_jobs, 'ausstehend': win._cs_pending})
    except Exception:
        traceback.print_exc()


def cs_melden(win, job, status, seiten=None, meldung=''):
    win._cs_pending = [m for m in win._cs_pending if m['id'] != job['id']]   # nur der neueste Stand zählt
    win._cs_pending.append({'id': job['id'], 'status': status, 'seiten': seiten, 'meldung': meldung[:200]})
    cs_speichern(win)
    QTimer.singleShot(50, lambda: cs_tick(win, sofort=True))


def cs_loeschregel(info):
    """(minuten, ab): ab 'upload' = ab dem Hochladen (Web-App ab 1.1), 'druck' = ab dem Druck (1.0)."""
    info = info or {}
    if info.get('loeschen_nach_minuten'):
        return int(info['loeschen_nach_minuten']), info.get('loeschen_ab') or 'upload'
    if info.get('loeschen_nach_druck_minuten'):
        return int(info['loeschen_nach_druck_minuten']), 'druck'
    return 15, 'upload'


def _cs_zeit(text):
    """ISO-Zeit als lokale, naive datetime (Server sendet Zeitzone mit)."""
    t = datetime.fromisoformat(text)
    if t.tzinfo is not None:
        t = t.astimezone().replace(tzinfo=None)
    return t


def cs_aufraeumen(win):
    """Lokale Kopien zur selben Zeit wie auf dem Server löschen, Einträge nach 24 h entfernen."""
    minuten, ab = cs_loeschregel(win._cs_info)
    jetzt = datetime.now()
    geaendert = False
    for j in list(win._cs_jobs):
        try:
            if not j.get('dateien_weg') and j.get('status') != 'druckt':
                start = None
                if ab == 'upload':
                    start = j.get('erstellt') or j.get('eingang')
                elif j.get('gedruckt_am'):
                    start = j['gedruckt_am']
                if start and (jetzt - _cs_zeit(start)).total_seconds() >= minuten * 60:
                    cs_dateien_loeschen(j)
                    if j.get('status') in ('neu', 'fehler'):
                        j['status'] = 'abgelaufen'
                    geaendert = True
            alt = _cs_zeit(j.get('eingang') or j.get('erstellt') or jetzt.isoformat())
            if (jetzt - alt).total_seconds() > 24 * 3600:
                cs_dateien_loeschen(j)
                win._cs_jobs.remove(j)
                geaendert = True
        except Exception:
            traceback.print_exc()
    # verwaiste Ordner (z. B. nach einem Absturz)
    try:
        bekannt = {j['id'] for j in win._cs_jobs}
        for name in os.listdir(cs_ordner()):
            p = os.path.join(cs_ordner(), name)
            # nur alte Ordner: ein gerade laufender Abruf (oder ein zweites Fenster) schreibt evtl. noch hinein
            if os.path.isdir(p) and name not in bekannt and os.path.getmtime(p) < time.time() - 3600:
                shutil.rmtree(p, ignore_errors=True)
    except OSError:
        pass
    if geaendert:
        cs_speichern(win)
    return geaendert


def cs_tick(win, sofort=False):
    if not cs_konfiguriert(win.settings):
        cs_anzeige(win)
        return
    if win._cs_laeuft:
        if sofort:
            win._cs_nochmal = True
        return
    basis, key = cs_zugang(win.settings)
    if not basis or not key:
        win._cs_fehler = _('Server-Adresse oder API-Schlüssel ungültig.')
        cs_anzeige(win)
        return
    cs_aufraeumen(win)
    bekannte = {j['id'] for j in win._cs_jobs}
    pruefen = [j['id'] for j in win._cs_jobs if not j.get('dateien_weg')]
    ausstehend = list(win._cs_pending)
    win._cs_laeuft = True
    w = Worker(cs_abruf, basis, key, bekannte, pruefen, ausstehend)

    def fertig(erg):
        win._cs_laeuft = False
        win._cs_fehler = ''
        win._cs_zuletzt = datetime.now()
        win._cs_info = erg.get('info') or win._cs_info
        gemeldet = {(m['id'], m['status']) for m in erg.get('gemeldet', [])}
        win._cs_pending = [m for m in win._cs_pending if (m['id'], m['status']) not in gemeldet]
        neu = erg.get('neu') or []
        win._cs_jobs = neu[::-1] + win._cs_jobs if neu else win._cs_jobs
        for aid, z in (erg.get('zustand') or {}).items():
            for j in win._cs_jobs:
                if j['id'] == aid and not j.get('dateien_weg') and z in ('geloescht', 'weg', 'abgelaufen') \
                        and j.get('status') != 'druckt':
                    cs_dateien_loeschen(j)
                    j['status'] = 'kunde_geloescht' if z == 'geloescht' else (
                        j['status'] if j.get('status') == 'gedruckt' else 'abgelaufen')
        cs_speichern(win)
        cs_anzeige(win)
        if neu:
            _cs_neu_melden(win, neu)
        if win._cs_nochmal:
            win._cs_nochmal = False
            QTimer.singleShot(300, lambda: cs_tick(win))

    def fehler(msg):
        win._cs_laeuft = False
        win._cs_fehler = msg
        cs_anzeige(win)

    w.signals.done.connect(fertig)
    w.signals.error.connect(fehler)
    win._cs_worker = w
    win.pool.start(w)


def _cs_neu_melden(win, neu):
    """Neuer Auftrag: keine Windows-Benachrichtigung – das Copyshop-Fenster blinkt in der Taskleiste."""
    if not win.settings.get('copyshop_an'):
        return
    if win._cs_win is None:
        win._cs_win = CopyshopWindow(win)
    fw = win._cs_win
    fw.aktualisieren()
    if not fw.isVisible():
        fw.showMinimized()                       # nicht in den Vordergrund drängen
    try:
        if fw.isMinimized() or not fw.isActiveWindow():
            QApplication.alert(fw, 0)            # blinkt, bis das Fenster geöffnet wird
    except Exception:
        pass
    if win.settings.get('copyshop_auto'):
        QTimer.singleShot(200, lambda: cs_auto_drucken(win))


def cs_auto_drucken(win):
    for j in list(win._cs_jobs)[::-1]:          # älteste zuerst
        if j.get('status') == 'neu' and not j.get('dateien_weg'):
            if not cs_drucken(win, j, interaktiv=False):
                break


def _cs_drucker(win, job, o=None):
    """QPrinter für eine Datei eines Copyshop-Auftrags mit den Einstellungen des Kunden."""
    o = o or job.get('optionen', {})
    pr = QPrinter(QPrinter.HighResolution)
    name = win.settings.get('copyshop_drucker_eigen') or win.cmb_printer.currentText()
    if name in QPrinterInfo.availablePrinterNames():
        pr.setPrinterName(name)
    pr.setCopyCount(int(o.get('kopien', 1)))
    pr.setCollateCopies(True)
    pr.setColorMode(QPrinter.Color if o.get('farbe') == 'farbe' else QPrinter.GrayScale)
    pr.setDuplex(QPrinter.DuplexLongSide if o.get('seiten') == 'beidseitig' else QPrinter.DuplexNone)
    pr.setFullPage(False)
    return pr


def cs_drucken(win, job, interaktiv=True, parent=None):
    """Druckt einen Auftrag wie E-Mail-Anhänge (je Datei ein Druckauftrag). True = weiter."""
    if interaktiv:
        if not win.check_license():
            return False
    elif not getattr(win.lic, 'may_print', False):
        job['status'] = 'fehler'
        job['fehler'] = _('Keine gültige Lizenz – bitte Lizenz prüfen.')
        cs_anzeige(win)
        return False
    dateien = [f for f in job.get('dateien', []) if os.path.isfile(f.get('pfad', ''))]
    if not dateien:
        cs_dateien_loeschen(job)
        if job.get('status') in ('neu', 'fehler'):
            job['status'] = 'abgelaufen'
        cs_speichern(win)
        cs_anzeige(win)
        if interaktiv:
            QMessageBox.information(parent or win, APP_NAME, _('Die Dateien von Auftrag {nummer} sind auf diesem PC nicht mehr vorhanden (abgelaufen oder gelöscht). Bitte den Kunden, sie noch einmal zu senden.').format(nummer=job.get('nummer', '')))
        return True
    job['status'] = 'druckt'
    job.pop('fehler', None)
    cs_melden(win, job, 'druckt', 0)
    cs_anzeige(win)
    QApplication.setOverrideCursor(Qt.WaitCursor)
    gesamt, fehler = 0, ''
    try:
        for f in dateien:
            win.status(_('Copyshop-Auftrag {nummer}: drucke {datei} …').format(nummer=job['nummer'], datei=f['name']))
            QApplication.processEvents()
            o = cs_datei_optionen(job, f)
            pr = _cs_drucker(win, job, o)
            pr.setDocName(f"{job['nummer']} {f['name']}")
            n = print_files(pr, [(f['pfad'], f['typ'])], grayscale=(o.get('farbe') != 'farbe'),
                            header=None, orientation=o.get('format') or 'auto',
                            duplex=(o.get('seiten') == 'beidseitig'))
            del pr
            gesamt += int(n or f.get('seiten') or 0) * int(o.get('kopien', 1))
            QApplication.processEvents()
            _QThread.msleep(150)
    except Exception as e:
        traceback.print_exc()
        fehler = str(e) or e.__class__.__name__
    finally:
        QApplication.restoreOverrideCursor()
    if fehler:
        job['status'] = 'fehler'
        job['fehler'] = fehler
        cs_melden(win, job, 'fehler', None, fehler)
        win.status(_('Copyshop-Auftrag {nummer} konnte nicht gedruckt werden.').format(nummer=job['nummer']))
        cs_anzeige(win)
        if interaktiv:
            QMessageBox.warning(parent or win, APP_NAME, _('Copyshop-Auftrag {nummer} konnte nicht gedruckt werden:').format(nummer=job['nummer']) + '\n\n' + fehler)
        return False
    seiten = gesamt
    job['status'] = 'gedruckt'
    job['seiten_gedruckt'] = seiten
    job['gedruckt_am'] = datetime.now().isoformat(timespec='seconds')
    cs_melden(win, job, 'gedruckt', seiten)
    win.status(_('Copyshop-Auftrag {nummer} gedruckt ({seiten} Seiten).').format(nummer=job['nummer'], seiten=seiten))
    cs_anzeige(win)
    try:
        QTimer.singleShot(500, _trim_memory)
    except Exception:
        pass
    return True


def cs_anzeige(win):
    offen = sum(1 for j in getattr(win, '_cs_jobs', []) if j.get('status') in ('neu', 'fehler') and not j.get('dateien_weg'))
    b = getattr(win, 'btn_copyshop', None)
    if b is not None:
        b.setText(_('Copyshop') + (f' ({offen})' if offen else ''))
        b.setStyleSheet('font-weight: bold; color: #c62828;' if offen else '')
    if getattr(win, '_cs_win', None) is not None:
        win._cs_win.aktualisieren()


def cs_fenster(win, nach_vorne=False):
    if not win.settings.get('copyshop_an'):
        return
    if win._cs_win is None:
        win._cs_win = CopyshopWindow(win)
    win._cs_win.aktualisieren()
    if win._cs_win.isMinimized():
        win._cs_win.showNormal()
    win._cs_win.show()
    if nach_vorne:
        win._cs_win.raise_()
        win._cs_win.activateWindow()


def cs_anwenden(win):
    """Nach Start oder Einstellungen: Abruf starten/stoppen, Knopf und Fenster ein-/ausblenden."""
    an = bool(win.settings.get('copyshop_an'))
    for w in (getattr(win, 'btn_copyshop', None), getattr(win, 'act_copyshop', None), getattr(win, 'act_copyshop_tray', None)):
        if w is not None:
            w.setVisible(an)
    if an:
        if not win._cs_timer.isActive():
            win._cs_timer.start(8000)
        cs_anzeige(win)
        QTimer.singleShot(200, lambda: cs_tick(win, sofort=True))
    else:
        win._cs_timer.stop()
        if win._cs_win is not None:
            win._cs_win.hide()


# ---------------------------------------------------------------------------
# Druckleiste und Hauptfenster
# ---------------------------------------------------------------------------
def _kurze_druckerwahl(cmb):
    """Druckerwahl schmal halten: Name wird gekürzt angezeigt, ganze Namen in der Liste."""
    cmb.setMinimumWidth(0)
    cmb.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
    cmb.setMinimumContentsLength(14)
    cmb.setMaximumWidth(cmb.fontMetrics().horizontalAdvance('M' * 13) + 40)


def _druckertip(cmb):
    def upd(_t=None):
        cmb.setToolTip(_('Drucker:') + ' ' + cmb.currentText())
        try:
            v = cmb.view()
            breit = max((cmb.fontMetrics().horizontalAdvance(cmb.itemText(i)) for i in range(cmb.count())), default=0)
            v.setMinimumWidth(breit + 40)
        except Exception:
            pass
    cmb.currentTextChanged.connect(upd)
    upd()


_init_310_prev = MainWindow.__init__


def _init_310(self, *args, **kwargs):
    # Copyshop-Zustand vor dem Rest anlegen (Signale können früh feuern)
    self._cs_jobs, self._cs_pending, self._cs_info = [], [], {}
    self._cs_win, self._cs_laeuft, self._cs_nochmal = None, False, False
    self._cs_fehler, self._cs_zuletzt, self._cs_worker = '', None, None
    _init_310_prev(self, *args, **kwargs)
    # 1 Druckleiste: Ausrichtung, kürzere Druckerwahl, „Drucken“
    try:
        lay = self.cmb_color.parentWidget().layout()
        self.lbl_orient = QLabel(_('Ausrichtung:'))
        self.cmb_orient = QComboBox()
        for key, label in _AUSRICHTUNGEN:
            self.cmb_orient.addItem(_(label), key)
        self.cmb_orient.setCurrentIndex(max(0, self.cmb_orient.findData(self.settings.get('ausrichtung') or 'auto')))
        tip = _(_TIP_ORIENT_310)
        self.cmb_orient.setToolTip(tip)
        self.lbl_orient.setToolTip(tip)
        i = lay.indexOf(self.cmb_color)
        lay.insertWidget(i + 1, self.lbl_orient)
        lay.insertWidget(i + 2, self.cmb_orient)

        def orient_merken(_i):
            self.settings['ausrichtung'] = self.cmb_orient.currentData()
            self.save_settings()
        self.cmb_orient.currentIndexChanged.connect(orient_merken)
    except Exception:
        traceback.print_exc()
    try:
        _kurze_druckerwahl(self.cmb_printer)
        _druckertip(self.cmb_printer)
        cbd = getattr(self, 'cb_duplex', None)
        if cbd is not None:
            cbd.setText(_('Beidseitig'))
    except Exception:
        traceback.print_exc()
    try:
        self.btn_print.setText(_('Drucken'))
        self.btn_print.setToolTip(_(_TIP_PRINT_310))
        _with_key(self.btn_print, 'Ctrl+P')
        self.btn_print.setStyleSheet('font-weight: bold; padding: 6px 18px;')
    except Exception:
        traceback.print_exc()
    # 2 Copyshop: Knopf oben, Menüeintrag, Abruf-Zeitgeber
    try:
        self._cs_timer = QTimer(self)
        self._cs_timer.timeout.connect(lambda: cs_tick(self))
        cs_laden(self)
        self.btn_copyshop = QPushButton(_('Copyshop'))
        self.btn_copyshop.setToolTip(_('Aufträge, die Kunden per QR-Code vom Handy gesendet haben'))
        self.btn_copyshop.clicked.connect(lambda: cs_fenster(self, nach_vorne=True))
        zeile = None
        for lay2 in self.findChildren(QHBoxLayout):
            if lay2.indexOf(self.btn_refresh) >= 0:
                zeile = lay2
                break
        if zeile is not None:
            pos = zeile.indexOf(self.sp_auto) if zeile.indexOf(self.sp_auto) >= 0 else zeile.indexOf(self.btn_refresh)
            zeile.insertSpacing(pos + 1, 16)
            zeile.insertWidget(pos + 2, self.btn_copyshop)
        self.btn_copyshop.setVisible(False)
        for m in self.menuBar().actions():
            menu = m.menu()
            if menu is not None and m.text() == _('&Datei'):
                self.act_copyshop = QAction(_('Copyshop-Aufträge …'), self)
                self.act_copyshop.triggered.connect(lambda _c=False: cs_fenster(self, nach_vorne=True))
                acts = menu.actions()
                menu.insertAction(acts[1] if len(acts) > 1 else None, self.act_copyshop)
                break
        try:
            if self.tray is not None and self.tray.contextMenu() is not None:
                tm = self.tray.contextMenu()
                self.act_copyshop_tray = QAction(_('Copyshop-Aufträge …'), tm)
                self.act_copyshop_tray.triggered.connect(lambda _c=False: cs_fenster(self, nach_vorne=True))
                acts = tm.actions()
                tm.insertAction(acts[1] if len(acts) > 1 else None, self.act_copyshop_tray)
        except Exception:
            traceback.print_exc()
        cs_anwenden(self)
        if self.settings.get('copyshop_an'):
            QTimer.singleShot(1500, lambda: self.isVisible() and cs_fenster(self))
    except Exception:
        traceback.print_exc()


MainWindow.__init__ = _init_310


def _cs_schliessen(win):
    fw = getattr(win, '_cs_win', None)
    if fw is not None:
        try:
            fw.hide()
            fw.deleteLater()
        except Exception:
            pass
        win._cs_win = None


_quit_310_prev = MainWindow.quit_app


def _quit_310(self, *args, **kwargs):
    _cs_schliessen(self)
    return _quit_310_prev(self, *args, **kwargs)


MainWindow.quit_app = _quit_310

_close_310_prev = MainWindow.closeEvent


def _close_310(self, ev):
    _close_310_prev(self, ev)
    if ev.isAccepted():                          # Programm wird beendet (nicht nur in den Infobereich)
        _cs_schliessen(self)
        QApplication.instance().quit()


MainWindow.closeEvent = _close_310

_on_settings_310_prev = MainWindow.on_settings


def _on_settings_310(self, *args, **kwargs):
    r = _on_settings_310_prev(self, *args, **kwargs)
    try:
        cs_anwenden(self)
        if self.settings.get('copyshop_an') and cs_konfiguriert(self.settings):
            cs_fenster(self, nach_vorne=True)
    except Exception:
        traceback.print_exc()
    return r


MainWindow.on_settings = _on_settings_310

_settings_init_310_prev = SettingsDialog.__init__


def _settings_init_310(self, parent, settings):
    _settings_init_310_prev(self, parent, settings)
    try:
        lay = self.layout()
        g = QGroupBox(_('Copyshop-Erweiterung'))
        gv = QVBoxLayout(g)
        self.cb_cs = QCheckBox(_('Copyshop-Erweiterung einschalten'))
        self.cb_cs.setChecked(bool(settings.get('copyshop_an')))
        gv.addWidget(self.cb_cs)
        hint = QLabel(_('Druckaufträge, die Kunden per QR-Code vom Handy senden (PrintPilot Upload), erscheinen in einem eigenen Fenster und werden mit den Einstellungen des Kunden gedruckt.'))
        hint.setWordWrap(True)
        hint.setStyleSheet('color: gray;')
        gv.addWidget(hint)
        f = QFormLayout()
        self.ed_cs_url = QLineEdit(settings.get('copyshop_url') or '')      # leer, solange nichts eingetragen wurde
        self.ed_cs_key = QLineEdit()
        self.ed_cs_key.setEchoMode(QLineEdit.Password)
        if settings.get('copyshop_key'):
            self.ed_cs_key.setPlaceholderText(_('gespeichert – zum Ändern neu eingeben'))
        self.ed_cs_key.setToolTip(_('Der API-Schlüssel beginnt mit „ppu_“. Sie finden ihn im Shop-Bereich der Web-Anwendung unter Einstellungen.'))
        f.addRow(_('Server-Adresse:'), self.ed_cs_url)
        f.addRow(_('API-Schlüssel:'), self.ed_cs_key)
        gv.addLayout(f)
        row = QHBoxLayout()
        self.btn_cs_test = QPushButton(_('Verbindung testen'))
        self.lbl_cs_test = QLabel('')
        self.lbl_cs_test.setTextFormat(Qt.PlainText)
        self.lbl_cs_test.setWordWrap(True)
        row.addWidget(self.btn_cs_test)
        row.addWidget(self.lbl_cs_test, 1)
        gv.addLayout(row)
        self.btn_cs_test.clicked.connect(lambda: _cs_testen(self))

        def schalten(an):
            for w in (self.ed_cs_url, self.ed_cs_key, self.btn_cs_test):
                w.setEnabled(an)
        self.cb_cs.toggled.connect(schalten)
        schalten(self.cb_cs.isChecked())
        lay.insertWidget(max(0, lay.count() - 1), g)
        _settings_scroll_310(self)
    except Exception:
        traceback.print_exc()


def _settings_scroll_310(dlg):
    """Inhalt des Einstellungsfensters in einen Bildlauf-Bereich legen (kleine Bildschirme)."""
    from PySide6.QtWidgets import QScrollArea, QFrame
    lay = dlg.layout()
    inhalt = QWidget()
    il = QVBoxLayout(inhalt)
    il.setContentsMargins(0, 0, 6, 0)
    while lay.count() > 1:
        it = lay.takeAt(0)
        if it.widget() is not None:
            il.addWidget(it.widget())
        elif it.layout() is not None:
            il.addLayout(it.layout())
        else:
            il.addItem(it)
    il.addStretch(1)
    sc = QScrollArea()
    sc.setWidgetResizable(True)
    sc.setFrameShape(QFrame.NoFrame)
    sc.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    sc.setWidget(inhalt)
    lay.insertWidget(0, sc, 1)
    try:
        frei = dlg.screen().availableGeometry().height() if dlg.screen() else 800
    except Exception:
        frei = 800
    hoch = inhalt.sizeHint().height() + 80
    breit = max(dlg.minimumWidth(), inhalt.sizeHint().width() + 40)
    sc.setMinimumWidth(inhalt.sizeHint().width() + 12)
    dlg.resize(breit, min(hoch, int(frei * 0.9)))


def _cs_dialog_werte(dlg):
    basis = cs_basis_url(dlg.ed_cs_url.text())
    key = dlg.ed_cs_key.text().strip()
    if not key and dlg.settings.get('copyshop_key'):
        try:
            key = unprotect_secret(dlg.settings['copyshop_key'])
        except Exception:
            key = ''
    return basis, key


def _cs_testen(dlg):
    basis, key = _cs_dialog_werte(dlg)
    if not basis:
        dlg.lbl_cs_test.setText(_('Bitte eine gültige https-Adresse eingeben.'))
        dlg.lbl_cs_test.setStyleSheet('color: #c62828;')
        return
    if not cs_key_ok(key):
        dlg.lbl_cs_test.setText(_('Der API-Schlüssel beginnt mit „ppu_“. Sie finden ihn im Shop-Bereich der Web-Anwendung unter Einstellungen.'))
        dlg.lbl_cs_test.setStyleSheet('color: #c62828;')
        return
    QApplication.setOverrideCursor(Qt.WaitCursor)
    try:
        info = cs_anfrage(basis, key, 'info', timeout=12)
        name = (info.get('shop') or {}).get('name') or ''
        dlg.lbl_cs_test.setText(_('Verbunden mit „{name}“.').format(name=name))
        dlg.lbl_cs_test.setStyleSheet('color: #2e7d32;')
    except CsFehler as e:
        dlg.lbl_cs_test.setText(_('Verbindung fehlgeschlagen:') + ' ' + str(e))
        dlg.lbl_cs_test.setStyleSheet('color: #c62828;')
    finally:
        QApplication.restoreOverrideCursor()


SettingsDialog.__init__ = _settings_init_310

_settings_ok_310_prev = SettingsDialog.on_ok


def _settings_ok_310(self):
    try:
        if hasattr(self, 'cb_cs'):
            s = self.settings
            an = self.cb_cs.isChecked()
            basis, key = _cs_dialog_werte(self)
            if an:
                if not basis:
                    QMessageBox.warning(self, APP_NAME, _('Bitte eine gültige https-Adresse eingeben.'))
                    return
                if not cs_key_ok(key):
                    QMessageBox.warning(self, APP_NAME, _('Der API-Schlüssel beginnt mit „ppu_“. Sie finden ihn im Shop-Bereich der Web-Anwendung unter Einstellungen.'))
                    return
            s['copyshop_an'] = an
            if basis:
                s['copyshop_url'] = basis
            neu = self.ed_cs_key.text().strip()
            if neu and cs_key_ok(neu):
                s['copyshop_key'] = protect_secret(neu)
    except Exception:
        traceback.print_exc()
    return _settings_ok_310_prev(self)


SettingsDialog.on_ok = _settings_ok_310


# Bedienungsanleitung: Knopf heißt jetzt „Drucken“
def _fix_manual_310():
    try:
        for lang, secs in sprachen.MANUAL.items():
            tr = sprachen.TR.get(lang, {}) if lang != 'de' else {}
            alt = tr.get('Angehakte drucken', 'Angehakte drucken')
            neu = tr.get('Drucken', 'Drucken')
            for i, (head, bullets) in enumerate(secs):
                secs[i] = (head, [b.replace('„' + alt + '“', '„' + neu + '“').replace('"' + alt + '"', '"' + neu + '"')
                                  .replace('«' + alt + '»', '«' + neu + '»').replace('« ' + alt + ' »', '« ' + neu + ' »')
                                  .replace(alt, neu) for b in bullets])
    except Exception:
        traceback.print_exc()


_fix_manual_310()

# ---- 3.10: PrintPilot Mail läuft nur einmal (sonst stören sich zwei Fenster gegenseitig) ----
from PySide6.QtCore import QLockFile as _QLockFile310
from PySide6.QtNetwork import QLocalServer as _QLocalServer310, QLocalSocket as _QLocalSocket310

_INSTANZ_310 = {}


def _instanz_name():
    return 'PrintPilotMail-' + _hl310.sha1(os.path.abspath(data_dir()).lower().encode('utf-8')).hexdigest()[:12]


_main_310_prev = main


def main():
    if len(sys.argv) >= 3 and sys.argv[1] == '--selbsttest':
        return _main_310_prev()
    try:
        os.makedirs(data_dir(), exist_ok=True)
        lock = _QLockFile310(os.path.join(data_dir(), 'printpilot.lock'))
        lock.setStaleLockTime(0)                 # Absturz: Sperre wird über die Prozess-ID erkannt und freigegeben
        if not lock.tryLock(200):
            sock = _QLocalSocket310()
            sock.connectToServer(_instanz_name())
            if sock.waitForConnected(800):
                sock.write(b'zeigen')
                sock.flush()
                sock.waitForBytesWritten(800)
                sock.disconnectFromServer()
                return
            _INSTANZ_310['app'] = QApplication(sys.argv)      # für die Meldung nötig
            QMessageBox.information(None, APP_NAME, _('PrintPilot Mail läuft bereits (Symbol im Infobereich neben der Uhr).'))
            return
        _INSTANZ_310['lock'] = lock
    except Exception:
        traceback.print_exc()
    return _main_310_prev()


_init_310b_prev = MainWindow.__init__


def _init_310b(self, *args, **kwargs):
    _init_310b_prev(self, *args, **kwargs)
    try:
        srv = _QLocalServer310(self)
        name = _instanz_name()
        if not srv.listen(name):
            _QLocalServer310.removeServer(name)  # Reste nach einem Absturz
            srv.listen(name)

        def zeigen():
            c = srv.nextPendingConnection()
            if c is not None:
                c.disconnected.connect(c.deleteLater)
            self.showNormal()
            self.raise_()
            self.activateWindow()
        srv.newConnection.connect(zeigen)
        self._instanz_server = srv
    except Exception:
        traceback.print_exc()


MainWindow.__init__ = _init_310b


# ---- Selbsttest 3.10: Ausrichtung (Qt und Windows-GDI) ------------------------
_selftest_39 = selftest


def selftest(out_dir):
    _selftest_39(out_dir)
    zeilen = []
    try:
        from PIL import Image
        import pypdfium2 as _pdfium
        bild = os.path.join(out_dir, 'quer.png')
        Image.new('RGB', (900, 450), (20, 20, 200)).save(bild)
        erg = []
        for o in ('auto', 'hoch', 'quer'):
            out = os.path.join(out_dir, 'ausrichtung_%s.pdf' % o)
            pr = QPrinter(QPrinter.HighResolution)
            pr.setOutputFormat(QPrinter.PdfFormat)
            pr.setOutputFileName(out)
            print_files(pr, [(bild, 'PNG')], orientation=o)
            del pr
            d = _pdfium.PdfDocument(out)
            w_, h_ = d[0].get_size()
            d.close()
            erg.append(w_ > h_)
        if erg != [False, False, True]:
            raise RuntimeError('quer-Seiten: %r' % erg)
        zeilen.append('ausrichtung ok')
    except Exception:
        zeilen.append('ausrichtung FEHLER\n' + traceback.format_exc())
    if os.name == 'nt':
        try:
            name = 'Microsoft Print to PDF'
            if name in QPrinterInfo.availablePrinterNames():
                import windruck as _wd
                job = _wd.Job(name, 'Ausrichtung', 1, True, True, False, os.path.join(out_dir, 'gdi_quer.pdf'),
                              landscape=True).open()
                breit, hoch = job.width, job.height
                job.close()
                if breit <= hoch:
                    raise RuntimeError('Querformat nicht übernommen: %dx%d' % (breit, hoch))
                zeilen.append('windruck-quer ok, %dx%d' % (breit, hoch))
        except Exception:
            zeilen.append('windruck-quer FEHLER\n' + traceback.format_exc())
    with open(os.path.join(out_dir, 'selbsttest.txt'), 'a', encoding='utf-8') as f:
        f.write('\n' + '\n'.join(zeilen))

_MANUAL_310 = {'de': ('Copyshop-Erweiterung (Aufträge vom Handy)', ['Kunden scannen im Laden einen QR-Code und senden ihre Dateien mit Kopien, Farbe, ein-/beidseitig und Ausrichtung an PrintPilot Upload.', 'Einschalten unter Einstellungen → Copyshop-Erweiterung: Server-Adresse und API-Schlüssel aus dem Shop-Bereich eintragen, „Verbindung testen“.', 'Die Aufträge erscheinen im Fenster „Copyshop“ und werden mit den Einstellungen des Kunden gedruckt – auf Wunsch automatisch. Der Kunde sieht den Druckstatus auf seinem Handy.', '„Ausrichtung“ in der Druckleiste: Automatisch dreht jede Seite passend zum Blatt, Hochformat/Querformat bedruckt das Blatt immer so.']), 'en': ('Copy shop extension (jobs from phones)', ['Customers scan a QR code in the shop and send their files with copies, colour, single/double-sided and orientation to PrintPilot Upload.', 'Turn it on under Settings → Copy shop extension: enter the server address and the API key from the shop area, then “Test connection”.', 'Jobs appear in the “Copy shop” window and are printed with the customer’s settings – automatically if you like. The customer sees the print status on their phone.', '“Orientation” in the print bar: Automatic rotates each page to suit the sheet, Portrait/Landscape always prints the sheet that way.']), 'fr': ('Extension Copyshop (commandes depuis le téléphone)', ['Les clients scannent un QR code en boutique et envoient leurs fichiers (copies, couleur, recto/recto verso, orientation) à PrintPilot Upload.', 'Activation : Paramètres → Extension Copyshop ; saisir l’adresse du serveur et la clé API de l’espace boutique, puis « Tester la connexion ».', 'Les commandes apparaissent dans la fenêtre « Copyshop » et sont imprimées avec les réglages du client, automatiquement si souhaité. Le client voit l’état sur son téléphone.', '« Orientation » dans la barre d’impression : Automatique tourne chaque page selon la feuille, Portrait/Paysage imprime toujours ainsi.']), 'es': ('Extensión de copistería (pedidos desde el móvil)', ['Los clientes escanean un código QR en la tienda y envían sus archivos con copias, color, una/doble cara y orientación a PrintPilot Upload.', 'Actívela en Ajustes → Extensión de copistería: introduzca la dirección del servidor y la clave API del área de la tienda y pulse «Probar conexión».', 'Los pedidos aparecen en la ventana «Copistería» y se imprimen con los ajustes del cliente, automáticamente si lo desea. El cliente ve el estado en su móvil.', '«Orientación» en la barra de impresión: Automática gira cada página según la hoja; Vertical/Horizontal imprime siempre así.']), 'it': ('Estensione copisteria (ordini dal telefono)', ['I clienti scansionano un codice QR in negozio e inviano i file con copie, colore, fronte/retro e orientamento a PrintPilot Upload.', 'Attivazione: Impostazioni → Estensione copisteria; inserire indirizzo del server e chiave API dall’area negozio, poi «Prova connessione».', 'Gli ordini compaiono nella finestra «Copisteria» e vengono stampati con le impostazioni del cliente, anche automaticamente. Il cliente vede lo stato sul telefono.', '«Orientamento» nella barra di stampa: Automatico ruota ogni pagina in base al foglio, Verticale/Orizzontale stampa sempre così.']), 'pt': ('Extensão de reprografia (pedidos do telemóvel)', ['Os clientes leem um código QR na loja e enviam os ficheiros com cópias, cor, frente/frente e verso e orientação para o PrintPilot Upload.', 'Ative em Definições → Extensão de reprografia: introduza o endereço do servidor e a chave API da área da loja e clique em «Testar ligação».', 'Os pedidos aparecem na janela «Reprografia» e são impressos com as definições do cliente, automaticamente se quiser. O cliente vê o estado no telemóvel.', '«Orientação» na barra de impressão: Automática roda cada página conforme a folha; Vertical/Horizontal imprime sempre assim.']), 'nl': ('Copyshop-uitbreiding (opdrachten vanaf de telefoon)', ['Klanten scannen in de winkel een QR-code en sturen hun bestanden met kopieën, kleur, enkel-/dubbelzijdig en afdrukstand naar PrintPilot Upload.', 'Inschakelen via Instellingen → Copyshop-uitbreiding: serveradres en API-sleutel uit het winkelgedeelte invoeren, dan „Verbinding testen”.', 'Opdrachten verschijnen in het venster „Copyshop” en worden met de instellingen van de klant afgedrukt – desgewenst automatisch. De klant ziet de status op zijn telefoon.', '„Afdrukstand” in de afdrukbalk: Automatisch draait elke pagina passend bij het vel, Staand/Liggend drukt het vel altijd zo af.']), 'pl': ('Rozszerzenie dla punktu ksero (zlecenia z telefonu)', ['Klienci skanują w sklepie kod QR i wysyłają pliki z liczbą kopii, kolorem, drukiem jedno-/dwustronnym i orientacją do PrintPilot Upload.', 'Włączanie: Ustawienia → Rozszerzenie dla punktu ksero; wpisz adres serwera i klucz API ze strefy sklepu, potem „Testuj połączenie”.', 'Zlecenia pojawiają się w oknie „Punkt ksero” i są drukowane z ustawieniami klienta – na życzenie automatycznie. Klient widzi status na telefonie.', '„Orientacja” na pasku druku: Automatycznie obraca każdą stronę do arkusza, Pionowo/Poziomo zawsze drukuje arkusz w ten sposób.']), 'ru': ('Расширение для копицентра (заказы с телефона)', ['Клиенты сканируют QR-код в магазине и отправляют файлы с числом копий, цветом, одно-/двусторонней печатью и ориентацией в PrintPilot Upload.', 'Включение: Настройки → Расширение для копицентра; введите адрес сервера и API-ключ из раздела магазина, затем «Проверить соединение».', 'Заказы появляются в окне «Копицентр» и печатаются с настройками клиента – при желании автоматически. Клиент видит статус на телефоне.', '«Ориентация» на панели печати: «Автоматически» поворачивает страницу под лист, «Книжная/Альбомная» всегда печатает так.']), 'tr': ('Fotokopici eklentisi (telefondan siparişler)', ['Müşteriler dükkânda bir QR kod tarar ve dosyalarını kopya sayısı, renk, tek/çift taraf ve yönlendirmeyle PrintPilot Upload’a gönderir.', 'Açmak için: Ayarlar → Fotokopici eklentisi; mağaza alanındaki sunucu adresini ve API anahtarını girin, ardından „Bağlantıyı test et“.', 'Siparişler „Fotokopici“ penceresinde görünür ve müşterinin ayarlarıyla yazdırılır – istenirse otomatik. Müşteri durumu telefonunda görür.', 'Yazdırma çubuğundaki „Yönlendirme“: Otomatik her sayfayı kâğıda göre döndürür, Dikey/Yatay kâğıdı her zaman öyle yazdırır.'])}
try:
    for _lang, (_head, _bul) in _MANUAL_310.items():
        _secs = sprachen.MANUAL.get(_lang)
        if isinstance(_secs, list) and not any(h == _head for h, _b in _secs):
            _secs.append((_head, list(_bul)))
except Exception:
    traceback.print_exc()


# ===========================================================================
# Microsoft-Store-Version (siehe store_modus.py)
# ===========================================================================
_AUTOSTART_AUS = 'Der Autostart ist in Windows abgeschaltet. Bitte in den Windows-Einstellungen unter „Apps → Autostart“ für PrintPilot Mail einschalten.'
for _lang, _txt in {
    'en': 'Startup is turned off in Windows. Please turn it on for PrintPilot Mail in Windows Settings under “Apps → Startup”.',
    'fr': 'Le démarrage automatique est désactivé dans Windows. Activez-le pour PrintPilot Mail dans les paramètres Windows, sous « Applications → Démarrage ».',
    'es': 'El inicio automático está desactivado en Windows. Actívelo para PrintPilot Mail en la configuración de Windows, en «Aplicaciones → Inicio».',
    'it': 'L’avvio automatico è disattivato in Windows. Attivarlo per PrintPilot Mail nelle impostazioni di Windows, in «App → Avvio».',
    'pt': 'O arranque automático está desativado no Windows. Ative-o para o PrintPilot Mail nas definições do Windows, em «Aplicações → Arranque».',
    'nl': 'Automatisch opstarten is uitgeschakeld in Windows. Schakel het voor PrintPilot Mail in via de Windows-instellingen onder „Apps → Opstarten”.',
    'pl': 'Autostart jest wyłączony w systemie Windows. Włącz go dla PrintPilot Mail w ustawieniach systemu Windows: „Aplikacje → Autostart”.',
    'ru': 'Автозапуск отключён в Windows. Включите его для PrintPilot Mail в параметрах Windows: «Приложения → Автозагрузка».',
    'tr': 'Otomatik başlatma Windows’ta kapalı. Windows ayarlarında „Uygulamalar → Başlangıç“ bölümünden PrintPilot Mail için açın.',
}.items():
    sprachen.TR.setdefault(_lang, {})[_AUTOSTART_AUS] = _txt

_selftest_vor_store = selftest


def selftest(out_dir):
    _selftest_vor_store(out_dir)
    if not store_modus.ist_store():
        return
    try:
        with open(os.path.join(data_dir(), 'selbsttest.tmp'), 'w') as f:
            f.write('ok')
        os.remove(f.name)
        store_modus.durch_autostart_gestartet()
        store_modus.autostart_setzen(True)
        an = store_modus.autostart_aktiv()
        store_modus.autostart_setzen(False)
        if not an or store_modus.autostart_aktiv():
            raise RuntimeError('Autostart lässt sich nicht umschalten')
        zeile = 'store ok, %s, daten=%s' % (store_modus.paket_familie(), data_dir())
    except Exception:
        zeile = 'store FEHLER\n' + traceback.format_exc()
    with open(os.path.join(out_dir, 'selbsttest.txt'), 'a', encoding='utf-8') as f:
        f.write('\n' + zeile)


_main_vor_store = main


def main():
    if store_modus.ist_store() and '--selbsttest' not in sys.argv:
        try:
            if (load_json(SETTINGS_FILE(), {}).get('autostart_hidden', True)
                    and store_modus.durch_autostart_gestartet()):
                sys.argv.append('--minimiert')
        except Exception:
            traceback.print_exc()
    return _main_vor_store()


if __name__ == "__main__":
    main()
