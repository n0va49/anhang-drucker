# PrintPilot Mail

Sammelt PDF- und Bild-Anhänge (JPEG, PNG, TIFF, GIF, BMP, WebP) aus bis zu drei E-Mail-Postfächern (IMAP mit App-Passwort, Microsoft-Anmeldung für Outlook.com/Hotmail/Microsoft 365 oder Gmail-API) in einer Liste und druckt sie per Klick.

- `anhang_drucker.py` – das Programm
- `lizenz.py` – Prüfung der Lizenzschlüssel (Ed25519-Signatur; enthält nur den öffentlichen Prüfschlüssel)
- `lizenz_generator.py` – erzeugt Lizenzschlüssel; braucht `lizenz_privat.pem` im selben Ordner. Diese Datei liegt nur beim Hersteller und wird niemals eingecheckt oder hochgeladen (`*.pem` steht in `.gitignore`).
- `PrintPilotMail.spec` – Bauanleitung für PyInstaller (schlanke Ordner-Version und Einzeldatei)

## Bauen und Veröffentlichen

Bei jedem Push auf `main` baut GitHub Actions:

- `PrintPilotMail-win64.zip` – Ordner-Version (startet schnell, kein Entpacken bei jedem Start)
- `PrintPilotMail.exe` – Einzeldatei

und legt sie als Release `v<APP_VERSION>` ab (Version aus `anhang_drucker.py`). Für eine neue Version `APP_VERSION` erhöhen und pushen.

`LizenzGenerator.exe` wird nur als Build-Artefakt (7 Tage) erzeugt und nie veröffentlicht. Ohne `lizenz_privat.pem` kann er keine Schlüssel erzeugen.

## Updates

Das Programm prüft einmal am Tag (und über „? → Nach Updates suchen …“) das neueste Release dieses Repos. Ist die Version höher als die installierte, lädt es nach Rückfrage die passende Datei, prüft die SHA-256-Prüfsumme, ersetzt sich nach dem Beenden und startet neu.

## Einstellungen im Repo (Settings → Secrets and variables → Actions → Variables)

- `SUPPORT_EMAIL` – Support-Adresse, wird im Programm (Fußzeile, Hilfe, Über-Dialog) angezeigt
- `SHOP_URL` – Link zur Kauf-/Verlängerungsseite

## Microsoft Store

Der Workflow `store.yml` baut `PrintPilotMail.msix` und Bildschirmfotos als Build-Artefakt „Store-Paket“ und testet das Paket installiert unter Windows. Das Paket bleibt unsigniert, Microsoft signiert es nach der Prüfung.

- `store/identitaet.json` – Name, Publisher und Anzeigename genau wie im Partner Center unter „Produktidentität“
- `store/AppxManifest.xml` – Paketmanifest, Version kommt aus `APP_VERSION`
- `store_modus.py` – Unterschiede der Store-Version: Updates über den Store, Autostart über Windows, Daten im Paketordner
