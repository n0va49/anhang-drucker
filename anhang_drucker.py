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
import threading
import time
import traceback
from datetime import datetime
from email.utils import parseaddr, parsedate_to_datetime

from PySide6.QtCore import (QObject, QRunnable, QThreadPool, QTimer, Qt, QEventLoop,
                            QUrl, Signal, QRectF, QByteArray, QUrlQuery)
from PySide6.QtGui import (QDesktopServices, QImage, QImageReader, QPainter, QAction,
                           QShortcut, QKeySequence, QTextDocument, QFont, QPageLayout,
                           QIcon, QPixmap, QPalette, QColor)
from PySide6.QtPrintSupport import QPrintDialog, QPrinter, QPrinterInfo
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QCheckBox,
                               QComboBox, QDialog, QDialogButtonBox, QFileDialog,
                               QFormLayout, QHBoxLayout,
                               QHeaderView, QLabel, QLineEdit, QMainWindow,
                               QMessageBox, QPushButton, QSpinBox, QProgressDialog,
                               QStatusBar, QTableWidget, QTableWidgetItem,
                               QVBoxLayout, QWidget, QGroupBox, QSizePolicy,
                               QSystemTrayIcon, QMenu, QTextBrowser, QStyleFactory)

import lizenz
import sprachen
from icon_data import ICON_PNG
from sprachen import _

APP_NAME = "PrintPilot Mail"
APP_VERSION = "2.7"
TRIAL_DAYS = 3
SHOP_URL = "https://www.deine-webseite.de/anhang-drucker"  # PLATZHALTER: Link zur Kauf-/Verlängerungsseite
COPYRIGHT_HOLDER = "N0VA49"
COPYRIGHT_YEAR = 2026
SUPPORT_EMAIL = ""
MS_CLIENT_ID = ""  # Anwendungs-ID (Client-ID) der App-Registrierung im Microsoft-Entra-Portal
try:  # wird beim Bauen aus den GitHub-Variablen SUPPORT_EMAIL, SHOP_URL und MS_CLIENT_ID erzeugt
    import kontakt
    SUPPORT_EMAIL = getattr(kontakt, "SUPPORT_EMAIL", "") or SUPPORT_EMAIL
    SHOP_URL = getattr(kontakt, "SHOP_URL", "") or SHOP_URL
    MS_CLIENT_ID = getattr(kontakt, "MS_CLIENT_ID", "") or MS_CLIENT_ID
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
MS_TOKEN_FILE = lambda: os.path.join(data_dir(), "microsoft_token.dat")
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
MS_PROVIDER = "Outlook.com / Hotmail / Microsoft 365"
MS_IMAP_HOST = "outlook.office365.com"
MS_AUTHORITY = "https://login.microsoftonline.com/common"
MS_SCOPES = ["https://outlook.office.com/IMAP.AccessAsUser.All"]  # offline_access ergänzt MSAL selbst

