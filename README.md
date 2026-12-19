# PrintPilot Mail

Sammelt PDF-, JPEG- und PNG-Anhänge aus bis zu drei E-Mail-Postfächern (IMAP mit App-Passwort, Microsoft-Anmeldung für Outlook.com/Hotmail/Microsoft 365 oder Gmail-API) in einer Liste und druckt sie per Klick.

- `anhang_drucker.py` – das Programm
- `lizenz.py` – Prüfung der Lizenzschlüssel (enthält nur den öffentlichen Schlüssel)
- `lizenz_generator.py` – erzeugt Lizenzschlüssel, braucht `privater_schluessel.pem` (niemals einchecken!)
- `PrintPilotMail.spec` – Bauanleitung für PyInstaller (schlanke Ordner-Version und Einzeldatei)

## Bauen und Veröffentlichen

Bei jedem Push auf `main` baut GitHub Actions:

- `PrintPilotMail-win64.zip` – Ordner-Version (startet schnell, kein Entpacken bei jedem Start)
- `PrintPilotMail.exe` – Einzeldatei
- `LizenzGenerator.exe`

und legt sie als Release `v<APP_VERSION>` ab (Version aus `anhang_drucker.py`). Für eine neue Version `APP_VERSION` erhöhen und pushen.

## Updates

Das Programm prüft einmal am Tag (und über „? → Nach Updates suchen …“) das neueste Release dieses Repos. Ist die Version höher als die installierte, lädt es nach Rückfrage die passende Datei, prüft die SHA-256-Prüfsumme, ersetzt sich nach dem Beenden und startet neu.

## Einstellungen im Repo (Settings → Secrets and variables → Actions → Variables)

- `SUPPORT_EMAIL` – Support-Adresse, wird im Programm (Fußzeile, Hilfe, Über-Dialog) angezeigt
- `SHOP_URL` – Link zur Kauf-/Verlängerungsseite
