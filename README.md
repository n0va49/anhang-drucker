# PrintPilot Mail

Sammelt PDF-, JPEG- und PNG-Anhänge aus einem E-Mail-Postfach (IMAP mit App-Passwort oder Gmail-API) in einer Liste und druckt sie per Klick.

- `anhang_drucker.py` – das Programm
- `lizenz.py` – Prüfung der Lizenzschlüssel (enthält nur den öffentlichen Schlüssel)
- `lizenz_generator.py` – erzeugt Lizenzschlüssel, braucht `privater_schluessel.pem` (niemals einchecken!)

Bei jedem Push auf `main` baut GitHub Actions `PrintPilotMail.exe` und `LizenzGenerator.exe` (Reiter „Actions“ → letzter Lauf → Artifacts).