PROVIDERS = [
    ('Gmail / Google Workspace', 'imap.gmail.com', 993, 'Bei Gmail brauchen Sie ein App-Passwort (nicht Ihr normales Passwort): Google-Konto → Sicherheit → 2-Schritt-Bestätigung einschalten → App-Passwörter. Das 16-stellige Passwort hier eintragen.', 'gmail.com googlemail.com'),
    (MS_PROVIDER, MS_IMAP_HOST, 993, 'Anmeldung über Microsoft: Beim Speichern öffnet sich Ihr Browser, dort melden Sie sich bei Microsoft an. Kein Passwort nötig. Falls die Verbindung danach abgelehnt wird: In Outlook im Web unter Einstellungen → E-Mail → Weiterleitung und IMAP den IMAP-Zugriff für Geräte und Apps erlauben.', 'outlook.com outlook.de outlook.at outlook.fr outlook.it outlook.es hotmail.com hotmail.de hotmail.fr hotmail.it hotmail.es hotmail.co.uk live.com live.de live.at live.fr live.it live.nl msn.com'),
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


class MsAuth:
    """Microsoft-Anmeldung (OAuth 2.0) für Outlook.com, Hotmail und Microsoft 365.
    Die Anmeldedaten (Token) werden mit DPAPI verschlüsselt im Datenordner gespeichert."""

    def __init__(self):
        import msal
        if not MS_CLIENT_ID:
            raise RuntimeError(_("Die Microsoft-Anmeldung ist in dieser Version nicht eingerichtet."))
        self.cache = msal.SerializableTokenCache()
        try:
            with open(MS_TOKEN_FILE(), "r", encoding="utf-8") as f:
                self.cache.deserialize(unprotect_secret(f.read().strip()))
        except (OSError, ValueError):
            pass
        self.app = msal.PublicClientApplication(MS_CLIENT_ID, authority=MS_AUTHORITY, token_cache=self.cache)

    def _save(self):
        if self.cache.has_state_changed:
            with open(MS_TOKEN_FILE(), "w", encoding="utf-8") as f:
                f.write(protect_secret(self.cache.serialize()))

    def token(self, user="", interactive=False):
        """Liefert (Konto, Zugriffstoken). Ohne interactive nur aus dem gespeicherten Token."""
        accounts = self.app.get_accounts(username=user) if user else self.app.get_accounts()
        result = None
        if accounts:
            result = self.app.acquire_token_silent(MS_SCOPES, account=accounts[0])
        if not (result and "access_token" in result):
            if not interactive:
                raise RuntimeError(_("Die Microsoft-Anmeldung ist abgelaufen. Bitte unter „E-Mail-Konto einrichten …“ "
                                     "erneut bei Microsoft anmelden."))
            result = self.app.acquire_token_interactive(MS_SCOPES, login_hint=user or None,
                                                        prompt="select_account", timeout=300)
        if not result or "access_token" not in result:
            err = (result or {}).get("error_description") or (result or {}).get("error") or "?"
            raise RuntimeError(_("Anmeldung bei Microsoft fehlgeschlagen.") + "\n\n(" + str(err).splitlines()[0] + ")")
        self._save()
        name = (result.get("id_token_claims") or {}).get("preferred_username") or user
        if not name:
            acc = self.app.get_accounts()
            name = acc[0].get("username") if acc else ""
        return name, result["access_token"]

    @staticmethod
    def forget():
        try:
            os.remove(MS_TOKEN_FILE())
        except OSError:
            pass


def xoauth2(user, token):
    return f"user={user}\x01auth=Bearer {token}\x01\x01".encode()


def imap_ready(acc):
    return acc.get("mode") == "imap" and bool(acc.get("password") or acc.get("auth") == "microsoft")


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
        ms = acc.get("auth") == "microsoft"
        self.connect(acc["host"], int(acc.get("port") or 993), acc["user"],
                     None if ms else unprotect_secret(acc.get("password")), acc.get("folder") or "INBOX",
                     oauth=ms)
        return self.email

    def connect(self, host, port, user, password, folder, oauth=False):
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
        if oauth:
            try:
                user, token = MsAuth().token(user)
                conn.authenticate("XOAUTH2", lambda _c: xoauth2(user, token))
            except imaplib.IMAP4.error as e:
                try:
                    conn.shutdown()
                except Exception:
                    pass
                raise RuntimeError(
                    _("Microsoft hat die Anmeldung angenommen, aber der IMAP-Zugriff wurde abgelehnt. Bitte in "
                      "Outlook im Web unter Einstellungen → E-Mail → Weiterleitung und IMAP den IMAP-Zugriff für "
                      "Geräte und Apps erlauben und es erneut versuchen.") + "\n\n(Server: "
                    + (e.args[0].decode(errors="replace") if e.args and isinstance(e.args[0], bytes) else str(e)) + ")")
            except Exception:
                try:
                    conn.shutdown()
                except Exception:
                    pass
                raise
        else:
            try:
                conn.login(user, password)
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
        self.login_data = (host, port, user, password, folder, oauth)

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
        if acc.pop("auth", None) == "microsoft":
            MsAuth.forget()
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


def restart_program():
    from PySide6.QtCore import QProcess
    cmd = own_command()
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
        self.cb_autostart.setChecked(settings.get("autostart", False))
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

    def is_ms(self):
        return not self.is_api() and PROVIDERS[self.cmb.currentIndex()][0] == MS_PROVIDER

    def on_provider(self, *_a, keep=False):
        api = self.is_api()
        for w in (self.ed_user, self.ed_pw, self.ed_host, self.sp_port, self.ed_folder):
            w.setVisible(not api)
            self.form.labelForField(w).setVisible(not api)
        ms = self.is_ms()
        self.ed_pw.setVisible(not api and not ms)
        self.form.labelForField(self.ed_pw).setVisible(not api and not ms)
        self.btn_test.setText(_("Bei Microsoft anmelden und speichern") if ms
                              else _("Verbindung prüfen und speichern"))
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
        if self.is_ms():
            self.save_microsoft()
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

    def save_microsoft(self):
        if not MS_CLIENT_ID:
            QMessageBox.warning(self, APP_NAME, _("Die Microsoft-Anmeldung ist in dieser Version nicht eingerichtet."))
            return
        user = self.ed_user.text().strip()
        host = self.ed_host.text().strip() or MS_IMAP_HOST
        port = self.sp_port.value()
        folder = self.ed_folder.text().strip() or "INBOX"
        box = {}

        def work():
            try:
                name, _tok = MsAuth().token(user, interactive=True)
                m = ImapMail()
                m.connect(host, port, name, None, folder, oauth=True)
                box["user"] = m.email
                m.close()
            except Exception as e:  # noqa: BLE001
                box["error"] = str(e) or e.__class__.__name__

        info = QProgressDialog(_("Ihr Browser wurde geöffnet. Bitte dort bei Microsoft anmelden und den Zugriff "
                                 "erlauben. Dieses Fenster schließt sich danach von selbst."), "", 0, 0, self)
        info.setWindowTitle(APP_NAME)
        info.setCancelButton(None)
        info.setWindowModality(Qt.WindowModal)
        info.setMinimumDuration(0)
        th = threading.Thread(target=work, daemon=True)
        th.start()
        info.show()
        while th.is_alive():
            QApplication.processEvents(QEventLoop.AllEvents, 100)
            th.join(0.05)
        info.close()
        if "error" in box:
            QMessageBox.warning(self, APP_NAME, box["error"])
            return
        acc = {"mode": "imap", "auth": "microsoft", "host": host, "port": port,
               "user": box.get("user") or user, "folder": folder}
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
        elif imap_ready(acc):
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
        if imap_ready(acc):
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


if __name__ == "__main__":
    main()
