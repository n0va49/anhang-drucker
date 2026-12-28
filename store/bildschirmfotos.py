# -*- coding: utf-8 -*-
"""Bildschirmfotos für den Store-Eintrag, mit erfundenen Beispiel-E-Mails.

Aufruf: python store/bildschirmfotos.py ZIELORDNER [Sprache ...]
"""
import os
import sys
import tempfile
import time

os.environ["APPDATA"] = tempfile.mkdtemp()
os.environ["QT_SCALE_FACTOR"] = "1.5"  # 1280x720 im Programm ergibt 1920x1080 im Bild
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import anhang_drucker as ad  # noqa: E402
import sprachen  # noqa: E402

# (Absender, Betreff, [(Datei, Größe in KB, Seiten)]) – Sprache folgt der Oberfläche
MAILS = {
    "de": [("Bäckerei Sommer", "Bestellung Flyer", [("Flyer_Sommerfest.pdf", 842, 2)]),
           ("Praxis Dr. Linde", "Überweisungsformulare", [("Formular_A5.pdf", 210, 1), ("Merkblatt.pdf", 388, 4)]),
           ("Holzbau Berger", "Lieferschein 2087", [("Lieferschein_2087.pdf", 96, 1)]),
           ("Anna Vogt", "Fotos für den Aushang", [("Garten.jpg", 2310, 1), ("Terrasse.jpg", 2745, 1)]),
           ("Stadtwerke Musterstadt", "Ihre Rechnung Dezember", [("Rechnung_12.pdf", 154, 3)]),
           ("Kanzlei Weber", "Vertragsentwurf", [("Vertrag_Entwurf.pdf", 520, 12)]),
           ("Sportverein Nord", "Plakat Winterturnier", [("Plakat_A3.png", 3890, 1)]),
           ("Malerbetrieb Kruse", "Angebot Treppenhaus", [("Angebot_311.pdf", 133, 2)]),
           ("Grundschule Am Park", "Elternbrief", [("Elternbrief.pdf", 175, 2)])],
    "en": [("Summer Bakery", "Flyer order", [("Flyer_summer_party.pdf", 842, 2)]),
           ("Dr Linden Surgery", "Referral forms", [("Form_A5.pdf", 210, 1), ("Leaflet.pdf", 388, 4)]),
           ("Berger Joinery", "Delivery note 2087", [("Delivery_note_2087.pdf", 96, 1)]),
           ("Anna Vale", "Photos for the notice board", [("Garden.jpg", 2310, 1), ("Terrace.jpg", 2745, 1)]),
           ("Sampletown Utilities", "Your December invoice", [("Invoice_12.pdf", 154, 3)]),
           ("Weaver Law Office", "Draft contract", [("Contract_draft.pdf", 520, 12)]),
           ("North Sports Club", "Winter tournament poster", [("Poster_A3.png", 3890, 1)]),
           ("Cruz Decorators", "Quote for stairwell", [("Quote_311.pdf", 133, 2)]),
           ("Park Primary School", "Letter to parents", [("Parents_letter.pdf", 175, 2)])],
}


def zustand(sprache):
    messages, printed = {}, {}
    jetzt = time.time()
    for i, (name, betreff, dateien) in enumerate(MAILS[sprache]):
        mid, ts = f"m{i}", jetzt - 1800 - i * 9400
        adresse = "info@" + "".join(c for c in name.lower() if c.isascii() and c.isalpha()) + ".example"
        messages[mid] = [{
            "key": f"{mid}:{k}:{datei}", "msg_id": mid, "thread_id": mid, "att_id": str(k), "inline_data": None,
            "filename": datei, "type": {"pdf": "PDF", "jpg": "JPEG", "png": "PNG"}[datei[-3:]],
            "size": kb * 1024, "pages": seiten, "inline": False, "sender_name": name, "sender_addr": adresse,
            "subject": betreff, "ts": ts, "to": "druck@copyshop.example", "cc": "", "date": "",
        } for k, (datei, kb, seiten) in enumerate(dateien)]
        if i >= 6:
            for a in messages[mid]:
                printed[a["key"]] = time.strftime("%d.%m.%Y %H:%M", time.localtime(ts + 600))
    return {"version": ad.STATE_VERSION, "messages": messages, "printed": printed, "hidden": {}}


def main(ziel, wunsch):
    os.makedirs(ziel, exist_ok=True)
    app = ad.QApplication([])
    app.setQuitOnLastWindowClosed(False)
    # kein Postfach und keine Hintergrundabfragen: nur die Beispieldaten anzeigen
    ad.MainWindow.check_updates = lambda *_a, **_k: None
    ad.MainWindow.on_account = lambda *_a, **_k: None

    def warten(sek):
        ende = time.time() + sek
        while time.time() < ende:
            app.processEvents()
            time.sleep(0.01)

    for sprache in wunsch or MAILS:
        for thema in ("light", "dark"):
            settings = {"language": sprache, "theme": thema, "days": 30, "update_auto": False, "auto": False}
            ad.save_json(ad.SETTINGS_FILE(), settings)
            ad.save_json(ad.STATE_FILE(), zustand(sprache))
            sprachen.set_language(sprache)
            ad.apply_appearance(app, settings)
            w = ad.MainWindow()
            w.resize(1280, 720)
            w.lbl_account.setText("druck@copyshop.example")
            w.load_cached_items()
            for r in range(4):
                w.table.item(r, 0).setCheckState(ad.Qt.Checked)
            w.show()
            warten(1.0)  # verzögerte Startmeldungen abwarten, dann den angemeldeten Zustand zeigen
            w.statusBar().clearMessage()
            w.btn_login.hide()
            w.btn_logout.show()
            w.btn_logout.setEnabled(True)
            w.btn_refresh.setEnabled(True)
            warten(0.3)
            w.grab().save(os.path.join(ziel, f"{sprache}_{thema}.png"))
            w._quitting = True
            w.hide()


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
