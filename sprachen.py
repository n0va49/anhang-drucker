# -*- coding: utf-8 -*-
"""Übersetzungen. Schlüssel ist immer der deutsche Text."""

LANGUAGES = [("de", "Deutsch"), ("en", "English"), ("fr", "Français"), ("es", "Español"),
             ("it", "Italiano"), ("pt", "Português"), ("nl", "Nederlands"), ("pl", "Polski"),
             ("ru", "Русский"), ("tr", "Türkçe")]

_current = "de"


def set_language(code):
    global _current
    _current = code if code in dict(LANGUAGES) else "de"


def current_language():
    return _current


def system_language():
    import locale
    try:
        from PySide6.QtCore import QLocale
        code = QLocale.system().name()[:2]
    except Exception:
        code = (locale.getlocale()[0] or "de")[:2]
    return code if code in dict(LANGUAGES) else "en"


def _(text):
    if _current == "de":
        return text
    return TR.get(_current, {}).get(text, text)


def manual(code=None):
    return MANUAL.get(code or _current) or MANUAL["en"]


TR = {
    'en': {
        'Kein E-Mail-Konto eingerichtet.':
            'No email account set up.',
        'Server {server} nicht erreichbar ({fehler}).':
            'Server {server} not reachable ({fehler}).',
        'Anmeldung abgelehnt. Bitte E-Mail-Adresse und Passwort prüfen. Bei Gmail, Yahoo, iCloud und aktivem 2-Faktor-Schutz brauchen Sie ein App-Passwort.':
            'Login rejected. Please check your email address and password. Gmail, Yahoo, iCloud and accounts with two-factor authentication need an app password.',
        'Ordner „{ordner}“ nicht gefunden.':
            'Folder “{ordner}” not found.',
        'E-Mail nicht mehr auf dem Server gefunden.':
            'Email no longer found on the server.',
        'Bild konnte nicht gelesen werden: {datei}':
            'Could not read image: {datei}',
        'Drucker konnte nicht gestartet werden.':
            'Could not start the printer.',
        'Lizenziert für: {name}':
            'Licensed to: {name}',
        'Testversion: noch 1 Tag':
            'Trial: 1 day left',
        'Testversion: noch {n} Tage':
            'Trial: {n} days left',
        'Testphase abgelaufen':
            'Trial expired',
        'Lizenz':
            'License',
        'Sie können {app} {n} Tage kostenlos und ohne Einschränkung testen. Danach ist zum Drucken ein Lizenzschlüssel nötig. Die Liste und die Vorschau funktionieren weiterhin.':
            'You can try {app} free and without limits for {n} days. After that, printing requires a license key. The list and preview keep working.',
        'Lizenz kaufen:':
            'Buy a license:',
        'Fragen:':
            'Questions:',
        'Lizenzschlüssel hier einfügen:':
            'Paste your license key here:',
        'Aktivieren':
            'Activate',
        'Schließen':
            'Close',
        'Vielen Dank! {app} ist jetzt lizenziert für:':
            'Thank you! {app} is now licensed to:',
        'E-Mail-Konto einrichten':
            'Set up email account',
        'name@beispiel.de':
            'name@example.com',
        'App-Passwort bzw. Passwort':
            'App password or password',
        '(gespeichert)':
            '(saved)',
        'Ordner, der durchsucht wird. Standard: INBOX (Posteingang)':
            'Folder to search. Default: INBOX',
        'credentials.json auswählen …':
            'Choose credentials.json …',
        'Anbieter:':
            'Provider:',
        'E-Mail-Adresse:':
            'Email address:',
        'Passwort:':
            'Password:',
        'IMAP-Server:':
            'IMAP server:',
        'Port (SSL):':
            'Port (SSL):',
        'Ordner:':
            'Folder:',
        'Das Programm liest nur. Es löscht, verschiebt oder markiert keine E-Mails. Das Passwort wird verschlüsselt nur auf diesem PC gespeichert.':
            'The program only reads. It never deletes, moves or flags emails. The password is stored encrypted on this PC only.',
        'Verbindung prüfen und speichern':
            'Test connection and save',
        'Abbrechen':
            'Cancel',
        'Für Fortgeschrittene: Sie brauchen ein eigenes Google-Cloud-Projekt mit aktivierter Gmail-API und einer OAuth-Client-Datei (Desktop-App). Mit IMAP und App-Passwort (Eintrag „Gmail / Google Workspace“) geht es einfacher.':
            'For advanced users: you need your own Google Cloud project with the Gmail API enabled and an OAuth client file (desktop app). IMAP with an app password (entry “Gmail / Google Workspace”) is easier.',
        'credentials.json ist vorhanden.':
            'credentials.json is present.',
        'JSON-Dateien (*.json)':
            'JSON files (*.json)',
        'Das ist keine OAuth-Client-Datei vom Typ „Desktop-App“.':
            'This is not an OAuth client file of type “Desktop app”.',
        'Bitte zuerst die credentials.json auswählen.':
            'Please choose the credentials.json first.',
        'Bitte E-Mail-Adresse, Passwort und Server ausfüllen.':
            'Please fill in email address, password and server.',
        'Nicht angemeldet':
            'Not signed in',
        'Anmelden':
            'Sign in',
        'Abmelden':
            'Sign out',
        'E-Mail-Konto einrichten …':
            'Set up email account …',
        'Lizenz …':
            'License …',
        'Konto:':
            'Account:',
        'Suche':
            'Search',
        ' Tage':
            ' days',
        'Zeitraum: letzte':
            'Period: last',
        'Gedruckte ausblenden':
            'Hide printed',
        'Eingebettete Bilder/Logos ausblenden':
            'Hide embedded images/logos',
        'Kopffeld mitdrucken':
            'Print email header',
        'Bei E-Mails ohne Anhang, deren Bilder im Text stehen: die ganze E-Mail mit Absender, Empfänger, Datum, Betreff und Inhalt als ein Dokument drucken (z. B. als Nachweis). Aus: nur die Bilder einzeln drucken.':
            'For emails without attachments whose images are in the text: print the whole email with sender, recipient, date, subject and content as one document (e.g. as proof). Off: print only the images.',
        'Filtern nach Absender, Betreff, Datei …':
            'Filter by sender, subject, file …',
        'E-Mails jetzt abrufen':
            'Check emails now',
        'Automatisch abrufen alle':
            'Check automatically every',
        'Sek.':
            'sec.',
        'Öffnen / Vorschau':
            'Open / preview',
        'Drucken':
            'Print',
        'Speichern unter …':
            'Save as …',
        'Als gedruckt markieren':
            'Mark as printed',
        'Als nicht gedruckt markieren':
            'Mark as not printed',
        'Aus Liste entfernen':
            'Remove from list',
        'Alle auswählen':
            'Select all',
        'Markierte löschen':
            'Delete checked',
        'Entfernt die angehakten Einträge aus der Liste (im Postfach wird nichts gelöscht)':
            'Removes the checked entries from the list (nothing is deleted in the mailbox)',
        'Schwarzweiß':
            'Black & white',
        'Farbe':
            'Color',
        'Druckdialog anzeigen':
            'Show print dialog',
        'Angehakte drucken':
            'Print checked',
        'Drucker:':
            'Printer:',
        'Kopien:':
            'Copies:',
        'Druck:':
            'Mode:',
        'Lizenz eingeben / kaufen …':
            'Enter / buy license …',
        'Die Testphase ist abgelaufen.':
            'The trial period has expired.',
        'Zum Drucken und Speichern bitte einen Lizenzschlüssel eingeben.':
            'Please enter a license key to print and save.',
        'Fehler:':
            'Error:',
        '(kein Drucker gefunden)':
            '(no printer found)',
        'Anmeldung wird wiederhergestellt …':
            'Restoring sign-in …',
        'Bitte anmelden.':
            'Please sign in.',
        'Verbinde mit {server} …':
            'Connecting to {server} …',
        'Anmeldung fehlgeschlagen:':
            'Sign-in failed:',
        'Willkommen! Bitte zuerst Ihr E-Mail-Konto einrichten.':
            'Welcome! Please set up your email account first.',
        'Es fehlt noch die Datei credentials.json.':
            'The file credentials.json is missing.',
        'Bitte unter „E-Mail-Konto einrichten …“ auswählen.':
            'Please choose it under “Set up email account …”.',
        'Browser wird geöffnet – bitte bei Google anmelden …':
            'Opening browser – please sign in with Google …',
        'angemeldet':
            'signed in',
        'Angemeldet als {konto}':
            'Signed in as {konto}',
        'Wirklich abmelden?':
            'Really sign out?',
        'Abgemeldet. Das gespeicherte Passwort wurde gelöscht.':
            'Signed out. The saved password was deleted.',
        'Suche nach E-Mails mit Anhängen …':
            'Searching for emails with attachments …',
        '{n} neue E-Mails werden gelesen …':
            'Reading {n} new emails …',
        'E-Mails lesen …':
            'Reading emails …',
        'Aktualisiert um {zeit} – {n} Anhänge in der Liste.':
            'Updated at {zeit} – {n} attachments in the list.',
        'Abrufen …':
            'Checking …',
        'Automatischer Abruf fehlgeschlagen:':
            'Automatic check failed:',
        'Ganze E-Mail mit Kopffeld ({n} Bilder)':
            'Whole email with header ({n} images)',
        'Diese E-Mail hat {n} Anhang/Anhänge (PDF/JPEG/PNG)':
            'This email has {n} attachment(s) (PDF/JPEG/PNG)',
        'Bild im Text':
            'image in text',
        'Bild aus dem E-Mail-Text, als Anhang übernommen':
            'Image from the email text, added as attachment',
        '{n} Anhänge, davon {neu} noch nicht gedruckt':
            '{n} attachments, {neu} not yet printed',
        'Bitte zuerst anmelden.':
            'Please sign in first.',
        'Lade E-Mail':
            'Loading email',
        'Lade Anhang':
            'Loading attachment',
        'Zielordner wählen':
            'Choose target folder',
        '{n} Datei(en) gespeichert in {ordner}':
            '{n} file(s) saved to {ordner}',
        'Bitte zuerst Anhänge anhaken (oder Zeilen markieren).':
            'Please check attachments first (or select rows).',
        '{n} Anhang/Anhänge drucken':
            'Print {n} attachment(s)',
        'Drucken abgebrochen.':
            'Printing cancelled.',
        'Drucke {datei} …':
            'Printing {datei} …',
        '{n} Anhang/Anhänge an „{drucker}“ gesendet.':
            '{n} attachment(s) sent to “{drucker}”.',
        'Einige Dateien konnten nicht gedruckt werden:':
            'Some files could not be printed:',
        'Bitte zuerst Einträge anhaken oder markieren.':
            'Please check or select entries first.',
        '{n} Eintrag/Einträge aus der Liste löschen?':
            'Remove {n} entry/entries from the list?',
        'Die E-Mails im Postfach bleiben unverändert.':
            'The emails in your mailbox stay unchanged.',
        '{n} Eintrag/Einträge gelöscht.':
            '{n} entry/entries removed.',
        'Datum':
            'Date',
        'Absender':
            'Sender',
        'Betreff':
            'Subject',
        'Datei':
            'File',
        'Anhänge':
            'Attachments',
        'Typ':
            'Type',
        'Größe':
            'Size',
        'Gedruckt':
            'Printed',
        'Bei Gmail brauchen Sie ein App-Passwort (nicht Ihr normales Passwort): Google-Konto → Sicherheit → 2-Schritt-Bestätigung einschalten → App-Passwörter. Das 16-stellige Passwort hier eintragen.':
            'Gmail needs an app password (not your normal password): Google Account → Security → turn on 2-Step Verification → App passwords. Enter the 16-character password here.',
        'Bei GMX zuerst im Webmail unter Einstellungen → POP3/IMAP Abruf den IMAP-Zugriff erlauben. Mit 2-Faktor-Schutz: ein Anwendungspasswort verwenden.':
            'For GMX, first allow IMAP access in webmail under Settings → POP3/IMAP. With two-factor authentication, use an application password.',
        'Bei WEB.DE zuerst im Webmail unter Einstellungen → POP3/IMAP Abruf den IMAP-Zugriff erlauben. Mit 2-Faktor-Schutz: ein Anwendungspasswort verwenden.':
            'For WEB.DE, first allow IMAP access in webmail under Settings → POP3/IMAP. With two-factor authentication, use an application password.',
        'Bei T-Online im E-Mail-Center ein eigenes „Passwort für E-Mail-Programme“ anlegen und hier eintragen.':
            'For T-Online, create a separate “password for email programs” in the E-Mail Center and enter it here.',
        'Ihr normales Passwort des E-Mail-Postfachs.':
            'Your normal mailbox password.',
        'Bei Yahoo in den Kontoeinstellungen ein App-Passwort erzeugen und hier eintragen.':
            'For Yahoo, create an app password in your account settings and enter it here.',
        'Bei iCloud unter appleid.apple.com ein app-spezifisches Passwort erzeugen.':
            'For iCloud, create an app-specific password at appleid.apple.com.',
        'Server und Port finden Sie in der Hilfe Ihres E-Mail-Anbieters (Stichwort „IMAP-Server“). Hinweis: Outlook.com/Hotmail erlaubt keine Anmeldung per Passwort mehr.':
            "You can find server and port in your email provider's help (search for “IMAP server”). Note: Outlook.com/Hotmail no longer allows password sign-in.",
        'Anderer Anbieter (IMAP)':
            'Other provider (IMAP)',
        'Gmail über Google-API (eigene credentials.json, für Fortgeschrittene)':
            'Gmail via Google API (own credentials.json, advanced)',
        '&Datei':
            '&File',
        'Beenden':
            'Quit',
        '&Einstellungen':
            '&Settings',
        'Einstellungen …':
            'Settings …',
        '&Lizenz':
            '&License',
        'Lizenz anzeigen / eingeben …':
            'Show / enter license …',
        'Lizenz kaufen …':
            'Buy license …',
        'Bedienungsanleitung':
            'User guide',
        'Support kontaktieren …':
            'Contact support …',
        'Datenordner öffnen':
            'Open data folder',
        'Über {app}':
            'About {app}',
        'Version {v}':
            'Version {v}',
        'Support:':
            'Support:',
        'Einstellungen':
            'Settings',
        'Sprache:':
            'Language:',
        'Design:':
            'Theme:',
        'Hell':
            'Light',
        'Dunkel':
            'Dark',
        'Wie Windows':
            'Like Windows',
        'Mit Windows starten':
            'Start with Windows',
        'Beim Windows-Start nur im Infobereich (neben der Uhr) starten':
            'On Windows start, start only in the notification area (next to the clock)',
        'Beim Schließen im Infobereich weiterlaufen':
            'Keep running in the notification area when closed',
        'Hinweis anzeigen, wenn neue Anhänge eingehen':
            'Show a notification when new attachments arrive',
        'Schriftgröße:':
            'Font size:',
        'Normal':
            'Normal',
        'Groß':
            'Large',
        'Sehr groß':
            'Extra large',
        'Allgemein':
            'General',
        'Darstellung':
            'Appearance',
        'Speichern':
            'Save',
        'Die Sprache wird nach einem Neustart des Programms übernommen. Jetzt neu starten?':
            'The language will change after restarting the program. Restart now?',
        'Autostart konnte nicht geändert werden:':
            'Could not change autostart:',
        'Öffnen':
            'Open',
        '{n} neue Anhänge':
            '{n} new attachments',
        '{app} läuft im Infobereich weiter. Beenden über Rechtsklick auf das Symbol.':
            '{app} keeps running in the notification area. Quit via right-click on the icon.',
        'Neu: {n} Anhänge seit dem letzten Abruf':
            'New: {n} attachments since last check',
    },
    'fr': {
        'Kein E-Mail-Konto eingerichtet.':
            'Aucun compte e-mail configuré.',
        'Server {server} nicht erreichbar ({fehler}).':
            'Serveur {server} injoignable ({fehler}).',
        'Anmeldung abgelehnt. Bitte E-Mail-Adresse und Passwort prüfen. Bei Gmail, Yahoo, iCloud und aktivem 2-Faktor-Schutz brauchen Sie ein App-Passwort.':
            "Connexion refusée. Vérifiez l'adresse e-mail et le mot de passe. Gmail, Yahoo, iCloud et les comptes avec double authentification exigent un mot de passe d'application.",
        'Ordner „{ordner}“ nicht gefunden.':
            'Dossier « {ordner} » introuvable.',
        'E-Mail nicht mehr auf dem Server gefunden.':
            'E-mail introuvable sur le serveur.',
        'Bild konnte nicht gelesen werden: {datei}':
            "Impossible de lire l'image : {datei}",
        'Drucker konnte nicht gestartet werden.':
            "Impossible de démarrer l'imprimante.",
        'Lizenziert für: {name}':
            'Licence accordée à : {name}',
        'Testversion: noch 1 Tag':
            "Version d'essai : encore 1 jour",
        'Testversion: noch {n} Tage':
            "Version d'essai : encore {n} jours",
        'Testphase abgelaufen':
            "Période d'essai terminée",
        'Lizenz':
            'Licence',
        'Sie können {app} {n} Tage kostenlos und ohne Einschränkung testen. Danach ist zum Drucken ein Lizenzschlüssel nötig. Die Liste und die Vorschau funktionieren weiterhin.':
            "Vous pouvez essayer {app} gratuitement et sans limite pendant {n} jours. Ensuite, l'impression nécessite une clé de licence. La liste et l'aperçu restent disponibles.",
        'Lizenz kaufen:':
            'Acheter une licence :',
        'Fragen:':
            'Questions :',
        'Lizenzschlüssel hier einfügen:':
            'Collez votre clé de licence ici :',
        'Aktivieren':
            'Activer',
        'Schließen':
            'Fermer',
        'Vielen Dank! {app} ist jetzt lizenziert für:':
            'Merci ! {app} est désormais sous licence pour :',
        'E-Mail-Konto einrichten':
            'Configurer le compte e-mail',
        'name@beispiel.de':
            'nom@exemple.fr',
        'App-Passwort bzw. Passwort':
            "Mot de passe d'application ou mot de passe",
        '(gespeichert)':
            '(enregistré)',
        'Ordner, der durchsucht wird. Standard: INBOX (Posteingang)':
            'Dossier à parcourir. Par défaut : INBOX (boîte de réception)',
        'credentials.json auswählen …':
            'Choisir credentials.json …',
        'Anbieter:':
            'Fournisseur :',
        'E-Mail-Adresse:':
            'Adresse e-mail :',
        'Passwort:':
            'Mot de passe :',
        'IMAP-Server:':
            'Serveur IMAP :',
        'Port (SSL):':
            'Port (SSL) :',
        'Ordner:':
            'Dossier :',
        'Das Programm liest nur. Es löscht, verschiebt oder markiert keine E-Mails. Das Passwort wird verschlüsselt nur auf diesem PC gespeichert.':
            'Le programme lit uniquement. Il ne supprime, ne déplace et ne marque aucun e-mail. Le mot de passe est chiffré et stocké uniquement sur ce PC.',
        'Verbindung prüfen und speichern':
            'Tester la connexion et enregistrer',
        'Abbrechen':
            'Annuler',
        'Für Fortgeschrittene: Sie brauchen ein eigenes Google-Cloud-Projekt mit aktivierter Gmail-API und einer OAuth-Client-Datei (Desktop-App). Mit IMAP und App-Passwort (Eintrag „Gmail / Google Workspace“) geht es einfacher.':
            "Pour utilisateurs avancés : il faut un projet Google Cloud avec l'API Gmail activée et un fichier client OAuth (application de bureau). IMAP avec un mot de passe d'application (« Gmail / Google Workspace ») est plus simple.",
        'credentials.json ist vorhanden.':
            'credentials.json est présent.',
        'JSON-Dateien (*.json)':
            'Fichiers JSON (*.json)',
        'Das ist keine OAuth-Client-Datei vom Typ „Desktop-App“.':
            "Ce n'est pas un fichier client OAuth de type « Application de bureau ».",
        'Bitte zuerst die credentials.json auswählen.':
            "Veuillez d'abord choisir credentials.json.",
        'Bitte E-Mail-Adresse, Passwort und Server ausfüllen.':
            "Veuillez saisir l'adresse e-mail, le mot de passe et le serveur.",
        'Nicht angemeldet':
            'Non connecté',
        'Anmelden':
            'Se connecter',
        'Abmelden':
            'Se déconnecter',
        'E-Mail-Konto einrichten …':
            'Configurer le compte e-mail …',
        'Lizenz …':
            'Licence …',
        'Konto:':
            'Compte :',
        'Suche':
            'Recherche',
        ' Tage':
            ' jours',
        'Zeitraum: letzte':
            'Période : derniers',
        'Gedruckte ausblenden':
            'Masquer les imprimés',
        'Eingebettete Bilder/Logos ausblenden':
            'Masquer images/logos intégrés',
        'Kopffeld mitdrucken':
            "Imprimer l'en-tête",
        'Bei E-Mails ohne Anhang, deren Bilder im Text stehen: die ganze E-Mail mit Absender, Empfänger, Datum, Betreff und Inhalt als ein Dokument drucken (z. B. als Nachweis). Aus: nur die Bilder einzeln drucken.':
            "Pour les e-mails sans pièce jointe dont les images sont dans le texte : imprimer tout l'e-mail (expéditeur, destinataire, date, objet, contenu) en un seul document. Désactivé : imprimer seulement les images.",
        'Filtern nach Absender, Betreff, Datei …':
            'Filtrer par expéditeur, objet, fichier …',
        'E-Mails jetzt abrufen':
            'Relever les e-mails',
        'Automatisch abrufen alle':
            'Relever automatiquement toutes les',
        'Sek.':
            's',
        'Öffnen / Vorschau':
            'Ouvrir / aperçu',
        'Drucken':
            'Imprimer',
        'Speichern unter …':
            'Enregistrer sous …',
        'Als gedruckt markieren':
            'Marquer comme imprimé',
        'Als nicht gedruckt markieren':
            'Marquer comme non imprimé',
        'Aus Liste entfernen':
            'Retirer de la liste',
        'Alle auswählen':
            'Tout sélectionner',
        'Markierte löschen':
            'Supprimer la sélection',
        'Entfernt die angehakten Einträge aus der Liste (im Postfach wird nichts gelöscht)':
            "Retire les entrées cochées de la liste (rien n'est supprimé dans la boîte mail)",
        'Schwarzweiß':
            'Noir et blanc',
        'Farbe':
            'Couleur',
        'Druckdialog anzeigen':
            "Afficher la boîte d'impression",
        'Angehakte drucken':
            'Imprimer la sélection',
        'Drucker:':
            'Imprimante :',
        'Kopien:':
            'Copies :',
        'Druck:':
            'Mode :',
        'Lizenz eingeben / kaufen …':
            'Saisir / acheter une licence …',
        'Die Testphase ist abgelaufen.':
            "La période d'essai est terminée.",
        'Zum Drucken und Speichern bitte einen Lizenzschlüssel eingeben.':
            'Veuillez saisir une clé de licence pour imprimer et enregistrer.',
        'Fehler:':
            'Erreur :',
        '(kein Drucker gefunden)':
            '(aucune imprimante trouvée)',
        'Anmeldung wird wiederhergestellt …':
            'Restauration de la connexion …',
        'Bitte anmelden.':
            'Veuillez vous connecter.',
        'Verbinde mit {server} …':
            'Connexion à {server} …',
        'Anmeldung fehlgeschlagen:':
            'Échec de la connexion :',
        'Willkommen! Bitte zuerst Ihr E-Mail-Konto einrichten.':
            "Bienvenue ! Configurez d'abord votre compte e-mail.",
        'Es fehlt noch die Datei credentials.json.':
            'Le fichier credentials.json est manquant.',
        'Bitte unter „E-Mail-Konto einrichten …“ auswählen.':
            'Choisissez-le dans « Configurer le compte e-mail … ».',
        'Browser wird geöffnet – bitte bei Google anmelden …':
            'Ouverture du navigateur – connectez-vous à Google …',
        'angemeldet':
            'connecté',
        'Angemeldet als {konto}':
            'Connecté en tant que {konto}',
        'Wirklich abmelden?':
            'Vraiment se déconnecter ?',
        'Abgemeldet. Das gespeicherte Passwort wurde gelöscht.':
            'Déconnecté. Le mot de passe enregistré a été supprimé.',
        'Suche nach E-Mails mit Anhängen …':
            'Recherche des e-mails avec pièces jointes …',
        '{n} neue E-Mails werden gelesen …':
            'Lecture de {n} nouveaux e-mails …',
        'E-Mails lesen …':
            'Lecture des e-mails …',
        'Aktualisiert um {zeit} – {n} Anhänge in der Liste.':
            'Mis à jour à {zeit} – {n} pièces jointes dans la liste.',
        'Abrufen …':
            'Relève …',
        'Automatischer Abruf fehlgeschlagen:':
            'Échec de la relève automatique :',
        'Ganze E-Mail mit Kopffeld ({n} Bilder)':
            'E-mail complet avec en-tête ({n} images)',
        'Diese E-Mail hat {n} Anhang/Anhänge (PDF/JPEG/PNG)':
            'Cet e-mail a {n} pièce(s) jointe(s) (PDF/JPEG/PNG)',
        'Bild im Text':
            'image dans le texte',
        'Bild aus dem E-Mail-Text, als Anhang übernommen':
            "Image du texte de l'e-mail, reprise comme pièce jointe",
        '{n} Anhänge, davon {neu} noch nicht gedruckt':
            '{n} pièces jointes, dont {neu} non imprimées',
        'Bitte zuerst anmelden.':
            "Veuillez d'abord vous connecter.",
        'Lade E-Mail':
            "Chargement de l'e-mail",
        'Lade Anhang':
            'Chargement de la pièce jointe',
        'Zielordner wählen':
            'Choisir le dossier de destination',
        '{n} Datei(en) gespeichert in {ordner}':
            '{n} fichier(s) enregistré(s) dans {ordner}',
        'Bitte zuerst Anhänge anhaken (oder Zeilen markieren).':
            "Cochez d'abord des pièces jointes (ou sélectionnez des lignes).",
        '{n} Anhang/Anhänge drucken':
            'Imprimer {n} pièce(s) jointe(s)',
        'Drucken abgebrochen.':
            'Impression annulée.',
        'Drucke {datei} …':
            'Impression de {datei} …',
        '{n} Anhang/Anhänge an „{drucker}“ gesendet.':
            '{n} pièce(s) jointe(s) envoyée(s) à « {drucker} ».',
        'Einige Dateien konnten nicht gedruckt werden:':
            "Certains fichiers n'ont pas pu être imprimés :",
        'Bitte zuerst Einträge anhaken oder markieren.':
            "Cochez ou sélectionnez d'abord des entrées.",
        '{n} Eintrag/Einträge aus der Liste löschen?':
            'Retirer {n} entrée(s) de la liste ?',
        'Die E-Mails im Postfach bleiben unverändert.':
            'Les e-mails de la boîte restent inchangés.',
        '{n} Eintrag/Einträge gelöscht.':
            '{n} entrée(s) retirée(s).',
        'Datum':
            'Date',
        'Absender':
            'Expéditeur',
        'Betreff':
            'Objet',
        'Datei':
            'Fichier',
        'Anhänge':
            'Pièces jointes',
        'Typ':
            'Type',
        'Größe':
            'Taille',
        'Gedruckt':
            'Imprimé',
        'Bei Gmail brauchen Sie ein App-Passwort (nicht Ihr normales Passwort): Google-Konto → Sicherheit → 2-Schritt-Bestätigung einschalten → App-Passwörter. Das 16-stellige Passwort hier eintragen.':
            "Gmail exige un mot de passe d'application (pas votre mot de passe habituel) : Compte Google → Sécurité → activer la validation en deux étapes → Mots de passe des applications. Saisissez ici le mot de passe de 16 caractères.",
        'Bei GMX zuerst im Webmail unter Einstellungen → POP3/IMAP Abruf den IMAP-Zugriff erlauben. Mit 2-Faktor-Schutz: ein Anwendungspasswort verwenden.':
            "Pour GMX, autorisez d'abord l'accès IMAP dans le webmail (Paramètres → POP3/IMAP). Avec la double authentification, utilisez un mot de passe d'application.",
        'Bei WEB.DE zuerst im Webmail unter Einstellungen → POP3/IMAP Abruf den IMAP-Zugriff erlauben. Mit 2-Faktor-Schutz: ein Anwendungspasswort verwenden.':
            "Pour WEB.DE, autorisez d'abord l'accès IMAP dans le webmail (Paramètres → POP3/IMAP). Avec la double authentification, utilisez un mot de passe d'application.",
        'Bei T-Online im E-Mail-Center ein eigenes „Passwort für E-Mail-Programme“ anlegen und hier eintragen.':
            "Pour T-Online, créez un « mot de passe pour programmes e-mail » dans l'E-Mail-Center et saisissez-le ici.",
        'Ihr normales Passwort des E-Mail-Postfachs.':
            'Le mot de passe habituel de votre boîte mail.',
        'Bei Yahoo in den Kontoeinstellungen ein App-Passwort erzeugen und hier eintragen.':
            "Pour Yahoo, créez un mot de passe d'application dans les paramètres du compte et saisissez-le ici.",
        'Bei iCloud unter appleid.apple.com ein app-spezifisches Passwort erzeugen.':
            'Pour iCloud, créez un mot de passe pour app sur appleid.apple.com.',
        'Server und Port finden Sie in der Hilfe Ihres E-Mail-Anbieters (Stichwort „IMAP-Server“). Hinweis: Outlook.com/Hotmail erlaubt keine Anmeldung per Passwort mehr.':
            "Le serveur et le port figurent dans l'aide de votre fournisseur (« serveur IMAP »). Remarque : Outlook.com/Hotmail n'autorise plus la connexion par mot de passe.",
        'Anderer Anbieter (IMAP)':
            'Autre fournisseur (IMAP)',
        'Gmail über Google-API (eigene credentials.json, für Fortgeschrittene)':
            "Gmail via l'API Google (credentials.json propre, avancé)",
        '&Datei':
            '&Fichier',
        'Beenden':
            'Quitter',
        '&Einstellungen':
            '&Paramètres',
        'Einstellungen …':
            'Paramètres …',
        '&Lizenz':
            '&Licence',
        'Lizenz anzeigen / eingeben …':
            'Afficher / saisir la licence …',
        'Lizenz kaufen …':
            'Acheter une licence …',
        'Bedienungsanleitung':
            "Mode d'emploi",
        'Support kontaktieren …':
            'Contacter le support …',
        'Datenordner öffnen':
            'Ouvrir le dossier de données',
        'Über {app}':
            'À propos de {app}',
        'Version {v}':
            'Version {v}',
        'Support:':
            'Support :',
        'Einstellungen':
            'Paramètres',
        'Sprache:':
            'Langue :',
        'Design:':
            'Thème :',
        'Hell':
            'Clair',
        'Dunkel':
            'Sombre',
        'Wie Windows':
            'Comme Windows',
        'Mit Windows starten':
            'Démarrer avec Windows',
        'Beim Windows-Start nur im Infobereich (neben der Uhr) starten':
            "Au démarrage de Windows, démarrer uniquement dans la zone de notification (près de l'horloge)",
        'Beim Schließen im Infobereich weiterlaufen':
            'Continuer dans la zone de notification à la fermeture',
        'Hinweis anzeigen, wenn neue Anhänge eingehen':
            "Afficher une notification à l'arrivée de nouvelles pièces jointes",
        'Schriftgröße:':
            'Taille de police :',
        'Normal':
            'Normale',
        'Groß':
            'Grande',
        'Sehr groß':
            'Très grande',
        'Allgemein':
            'Général',
        'Darstellung':
            'Apparence',
        'Speichern':
            'Enregistrer',
        'Die Sprache wird nach einem Neustart des Programms übernommen. Jetzt neu starten?':
            'La langue sera appliquée après redémarrage du programme. Redémarrer maintenant ?',
        'Autostart konnte nicht geändert werden:':
            'Impossible de modifier le démarrage automatique :',
        'Öffnen':
            'Ouvrir',
        '{n} neue Anhänge':
            '{n} nouvelles pièces jointes',
        '{app} läuft im Infobereich weiter. Beenden über Rechtsklick auf das Symbol.':
            "{app} continue dans la zone de notification. Quittez via clic droit sur l'icône.",
        'Neu: {n} Anhänge seit dem letzten Abruf':
            'Nouveau : {n} pièces jointes depuis la dernière relève',
    },
    'es': {
        'Kein E-Mail-Konto eingerichtet.':
            'No hay ninguna cuenta de correo configurada.',
        'Server {server} nicht erreichbar ({fehler}).':
            'No se puede conectar con el servidor {server} ({fehler}).',
        'Anmeldung abgelehnt. Bitte E-Mail-Adresse und Passwort prüfen. Bei Gmail, Yahoo, iCloud und aktivem 2-Faktor-Schutz brauchen Sie ein App-Passwort.':
            'Inicio de sesión rechazado. Compruebe la dirección y la contraseña. Gmail, Yahoo, iCloud y las cuentas con verificación en dos pasos necesitan una contraseña de aplicación.',
        'Ordner „{ordner}“ nicht gefunden.':
            'No se encontró la carpeta «{ordner}».',
        'E-Mail nicht mehr auf dem Server gefunden.':
            'El correo ya no está en el servidor.',
        'Bild konnte nicht gelesen werden: {datei}':
            'No se pudo leer la imagen: {datei}',
        'Drucker konnte nicht gestartet werden.':
            'No se pudo iniciar la impresora.',
        'Lizenziert für: {name}':
            'Con licencia para: {name}',
        'Testversion: noch 1 Tag':
            'Prueba: queda 1 día',
        'Testversion: noch {n} Tage':
            'Prueba: quedan {n} días',
        'Testphase abgelaufen':
            'Prueba finalizada',
        'Lizenz':
            'Licencia',
        'Sie können {app} {n} Tage kostenlos und ohne Einschränkung testen. Danach ist zum Drucken ein Lizenzschlüssel nötig. Die Liste und die Vorschau funktionieren weiterhin.':
            'Puede probar {app} gratis y sin límites durante {n} días. Después, para imprimir se necesita una clave de licencia. La lista y la vista previa siguen funcionando.',
        'Lizenz kaufen:':
            'Comprar licencia:',
        'Fragen:':
            'Preguntas:',
        'Lizenzschlüssel hier einfügen:':
            'Pegue aquí su clave de licencia:',
        'Aktivieren':
            'Activar',
        'Schließen':
            'Cerrar',
        'Vielen Dank! {app} ist jetzt lizenziert für:':
            '¡Gracias! {app} tiene ahora licencia para:',
        'E-Mail-Konto einrichten':
            'Configurar cuenta de correo',
        'name@beispiel.de':
            'nombre@ejemplo.es',
        'App-Passwort bzw. Passwort':
            'Contraseña de aplicación o contraseña',
        '(gespeichert)':
            '(guardada)',
        'Ordner, der durchsucht wird. Standard: INBOX (Posteingang)':
            'Carpeta en la que buscar. Predeterminada: INBOX (bandeja de entrada)',
        'credentials.json auswählen …':
            'Elegir credentials.json …',
        'Anbieter:':
            'Proveedor:',
        'E-Mail-Adresse:':
            'Correo electrónico:',
        'Passwort:':
            'Contraseña:',
        'IMAP-Server:':
            'Servidor IMAP:',
        'Port (SSL):':
            'Puerto (SSL):',
        'Ordner:':
            'Carpeta:',
        'Das Programm liest nur. Es löscht, verschiebt oder markiert keine E-Mails. Das Passwort wird verschlüsselt nur auf diesem PC gespeichert.':
            'El programa solo lee. No borra, mueve ni marca correos. La contraseña se guarda cifrada solo en este PC.',
        'Verbindung prüfen und speichern':
            'Probar conexión y guardar',
        'Abbrechen':
            'Cancelar',
        'Für Fortgeschrittene: Sie brauchen ein eigenes Google-Cloud-Projekt mit aktivierter Gmail-API und einer OAuth-Client-Datei (Desktop-App). Mit IMAP und App-Passwort (Eintrag „Gmail / Google Workspace“) geht es einfacher.':
            'Para usuarios avanzados: necesita un proyecto propio de Google Cloud con la API de Gmail activada y un archivo de cliente OAuth (aplicación de escritorio). Es más fácil con IMAP y contraseña de aplicación («Gmail / Google Workspace»).',
        'credentials.json ist vorhanden.':
            'credentials.json está disponible.',
        'JSON-Dateien (*.json)':
            'Archivos JSON (*.json)',
        'Das ist keine OAuth-Client-Datei vom Typ „Desktop-App“.':
            'No es un archivo de cliente OAuth de tipo «Aplicación de escritorio».',
        'Bitte zuerst die credentials.json auswählen.':
            'Primero elija el archivo credentials.json.',
        'Bitte E-Mail-Adresse, Passwort und Server ausfüllen.':
            'Rellene correo, contraseña y servidor.',
        'Nicht angemeldet':
            'Sin iniciar sesión',
        'Anmelden':
            'Iniciar sesión',
        'Abmelden':
            'Cerrar sesión',
        'E-Mail-Konto einrichten …':
            'Configurar cuenta de correo …',
        'Lizenz …':
            'Licencia …',
        'Konto:':
            'Cuenta:',
        'Suche':
            'Búsqueda',
        ' Tage':
            ' días',
        'Zeitraum: letzte':
            'Periodo: últimos',
        'Gedruckte ausblenden':
            'Ocultar impresos',
        'Eingebettete Bilder/Logos ausblenden':
            'Ocultar imágenes/logotipos incrustados',
        'Kopffeld mitdrucken':
            'Imprimir encabezado',
        'Bei E-Mails ohne Anhang, deren Bilder im Text stehen: die ganze E-Mail mit Absender, Empfänger, Datum, Betreff und Inhalt als ein Dokument drucken (z. B. als Nachweis). Aus: nur die Bilder einzeln drucken.':
            'Para correos sin adjuntos con imágenes en el texto: imprimir el correo completo con remitente, destinatario, fecha, asunto y contenido como un documento. Desactivado: solo las imágenes.',
        'Filtern nach Absender, Betreff, Datei …':
            'Filtrar por remitente, asunto, archivo …',
        'E-Mails jetzt abrufen':
            'Comprobar correo ahora',
        'Automatisch abrufen alle':
            'Comprobar automáticamente cada',
        'Sek.':
            's',
        'Öffnen / Vorschau':
            'Abrir / vista previa',
        'Drucken':
            'Imprimir',
        'Speichern unter …':
            'Guardar como …',
        'Als gedruckt markieren':
            'Marcar como impreso',
        'Als nicht gedruckt markieren':
            'Marcar como no impreso',
        'Aus Liste entfernen':
            'Quitar de la lista',
        'Alle auswählen':
            'Seleccionar todo',
        'Markierte löschen':
            'Eliminar marcados',
        'Entfernt die angehakten Einträge aus der Liste (im Postfach wird nichts gelöscht)':
            'Quita las entradas marcadas de la lista (no se borra nada del buzón)',
        'Schwarzweiß':
            'Blanco y negro',
        'Farbe':
            'Color',
        'Druckdialog anzeigen':
            'Mostrar diálogo de impresión',
        'Angehakte drucken':
            'Imprimir marcados',
        'Drucker:':
            'Impresora:',
        'Kopien:':
            'Copias:',
        'Druck:':
            'Modo:',
        'Lizenz eingeben / kaufen …':
            'Introducir / comprar licencia …',
        'Die Testphase ist abgelaufen.':
            'El periodo de prueba ha terminado.',
        'Zum Drucken und Speichern bitte einen Lizenzschlüssel eingeben.':
            'Introduzca una clave de licencia para imprimir y guardar.',
        'Fehler:':
            'Error:',
        '(kein Drucker gefunden)':
            '(no se encontró impresora)',
        'Anmeldung wird wiederhergestellt …':
            'Restaurando sesión …',
        'Bitte anmelden.':
            'Inicie sesión.',
        'Verbinde mit {server} …':
            'Conectando con {server} …',
        'Anmeldung fehlgeschlagen:':
            'Error al iniciar sesión:',
        'Willkommen! Bitte zuerst Ihr E-Mail-Konto einrichten.':
            '¡Bienvenido! Primero configure su cuenta de correo.',
        'Es fehlt noch die Datei credentials.json.':
            'Falta el archivo credentials.json.',
        'Bitte unter „E-Mail-Konto einrichten …“ auswählen.':
            'Selecciónelo en «Configurar cuenta de correo …».',
        'Browser wird geöffnet – bitte bei Google anmelden …':
            'Abriendo el navegador: inicie sesión en Google …',
        'angemeldet':
            'sesión iniciada',
        'Angemeldet als {konto}':
            'Sesión iniciada como {konto}',
        'Wirklich abmelden?':
            '¿Seguro que quiere cerrar sesión?',
        'Abgemeldet. Das gespeicherte Passwort wurde gelöscht.':
            'Sesión cerrada. Se borró la contraseña guardada.',
        'Suche nach E-Mails mit Anhängen …':
            'Buscando correos con adjuntos …',
        '{n} neue E-Mails werden gelesen …':
            'Leyendo {n} correos nuevos …',
        'E-Mails lesen …':
            'Leyendo correos …',
        'Aktualisiert um {zeit} – {n} Anhänge in der Liste.':
            'Actualizado a las {zeit}: {n} adjuntos en la lista.',
        'Abrufen …':
            'Comprobando …',
        'Automatischer Abruf fehlgeschlagen:':
            'Falló la comprobación automática:',
        'Ganze E-Mail mit Kopffeld ({n} Bilder)':
            'Correo completo con encabezado ({n} imágenes)',
        'Diese E-Mail hat {n} Anhang/Anhänge (PDF/JPEG/PNG)':
            'Este correo tiene {n} adjunto(s) (PDF/JPEG/PNG)',
        'Bild im Text':
            'imagen en el texto',
        'Bild aus dem E-Mail-Text, als Anhang übernommen':
            'Imagen del texto del correo, añadida como adjunto',
        '{n} Anhänge, davon {neu} noch nicht gedruckt':
            '{n} adjuntos, {neu} sin imprimir',
        'Bitte zuerst anmelden.':
            'Primero inicie sesión.',
        'Lade E-Mail':
            'Cargando correo',
        'Lade Anhang':
            'Cargando adjunto',
        'Zielordner wählen':
            'Elegir carpeta de destino',
        '{n} Datei(en) gespeichert in {ordner}':
            '{n} archivo(s) guardado(s) en {ordner}',
        'Bitte zuerst Anhänge anhaken (oder Zeilen markieren).':
            'Primero marque adjuntos (o seleccione filas).',
        '{n} Anhang/Anhänge drucken':
            'Imprimir {n} adjunto(s)',
        'Drucken abgebrochen.':
            'Impresión cancelada.',
        'Drucke {datei} …':
            'Imprimiendo {datei} …',
        '{n} Anhang/Anhänge an „{drucker}“ gesendet.':
            '{n} adjunto(s) enviado(s) a «{drucker}».',
        'Einige Dateien konnten nicht gedruckt werden:':
            'Algunos archivos no se pudieron imprimir:',
        'Bitte zuerst Einträge anhaken oder markieren.':
            'Primero marque o seleccione entradas.',
        '{n} Eintrag/Einträge aus der Liste löschen?':
            '¿Quitar {n} entrada(s) de la lista?',
        'Die E-Mails im Postfach bleiben unverändert.':
            'Los correos del buzón no cambian.',
        '{n} Eintrag/Einträge gelöscht.':
            '{n} entrada(s) quitada(s).',
        'Datum':
            'Fecha',
        'Absender':
            'Remitente',
        'Betreff':
            'Asunto',
        'Datei':
            'Archivo',
        'Anhänge':
            'Adjuntos',
        'Typ':
            'Tipo',
        'Größe':
            'Tamaño',
        'Gedruckt':
            'Impreso',
        'Bei Gmail brauchen Sie ein App-Passwort (nicht Ihr normales Passwort): Google-Konto → Sicherheit → 2-Schritt-Bestätigung einschalten → App-Passwörter. Das 16-stellige Passwort hier eintragen.':
            'Gmail necesita una contraseña de aplicación (no su contraseña normal): Cuenta de Google → Seguridad → activar verificación en dos pasos → Contraseñas de aplicaciones. Introduzca aquí la contraseña de 16 caracteres.',
        'Bei GMX zuerst im Webmail unter Einstellungen → POP3/IMAP Abruf den IMAP-Zugriff erlauben. Mit 2-Faktor-Schutz: ein Anwendungspasswort verwenden.':
            'En GMX, primero permita el acceso IMAP en el webmail (Ajustes → POP3/IMAP). Con verificación en dos pasos, use una contraseña de aplicación.',
        'Bei WEB.DE zuerst im Webmail unter Einstellungen → POP3/IMAP Abruf den IMAP-Zugriff erlauben. Mit 2-Faktor-Schutz: ein Anwendungspasswort verwenden.':
            'En WEB.DE, primero permita el acceso IMAP en el webmail (Ajustes → POP3/IMAP). Con verificación en dos pasos, use una contraseña de aplicación.',
        'Bei T-Online im E-Mail-Center ein eigenes „Passwort für E-Mail-Programme“ anlegen und hier eintragen.':
            'En T-Online, cree una «contraseña para programas de correo» en el E-Mail-Center e introdúzcala aquí.',
        'Ihr normales Passwort des E-Mail-Postfachs.':
            'La contraseña normal de su buzón.',
        'Bei Yahoo in den Kontoeinstellungen ein App-Passwort erzeugen und hier eintragen.':
            'En Yahoo, cree una contraseña de aplicación en los ajustes de la cuenta e introdúzcala aquí.',
        'Bei iCloud unter appleid.apple.com ein app-spezifisches Passwort erzeugen.':
            'En iCloud, cree una contraseña específica de app en appleid.apple.com.',
        'Server und Port finden Sie in der Hilfe Ihres E-Mail-Anbieters (Stichwort „IMAP-Server“). Hinweis: Outlook.com/Hotmail erlaubt keine Anmeldung per Passwort mehr.':
            'Encontrará servidor y puerto en la ayuda de su proveedor («servidor IMAP»). Nota: Outlook.com/Hotmail ya no permite iniciar sesión con contraseña.',
        'Anderer Anbieter (IMAP)':
            'Otro proveedor (IMAP)',
        'Gmail über Google-API (eigene credentials.json, für Fortgeschrittene)':
            'Gmail mediante API de Google (credentials.json propio, avanzado)',
        '&Datei':
            '&Archivo',
        'Beenden':
            'Salir',
        '&Einstellungen':
            '&Ajustes',
        'Einstellungen …':
            'Ajustes …',
        '&Lizenz':
            '&Licencia',
        'Lizenz anzeigen / eingeben …':
            'Ver / introducir licencia …',
        'Lizenz kaufen …':
            'Comprar licencia …',
        'Bedienungsanleitung':
            'Manual de uso',
        'Support kontaktieren …':
            'Contactar con soporte …',
        'Datenordner öffnen':
            'Abrir carpeta de datos',
        'Über {app}':
            'Acerca de {app}',
        'Version {v}':
            'Versión {v}',
        'Support:':
            'Soporte:',
        'Einstellungen':
            'Ajustes',
        'Sprache:':
            'Idioma:',
        'Design:':
            'Tema:',
        'Hell':
            'Claro',
        'Dunkel':
            'Oscuro',
        'Wie Windows':
            'Como Windows',
        'Mit Windows starten':
            'Iniciar con Windows',
        'Beim Windows-Start nur im Infobereich (neben der Uhr) starten':
            'Al iniciar Windows, abrir solo en el área de notificación (junto al reloj)',
        'Beim Schließen im Infobereich weiterlaufen':
            'Seguir en el área de notificación al cerrar',
        'Hinweis anzeigen, wenn neue Anhänge eingehen':
            'Mostrar aviso cuando lleguen adjuntos nuevos',
        'Schriftgröße:':
            'Tamaño de letra:',
        'Normal':
            'Normal',
        'Groß':
            'Grande',
        'Sehr groß':
            'Muy grande',
        'Allgemein':
            'General',
        'Darstellung':
            'Apariencia',
        'Speichern':
            'Guardar',
        'Die Sprache wird nach einem Neustart des Programms übernommen. Jetzt neu starten?':
            'El idioma se aplicará tras reiniciar el programa. ¿Reiniciar ahora?',
        'Autostart konnte nicht geändert werden:':
            'No se pudo cambiar el inicio automático:',
        'Öffnen':
            'Abrir',
        '{n} neue Anhänge':
            '{n} adjuntos nuevos',
        '{app} läuft im Infobereich weiter. Beenden über Rechtsklick auf das Symbol.':
            '{app} sigue en el área de notificación. Salga con clic derecho en el icono.',
        'Neu: {n} Anhänge seit dem letzten Abruf':
            'Nuevo: {n} adjuntos desde la última comprobación',
    },
    'it': {
        'Kein E-Mail-Konto eingerichtet.':
            'Nessun account e-mail configurato.',
        'Server {server} nicht erreichbar ({fehler}).':
            'Server {server} non raggiungibile ({fehler}).',
        'Anmeldung abgelehnt. Bitte E-Mail-Adresse und Passwort prüfen. Bei Gmail, Yahoo, iCloud und aktivem 2-Faktor-Schutz brauchen Sie ein App-Passwort.':
            'Accesso rifiutato. Controlla indirizzo e-mail e password. Gmail, Yahoo, iCloud e gli account con verifica in due passaggi richiedono una password per le app.',
        'Ordner „{ordner}“ nicht gefunden.':
            'Cartella «{ordner}» non trovata.',
        'E-Mail nicht mehr auf dem Server gefunden.':
            'E-mail non più presente sul server.',
        'Bild konnte nicht gelesen werden: {datei}':
            "Impossibile leggere l'immagine: {datei}",
        'Drucker konnte nicht gestartet werden.':
            'Impossibile avviare la stampante.',
        'Lizenziert für: {name}':
            'Concesso in licenza a: {name}',
        'Testversion: noch 1 Tag':
            'Prova: ancora 1 giorno',
        'Testversion: noch {n} Tage':
            'Prova: ancora {n} giorni',
        'Testphase abgelaufen':
            'Periodo di prova scaduto',
        'Lizenz':
            'Licenza',
        'Sie können {app} {n} Tage kostenlos und ohne Einschränkung testen. Danach ist zum Drucken ein Lizenzschlüssel nötig. Die Liste und die Vorschau funktionieren weiterhin.':
            "Puoi provare {app} gratis e senza limiti per {n} giorni. Dopo, per stampare serve una chiave di licenza. L'elenco e l'anteprima continuano a funzionare.",
        'Lizenz kaufen:':
            'Acquista licenza:',
        'Fragen:':
            'Domande:',
        'Lizenzschlüssel hier einfügen:':
            'Incolla qui la chiave di licenza:',
        'Aktivieren':
            'Attiva',
        'Schließen':
            'Chiudi',
        'Vielen Dank! {app} ist jetzt lizenziert für:':
            'Grazie! {app} è ora concesso in licenza a:',
        'E-Mail-Konto einrichten':
            'Configura account e-mail',
        'name@beispiel.de':
            'nome@esempio.it',
        'App-Passwort bzw. Passwort':
            'Password per le app o password',
        '(gespeichert)':
            '(salvata)',
        'Ordner, der durchsucht wird. Standard: INBOX (Posteingang)':
            'Cartella da analizzare. Predefinita: INBOX (posta in arrivo)',
        'credentials.json auswählen …':
            'Scegli credentials.json …',
        'Anbieter:':
            'Provider:',
        'E-Mail-Adresse:':
            'Indirizzo e-mail:',
        'Passwort:':
            'Password:',
        'IMAP-Server:':
            'Server IMAP:',
        'Port (SSL):':
            'Porta (SSL):',
        'Ordner:':
            'Cartella:',
        'Das Programm liest nur. Es löscht, verschiebt oder markiert keine E-Mails. Das Passwort wird verschlüsselt nur auf diesem PC gespeichert.':
            'Il programma legge soltanto. Non elimina, sposta o contrassegna e-mail. La password è salvata cifrata solo su questo PC.',
        'Verbindung prüfen und speichern':
            'Verifica connessione e salva',
        'Abbrechen':
            'Annulla',
        'Für Fortgeschrittene: Sie brauchen ein eigenes Google-Cloud-Projekt mit aktivierter Gmail-API und einer OAuth-Client-Datei (Desktop-App). Mit IMAP und App-Passwort (Eintrag „Gmail / Google Workspace“) geht es einfacher.':
            "Per utenti esperti: serve un proprio progetto Google Cloud con l'API Gmail attiva e un file client OAuth (app desktop). Con IMAP e password per le app (voce «Gmail / Google Workspace») è più semplice.",
        'credentials.json ist vorhanden.':
            'credentials.json è presente.',
        'JSON-Dateien (*.json)':
            'File JSON (*.json)',
        'Das ist keine OAuth-Client-Datei vom Typ „Desktop-App“.':
            'Questo non è un file client OAuth di tipo «App desktop».',
        'Bitte zuerst die credentials.json auswählen.':
            'Scegli prima il file credentials.json.',
        'Bitte E-Mail-Adresse, Passwort und Server ausfüllen.':
            'Compila indirizzo e-mail, password e server.',
        'Nicht angemeldet':
            'Non connesso',
        'Anmelden':
            'Accedi',
        'Abmelden':
            'Esci',
        'E-Mail-Konto einrichten …':
            'Configura account e-mail …',
        'Lizenz …':
            'Licenza …',
        'Konto:':
            'Account:',
        'Suche':
            'Ricerca',
        ' Tage':
            ' giorni',
        'Zeitraum: letzte':
            'Periodo: ultimi',
        'Gedruckte ausblenden':
            'Nascondi stampati',
        'Eingebettete Bilder/Logos ausblenden':
            'Nascondi immagini/loghi incorporati',
        'Kopffeld mitdrucken':
            'Stampa intestazione',
        'Bei E-Mails ohne Anhang, deren Bilder im Text stehen: die ganze E-Mail mit Absender, Empfänger, Datum, Betreff und Inhalt als ein Dokument drucken (z. B. als Nachweis). Aus: nur die Bilder einzeln drucken.':
            "Per e-mail senza allegati con immagini nel testo: stampa l'intera e-mail con mittente, destinatario, data, oggetto e contenuto come un unico documento. Disattivato: solo le immagini.",
        'Filtern nach Absender, Betreff, Datei …':
            'Filtra per mittente, oggetto, file …',
        'E-Mails jetzt abrufen':
            'Controlla e-mail ora',
        'Automatisch abrufen alle':
            'Controlla automaticamente ogni',
        'Sek.':
            's',
        'Öffnen / Vorschau':
            'Apri / anteprima',
        'Drucken':
            'Stampa',
        'Speichern unter …':
            'Salva con nome …',
        'Als gedruckt markieren':
            'Segna come stampato',
        'Als nicht gedruckt markieren':
            'Segna come non stampato',
        'Aus Liste entfernen':
            "Rimuovi dall'elenco",
        'Alle auswählen':
            'Seleziona tutto',
        'Markierte löschen':
            'Elimina selezionati',
        'Entfernt die angehakten Einträge aus der Liste (im Postfach wird nichts gelöscht)':
            "Rimuove le voci selezionate dall'elenco (nella casella non viene eliminato nulla)",
        'Schwarzweiß':
            'Bianco e nero',
        'Farbe':
            'Colore',
        'Druckdialog anzeigen':
            'Mostra finestra di stampa',
        'Angehakte drucken':
            'Stampa selezionati',
        'Drucker:':
            'Stampante:',
        'Kopien:':
            'Copie:',
        'Druck:':
            'Modalità:',
        'Lizenz eingeben / kaufen …':
            'Inserisci / acquista licenza …',
        'Die Testphase ist abgelaufen.':
            'Il periodo di prova è scaduto.',
        'Zum Drucken und Speichern bitte einen Lizenzschlüssel eingeben.':
            'Inserisci una chiave di licenza per stampare e salvare.',
        'Fehler:':
            'Errore:',
        '(kein Drucker gefunden)':
            '(nessuna stampante trovata)',
        'Anmeldung wird wiederhergestellt …':
            'Ripristino accesso …',
        'Bitte anmelden.':
            "Effettua l'accesso.",
        'Verbinde mit {server} …':
            'Connessione a {server} …',
        'Anmeldung fehlgeschlagen:':
            'Accesso non riuscito:',
        'Willkommen! Bitte zuerst Ihr E-Mail-Konto einrichten.':
            'Benvenuto! Configura prima il tuo account e-mail.',
        'Es fehlt noch die Datei credentials.json.':
            'Manca il file credentials.json.',
        'Bitte unter „E-Mail-Konto einrichten …“ auswählen.':
            'Selezionalo in «Configura account e-mail …».',
        'Browser wird geöffnet – bitte bei Google anmelden …':
            'Apertura del browser – accedi con Google …',
        'angemeldet':
            'connesso',
        'Angemeldet als {konto}':
            'Connesso come {konto}',
        'Wirklich abmelden?':
            'Uscire davvero?',
        'Abgemeldet. Das gespeicherte Passwort wurde gelöscht.':
            'Disconnesso. La password salvata è stata eliminata.',
        'Suche nach E-Mails mit Anhängen …':
            'Ricerca e-mail con allegati …',
        '{n} neue E-Mails werden gelesen …':
            'Lettura di {n} nuove e-mail …',
        'E-Mails lesen …':
            'Lettura e-mail …',
        'Aktualisiert um {zeit} – {n} Anhänge in der Liste.':
            "Aggiornato alle {zeit} – {n} allegati nell'elenco.",
        'Abrufen …':
            'Controllo …',
        'Automatischer Abruf fehlgeschlagen:':
            'Controllo automatico non riuscito:',
        'Ganze E-Mail mit Kopffeld ({n} Bilder)':
            'E-mail completa con intestazione ({n} immagini)',
        'Diese E-Mail hat {n} Anhang/Anhänge (PDF/JPEG/PNG)':
            'Questa e-mail ha {n} allegato/i (PDF/JPEG/PNG)',
        'Bild im Text':
            'immagine nel testo',
        'Bild aus dem E-Mail-Text, als Anhang übernommen':
            "Immagine dal testo dell'e-mail, aggiunta come allegato",
        '{n} Anhänge, davon {neu} noch nicht gedruckt':
            '{n} allegati, {neu} non ancora stampati',
        'Bitte zuerst anmelden.':
            "Effettua prima l'accesso.",
        'Lade E-Mail':
            'Caricamento e-mail',
        'Lade Anhang':
            'Caricamento allegato',
        'Zielordner wählen':
            'Scegli cartella di destinazione',
        '{n} Datei(en) gespeichert in {ordner}':
            '{n} file salvati in {ordner}',
        'Bitte zuerst Anhänge anhaken (oder Zeilen markieren).':
            'Seleziona prima gli allegati (o evidenzia le righe).',
        '{n} Anhang/Anhänge drucken':
            'Stampa {n} allegato/i',
        'Drucken abgebrochen.':
            'Stampa annullata.',
        'Drucke {datei} …':
            'Stampa di {datei} …',
        '{n} Anhang/Anhänge an „{drucker}“ gesendet.':
            '{n} allegato/i inviato/i a «{drucker}».',
        'Einige Dateien konnten nicht gedruckt werden:':
            'Alcuni file non sono stati stampati:',
        'Bitte zuerst Einträge anhaken oder markieren.':
            'Seleziona prima delle voci.',
        '{n} Eintrag/Einträge aus der Liste löschen?':
            "Rimuovere {n} voce/i dall'elenco?",
        'Die E-Mails im Postfach bleiben unverändert.':
            'Le e-mail nella casella restano invariate.',
        '{n} Eintrag/Einträge gelöscht.':
            '{n} voce/i rimossa/e.',
        'Datum':
            'Data',
        'Absender':
            'Mittente',
        'Betreff':
            'Oggetto',
        'Datei':
            'File',
        'Anhänge':
            'Allegati',
        'Typ':
            'Tipo',
        'Größe':
            'Dimensione',
        'Gedruckt':
            'Stampato',
        'Bei Gmail brauchen Sie ein App-Passwort (nicht Ihr normales Passwort): Google-Konto → Sicherheit → 2-Schritt-Bestätigung einschalten → App-Passwörter. Das 16-stellige Passwort hier eintragen.':
            'Gmail richiede una password per le app (non la password normale): Account Google → Sicurezza → attiva la verifica in due passaggi → Password per le app. Inserisci qui la password di 16 caratteri.',
        'Bei GMX zuerst im Webmail unter Einstellungen → POP3/IMAP Abruf den IMAP-Zugriff erlauben. Mit 2-Faktor-Schutz: ein Anwendungspasswort verwenden.':
            "Per GMX, consenti prima l'accesso IMAP nella webmail (Impostazioni → POP3/IMAP). Con la verifica in due passaggi usa una password per le app.",
        'Bei WEB.DE zuerst im Webmail unter Einstellungen → POP3/IMAP Abruf den IMAP-Zugriff erlauben. Mit 2-Faktor-Schutz: ein Anwendungspasswort verwenden.':
            "Per WEB.DE, consenti prima l'accesso IMAP nella webmail (Impostazioni → POP3/IMAP). Con la verifica in due passaggi usa una password per le app.",
        'Bei T-Online im E-Mail-Center ein eigenes „Passwort für E-Mail-Programme“ anlegen und hier eintragen.':
            "Per T-Online, crea una «password per programmi e-mail» nell'E-Mail-Center e inseriscila qui.",
        'Ihr normales Passwort des E-Mail-Postfachs.':
            'La normale password della casella e-mail.',
        'Bei Yahoo in den Kontoeinstellungen ein App-Passwort erzeugen und hier eintragen.':
            "Per Yahoo, crea una password per le app nelle impostazioni dell'account e inseriscila qui.",
        'Bei iCloud unter appleid.apple.com ein app-spezifisches Passwort erzeugen.':
            'Per iCloud, crea una password specifica per app su appleid.apple.com.',
        'Server und Port finden Sie in der Hilfe Ihres E-Mail-Anbieters (Stichwort „IMAP-Server“). Hinweis: Outlook.com/Hotmail erlaubt keine Anmeldung per Passwort mehr.':
            "Server e porta si trovano nella guida del tuo provider («server IMAP»). Nota: Outlook.com/Hotmail non consente più l'accesso con password.",
        'Anderer Anbieter (IMAP)':
            'Altro provider (IMAP)',
        'Gmail über Google-API (eigene credentials.json, für Fortgeschrittene)':
            'Gmail tramite API Google (credentials.json proprio, avanzato)',
        '&Datei':
            '&File',
        'Beenden':
            'Esci dal programma',
        '&Einstellungen':
            '&Impostazioni',
        'Einstellungen …':
            'Impostazioni …',
        '&Lizenz':
            '&Licenza',
        'Lizenz anzeigen / eingeben …':
            'Mostra / inserisci licenza …',
        'Lizenz kaufen …':
            'Acquista licenza …',
        'Bedienungsanleitung':
            "Guida all'uso",
        'Support kontaktieren …':
            'Contatta il supporto …',
        'Datenordner öffnen':
            'Apri cartella dati',
        'Über {app}':
            'Informazioni su {app}',
        'Version {v}':
            'Versione {v}',
        'Support:':
            'Supporto:',
        'Einstellungen':
            'Impostazioni',
        'Sprache:':
            'Lingua:',
        'Design:':
            'Tema:',
        'Hell':
            'Chiaro',
        'Dunkel':
            'Scuro',
        'Wie Windows':
            'Come Windows',
        'Mit Windows starten':
            'Avvia con Windows',
        'Beim Windows-Start nur im Infobereich (neben der Uhr) starten':
            "All'avvio di Windows, avvia solo nell'area di notifica (accanto all'orologio)",
        'Beim Schließen im Infobereich weiterlaufen':
            "Continua nell'area di notifica alla chiusura",
        'Hinweis anzeigen, wenn neue Anhänge eingehen':
            'Mostra un avviso quando arrivano nuovi allegati',
        'Schriftgröße:':
            'Dimensione carattere:',
        'Normal':
            'Normale',
        'Groß':
            'Grande',
        'Sehr groß':
            'Molto grande',
        'Allgemein':
            'Generale',
        'Darstellung':
            'Aspetto',
        'Speichern':
            'Salva',
        'Die Sprache wird nach einem Neustart des Programms übernommen. Jetzt neu starten?':
            'La lingua verrà applicata al riavvio del programma. Riavviare ora?',
        'Autostart konnte nicht geändert werden:':
            "Impossibile modificare l'avvio automatico:",
        'Öffnen':
            'Apri',
        '{n} neue Anhänge':
            '{n} nuovi allegati',
        '{app} läuft im Infobereich weiter. Beenden über Rechtsklick auf das Symbol.':
            "{app} continua nell'area di notifica. Esci con clic destro sull'icona.",
        'Neu: {n} Anhänge seit dem letzten Abruf':
            "Nuovi: {n} allegati dall'ultimo controllo",
    },
    'pt': {
        'Kein E-Mail-Konto eingerichtet.':
            'Nenhuma conta de e-mail configurada.',
        'Server {server} nicht erreichbar ({fehler}).':
            'Servidor {server} inacessível ({fehler}).',
        'Anmeldung abgelehnt. Bitte E-Mail-Adresse und Passwort prüfen. Bei Gmail, Yahoo, iCloud und aktivem 2-Faktor-Schutz brauchen Sie ein App-Passwort.':
            'Acesso recusado. Verifique o endereço de e-mail e a palavra-passe. Gmail, Yahoo, iCloud e contas com verificação em dois passos precisam de uma palavra-passe de aplicação.',
        'Ordner „{ordner}“ nicht gefunden.':
            'Pasta «{ordner}» não encontrada.',
        'E-Mail nicht mehr auf dem Server gefunden.':
            'O e-mail já não existe no servidor.',
        'Bild konnte nicht gelesen werden: {datei}':
            'Não foi possível ler a imagem: {datei}',
        'Drucker konnte nicht gestartet werden.':
            'Não foi possível iniciar a impressora.',
        'Lizenziert für: {name}':
            'Licenciado para: {name}',
        'Testversion: noch 1 Tag':
            'Versão de teste: falta 1 dia',
        'Testversion: noch {n} Tage':
            'Versão de teste: faltam {n} dias',
        'Testphase abgelaufen':
            'Período de teste terminado',
        'Lizenz':
            'Licença',
        'Sie können {app} {n} Tage kostenlos und ohne Einschränkung testen. Danach ist zum Drucken ein Lizenzschlüssel nötig. Die Liste und die Vorschau funktionieren weiterhin.':
            'Pode experimentar o {app} gratuitamente e sem limites durante {n} dias. Depois, para imprimir é necessária uma chave de licença. A lista e a pré-visualização continuam a funcionar.',
        'Lizenz kaufen:':
            'Comprar licença:',
        'Fragen:':
            'Dúvidas:',
        'Lizenzschlüssel hier einfügen:':
            'Cole aqui a sua chave de licença:',
        'Aktivieren':
            'Ativar',
        'Schließen':
            'Fechar',
        'Vielen Dank! {app} ist jetzt lizenziert für:':
            'Obrigado! O {app} está agora licenciado para:',
        'E-Mail-Konto einrichten':
            'Configurar conta de e-mail',
        'name@beispiel.de':
            'nome@exemplo.pt',
        'App-Passwort bzw. Passwort':
            'Palavra-passe de aplicação ou palavra-passe',
        '(gespeichert)':
            '(guardada)',
        'Ordner, der durchsucht wird. Standard: INBOX (Posteingang)':
            'Pasta a pesquisar. Predefinição: INBOX (caixa de entrada)',
        'credentials.json auswählen …':
            'Escolher credentials.json …',
        'Anbieter:':
            'Fornecedor:',
        'E-Mail-Adresse:':
            'Endereço de e-mail:',
        'Passwort:':
            'Palavra-passe:',
        'IMAP-Server:':
            'Servidor IMAP:',
        'Port (SSL):':
            'Porta (SSL):',
        'Ordner:':
            'Pasta:',
        'Das Programm liest nur. Es löscht, verschiebt oder markiert keine E-Mails. Das Passwort wird verschlüsselt nur auf diesem PC gespeichert.':
            'O programa apenas lê. Não apaga, move nem marca e-mails. A palavra-passe é guardada encriptada apenas neste PC.',
        'Verbindung prüfen und speichern':
            'Testar ligação e guardar',
        'Abbrechen':
            'Cancelar',
        'Für Fortgeschrittene: Sie brauchen ein eigenes Google-Cloud-Projekt mit aktivierter Gmail-API und einer OAuth-Client-Datei (Desktop-App). Mit IMAP und App-Passwort (Eintrag „Gmail / Google Workspace“) geht es einfacher.':
            'Para utilizadores avançados: precisa de um projeto Google Cloud próprio com a API do Gmail ativa e um ficheiro de cliente OAuth (aplicação de ambiente de trabalho). Com IMAP e palavra-passe de aplicação («Gmail / Google Workspace») é mais simples.',
        'credentials.json ist vorhanden.':
            'credentials.json está presente.',
        'JSON-Dateien (*.json)':
            'Ficheiros JSON (*.json)',
        'Das ist keine OAuth-Client-Datei vom Typ „Desktop-App“.':
            'Este não é um ficheiro de cliente OAuth do tipo «Aplicação de ambiente de trabalho».',
        'Bitte zuerst die credentials.json auswählen.':
            'Escolha primeiro o credentials.json.',
        'Bitte E-Mail-Adresse, Passwort und Server ausfüllen.':
            'Preencha o endereço de e-mail, a palavra-passe e o servidor.',
        'Nicht angemeldet':
            'Sem sessão iniciada',
        'Anmelden':
            'Iniciar sessão',
        'Abmelden':
            'Terminar sessão',
        'E-Mail-Konto einrichten …':
            'Configurar conta de e-mail …',
        'Lizenz …':
            'Licença …',
        'Konto:':
            'Conta:',
        'Suche':
            'Pesquisa',
        ' Tage':
            ' dias',
        'Zeitraum: letzte':
            'Período: últimos',
        'Gedruckte ausblenden':
            'Ocultar impressos',
        'Eingebettete Bilder/Logos ausblenden':
            'Ocultar imagens/logótipos incorporados',
        'Kopffeld mitdrucken':
            'Imprimir cabeçalho',
        'Bei E-Mails ohne Anhang, deren Bilder im Text stehen: die ganze E-Mail mit Absender, Empfänger, Datum, Betreff und Inhalt als ein Dokument drucken (z. B. als Nachweis). Aus: nur die Bilder einzeln drucken.':
            'Em e-mails sem anexos com imagens no texto: imprimir o e-mail completo com remetente, destinatário, data, assunto e conteúdo num só documento. Desligado: imprimir só as imagens.',
        'Filtern nach Absender, Betreff, Datei …':
            'Filtrar por remetente, assunto, ficheiro …',
        'E-Mails jetzt abrufen':
            'Verificar e-mails agora',
        'Automatisch abrufen alle':
            'Verificar automaticamente a cada',
        'Sek.':
            's',
        'Öffnen / Vorschau':
            'Abrir / pré-visualizar',
        'Drucken':
            'Imprimir',
        'Speichern unter …':
            'Guardar como …',
        'Als gedruckt markieren':
            'Marcar como impresso',
        'Als nicht gedruckt markieren':
            'Marcar como não impresso',
        'Aus Liste entfernen':
            'Remover da lista',
        'Alle auswählen':
            'Selecionar tudo',
        'Markierte löschen':
            'Eliminar assinalados',
        'Entfernt die angehakten Einträge aus der Liste (im Postfach wird nichts gelöscht)':
            'Remove as entradas assinaladas da lista (nada é apagado na caixa de correio)',
        'Schwarzweiß':
            'Preto e branco',
        'Farbe':
            'Cores',
        'Druckdialog anzeigen':
            'Mostrar caixa de impressão',
        'Angehakte drucken':
            'Imprimir assinalados',
        'Drucker:':
            'Impressora:',
        'Kopien:':
            'Cópias:',
        'Druck:':
            'Modo:',
        'Lizenz eingeben / kaufen …':
            'Introduzir / comprar licença …',
        'Die Testphase ist abgelaufen.':
            'O período de teste terminou.',
        'Zum Drucken und Speichern bitte einen Lizenzschlüssel eingeben.':
            'Introduza uma chave de licença para imprimir e guardar.',
        'Fehler:':
            'Erro:',
        '(kein Drucker gefunden)':
            '(nenhuma impressora encontrada)',
        'Anmeldung wird wiederhergestellt …':
            'A restaurar sessão …',
        'Bitte anmelden.':
            'Inicie sessão.',
        'Verbinde mit {server} …':
            'A ligar a {server} …',
        'Anmeldung fehlgeschlagen:':
            'Falha ao iniciar sessão:',
        'Willkommen! Bitte zuerst Ihr E-Mail-Konto einrichten.':
            'Bem-vindo! Configure primeiro a sua conta de e-mail.',
        'Es fehlt noch die Datei credentials.json.':
            'Falta o ficheiro credentials.json.',
        'Bitte unter „E-Mail-Konto einrichten …“ auswählen.':
            'Escolha-o em «Configurar conta de e-mail …».',
        'Browser wird geöffnet – bitte bei Google anmelden …':
            'A abrir o navegador – inicie sessão na Google …',
        'angemeldet':
            'sessão iniciada',
        'Angemeldet als {konto}':
            'Sessão iniciada como {konto}',
        'Wirklich abmelden?':
            'Terminar sessão mesmo?',
        'Abgemeldet. Das gespeicherte Passwort wurde gelöscht.':
            'Sessão terminada. A palavra-passe guardada foi apagada.',
        'Suche nach E-Mails mit Anhängen …':
            'A procurar e-mails com anexos …',
        '{n} neue E-Mails werden gelesen …':
            'A ler {n} e-mails novos …',
        'E-Mails lesen …':
            'A ler e-mails …',
        'Aktualisiert um {zeit} – {n} Anhänge in der Liste.':
            'Atualizado às {zeit} – {n} anexos na lista.',
        'Abrufen …':
            'A verificar …',
        'Automatischer Abruf fehlgeschlagen:':
            'Falha na verificação automática:',
        'Ganze E-Mail mit Kopffeld ({n} Bilder)':
            'E-mail completo com cabeçalho ({n} imagens)',
        'Diese E-Mail hat {n} Anhang/Anhänge (PDF/JPEG/PNG)':
            'Este e-mail tem {n} anexo(s) (PDF/JPEG/PNG)',
        'Bild im Text':
            'imagem no texto',
        'Bild aus dem E-Mail-Text, als Anhang übernommen':
            'Imagem do texto do e-mail, adicionada como anexo',
        '{n} Anhänge, davon {neu} noch nicht gedruckt':
            '{n} anexos, {neu} ainda não impressos',
        'Bitte zuerst anmelden.':
            'Inicie sessão primeiro.',
        'Lade E-Mail':
            'A carregar e-mail',
        'Lade Anhang':
            'A carregar anexo',
        'Zielordner wählen':
            'Escolher pasta de destino',
        '{n} Datei(en) gespeichert in {ordner}':
            '{n} ficheiro(s) guardado(s) em {ordner}',
        'Bitte zuerst Anhänge anhaken (oder Zeilen markieren).':
            'Assinale primeiro os anexos (ou selecione linhas).',
        '{n} Anhang/Anhänge drucken':
            'Imprimir {n} anexo(s)',
        'Drucken abgebrochen.':
            'Impressão cancelada.',
        'Drucke {datei} …':
            'A imprimir {datei} …',
        '{n} Anhang/Anhänge an „{drucker}“ gesendet.':
            '{n} anexo(s) enviado(s) para «{drucker}».',
        'Einige Dateien konnten nicht gedruckt werden:':
            'Alguns ficheiros não puderam ser impressos:',
        'Bitte zuerst Einträge anhaken oder markieren.':
            'Assinale ou selecione primeiro as entradas.',
        '{n} Eintrag/Einträge aus der Liste löschen?':
            'Remover {n} entrada(s) da lista?',
        'Die E-Mails im Postfach bleiben unverändert.':
            'Os e-mails na caixa de correio ficam inalterados.',
        '{n} Eintrag/Einträge gelöscht.':
            '{n} entrada(s) removida(s).',
        'Datum':
            'Data',
        'Absender':
            'Remetente',
        'Betreff':
            'Assunto',
        'Datei':
            'Ficheiro',
        'Anhänge':
            'Anexos',
        'Typ':
            'Tipo',
        'Größe':
            'Tamanho',
        'Gedruckt':
            'Impresso',
        'Bei Gmail brauchen Sie ein App-Passwort (nicht Ihr normales Passwort): Google-Konto → Sicherheit → 2-Schritt-Bestätigung einschalten → App-Passwörter. Das 16-stellige Passwort hier eintragen.':
            'O Gmail precisa de uma palavra-passe de aplicação (não a sua palavra-passe normal): Conta Google → Segurança → ativar verificação em dois passos → Palavras-passe de aplicações. Introduza aqui a palavra-passe de 16 caracteres.',
        'Bei GMX zuerst im Webmail unter Einstellungen → POP3/IMAP Abruf den IMAP-Zugriff erlauben. Mit 2-Faktor-Schutz: ein Anwendungspasswort verwenden.':
            'No GMX, permita primeiro o acesso IMAP no webmail (Definições → POP3/IMAP). Com verificação em dois passos, use uma palavra-passe de aplicação.',
        'Bei WEB.DE zuerst im Webmail unter Einstellungen → POP3/IMAP Abruf den IMAP-Zugriff erlauben. Mit 2-Faktor-Schutz: ein Anwendungspasswort verwenden.':
            'No WEB.DE, permita primeiro o acesso IMAP no webmail (Definições → POP3/IMAP). Com verificação em dois passos, use uma palavra-passe de aplicação.',
        'Bei T-Online im E-Mail-Center ein eigenes „Passwort für E-Mail-Programme“ anlegen und hier eintragen.':
            'Na T-Online, crie uma «palavra-passe para programas de e-mail» no E-Mail-Center e introduza-a aqui.',
        'Ihr normales Passwort des E-Mail-Postfachs.':
            'A palavra-passe normal da sua caixa de correio.',
        'Bei Yahoo in den Kontoeinstellungen ein App-Passwort erzeugen und hier eintragen.':
            'No Yahoo, crie uma palavra-passe de aplicação nas definições da conta e introduza-a aqui.',
        'Bei iCloud unter appleid.apple.com ein app-spezifisches Passwort erzeugen.':
            'No iCloud, crie uma palavra-passe específica da app em appleid.apple.com.',
        'Server und Port finden Sie in der Hilfe Ihres E-Mail-Anbieters (Stichwort „IMAP-Server“). Hinweis: Outlook.com/Hotmail erlaubt keine Anmeldung per Passwort mehr.':
            'Encontra o servidor e a porta na ajuda do seu fornecedor («servidor IMAP»). Nota: o Outlook.com/Hotmail já não permite iniciar sessão com palavra-passe.',
        'Anderer Anbieter (IMAP)':
            'Outro fornecedor (IMAP)',
        'Gmail über Google-API (eigene credentials.json, für Fortgeschrittene)':
            'Gmail via API Google (credentials.json próprio, avançado)',
        '&Datei':
            '&Ficheiro',
        'Beenden':
            'Sair',
        '&Einstellungen':
            '&Definições',
        'Einstellungen …':
            'Definições …',
        '&Lizenz':
            '&Licença',
        'Lizenz anzeigen / eingeben …':
            'Ver / introduzir licença …',
        'Lizenz kaufen …':
            'Comprar licença …',
        'Bedienungsanleitung':
            'Manual de utilização',
        'Support kontaktieren …':
            'Contactar suporte …',
        'Datenordner öffnen':
            'Abrir pasta de dados',
        'Über {app}':
            'Acerca do {app}',
        'Version {v}':
            'Versão {v}',
        'Support:':
            'Suporte:',
        'Einstellungen':
            'Definições',
        'Sprache:':
            'Idioma:',
        'Design:':
            'Tema:',
        'Hell':
            'Claro',
        'Dunkel':
            'Escuro',
        'Wie Windows':
            'Como o Windows',
        'Mit Windows starten':
            'Iniciar com o Windows',
        'Beim Windows-Start nur im Infobereich (neben der Uhr) starten':
            'Ao iniciar o Windows, iniciar apenas na área de notificação (junto ao relógio)',
        'Beim Schließen im Infobereich weiterlaufen':
            'Continuar na área de notificação ao fechar',
        'Hinweis anzeigen, wenn neue Anhänge eingehen':
            'Mostrar aviso quando chegarem novos anexos',
        'Schriftgröße:':
            'Tamanho da letra:',
        'Normal':
            'Normal',
        'Groß':
            'Grande',
        'Sehr groß':
            'Muito grande',
        'Allgemein':
            'Geral',
        'Darstellung':
            'Aspeto',
        'Speichern':
            'Guardar',
        'Die Sprache wird nach einem Neustart des Programms übernommen. Jetzt neu starten?':
            'O idioma será aplicado após reiniciar o programa. Reiniciar agora?',
        'Autostart konnte nicht geändert werden:':
            'Não foi possível alterar o arranque automático:',
        'Öffnen':
            'Abrir',
        '{n} neue Anhänge':
            '{n} anexos novos',
        '{app} läuft im Infobereich weiter. Beenden über Rechtsklick auf das Symbol.':
            'O {app} continua na área de notificação. Saia com clique direito no ícone.',
        'Neu: {n} Anhänge seit dem letzten Abruf':
            'Novo: {n} anexos desde a última verificação',
    },
    'nl': {
        'Kein E-Mail-Konto eingerichtet.':
            'Geen e-mailaccount ingesteld.',
        'Server {server} nicht erreichbar ({fehler}).':
            'Server {server} niet bereikbaar ({fehler}).',
        'Anmeldung abgelehnt. Bitte E-Mail-Adresse und Passwort prüfen. Bei Gmail, Yahoo, iCloud und aktivem 2-Faktor-Schutz brauchen Sie ein App-Passwort.':
            'Aanmelding geweigerd. Controleer e-mailadres en wachtwoord. Gmail, Yahoo, iCloud en accounts met tweestapsverificatie hebben een app-wachtwoord nodig.',
        'Ordner „{ordner}“ nicht gefunden.':
            'Map ‘{ordner}’ niet gevonden.',
        'E-Mail nicht mehr auf dem Server gefunden.':
            'E-mail niet meer op de server gevonden.',
        'Bild konnte nicht gelesen werden: {datei}':
            'Afbeelding kon niet worden gelezen: {datei}',
        'Drucker konnte nicht gestartet werden.':
            'Printer kon niet worden gestart.',
        'Lizenziert für: {name}':
            'Gelicentieerd aan: {name}',
        'Testversion: noch 1 Tag':
            'Proefversie: nog 1 dag',
        'Testversion: noch {n} Tage':
            'Proefversie: nog {n} dagen',
        'Testphase abgelaufen':
            'Proefperiode verlopen',
        'Lizenz':
            'Licentie',
        'Sie können {app} {n} Tage kostenlos und ohne Einschränkung testen. Danach ist zum Drucken ein Lizenzschlüssel nötig. Die Liste und die Vorschau funktionieren weiterhin.':
            'U kunt {app} {n} dagen gratis en zonder beperkingen uitproberen. Daarna is voor afdrukken een licentiesleutel nodig. De lijst en het voorbeeld blijven werken.',
        'Lizenz kaufen:':
            'Licentie kopen:',
        'Fragen:':
            'Vragen:',
        'Lizenzschlüssel hier einfügen:':
            'Plak hier uw licentiesleutel:',
        'Aktivieren':
            'Activeren',
        'Schließen':
            'Sluiten',
        'Vielen Dank! {app} ist jetzt lizenziert für:':
            'Bedankt! {app} is nu gelicentieerd aan:',
        'E-Mail-Konto einrichten':
            'E-mailaccount instellen',
        'name@beispiel.de':
            'naam@voorbeeld.nl',
        'App-Passwort bzw. Passwort':
            'App-wachtwoord of wachtwoord',
        '(gespeichert)':
            '(opgeslagen)',
        'Ordner, der durchsucht wird. Standard: INBOX (Posteingang)':
            'Map die wordt doorzocht. Standaard: INBOX (postvak in)',
        'credentials.json auswählen …':
            'credentials.json kiezen …',
        'Anbieter:':
            'Provider:',
        'E-Mail-Adresse:':
            'E-mailadres:',
        'Passwort:':
            'Wachtwoord:',
        'IMAP-Server:':
            'IMAP-server:',
        'Port (SSL):':
            'Poort (SSL):',
        'Ordner:':
            'Map:',
        'Das Programm liest nur. Es löscht, verschiebt oder markiert keine E-Mails. Das Passwort wird verschlüsselt nur auf diesem PC gespeichert.':
            'Het programma leest alleen. Het verwijdert, verplaatst of markeert geen e-mails. Het wachtwoord wordt versleuteld alleen op deze pc opgeslagen.',
        'Verbindung prüfen und speichern':
            'Verbinding testen en opslaan',
        'Abbrechen':
            'Annuleren',
        'Für Fortgeschrittene: Sie brauchen ein eigenes Google-Cloud-Projekt mit aktivierter Gmail-API und einer OAuth-Client-Datei (Desktop-App). Mit IMAP und App-Passwort (Eintrag „Gmail / Google Workspace“) geht es einfacher.':
            'Voor gevorderden: u hebt een eigen Google Cloud-project nodig met de Gmail-API ingeschakeld en een OAuth-clientbestand (desktop-app). Met IMAP en een app-wachtwoord (‘Gmail / Google Workspace’) gaat het eenvoudiger.',
        'credentials.json ist vorhanden.':
            'credentials.json is aanwezig.',
        'JSON-Dateien (*.json)':
            'JSON-bestanden (*.json)',
        'Das ist keine OAuth-Client-Datei vom Typ „Desktop-App“.':
            'Dit is geen OAuth-clientbestand van het type ‘Desktop-app’.',
        'Bitte zuerst die credentials.json auswählen.':
            'Kies eerst de credentials.json.',
        'Bitte E-Mail-Adresse, Passwort und Server ausfüllen.':
            'Vul e-mailadres, wachtwoord en server in.',
        'Nicht angemeldet':
            'Niet aangemeld',
        'Anmelden':
            'Aanmelden',
        'Abmelden':
            'Afmelden',
        'E-Mail-Konto einrichten …':
            'E-mailaccount instellen …',
        'Lizenz …':
            'Licentie …',
        'Konto:':
            'Account:',
        'Suche':
            'Zoeken',
        ' Tage':
            ' dagen',
        'Zeitraum: letzte':
            'Periode: laatste',
        'Gedruckte ausblenden':
            'Afgedrukte verbergen',
        'Eingebettete Bilder/Logos ausblenden':
            "Ingesloten afbeeldingen/logo's verbergen",
        'Kopffeld mitdrucken':
            'Kopregels mee afdrukken',
        'Bei E-Mails ohne Anhang, deren Bilder im Text stehen: die ganze E-Mail mit Absender, Empfänger, Datum, Betreff und Inhalt als ein Dokument drucken (z. B. als Nachweis). Aus: nur die Bilder einzeln drucken.':
            'Bij e-mails zonder bijlage met afbeeldingen in de tekst: de hele e-mail met afzender, ontvanger, datum, onderwerp en inhoud als één document afdrukken. Uit: alleen de afbeeldingen afdrukken.',
        'Filtern nach Absender, Betreff, Datei …':
            'Filteren op afzender, onderwerp, bestand …',
        'E-Mails jetzt abrufen':
            'Nu e-mails ophalen',
        'Automatisch abrufen alle':
            'Automatisch ophalen elke',
        'Sek.':
            'sec.',
        'Öffnen / Vorschau':
            'Openen / voorbeeld',
        'Drucken':
            'Afdrukken',
        'Speichern unter …':
            'Opslaan als …',
        'Als gedruckt markieren':
            'Markeren als afgedrukt',
        'Als nicht gedruckt markieren':
            'Markeren als niet afgedrukt',
        'Aus Liste entfernen':
            'Uit lijst verwijderen',
        'Alle auswählen':
            'Alles selecteren',
        'Markierte löschen':
            'Aangevinkte verwijderen',
        'Entfernt die angehakten Einträge aus der Liste (im Postfach wird nichts gelöscht)':
            'Verwijdert de aangevinkte items uit de lijst (in de mailbox wordt niets verwijderd)',
        'Schwarzweiß':
            'Zwart-wit',
        'Farbe':
            'Kleur',
        'Druckdialog anzeigen':
            'Afdrukvenster tonen',
        'Angehakte drucken':
            'Aangevinkte afdrukken',
        'Drucker:':
            'Printer:',
        'Kopien:':
            'Kopieën:',
        'Druck:':
            'Modus:',
        'Lizenz eingeben / kaufen …':
            'Licentie invoeren / kopen …',
        'Die Testphase ist abgelaufen.':
            'De proefperiode is verlopen.',
        'Zum Drucken und Speichern bitte einen Lizenzschlüssel eingeben.':
            'Voer een licentiesleutel in om af te drukken en op te slaan.',
        'Fehler:':
            'Fout:',
        '(kein Drucker gefunden)':
            '(geen printer gevonden)',
        'Anmeldung wird wiederhergestellt …':
            'Aanmelding wordt hersteld …',
        'Bitte anmelden.':
            'Meld u aan.',
        'Verbinde mit {server} …':
            'Verbinden met {server} …',
        'Anmeldung fehlgeschlagen:':
            'Aanmelden mislukt:',
        'Willkommen! Bitte zuerst Ihr E-Mail-Konto einrichten.':
            'Welkom! Stel eerst uw e-mailaccount in.',
        'Es fehlt noch die Datei credentials.json.':
            'Het bestand credentials.json ontbreekt.',
        'Bitte unter „E-Mail-Konto einrichten …“ auswählen.':
            'Kies het onder ‘E-mailaccount instellen …’.',
        'Browser wird geöffnet – bitte bei Google anmelden …':
            'Browser wordt geopend – meld u aan bij Google …',
        'angemeldet':
            'aangemeld',
        'Angemeldet als {konto}':
            'Aangemeld als {konto}',
        'Wirklich abmelden?':
            'Echt afmelden?',
        'Abgemeldet. Das gespeicherte Passwort wurde gelöscht.':
            'Afgemeld. Het opgeslagen wachtwoord is verwijderd.',
        'Suche nach E-Mails mit Anhängen …':
            'Zoeken naar e-mails met bijlagen …',
        '{n} neue E-Mails werden gelesen …':
            '{n} nieuwe e-mails worden gelezen …',
        'E-Mails lesen …':
            'E-mails lezen …',
        'Aktualisiert um {zeit} – {n} Anhänge in der Liste.':
            'Bijgewerkt om {zeit} – {n} bijlagen in de lijst.',
        'Abrufen …':
            'Ophalen …',
        'Automatischer Abruf fehlgeschlagen:':
            'Automatisch ophalen mislukt:',
        'Ganze E-Mail mit Kopffeld ({n} Bilder)':
            'Hele e-mail met kopregels ({n} afbeeldingen)',
        'Diese E-Mail hat {n} Anhang/Anhänge (PDF/JPEG/PNG)':
            'Deze e-mail heeft {n} bijlage(n) (PDF/JPEG/PNG)',
        'Bild im Text':
            'afbeelding in tekst',
        'Bild aus dem E-Mail-Text, als Anhang übernommen':
            'Afbeelding uit de e-mailtekst, als bijlage overgenomen',
        '{n} Anhänge, davon {neu} noch nicht gedruckt':
            '{n} bijlagen, waarvan {neu} nog niet afgedrukt',
        'Bitte zuerst anmelden.':
            'Meld u eerst aan.',
        'Lade E-Mail':
            'E-mail laden',
        'Lade Anhang':
            'Bijlage laden',
        'Zielordner wählen':
            'Doelmap kiezen',
        '{n} Datei(en) gespeichert in {ordner}':
            '{n} bestand(en) opgeslagen in {ordner}',
        'Bitte zuerst Anhänge anhaken (oder Zeilen markieren).':
            'Vink eerst bijlagen aan (of selecteer rijen).',
        '{n} Anhang/Anhänge drucken':
            '{n} bijlage(n) afdrukken',
        'Drucken abgebrochen.':
            'Afdrukken geannuleerd.',
        'Drucke {datei} …':
            '{datei} wordt afgedrukt …',
        '{n} Anhang/Anhänge an „{drucker}“ gesendet.':
            '{n} bijlage(n) verzonden naar ‘{drucker}’.',
        'Einige Dateien konnten nicht gedruckt werden:':
            'Sommige bestanden konden niet worden afgedrukt:',
        'Bitte zuerst Einträge anhaken oder markieren.':
            'Vink eerst items aan of selecteer ze.',
        '{n} Eintrag/Einträge aus der Liste löschen?':
            '{n} item(s) uit de lijst verwijderen?',
        'Die E-Mails im Postfach bleiben unverändert.':
            'De e-mails in de mailbox blijven ongewijzigd.',
        '{n} Eintrag/Einträge gelöscht.':
            '{n} item(s) verwijderd.',
        'Datum':
            'Datum',
        'Absender':
            'Afzender',
        'Betreff':
            'Onderwerp',
        'Datei':
            'Bestand',
        'Anhänge':
            'Bijlagen',
        'Typ':
            'Type',
        'Größe':
            'Grootte',
        'Gedruckt':
            'Afgedrukt',
        'Bei Gmail brauchen Sie ein App-Passwort (nicht Ihr normales Passwort): Google-Konto → Sicherheit → 2-Schritt-Bestätigung einschalten → App-Passwörter. Das 16-stellige Passwort hier eintragen.':
            'Gmail heeft een app-wachtwoord nodig (niet uw normale wachtwoord): Google-account → Beveiliging → verificatie in twee stappen inschakelen → App-wachtwoorden. Voer hier het wachtwoord van 16 tekens in.',
        'Bei GMX zuerst im Webmail unter Einstellungen → POP3/IMAP Abruf den IMAP-Zugriff erlauben. Mit 2-Faktor-Schutz: ein Anwendungspasswort verwenden.':
            'Sta bij GMX eerst IMAP-toegang toe in de webmail (Instellingen → POP3/IMAP). Met tweestapsverificatie: gebruik een app-wachtwoord.',
        'Bei WEB.DE zuerst im Webmail unter Einstellungen → POP3/IMAP Abruf den IMAP-Zugriff erlauben. Mit 2-Faktor-Schutz: ein Anwendungspasswort verwenden.':
            'Sta bij WEB.DE eerst IMAP-toegang toe in de webmail (Instellingen → POP3/IMAP). Met tweestapsverificatie: gebruik een app-wachtwoord.',
        'Bei T-Online im E-Mail-Center ein eigenes „Passwort für E-Mail-Programme“ anlegen und hier eintragen.':
            "Maak bij T-Online in het E-Mail-Center een apart ‘wachtwoord voor e-mailprogramma's’ aan en voer het hier in.",
        'Ihr normales Passwort des E-Mail-Postfachs.':
            'Uw normale wachtwoord van de mailbox.',
        'Bei Yahoo in den Kontoeinstellungen ein App-Passwort erzeugen und hier eintragen.':
            'Maak bij Yahoo een app-wachtwoord aan in de accountinstellingen en voer het hier in.',
        'Bei iCloud unter appleid.apple.com ein app-spezifisches Passwort erzeugen.':
            'Maak bij iCloud een app-specifiek wachtwoord aan op appleid.apple.com.',
        'Server und Port finden Sie in der Hilfe Ihres E-Mail-Anbieters (Stichwort „IMAP-Server“). Hinweis: Outlook.com/Hotmail erlaubt keine Anmeldung per Passwort mehr.':
            'Server en poort vindt u in de help van uw e-mailprovider (zoek op ‘IMAP-server’). Let op: Outlook.com/Hotmail staat aanmelden met wachtwoord niet meer toe.',
        'Anderer Anbieter (IMAP)':
            'Andere provider (IMAP)',
        'Gmail über Google-API (eigene credentials.json, für Fortgeschrittene)':
            'Gmail via Google-API (eigen credentials.json, gevorderd)',
        '&Datei':
            '&Bestand',
        'Beenden':
            'Afsluiten',
        '&Einstellungen':
            '&Instellingen',
        'Einstellungen …':
            'Instellingen …',
        '&Lizenz':
            '&Licentie',
        'Lizenz anzeigen / eingeben …':
            'Licentie tonen / invoeren …',
        'Lizenz kaufen …':
            'Licentie kopen …',
        'Bedienungsanleitung':
            'Handleiding',
        'Support kontaktieren …':
            'Contact met support …',
        'Datenordner öffnen':
            'Gegevensmap openen',
        'Über {app}':
            'Over {app}',
        'Version {v}':
            'Versie {v}',
        'Support:':
            'Support:',
        'Einstellungen':
            'Instellingen',
        'Sprache:':
            'Taal:',
        'Design:':
            'Thema:',
        'Hell':
            'Licht',
        'Dunkel':
            'Donker',
        'Wie Windows':
            'Zoals Windows',
        'Mit Windows starten':
            'Starten met Windows',
        'Beim Windows-Start nur im Infobereich (neben der Uhr) starten':
            'Bij het starten van Windows alleen in het systeemvak (naast de klok) starten',
        'Beim Schließen im Infobereich weiterlaufen':
            'Bij sluiten in het systeemvak blijven draaien',
        'Hinweis anzeigen, wenn neue Anhänge eingehen':
            'Melding tonen als er nieuwe bijlagen binnenkomen',
        'Schriftgröße:':
            'Lettergrootte:',
        'Normal':
            'Normaal',
        'Groß':
            'Groot',
        'Sehr groß':
            'Zeer groot',
        'Allgemein':
            'Algemeen',
        'Darstellung':
            'Weergave',
        'Speichern':
            'Opslaan',
        'Die Sprache wird nach einem Neustart des Programms übernommen. Jetzt neu starten?':
            'De taal wordt toegepast na een herstart van het programma. Nu herstarten?',
        'Autostart konnte nicht geändert werden:':
            'Automatisch starten kon niet worden gewijzigd:',
        'Öffnen':
            'Openen',
        '{n} neue Anhänge':
            '{n} nieuwe bijlagen',
        '{app} läuft im Infobereich weiter. Beenden über Rechtsklick auf das Symbol.':
            '{app} blijft in het systeemvak draaien. Afsluiten via rechtsklik op het pictogram.',
        'Neu: {n} Anhänge seit dem letzten Abruf':
            'Nieuw: {n} bijlagen sinds de laatste keer ophalen',
    },
    'pl': {
        'Kein E-Mail-Konto eingerichtet.':
            'Nie skonfigurowano konta e-mail.',
        'Server {server} nicht erreichbar ({fehler}).':
            'Serwer {server} jest nieosiągalny ({fehler}).',
        'Anmeldung abgelehnt. Bitte E-Mail-Adresse und Passwort prüfen. Bei Gmail, Yahoo, iCloud und aktivem 2-Faktor-Schutz brauchen Sie ein App-Passwort.':
            'Logowanie odrzucone. Sprawdź adres e-mail i hasło. Gmail, Yahoo, iCloud i konta z weryfikacją dwuetapową wymagają hasła aplikacji.',
        'Ordner „{ordner}“ nicht gefunden.':
            'Nie znaleziono folderu „{ordner}”.',
        'E-Mail nicht mehr auf dem Server gefunden.':
            'Wiadomości nie ma już na serwerze.',
        'Bild konnte nicht gelesen werden: {datei}':
            'Nie można odczytać obrazu: {datei}',
        'Drucker konnte nicht gestartet werden.':
            'Nie można uruchomić drukarki.',
        'Lizenziert für: {name}':
            'Licencja dla: {name}',
        'Testversion: noch 1 Tag':
            'Wersja próbna: został 1 dzień',
        'Testversion: noch {n} Tage':
            'Wersja próbna: zostało {n} dni',
        'Testphase abgelaufen':
            'Okres próbny zakończony',
        'Lizenz':
            'Licencja',
        'Sie können {app} {n} Tage kostenlos und ohne Einschränkung testen. Danach ist zum Drucken ein Lizenzschlüssel nötig. Die Liste und die Vorschau funktionieren weiterhin.':
            'Możesz testować {app} za darmo i bez ograniczeń przez {n} dni. Potem do drukowania potrzebny jest klucz licencyjny. Lista i podgląd nadal działają.',
        'Lizenz kaufen:':
            'Kup licencję:',
        'Fragen:':
            'Pytania:',
        'Lizenzschlüssel hier einfügen:':
            'Wklej tutaj klucz licencyjny:',
        'Aktivieren':
            'Aktywuj',
        'Schließen':
            'Zamknij',
        'Vielen Dank! {app} ist jetzt lizenziert für:':
            'Dziękujemy! {app} jest teraz licencjonowany dla:',
        'E-Mail-Konto einrichten':
            'Konfiguracja konta e-mail',
        'name@beispiel.de':
            'nazwa@przyklad.pl',
        'App-Passwort bzw. Passwort':
            'Hasło aplikacji lub hasło',
        '(gespeichert)':
            '(zapisane)',
        'Ordner, der durchsucht wird. Standard: INBOX (Posteingang)':
            'Przeszukiwany folder. Domyślnie: INBOX (odebrane)',
        'credentials.json auswählen …':
            'Wybierz credentials.json …',
        'Anbieter:':
            'Dostawca:',
        'E-Mail-Adresse:':
            'Adres e-mail:',
        'Passwort:':
            'Hasło:',
        'IMAP-Server:':
            'Serwer IMAP:',
        'Port (SSL):':
            'Port (SSL):',
        'Ordner:':
            'Folder:',
        'Das Programm liest nur. Es löscht, verschiebt oder markiert keine E-Mails. Das Passwort wird verschlüsselt nur auf diesem PC gespeichert.':
            'Program tylko odczytuje. Nie usuwa, nie przenosi i nie oznacza wiadomości. Hasło jest zapisane w postaci zaszyfrowanej tylko na tym komputerze.',
        'Verbindung prüfen und speichern':
            'Sprawdź połączenie i zapisz',
        'Abbrechen':
            'Anuluj',
        'Für Fortgeschrittene: Sie brauchen ein eigenes Google-Cloud-Projekt mit aktivierter Gmail-API und einer OAuth-Client-Datei (Desktop-App). Mit IMAP und App-Passwort (Eintrag „Gmail / Google Workspace“) geht es einfacher.':
            'Dla zaawansowanych: potrzebny jest własny projekt Google Cloud z włączonym Gmail API i plikiem klienta OAuth (aplikacja komputerowa). Prościej jest przez IMAP z hasłem aplikacji („Gmail / Google Workspace”).',
        'credentials.json ist vorhanden.':
            'Plik credentials.json jest dostępny.',
        'JSON-Dateien (*.json)':
            'Pliki JSON (*.json)',
        'Das ist keine OAuth-Client-Datei vom Typ „Desktop-App“.':
            'To nie jest plik klienta OAuth typu „Aplikacja komputerowa”.',
        'Bitte zuerst die credentials.json auswählen.':
            'Najpierw wybierz plik credentials.json.',
        'Bitte E-Mail-Adresse, Passwort und Server ausfüllen.':
            'Uzupełnij adres e-mail, hasło i serwer.',
        'Nicht angemeldet':
            'Nie zalogowano',
        'Anmelden':
            'Zaloguj',
        'Abmelden':
            'Wyloguj',
        'E-Mail-Konto einrichten …':
            'Konfiguracja konta e-mail …',
        'Lizenz …':
            'Licencja …',
        'Konto:':
            'Konto:',
        'Suche':
            'Wyszukiwanie',
        ' Tage':
            ' dni',
        'Zeitraum: letzte':
            'Okres: ostatnie',
        'Gedruckte ausblenden':
            'Ukryj wydrukowane',
        'Eingebettete Bilder/Logos ausblenden':
            'Ukryj osadzone obrazy/logo',
        'Kopffeld mitdrucken':
            'Drukuj nagłówek',
        'Bei E-Mails ohne Anhang, deren Bilder im Text stehen: die ganze E-Mail mit Absender, Empfänger, Datum, Betreff und Inhalt als ein Dokument drucken (z. B. als Nachweis). Aus: nur die Bilder einzeln drucken.':
            'Dla wiadomości bez załączników z obrazami w treści: drukuj całą wiadomość z nadawcą, odbiorcą, datą, tematem i treścią jako jeden dokument. Wyłączone: drukuj tylko obrazy.',
        'Filtern nach Absender, Betreff, Datei …':
            'Filtruj wg nadawcy, tematu, pliku …',
        'E-Mails jetzt abrufen':
            'Sprawdź pocztę teraz',
        'Automatisch abrufen alle':
            'Sprawdzaj automatycznie co',
        'Sek.':
            's',
        'Öffnen / Vorschau':
            'Otwórz / podgląd',
        'Drucken':
            'Drukuj',
        'Speichern unter …':
            'Zapisz jako …',
        'Als gedruckt markieren':
            'Oznacz jako wydrukowane',
        'Als nicht gedruckt markieren':
            'Oznacz jako niewydrukowane',
        'Aus Liste entfernen':
            'Usuń z listy',
        'Alle auswählen':
            'Zaznacz wszystko',
        'Markierte löschen':
            'Usuń zaznaczone',
        'Entfernt die angehakten Einträge aus der Liste (im Postfach wird nichts gelöscht)':
            'Usuwa zaznaczone pozycje z listy (w skrzynce nic nie jest usuwane)',
        'Schwarzweiß':
            'Czarno-białe',
        'Farbe':
            'Kolor',
        'Druckdialog anzeigen':
            'Pokaż okno drukowania',
        'Angehakte drucken':
            'Drukuj zaznaczone',
        'Drucker:':
            'Drukarka:',
        'Kopien:':
            'Kopie:',
        'Druck:':
            'Tryb:',
        'Lizenz eingeben / kaufen …':
            'Wpisz / kup licencję …',
        'Die Testphase ist abgelaufen.':
            'Okres próbny się zakończył.',
        'Zum Drucken und Speichern bitte einen Lizenzschlüssel eingeben.':
            'Aby drukować i zapisywać, wpisz klucz licencyjny.',
        'Fehler:':
            'Błąd:',
        '(kein Drucker gefunden)':
            '(nie znaleziono drukarki)',
        'Anmeldung wird wiederhergestellt …':
            'Przywracanie logowania …',
        'Bitte anmelden.':
            'Zaloguj się.',
        'Verbinde mit {server} …':
            'Łączenie z {server} …',
        'Anmeldung fehlgeschlagen:':
            'Logowanie nie powiodło się:',
        'Willkommen! Bitte zuerst Ihr E-Mail-Konto einrichten.':
            'Witamy! Najpierw skonfiguruj konto e-mail.',
        'Es fehlt noch die Datei credentials.json.':
            'Brakuje pliku credentials.json.',
        'Bitte unter „E-Mail-Konto einrichten …“ auswählen.':
            'Wybierz go w „Konfiguracja konta e-mail …”.',
        'Browser wird geöffnet – bitte bei Google anmelden …':
            'Otwieranie przeglądarki – zaloguj się w Google …',
        'angemeldet':
            'zalogowano',
        'Angemeldet als {konto}':
            'Zalogowano jako {konto}',
        'Wirklich abmelden?':
            'Na pewno wylogować?',
        'Abgemeldet. Das gespeicherte Passwort wurde gelöscht.':
            'Wylogowano. Zapisane hasło zostało usunięte.',
        'Suche nach E-Mails mit Anhängen …':
            'Szukanie wiadomości z załącznikami …',
        '{n} neue E-Mails werden gelesen …':
            'Odczyt {n} nowych wiadomości …',
        'E-Mails lesen …':
            'Odczyt wiadomości …',
        'Aktualisiert um {zeit} – {n} Anhänge in der Liste.':
            'Zaktualizowano o {zeit} – {n} załączników na liście.',
        'Abrufen …':
            'Sprawdzanie …',
        'Automatischer Abruf fehlgeschlagen:':
            'Automatyczne sprawdzanie nie powiodło się:',
        'Ganze E-Mail mit Kopffeld ({n} Bilder)':
            'Cała wiadomość z nagłówkiem ({n} obrazów)',
        'Diese E-Mail hat {n} Anhang/Anhänge (PDF/JPEG/PNG)':
            'Ta wiadomość ma {n} załącznik(i) (PDF/JPEG/PNG)',
        'Bild im Text':
            'obraz w treści',
        'Bild aus dem E-Mail-Text, als Anhang übernommen':
            'Obraz z treści wiadomości, dodany jako załącznik',
        '{n} Anhänge, davon {neu} noch nicht gedruckt':
            '{n} załączników, w tym {neu} jeszcze niewydrukowanych',
        'Bitte zuerst anmelden.':
            'Najpierw się zaloguj.',
        'Lade E-Mail':
            'Ładowanie wiadomości',
        'Lade Anhang':
            'Ładowanie załącznika',
        'Zielordner wählen':
            'Wybierz folder docelowy',
        '{n} Datei(en) gespeichert in {ordner}':
            'Zapisano {n} plik(ów) w {ordner}',
        'Bitte zuerst Anhänge anhaken (oder Zeilen markieren).':
            'Najpierw zaznacz załączniki (lub wiersze).',
        '{n} Anhang/Anhänge drucken':
            'Drukuj {n} załącznik(i)',
        'Drucken abgebrochen.':
            'Drukowanie anulowane.',
        'Drucke {datei} …':
            'Drukowanie {datei} …',
        '{n} Anhang/Anhänge an „{drucker}“ gesendet.':
            'Wysłano {n} załącznik(i) do „{drucker}”.',
        'Einige Dateien konnten nicht gedruckt werden:':
            'Niektórych plików nie udało się wydrukować:',
        'Bitte zuerst Einträge anhaken oder markieren.':
            'Najpierw zaznacz pozycje.',
        '{n} Eintrag/Einträge aus der Liste löschen?':
            'Usunąć {n} pozycję/pozycji z listy?',
        'Die E-Mails im Postfach bleiben unverändert.':
            'Wiadomości w skrzynce pozostaną bez zmian.',
        '{n} Eintrag/Einträge gelöscht.':
            'Usunięto {n} pozycję/pozycji.',
        'Datum':
            'Data',
        'Absender':
            'Nadawca',
        'Betreff':
            'Temat',
        'Datei':
            'Plik',
        'Anhänge':
            'Załączniki',
        'Typ':
            'Typ',
        'Größe':
            'Rozmiar',
        'Gedruckt':
            'Wydrukowano',
        'Bei Gmail brauchen Sie ein App-Passwort (nicht Ihr normales Passwort): Google-Konto → Sicherheit → 2-Schritt-Bestätigung einschalten → App-Passwörter. Das 16-stellige Passwort hier eintragen.':
            'Gmail wymaga hasła aplikacji (nie zwykłego hasła): Konto Google → Bezpieczeństwo → włącz weryfikację dwuetapową → Hasła aplikacji. Wpisz tutaj 16-znakowe hasło.',
        'Bei GMX zuerst im Webmail unter Einstellungen → POP3/IMAP Abruf den IMAP-Zugriff erlauben. Mit 2-Faktor-Schutz: ein Anwendungspasswort verwenden.':
            'W GMX najpierw zezwól na dostęp IMAP w poczcie WWW (Ustawienia → POP3/IMAP). Przy weryfikacji dwuetapowej użyj hasła aplikacji.',
        'Bei WEB.DE zuerst im Webmail unter Einstellungen → POP3/IMAP Abruf den IMAP-Zugriff erlauben. Mit 2-Faktor-Schutz: ein Anwendungspasswort verwenden.':
            'W WEB.DE najpierw zezwól na dostęp IMAP w poczcie WWW (Ustawienia → POP3/IMAP). Przy weryfikacji dwuetapowej użyj hasła aplikacji.',
        'Bei T-Online im E-Mail-Center ein eigenes „Passwort für E-Mail-Programme“ anlegen und hier eintragen.':
            'W T-Online utwórz w E-Mail-Center osobne „hasło do programów pocztowych” i wpisz je tutaj.',
        'Ihr normales Passwort des E-Mail-Postfachs.':
            'Twoje zwykłe hasło do skrzynki pocztowej.',
        'Bei Yahoo in den Kontoeinstellungen ein App-Passwort erzeugen und hier eintragen.':
            'W Yahoo utwórz hasło aplikacji w ustawieniach konta i wpisz je tutaj.',
        'Bei iCloud unter appleid.apple.com ein app-spezifisches Passwort erzeugen.':
            'W iCloud utwórz hasło dla aplikacji na appleid.apple.com.',
        'Server und Port finden Sie in der Hilfe Ihres E-Mail-Anbieters (Stichwort „IMAP-Server“). Hinweis: Outlook.com/Hotmail erlaubt keine Anmeldung per Passwort mehr.':
            'Serwer i port znajdziesz w pomocy swojego dostawcy poczty (hasło „serwer IMAP”). Uwaga: Outlook.com/Hotmail nie pozwala już logować się hasłem.',
        'Anderer Anbieter (IMAP)':
            'Inny dostawca (IMAP)',
        'Gmail über Google-API (eigene credentials.json, für Fortgeschrittene)':
            'Gmail przez Google API (własny credentials.json, zaawansowane)',
        '&Datei':
            '&Plik',
        'Beenden':
            'Zakończ',
        '&Einstellungen':
            '&Ustawienia',
        'Einstellungen …':
            'Ustawienia …',
        '&Lizenz':
            '&Licencja',
        'Lizenz anzeigen / eingeben …':
            'Pokaż / wpisz licencję …',
        'Lizenz kaufen …':
            'Kup licencję …',
        'Bedienungsanleitung':
            'Instrukcja obsługi',
        'Support kontaktieren …':
            'Kontakt z pomocą …',
        'Datenordner öffnen':
            'Otwórz folder danych',
        'Über {app}':
            'O programie {app}',
        'Version {v}':
            'Wersja {v}',
        'Support:':
            'Pomoc:',
        'Einstellungen':
            'Ustawienia',
        'Sprache:':
            'Język:',
        'Design:':
            'Motyw:',
        'Hell':
            'Jasny',
        'Dunkel':
            'Ciemny',
        'Wie Windows':
            'Jak w Windows',
        'Mit Windows starten':
            'Uruchamiaj z Windows',
        'Beim Windows-Start nur im Infobereich (neben der Uhr) starten':
            'Przy starcie Windows uruchamiaj tylko w obszarze powiadomień (obok zegara)',
        'Beim Schließen im Infobereich weiterlaufen':
            'Po zamknięciu działaj dalej w obszarze powiadomień',
        'Hinweis anzeigen, wenn neue Anhänge eingehen':
            'Pokazuj powiadomienie o nowych załącznikach',
        'Schriftgröße:':
            'Rozmiar czcionki:',
        'Normal':
            'Normalny',
        'Groß':
            'Duży',
        'Sehr groß':
            'Bardzo duży',
        'Allgemein':
            'Ogólne',
        'Darstellung':
            'Wygląd',
        'Speichern':
            'Zapisz',
        'Die Sprache wird nach einem Neustart des Programms übernommen. Jetzt neu starten?':
            'Język zostanie zmieniony po ponownym uruchomieniu programu. Uruchomić ponownie teraz?',
        'Autostart konnte nicht geändert werden:':
            'Nie można zmienić autostartu:',
        'Öffnen':
            'Otwórz',
        '{n} neue Anhänge':
            '{n} nowych załączników',
        '{app} läuft im Infobereich weiter. Beenden über Rechtsklick auf das Symbol.':
            '{app} działa dalej w obszarze powiadomień. Zakończ prawym kliknięciem ikony.',
        'Neu: {n} Anhänge seit dem letzten Abruf':
            'Nowe: {n} załączników od ostatniego sprawdzenia',
    },
    'ru': {
        'Kein E-Mail-Konto eingerichtet.':
            'Учётная запись почты не настроена.',
        'Server {server} nicht erreichbar ({fehler}).':
            'Сервер {server} недоступен ({fehler}).',
        'Anmeldung abgelehnt. Bitte E-Mail-Adresse und Passwort prüfen. Bei Gmail, Yahoo, iCloud und aktivem 2-Faktor-Schutz brauchen Sie ein App-Passwort.':
            'Вход отклонён. Проверьте адрес и пароль. Для Gmail, Yahoo, iCloud и учётных записей с двухэтапной проверкой нужен пароль приложения.',
        'Ordner „{ordner}“ nicht gefunden.':
            'Папка «{ordner}» не найдена.',
        'E-Mail nicht mehr auf dem Server gefunden.':
            'Письмо больше не найдено на сервере.',
        'Bild konnte nicht gelesen werden: {datei}':
            'Не удалось прочитать изображение: {datei}',
        'Drucker konnte nicht gestartet werden.':
            'Не удалось запустить принтер.',
        'Lizenziert für: {name}':
            'Лицензия выдана: {name}',
        'Testversion: noch 1 Tag':
            'Пробная версия: остался 1 день',
        'Testversion: noch {n} Tage':
            'Пробная версия: осталось дней: {n}',
        'Testphase abgelaufen':
            'Пробный период истёк',
        'Lizenz':
            'Лицензия',
        'Sie können {app} {n} Tage kostenlos und ohne Einschränkung testen. Danach ist zum Drucken ein Lizenzschlüssel nötig. Die Liste und die Vorschau funktionieren weiterhin.':
            'Вы можете бесплатно и без ограничений пользоваться {app} {n} дн. После этого для печати нужен лицензионный ключ. Список и предпросмотр продолжают работать.',
        'Lizenz kaufen:':
            'Купить лицензию:',
        'Fragen:':
            'Вопросы:',
        'Lizenzschlüssel hier einfügen:':
            'Вставьте сюда лицензионный ключ:',
        'Aktivieren':
            'Активировать',
        'Schließen':
            'Закрыть',
        'Vielen Dank! {app} ist jetzt lizenziert für:':
            'Спасибо! {app} теперь лицензирован для:',
        'E-Mail-Konto einrichten':
            'Настройка почтового ящика',
        'name@beispiel.de':
            'имя@пример.ru',
        'App-Passwort bzw. Passwort':
            'Пароль приложения или пароль',
        '(gespeichert)':
            '(сохранён)',
        'Ordner, der durchsucht wird. Standard: INBOX (Posteingang)':
            'Папка для поиска. По умолчанию: INBOX (входящие)',
        'credentials.json auswählen …':
            'Выбрать credentials.json …',
        'Anbieter:':
            'Провайдер:',
        'E-Mail-Adresse:':
            'Адрес эл. почты:',
        'Passwort:':
            'Пароль:',
        'IMAP-Server:':
            'IMAP-сервер:',
        'Port (SSL):':
            'Порт (SSL):',
        'Ordner:':
            'Папка:',
        'Das Programm liest nur. Es löscht, verschiebt oder markiert keine E-Mails. Das Passwort wird verschlüsselt nur auf diesem PC gespeichert.':
            'Программа только читает почту. Она не удаляет, не перемещает и не помечает письма. Пароль хранится в зашифрованном виде только на этом ПК.',
        'Verbindung prüfen und speichern':
            'Проверить подключение и сохранить',
        'Abbrechen':
            'Отмена',
        'Für Fortgeschrittene: Sie brauchen ein eigenes Google-Cloud-Projekt mit aktivierter Gmail-API und einer OAuth-Client-Datei (Desktop-App). Mit IMAP und App-Passwort (Eintrag „Gmail / Google Workspace“) geht es einfacher.':
            'Для опытных пользователей: нужен собственный проект Google Cloud с включённым Gmail API и файлом клиента OAuth (приложение для ПК). Проще через IMAP с паролем приложения («Gmail / Google Workspace»).',
        'credentials.json ist vorhanden.':
            'Файл credentials.json найден.',
        'JSON-Dateien (*.json)':
            'Файлы JSON (*.json)',
        'Das ist keine OAuth-Client-Datei vom Typ „Desktop-App“.':
            'Это не файл клиента OAuth типа «Приложение для ПК».',
        'Bitte zuerst die credentials.json auswählen.':
            'Сначала выберите credentials.json.',
        'Bitte E-Mail-Adresse, Passwort und Server ausfüllen.':
            'Заполните адрес, пароль и сервер.',
        'Nicht angemeldet':
            'Вход не выполнен',
        'Anmelden':
            'Войти',
        'Abmelden':
            'Выйти',
        'E-Mail-Konto einrichten …':
            'Настройка почтового ящика …',
        'Lizenz …':
            'Лицензия …',
        'Konto:':
            'Ящик:',
        'Suche':
            'Поиск',
        ' Tage':
            ' дн.',
        'Zeitraum: letzte':
            'Период: последние',
        'Gedruckte ausblenden':
            'Скрыть напечатанные',
        'Eingebettete Bilder/Logos ausblenden':
            'Скрыть встроенные изображения/логотипы',
        'Kopffeld mitdrucken':
            'Печатать заголовок',
        'Bei E-Mails ohne Anhang, deren Bilder im Text stehen: die ganze E-Mail mit Absender, Empfänger, Datum, Betreff und Inhalt als ein Dokument drucken (z. B. als Nachweis). Aus: nur die Bilder einzeln drucken.':
            'Для писем без вложений с изображениями в тексте: печатать всё письмо (отправитель, получатель, дата, тема, текст) одним документом. Выкл.: печатать только изображения.',
        'Filtern nach Absender, Betreff, Datei …':
            'Фильтр по отправителю, теме, файлу …',
        'E-Mails jetzt abrufen':
            'Проверить почту',
        'Automatisch abrufen alle':
            'Проверять автоматически каждые',
        'Sek.':
            'с',
        'Öffnen / Vorschau':
            'Открыть / просмотр',
        'Drucken':
            'Печать',
        'Speichern unter …':
            'Сохранить как …',
        'Als gedruckt markieren':
            'Отметить как напечатанное',
        'Als nicht gedruckt markieren':
            'Отметить как не напечатанное',
        'Aus Liste entfernen':
            'Убрать из списка',
        'Alle auswählen':
            'Выбрать все',
        'Markierte löschen':
            'Удалить отмеченные',
        'Entfernt die angehakten Einträge aus der Liste (im Postfach wird nichts gelöscht)':
            'Убирает отмеченные записи из списка (в почтовом ящике ничего не удаляется)',
        'Schwarzweiß':
            'Чёрно-белая',
        'Farbe':
            'Цветная',
        'Druckdialog anzeigen':
            'Показывать окно печати',
        'Angehakte drucken':
            'Печать отмеченных',
        'Drucker:':
            'Принтер:',
        'Kopien:':
            'Копии:',
        'Druck:':
            'Режим:',
        'Lizenz eingeben / kaufen …':
            'Ввести / купить лицензию …',
        'Die Testphase ist abgelaufen.':
            'Пробный период истёк.',
        'Zum Drucken und Speichern bitte einen Lizenzschlüssel eingeben.':
            'Для печати и сохранения введите лицензионный ключ.',
        'Fehler:':
            'Ошибка:',
        '(kein Drucker gefunden)':
            '(принтер не найден)',
        'Anmeldung wird wiederhergestellt …':
            'Восстановление входа …',
        'Bitte anmelden.':
            'Выполните вход.',
        'Verbinde mit {server} …':
            'Подключение к {server} …',
        'Anmeldung fehlgeschlagen:':
            'Ошибка входа:',
        'Willkommen! Bitte zuerst Ihr E-Mail-Konto einrichten.':
            'Добро пожаловать! Сначала настройте почтовый ящик.',
        'Es fehlt noch die Datei credentials.json.':
            'Отсутствует файл credentials.json.',
        'Bitte unter „E-Mail-Konto einrichten …“ auswählen.':
            'Выберите его в «Настройка почтового ящика …».',
        'Browser wird geöffnet – bitte bei Google anmelden …':
            'Открывается браузер – войдите в Google …',
        'angemeldet':
            'вход выполнен',
        'Angemeldet als {konto}':
            'Вход выполнен: {konto}',
        'Wirklich abmelden?':
            'Действительно выйти?',
        'Abgemeldet. Das gespeicherte Passwort wurde gelöscht.':
            'Выход выполнен. Сохранённый пароль удалён.',
        'Suche nach E-Mails mit Anhängen …':
            'Поиск писем с вложениями …',
        '{n} neue E-Mails werden gelesen …':
            'Чтение новых писем: {n} …',
        'E-Mails lesen …':
            'Чтение писем …',
        'Aktualisiert um {zeit} – {n} Anhänge in der Liste.':
            'Обновлено в {zeit} – вложений в списке: {n}.',
        'Abrufen …':
            'Проверка …',
        'Automatischer Abruf fehlgeschlagen:':
            'Ошибка автоматической проверки:',
        'Ganze E-Mail mit Kopffeld ({n} Bilder)':
            'Всё письмо с заголовком (изображений: {n})',
        'Diese E-Mail hat {n} Anhang/Anhänge (PDF/JPEG/PNG)':
            'Вложений в письме (PDF/JPEG/PNG): {n}',
        'Bild im Text':
            'изображение в тексте',
        'Bild aus dem E-Mail-Text, als Anhang übernommen':
            'Изображение из текста письма, добавлено как вложение',
        '{n} Anhänge, davon {neu} noch nicht gedruckt':
            'Вложений: {n}, ещё не напечатано: {neu}',
        'Bitte zuerst anmelden.':
            'Сначала выполните вход.',
        'Lade E-Mail':
            'Загрузка письма',
        'Lade Anhang':
            'Загрузка вложения',
        'Zielordner wählen':
            'Выберите папку',
        '{n} Datei(en) gespeichert in {ordner}':
            'Сохранено файлов: {n} в {ordner}',
        'Bitte zuerst Anhänge anhaken (oder Zeilen markieren).':
            'Сначала отметьте вложения (или выделите строки).',
        '{n} Anhang/Anhänge drucken':
            'Печать вложений: {n}',
        'Drucken abgebrochen.':
            'Печать отменена.',
        'Drucke {datei} …':
            'Печать {datei} …',
        '{n} Anhang/Anhänge an „{drucker}“ gesendet.':
            'Отправлено на «{drucker}»: {n}.',
        'Einige Dateien konnten nicht gedruckt werden:':
            'Не удалось напечатать некоторые файлы:',
        'Bitte zuerst Einträge anhaken oder markieren.':
            'Сначала отметьте или выделите записи.',
        '{n} Eintrag/Einträge aus der Liste löschen?':
            'Убрать из списка записей: {n}?',
        'Die E-Mails im Postfach bleiben unverändert.':
            'Письма в почтовом ящике останутся без изменений.',
        '{n} Eintrag/Einträge gelöscht.':
            'Убрано записей: {n}.',
        'Datum':
            'Дата',
        'Absender':
            'Отправитель',
        'Betreff':
            'Тема',
        'Datei':
            'Файл',
        'Anhänge':
            'Вложения',
        'Typ':
            'Тип',
        'Größe':
            'Размер',
        'Gedruckt':
            'Напечатано',
        'Bei Gmail brauchen Sie ein App-Passwort (nicht Ihr normales Passwort): Google-Konto → Sicherheit → 2-Schritt-Bestätigung einschalten → App-Passwörter. Das 16-stellige Passwort hier eintragen.':
            'Для Gmail нужен пароль приложения (не обычный пароль): Аккаунт Google → Безопасность → включить двухэтапную аутентификацию → Пароли приложений. Введите здесь 16-значный пароль.',
        'Bei GMX zuerst im Webmail unter Einstellungen → POP3/IMAP Abruf den IMAP-Zugriff erlauben. Mit 2-Faktor-Schutz: ein Anwendungspasswort verwenden.':
            'В GMX сначала разрешите доступ по IMAP в веб-почте (Настройки → POP3/IMAP). При двухфакторной защите используйте пароль приложения.',
        'Bei WEB.DE zuerst im Webmail unter Einstellungen → POP3/IMAP Abruf den IMAP-Zugriff erlauben. Mit 2-Faktor-Schutz: ein Anwendungspasswort verwenden.':
            'В WEB.DE сначала разрешите доступ по IMAP в веб-почте (Настройки → POP3/IMAP). При двухфакторной защите используйте пароль приложения.',
        'Bei T-Online im E-Mail-Center ein eigenes „Passwort für E-Mail-Programme“ anlegen und hier eintragen.':
            'В T-Online создайте в E-Mail-Center отдельный «пароль для почтовых программ» и введите его здесь.',
        'Ihr normales Passwort des E-Mail-Postfachs.':
            'Обычный пароль вашего почтового ящика.',
        'Bei Yahoo in den Kontoeinstellungen ein App-Passwort erzeugen und hier eintragen.':
            'В Yahoo создайте пароль приложения в настройках аккаунта и введите его здесь.',
        'Bei iCloud unter appleid.apple.com ein app-spezifisches Passwort erzeugen.':
            'В iCloud создайте пароль для приложения на appleid.apple.com.',
        'Server und Port finden Sie in der Hilfe Ihres E-Mail-Anbieters (Stichwort „IMAP-Server“). Hinweis: Outlook.com/Hotmail erlaubt keine Anmeldung per Passwort mehr.':
            'Сервер и порт указаны в справке вашего почтового провайдера (ищите «IMAP-сервер»). Внимание: Outlook.com/Hotmail больше не поддерживает вход по паролю.',
        'Anderer Anbieter (IMAP)':
            'Другой провайдер (IMAP)',
        'Gmail über Google-API (eigene credentials.json, für Fortgeschrittene)':
            'Gmail через Google API (свой credentials.json, для опытных)',
        '&Datei':
            '&Файл',
        'Beenden':
            'Выход',
        '&Einstellungen':
            '&Настройки',
        'Einstellungen …':
            'Настройки …',
        '&Lizenz':
            '&Лицензия',
        'Lizenz anzeigen / eingeben …':
            'Показать / ввести лицензию …',
        'Lizenz kaufen …':
            'Купить лицензию …',
        'Bedienungsanleitung':
            'Руководство пользователя',
        'Support kontaktieren …':
            'Связаться с поддержкой …',
        'Datenordner öffnen':
            'Открыть папку данных',
        'Über {app}':
            'О программе {app}',
        'Version {v}':
            'Версия {v}',
        'Support:':
            'Поддержка:',
        'Einstellungen':
            'Настройки',
        'Sprache:':
            'Язык:',
        'Design:':
            'Тема:',
        'Hell':
            'Светлая',
        'Dunkel':
            'Тёмная',
        'Wie Windows':
            'Как в Windows',
        'Mit Windows starten':
            'Запускать вместе с Windows',
        'Beim Windows-Start nur im Infobereich (neben der Uhr) starten':
            'При запуске Windows запускать только в области уведомлений (рядом с часами)',
        'Beim Schließen im Infobereich weiterlaufen':
            'При закрытии продолжать работу в области уведомлений',
        'Hinweis anzeigen, wenn neue Anhänge eingehen':
            'Показывать уведомление о новых вложениях',
        'Schriftgröße:':
            'Размер шрифта:',
        'Normal':
            'Обычный',
        'Groß':
            'Крупный',
        'Sehr groß':
            'Очень крупный',
        'Allgemein':
            'Общие',
        'Darstellung':
            'Внешний вид',
        'Speichern':
            'Сохранить',
        'Die Sprache wird nach einem Neustart des Programms übernommen. Jetzt neu starten?':
            'Язык изменится после перезапуска программы. Перезапустить сейчас?',
        'Autostart konnte nicht geändert werden:':
            'Не удалось изменить автозапуск:',
        'Öffnen':
            'Открыть',
        '{n} neue Anhänge':
            'Новых вложений: {n}',
        '{app} läuft im Infobereich weiter. Beenden über Rechtsklick auf das Symbol.':
            '{app} продолжает работать в области уведомлений. Выход — правой кнопкой по значку.',
        'Neu: {n} Anhänge seit dem letzten Abruf':
            'Новых вложений с последней проверки: {n}',
    },
    'tr': {
        'Kein E-Mail-Konto eingerichtet.':
            'E-posta hesabı ayarlanmadı.',
        'Server {server} nicht erreichbar ({fehler}).':
            '{server} sunucusuna ulaşılamıyor ({fehler}).',
        'Anmeldung abgelehnt. Bitte E-Mail-Adresse und Passwort prüfen. Bei Gmail, Yahoo, iCloud und aktivem 2-Faktor-Schutz brauchen Sie ein App-Passwort.':
            'Giriş reddedildi. E-posta adresini ve şifreyi kontrol edin. Gmail, Yahoo, iCloud ve iki adımlı doğrulamalı hesaplar için uygulama şifresi gerekir.',
        'Ordner „{ordner}“ nicht gefunden.':
            '“{ordner}” klasörü bulunamadı.',
        'E-Mail nicht mehr auf dem Server gefunden.':
            'E-posta artık sunucuda bulunamadı.',
        'Bild konnte nicht gelesen werden: {datei}':
            'Resim okunamadı: {datei}',
        'Drucker konnte nicht gestartet werden.':
            'Yazıcı başlatılamadı.',
        'Lizenziert für: {name}':
            'Lisans sahibi: {name}',
        'Testversion: noch 1 Tag':
            'Deneme sürümü: 1 gün kaldı',
        'Testversion: noch {n} Tage':
            'Deneme sürümü: {n} gün kaldı',
        'Testphase abgelaufen':
            'Deneme süresi doldu',
        'Lizenz':
            'Lisans',
        'Sie können {app} {n} Tage kostenlos und ohne Einschränkung testen. Danach ist zum Drucken ein Lizenzschlüssel nötig. Die Liste und die Vorschau funktionieren weiterhin.':
            '{app} programını {n} gün boyunca ücretsiz ve sınırsız deneyebilirsiniz. Ardından yazdırmak için lisans anahtarı gerekir. Liste ve önizleme çalışmaya devam eder.',
        'Lizenz kaufen:':
            'Lisans satın al:',
        'Fragen:':
            'Sorular:',
        'Lizenzschlüssel hier einfügen:':
            'Lisans anahtarınızı buraya yapıştırın:',
        'Aktivieren':
            'Etkinleştir',
        'Schließen':
            'Kapat',
        'Vielen Dank! {app} ist jetzt lizenziert für:':
            'Teşekkürler! {app} artık şu kişiye lisanslı:',
        'E-Mail-Konto einrichten':
            'E-posta hesabını ayarla',
        'name@beispiel.de':
            'ad@ornek.com',
        'App-Passwort bzw. Passwort':
            'Uygulama şifresi veya şifre',
        '(gespeichert)':
            '(kaydedildi)',
        'Ordner, der durchsucht wird. Standard: INBOX (Posteingang)':
            'Aranacak klasör. Varsayılan: INBOX (gelen kutusu)',
        'credentials.json auswählen …':
            'credentials.json seç …',
        'Anbieter:':
            'Sağlayıcı:',
        'E-Mail-Adresse:':
            'E-posta adresi:',
        'Passwort:':
            'Şifre:',
        'IMAP-Server:':
            'IMAP sunucusu:',
        'Port (SSL):':
            'Port (SSL):',
        'Ordner:':
            'Klasör:',
        'Das Programm liest nur. Es löscht, verschiebt oder markiert keine E-Mails. Das Passwort wird verschlüsselt nur auf diesem PC gespeichert.':
            'Program yalnızca okur. E-postaları silmez, taşımaz veya işaretlemez. Şifre yalnızca bu bilgisayarda şifrelenmiş olarak saklanır.',
        'Verbindung prüfen und speichern':
            'Bağlantıyı test et ve kaydet',
        'Abbrechen':
            'İptal',
        'Für Fortgeschrittene: Sie brauchen ein eigenes Google-Cloud-Projekt mit aktivierter Gmail-API und einer OAuth-Client-Datei (Desktop-App). Mit IMAP und App-Passwort (Eintrag „Gmail / Google Workspace“) geht es einfacher.':
            "İleri düzey kullanıcılar için: Gmail API'si etkin kendi Google Cloud projeniz ve bir OAuth istemci dosyanız (masaüstü uygulaması) olmalı. IMAP ve uygulama şifresiyle (“Gmail / Google Workspace”) daha kolaydır.",
        'credentials.json ist vorhanden.':
            'credentials.json mevcut.',
        'JSON-Dateien (*.json)':
            'JSON dosyaları (*.json)',
        'Das ist keine OAuth-Client-Datei vom Typ „Desktop-App“.':
            'Bu, “Masaüstü uygulaması” türünde bir OAuth istemci dosyası değil.',
        'Bitte zuerst die credentials.json auswählen.':
            'Önce credentials.json dosyasını seçin.',
        'Bitte E-Mail-Adresse, Passwort und Server ausfüllen.':
            'E-posta adresi, şifre ve sunucuyu doldurun.',
        'Nicht angemeldet':
            'Giriş yapılmadı',
        'Anmelden':
            'Giriş yap',
        'Abmelden':
            'Çıkış yap',
        'E-Mail-Konto einrichten …':
            'E-posta hesabını ayarla …',
        'Lizenz …':
            'Lisans …',
        'Konto:':
            'Hesap:',
        'Suche':
            'Arama',
        ' Tage':
            ' gün',
        'Zeitraum: letzte':
            'Dönem: son',
        'Gedruckte ausblenden':
            'Yazdırılanları gizle',
        'Eingebettete Bilder/Logos ausblenden':
            'Gömülü resimleri/logoları gizle',
        'Kopffeld mitdrucken':
            'Başlığı da yazdır',
        'Bei E-Mails ohne Anhang, deren Bilder im Text stehen: die ganze E-Mail mit Absender, Empfänger, Datum, Betreff und Inhalt als ein Dokument drucken (z. B. als Nachweis). Aus: nur die Bilder einzeln drucken.':
            'Eki olmayan ve metninde resim bulunan e-postalarda: gönderen, alıcı, tarih, konu ve içerikle tüm e-postayı tek belge olarak yazdır. Kapalı: yalnızca resimleri yazdır.',
        'Filtern nach Absender, Betreff, Datei …':
            'Gönderen, konu, dosyaya göre filtrele …',
        'E-Mails jetzt abrufen':
            'E-postaları şimdi al',
        'Automatisch abrufen alle':
            'Otomatik olarak her',
        'Sek.':
            'sn',
        'Öffnen / Vorschau':
            'Aç / önizleme',
        'Drucken':
            'Yazdır',
        'Speichern unter …':
            'Farklı kaydet …',
        'Als gedruckt markieren':
            'Yazdırıldı olarak işaretle',
        'Als nicht gedruckt markieren':
            'Yazdırılmadı olarak işaretle',
        'Aus Liste entfernen':
            'Listeden kaldır',
        'Alle auswählen':
            'Tümünü seç',
        'Markierte löschen':
            'İşaretlileri sil',
        'Entfernt die angehakten Einträge aus der Liste (im Postfach wird nichts gelöscht)':
            'İşaretli kayıtları listeden kaldırır (posta kutusunda hiçbir şey silinmez)',
        'Schwarzweiß':
            'Siyah beyaz',
        'Farbe':
            'Renkli',
        'Druckdialog anzeigen':
            'Yazdırma penceresini göster',
        'Angehakte drucken':
            'İşaretlileri yazdır',
        'Drucker:':
            'Yazıcı:',
        'Kopien:':
            'Kopya:',
        'Druck:':
            'Mod:',
        'Lizenz eingeben / kaufen …':
            'Lisans gir / satın al …',
        'Die Testphase ist abgelaufen.':
            'Deneme süresi doldu.',
        'Zum Drucken und Speichern bitte einen Lizenzschlüssel eingeben.':
            'Yazdırmak ve kaydetmek için lisans anahtarı girin.',
        'Fehler:':
            'Hata:',
        '(kein Drucker gefunden)':
            '(yazıcı bulunamadı)',
        'Anmeldung wird wiederhergestellt …':
            'Oturum geri yükleniyor …',
        'Bitte anmelden.':
            'Lütfen giriş yapın.',
        'Verbinde mit {server} …':
            '{server} sunucusuna bağlanılıyor …',
        'Anmeldung fehlgeschlagen:':
            'Giriş başarısız:',
        'Willkommen! Bitte zuerst Ihr E-Mail-Konto einrichten.':
            'Hoş geldiniz! Önce e-posta hesabınızı ayarlayın.',
        'Es fehlt noch die Datei credentials.json.':
            'credentials.json dosyası eksik.',
        'Bitte unter „E-Mail-Konto einrichten …“ auswählen.':
            '“E-posta hesabını ayarla …” altından seçin.',
        'Browser wird geöffnet – bitte bei Google anmelden …':
            'Tarayıcı açılıyor – Google ile giriş yapın …',
        'angemeldet':
            'giriş yapıldı',
        'Angemeldet als {konto}':
            'Giriş yapan: {konto}',
        'Wirklich abmelden?':
            'Gerçekten çıkış yapılsın mı?',
        'Abgemeldet. Das gespeicherte Passwort wurde gelöscht.':
            'Çıkış yapıldı. Kaydedilen şifre silindi.',
        'Suche nach E-Mails mit Anhängen …':
            'Ekli e-postalar aranıyor …',
        '{n} neue E-Mails werden gelesen …':
            '{n} yeni e-posta okunuyor …',
        'E-Mails lesen …':
            'E-postalar okunuyor …',
        'Aktualisiert um {zeit} – {n} Anhänge in der Liste.':
            '{zeit} itibarıyla güncellendi – listede {n} ek var.',
        'Abrufen …':
            'Alınıyor …',
        'Automatischer Abruf fehlgeschlagen:':
            'Otomatik alma başarısız:',
        'Ganze E-Mail mit Kopffeld ({n} Bilder)':
            'Başlıklı tüm e-posta ({n} resim)',
        'Diese E-Mail hat {n} Anhang/Anhänge (PDF/JPEG/PNG)':
            'Bu e-postada {n} ek var (PDF/JPEG/PNG)',
        'Bild im Text':
            'metindeki resim',
        'Bild aus dem E-Mail-Text, als Anhang übernommen':
            'E-posta metnindeki resim, ek olarak alındı',
        '{n} Anhänge, davon {neu} noch nicht gedruckt':
            '{n} ek, {neu} tanesi henüz yazdırılmadı',
        'Bitte zuerst anmelden.':
            'Önce giriş yapın.',
        'Lade E-Mail':
            'E-posta yükleniyor',
        'Lade Anhang':
            'Ek yükleniyor',
        'Zielordner wählen':
            'Hedef klasörü seçin',
        '{n} Datei(en) gespeichert in {ordner}':
            '{n} dosya {ordner} konumuna kaydedildi',
        'Bitte zuerst Anhänge anhaken (oder Zeilen markieren).':
            'Önce ekleri işaretleyin (veya satırları seçin).',
        '{n} Anhang/Anhänge drucken':
            '{n} eki yazdır',
        'Drucken abgebrochen.':
            'Yazdırma iptal edildi.',
        'Drucke {datei} …':
            '{datei} yazdırılıyor …',
        '{n} Anhang/Anhänge an „{drucker}“ gesendet.':
            '{n} ek “{drucker}” yazıcısına gönderildi.',
        'Einige Dateien konnten nicht gedruckt werden:':
            'Bazı dosyalar yazdırılamadı:',
        'Bitte zuerst Einträge anhaken oder markieren.':
            'Önce kayıtları işaretleyin veya seçin.',
        '{n} Eintrag/Einträge aus der Liste löschen?':
            '{n} kayıt listeden kaldırılsın mı?',
        'Die E-Mails im Postfach bleiben unverändert.':
            'Posta kutusundaki e-postalar değişmez.',
        '{n} Eintrag/Einträge gelöscht.':
            '{n} kayıt kaldırıldı.',
        'Datum':
            'Tarih',
        'Absender':
            'Gönderen',
        'Betreff':
            'Konu',
        'Datei':
            'Dosya',
        'Anhänge':
            'Ekler',
        'Typ':
            'Tür',
        'Größe':
            'Boyut',
        'Gedruckt':
            'Yazdırıldı',
        'Bei Gmail brauchen Sie ein App-Passwort (nicht Ihr normales Passwort): Google-Konto → Sicherheit → 2-Schritt-Bestätigung einschalten → App-Passwörter. Das 16-stellige Passwort hier eintragen.':
            'Gmail için uygulama şifresi gerekir (normal şifreniz değil): Google Hesabı → Güvenlik → 2 Adımlı Doğrulamayı açın → Uygulama şifreleri. 16 karakterli şifreyi buraya girin.',
        'Bei GMX zuerst im Webmail unter Einstellungen → POP3/IMAP Abruf den IMAP-Zugriff erlauben. Mit 2-Faktor-Schutz: ein Anwendungspasswort verwenden.':
            "GMX'te önce web postasında IMAP erişimine izin verin (Ayarlar → POP3/IMAP). İki adımlı doğrulamada uygulama şifresi kullanın.",
        'Bei WEB.DE zuerst im Webmail unter Einstellungen → POP3/IMAP Abruf den IMAP-Zugriff erlauben. Mit 2-Faktor-Schutz: ein Anwendungspasswort verwenden.':
            "WEB.DE'de önce web postasında IMAP erişimine izin verin (Ayarlar → POP3/IMAP). İki adımlı doğrulamada uygulama şifresi kullanın.",
        'Bei T-Online im E-Mail-Center ein eigenes „Passwort für E-Mail-Programme“ anlegen und hier eintragen.':
            "T-Online'da E-Mail-Center'da ayrı bir “e-posta programları için şifre” oluşturup buraya girin.",
        'Ihr normales Passwort des E-Mail-Postfachs.':
            'Posta kutunuzun normal şifresi.',
        'Bei Yahoo in den Kontoeinstellungen ein App-Passwort erzeugen und hier eintragen.':
            "Yahoo'da hesap ayarlarından bir uygulama şifresi oluşturup buraya girin.",
        'Bei iCloud unter appleid.apple.com ein app-spezifisches Passwort erzeugen.':
            'iCloud için appleid.apple.com adresinde uygulamaya özel şifre oluşturun.',
        'Server und Port finden Sie in der Hilfe Ihres E-Mail-Anbieters (Stichwort „IMAP-Server“). Hinweis: Outlook.com/Hotmail erlaubt keine Anmeldung per Passwort mehr.':
            'Sunucu ve portu e-posta sağlayıcınızın yardım sayfasında bulabilirsiniz (“IMAP sunucusu”). Not: Outlook.com/Hotmail artık şifreyle girişe izin vermiyor.',
        'Anderer Anbieter (IMAP)':
            'Diğer sağlayıcı (IMAP)',
        'Gmail über Google-API (eigene credentials.json, für Fortgeschrittene)':
            'Google API ile Gmail (kendi credentials.json, ileri düzey)',
        '&Datei':
            '&Dosya',
        'Beenden':
            'Çıkış',
        '&Einstellungen':
            '&Ayarlar',
        'Einstellungen …':
            'Ayarlar …',
        '&Lizenz':
            '&Lisans',
        'Lizenz anzeigen / eingeben …':
            'Lisansı göster / gir …',
        'Lizenz kaufen …':
            'Lisans satın al …',
        'Bedienungsanleitung':
            'Kullanım kılavuzu',
        'Support kontaktieren …':
            'Destekle iletişime geç …',
        'Datenordner öffnen':
            'Veri klasörünü aç',
        'Über {app}':
            '{app} hakkında',
        'Version {v}':
            'Sürüm {v}',
        'Support:':
            'Destek:',
        'Einstellungen':
            'Ayarlar',
        'Sprache:':
            'Dil:',
        'Design:':
            'Tema:',
        'Hell':
            'Açık',
        'Dunkel':
            'Koyu',
        'Wie Windows':
            'Windows gibi',
        'Mit Windows starten':
            'Windows ile başlat',
        'Beim Windows-Start nur im Infobereich (neben der Uhr) starten':
            'Windows açılırken yalnızca bildirim alanında (saatin yanında) başlat',
        'Beim Schließen im Infobereich weiterlaufen':
            'Kapatınca bildirim alanında çalışmaya devam et',
        'Hinweis anzeigen, wenn neue Anhänge eingehen':
            'Yeni ek geldiğinde bildirim göster',
        'Schriftgröße:':
            'Yazı boyutu:',
        'Normal':
            'Normal',
        'Groß':
            'Büyük',
        'Sehr groß':
            'Çok büyük',
        'Allgemein':
            'Genel',
        'Darstellung':
            'Görünüm',
        'Speichern':
            'Kaydet',
        'Die Sprache wird nach einem Neustart des Programms übernommen. Jetzt neu starten?':
            'Dil, program yeniden başlatıldıktan sonra uygulanır. Şimdi yeniden başlatılsın mı?',
        'Autostart konnte nicht geändert werden:':
            'Otomatik başlatma değiştirilemedi:',
        'Öffnen':
            'Aç',
        '{n} neue Anhänge':
            '{n} yeni ek',
        '{app} läuft im Infobereich weiter. Beenden über Rechtsklick auf das Symbol.':
            '{app} bildirim alanında çalışmaya devam ediyor. Simgeye sağ tıklayarak çıkın.',
        'Neu: {n} Anhänge seit dem letzten Abruf':
            'Yeni: son kontrolden beri {n} ek',
    },
}

MANUAL = {
    'de': [
        ('1. Erster Start: E-Mail-Konto einrichten', [
            'Beim ersten Start öffnet sich „E-Mail-Konto einrichten“ (später: Menü Datei).',
            'Anbieter wählen, E-Mail-Adresse und Passwort eintragen, auf „Verbindung prüfen und speichern“ klicken.',
            'Gmail: Sie brauchen ein App-Passwort. Google-Konto → Sicherheit → 2-Schritt-Bestätigung einschalten → App-Passwörter → 16-stelliges Passwort kopieren.',
            'GMX und WEB.DE: vorher im Webmail unter Einstellungen → POP3/IMAP den IMAP-Zugriff erlauben.',
        ]),
        ('2. Anhänge abrufen', [
            'Das Programm sucht E-Mails mit PDF-, JPEG- und PNG-Anhängen und zeigt sie in der Liste.',
            '„Automatisch abrufen alle … Sek.“ hält die Liste aktuell. „E-Mails jetzt abrufen“ sucht sofort.',
            'Oben stellen Sie Zeitraum und Dateitypen ein. Das Suchfeld filtert nach Absender, Betreff oder Dateiname.',
        ]),
        ('3. Drucken', [
            'Anhänge anhaken (oder „Alle auswählen“), Drucker, Kopien und Schwarzweiß/Farbe wählen, dann „Angehakte drucken“.',
            'Gedruckte Einträge werden grau und bekommen in der Spalte „Gedruckt“ Datum und Uhrzeit.',
            '„Druckdialog anzeigen“ öffnet vor dem Druck das Windows-Druckfenster, z. B. für Papierfach oder Duplex.',
        ]),
        ('4. Weitere Funktionen', [
            'Doppelklick öffnet die Datei in der Vorschau.',
            'Rechtsklick: Speichern unter, als gedruckt markieren, aus Liste entfernen.',
            'Entf-Taste oder „Markierte löschen“ entfernt Einträge nur aus der Liste, nicht aus dem Postfach.',
            '„Kopffeld mitdrucken“: E-Mails, deren Bilder im Text stehen, werden als ganzes Dokument mit Absender, Datum und Betreff gedruckt.',
        ]),
        ('5. Einstellungen', [
            'Menü Einstellungen: Sprache, helles oder dunkles Design, Schriftgröße.',
            '„Mit Windows starten“ startet das Programm automatisch, auf Wunsch unsichtbar im Infobereich neben der Uhr.',
            'Mit „Hinweis bei neuen Anhängen“ meldet sich das Programm, sobald neue Anhänge eingehen.',
        ]),
        ('6. Lizenz', [
            'Sie können das Programm 3 Tage kostenlos testen.',
            'Danach Menü Lizenz → Lizenzschlüssel einfügen → Aktivieren. Ihr Name steht dann oben rechts.',
        ]),
        ('7. Datenschutz', [
            'Das Programm liest Ihr Postfach nur. Es löscht, verschiebt oder markiert nichts.',
            'Das Passwort wird verschlüsselt nur auf Ihrem PC gespeichert. Es werden keine Daten an den Hersteller gesendet.',
        ]),
        ('8. Probleme lösen', [
            '„Anmeldung abgelehnt“: App-Passwort verwenden bzw. IMAP beim Anbieter freischalten.',
            'Kein Drucker in der Liste: Drucker zuerst in Windows einrichten und Programm neu starten.',
            'Weitere Hilfe: Menü ? → Support kontaktieren.',
        ]),
    ],
    'en': [
        ('1. First start: set up your email account', [
            'On first start, “Set up email account” opens (later: File menu).',
            'Choose your provider, enter email address and password, click “Test connection and save”.',
            'Gmail: you need an app password. Google Account → Security → turn on 2-Step Verification → App passwords → copy the 16-character password.',
            'GMX and WEB.DE: first allow IMAP access in webmail under Settings → POP3/IMAP.',
        ]),
        ('2. Fetching attachments', [
            'The program finds emails with PDF, JPEG and PNG attachments and lists them.',
            '“Check automatically every … sec.” keeps the list up to date. “Check emails now” searches immediately.',
            'At the top you set the period and file types. The search field filters by sender, subject or file name.',
        ]),
        ('3. Printing', [
            'Check attachments (or “Select all”), choose printer, copies and black & white/color, then click “Print checked”.',
            'Printed entries turn gray and show date and time in the “Printed” column.',
            '“Show print dialog” opens the Windows print window first, e.g. for paper tray or duplex.',
        ]),
        ('4. More features', [
            'Double-click opens the file in a preview.',
            'Right-click: save as, mark as printed, remove from list.',
            'The Delete key or “Delete checked” only removes entries from the list, not from your mailbox.',
            '“Print email header”: emails whose images are in the text are printed as one document with sender, date and subject.',
        ]),
        ('5. Settings', [
            'Settings menu: language, light or dark theme, font size.',
            '“Start with Windows” starts the program automatically, optionally hidden in the notification area next to the clock.',
            'With “Show a notification” the program tells you when new attachments arrive.',
        ]),
        ('6. License', [
            'You can try the program free for 3 days.',
            'After that: License menu → paste license key → Activate. Your name then appears at the top right.',
        ]),
        ('7. Privacy', [
            'The program only reads your mailbox. It never deletes, moves or flags anything.',
            'The password is stored encrypted on your PC only. No data is sent to the vendor.',
        ]),
        ('8. Troubleshooting', [
            '“Login rejected”: use an app password or enable IMAP with your provider.',
            'No printer listed: set up the printer in Windows first and restart the program.',
            'More help: ? menu → Contact support.',
        ]),
    ],
    'fr': [
        ('1. Premier démarrage : configurer le compte e-mail', [
            "Au premier démarrage, « Configurer le compte e-mail » s'ouvre (ensuite : menu Fichier).",
            "Choisissez le fournisseur, saisissez l'adresse et le mot de passe, puis cliquez sur « Tester la connexion et enregistrer ».",
            "Gmail : il faut un mot de passe d'application. Compte Google → Sécurité → activer la validation en deux étapes → Mots de passe des applications.",
            "GMX et WEB.DE : autorisez d'abord l'accès IMAP dans le webmail (Paramètres → POP3/IMAP).",
        ]),
        ('2. Relever les pièces jointes', [
            'Le programme trouve les e-mails avec pièces jointes PDF, JPEG et PNG et les affiche dans la liste.',
            '« Relever automatiquement » garde la liste à jour. « Relever les e-mails » cherche immédiatement.',
            'En haut, réglez la période et les types de fichiers. Le champ de recherche filtre par expéditeur, objet ou nom de fichier.',
        ]),
        ('3. Imprimer', [
            'Cochez les pièces jointes (ou « Tout sélectionner »), choisissez imprimante, copies et noir et blanc/couleur, puis « Imprimer la sélection ».',
            "Les entrées imprimées deviennent grises et la colonne « Imprimé » indique la date et l'heure.",
            "« Afficher la boîte d'impression » ouvre d'abord la fenêtre d'impression de Windows.",
        ]),
        ('4. Autres fonctions', [
            "Un double-clic ouvre l'aperçu du fichier.",
            'Clic droit : enregistrer sous, marquer comme imprimé, retirer de la liste.',
            'La touche Suppr ou « Supprimer la sélection » retire les entrées de la liste seulement, pas de la boîte mail.',
            "« Imprimer l'en-tête » : les e-mails avec images dans le texte sont imprimés en un document avec expéditeur, date et objet.",
        ]),
        ('5. Paramètres', [
            'Menu Paramètres : langue, thème clair ou sombre, taille de police.',
            '« Démarrer avec Windows » lance le programme automatiquement, au besoin caché dans la zone de notification.',
            'Avec la notification activée, le programme vous signale les nouvelles pièces jointes.',
        ]),
        ('6. Licence', [
            'Vous pouvez essayer le programme gratuitement pendant 3 jours.',
            "Ensuite : menu Licence → coller la clé → Activer. Votre nom s'affiche alors en haut à droite.",
        ]),
        ('7. Confidentialité', [
            'Le programme lit uniquement votre boîte mail. Il ne supprime, ne déplace et ne marque rien.',
            "Le mot de passe est chiffré et stocké uniquement sur votre PC. Aucune donnée n'est envoyée à l'éditeur.",
        ]),
        ('8. Dépannage', [
            "« Connexion refusée » : utilisez un mot de passe d'application ou activez IMAP chez votre fournisseur.",
            "Aucune imprimante : installez d'abord l'imprimante dans Windows et redémarrez le programme.",
            "Plus d'aide : menu ? → Contacter le support.",
        ]),
    ],
    'es': [
        ('1. Primer inicio: configurar la cuenta de correo', [
            'Al primer inicio se abre «Configurar cuenta de correo» (después: menú Archivo).',
            'Elija el proveedor, introduzca correo y contraseña y pulse «Probar conexión y guardar».',
            'Gmail: necesita una contraseña de aplicación. Cuenta de Google → Seguridad → activar verificación en dos pasos → Contraseñas de aplicaciones.',
            'GMX y WEB.DE: primero permita el acceso IMAP en el webmail (Ajustes → POP3/IMAP).',
        ]),
        ('2. Obtener adjuntos', [
            'El programa busca correos con adjuntos PDF, JPEG y PNG y los muestra en la lista.',
            '«Comprobar automáticamente» mantiene la lista al día. «Comprobar correo ahora» busca al instante.',
            'Arriba se ajustan el periodo y los tipos de archivo. El campo de búsqueda filtra por remitente, asunto o nombre de archivo.',
        ]),
        ('3. Imprimir', [
            'Marque los adjuntos (o «Seleccionar todo»), elija impresora, copias y blanco y negro/color, y pulse «Imprimir marcados».',
            'Las entradas impresas se ven en gris y la columna «Impreso» muestra fecha y hora.',
            '«Mostrar diálogo de impresión» abre antes la ventana de impresión de Windows.',
        ]),
        ('4. Más funciones', [
            'Doble clic abre la vista previa del archivo.',
            'Clic derecho: guardar como, marcar como impreso, quitar de la lista.',
            'La tecla Supr o «Eliminar marcados» solo quita entradas de la lista, no del buzón.',
            '«Imprimir encabezado»: los correos con imágenes en el texto se imprimen como un documento con remitente, fecha y asunto.',
        ]),
        ('5. Ajustes', [
            'Menú Ajustes: idioma, tema claro u oscuro, tamaño de letra.',
            '«Iniciar con Windows» abre el programa automáticamente, si quiere oculto en el área de notificación.',
            'Con el aviso activado, el programa le informa de los adjuntos nuevos.',
        ]),
        ('6. Licencia', [
            'Puede probar el programa gratis durante 3 días.',
            'Después: menú Licencia → pegar la clave → Activar. Su nombre aparecerá arriba a la derecha.',
        ]),
        ('7. Privacidad', [
            'El programa solo lee su buzón. No borra, mueve ni marca nada.',
            'La contraseña se guarda cifrada solo en su PC. No se envía ningún dato al fabricante.',
        ]),
        ('8. Solución de problemas', [
            '«Inicio de sesión rechazado»: use una contraseña de aplicación o active IMAP en su proveedor.',
            'No aparece ninguna impresora: configúrela primero en Windows y reinicie el programa.',
            'Más ayuda: menú ? → Contactar con soporte.',
        ]),
    ],
    'it': [
        ("1. Primo avvio: configurare l'account e-mail", [
            'Al primo avvio si apre «Configura account e-mail» (in seguito: menu File).',
            'Scegli il provider, inserisci indirizzo e password e fai clic su «Verifica connessione e salva».',
            'Gmail: serve una password per le app. Account Google → Sicurezza → attiva la verifica in due passaggi → Password per le app.',
            "GMX e WEB.DE: consenti prima l'accesso IMAP nella webmail (Impostazioni → POP3/IMAP).",
        ]),
        ('2. Recuperare gli allegati', [
            "Il programma trova le e-mail con allegati PDF, JPEG e PNG e le mostra nell'elenco.",
            "«Controlla automaticamente» mantiene l'elenco aggiornato. «Controlla e-mail ora» cerca subito.",
            'In alto imposti periodo e tipi di file. Il campo di ricerca filtra per mittente, oggetto o nome file.',
        ]),
        ('3. Stampare', [
            'Seleziona gli allegati (o «Seleziona tutto»), scegli stampante, copie e bianco e nero/colore, poi «Stampa selezionati».',
            'Le voci stampate diventano grigie e la colonna «Stampato» mostra data e ora.',
            '«Mostra finestra di stampa» apre prima la finestra di stampa di Windows.',
        ]),
        ('4. Altre funzioni', [
            "Il doppio clic apre l'anteprima del file.",
            "Clic destro: salva con nome, segna come stampato, rimuovi dall'elenco.",
            "Il tasto Canc o «Elimina selezionati» rimuove le voci solo dall'elenco, non dalla casella.",
            '«Stampa intestazione»: le e-mail con immagini nel testo vengono stampate come un unico documento con mittente, data e oggetto.',
        ]),
        ('5. Impostazioni', [
            'Menu Impostazioni: lingua, tema chiaro o scuro, dimensione del carattere.',
            "«Avvia con Windows» avvia il programma automaticamente, anche nascosto nell'area di notifica.",
            "Con l'avviso attivo, il programma segnala i nuovi allegati.",
        ]),
        ('6. Licenza', [
            'Puoi provare il programma gratis per 3 giorni.',
            'Poi: menu Licenza → incolla la chiave → Attiva. Il tuo nome apparirà in alto a destra.',
        ]),
        ('7. Privacy', [
            'Il programma legge soltanto la tua casella. Non elimina, sposta o contrassegna nulla.',
            'La password è salvata cifrata solo sul tuo PC. Nessun dato viene inviato al produttore.',
        ]),
        ('8. Risoluzione problemi', [
            '«Accesso rifiutato»: usa una password per le app o attiva IMAP presso il provider.',
            'Nessuna stampante: configurala prima in Windows e riavvia il programma.',
            'Altro aiuto: menu ? → Contatta il supporto.',
        ]),
    ],
    'pt': [
        ('1. Primeiro arranque: configurar a conta de e-mail', [
            'No primeiro arranque abre-se «Configurar conta de e-mail» (depois: menu Ficheiro).',
            'Escolha o fornecedor, introduza endereço e palavra-passe e clique em «Testar ligação e guardar».',
            'Gmail: precisa de uma palavra-passe de aplicação. Conta Google → Segurança → ativar verificação em dois passos → Palavras-passe de aplicações.',
            'GMX e WEB.DE: permita primeiro o acesso IMAP no webmail (Definições → POP3/IMAP).',
        ]),
        ('2. Obter anexos', [
            'O programa encontra e-mails com anexos PDF, JPEG e PNG e mostra-os na lista.',
            '«Verificar automaticamente» mantém a lista atualizada. «Verificar e-mails agora» procura de imediato.',
            'No topo define o período e os tipos de ficheiro. O campo de pesquisa filtra por remetente, assunto ou nome do ficheiro.',
        ]),
        ('3. Imprimir', [
            'Assinale os anexos (ou «Selecionar tudo»), escolha impressora, cópias e preto e branco/cores e clique em «Imprimir assinalados».',
            'As entradas impressas ficam a cinzento e a coluna «Impresso» mostra data e hora.',
            '«Mostrar caixa de impressão» abre antes a janela de impressão do Windows.',
        ]),
        ('4. Mais funções', [
            'Duplo clique abre a pré-visualização do ficheiro.',
            'Clique direito: guardar como, marcar como impresso, remover da lista.',
            'A tecla Delete ou «Eliminar assinalados» remove entradas só da lista, não da caixa de correio.',
            '«Imprimir cabeçalho»: e-mails com imagens no texto são impressos num documento com remetente, data e assunto.',
        ]),
        ('5. Definições', [
            'Menu Definições: idioma, tema claro ou escuro, tamanho da letra.',
            '«Iniciar com o Windows» abre o programa automaticamente, se quiser oculto na área de notificação.',
            'Com o aviso ativo, o programa informa quando chegam novos anexos.',
        ]),
        ('6. Licença', [
            'Pode experimentar o programa gratuitamente durante 3 dias.',
            'Depois: menu Licença → colar a chave → Ativar. O seu nome aparece no canto superior direito.',
        ]),
        ('7. Privacidade', [
            'O programa apenas lê a sua caixa de correio. Não apaga, move nem marca nada.',
            'A palavra-passe é guardada encriptada apenas no seu PC. Nenhum dado é enviado ao fabricante.',
        ]),
        ('8. Resolução de problemas', [
            '«Acesso recusado»: use uma palavra-passe de aplicação ou ative o IMAP no seu fornecedor.',
            'Nenhuma impressora: configure-a primeiro no Windows e reinicie o programa.',
            'Mais ajuda: menu ? → Contactar suporte.',
        ]),
    ],
    'nl': [
        ('1. Eerste start: e-mailaccount instellen', [
            'Bij de eerste start opent ‘E-mailaccount instellen’ (later: menu Bestand).',
            'Kies de provider, voer e-mailadres en wachtwoord in en klik op ‘Verbinding testen en opslaan’.',
            'Gmail: u hebt een app-wachtwoord nodig. Google-account → Beveiliging → verificatie in twee stappen inschakelen → App-wachtwoorden.',
            'GMX en WEB.DE: sta eerst IMAP-toegang toe in de webmail (Instellingen → POP3/IMAP).',
        ]),
        ('2. Bijlagen ophalen', [
            'Het programma zoekt e-mails met PDF-, JPEG- en PNG-bijlagen en toont ze in de lijst.',
            '‘Automatisch ophalen’ houdt de lijst actueel. ‘Nu e-mails ophalen’ zoekt meteen.',
            'Bovenaan stelt u periode en bestandstypen in. Het zoekveld filtert op afzender, onderwerp of bestandsnaam.',
        ]),
        ('3. Afdrukken', [
            'Vink bijlagen aan (of ‘Alles selecteren’), kies printer, kopieën en zwart-wit/kleur en klik op ‘Aangevinkte afdrukken’.',
            'Afgedrukte items worden grijs en de kolom ‘Afgedrukt’ toont datum en tijd.',
            '‘Afdrukvenster tonen’ opent eerst het afdrukvenster van Windows.',
        ]),
        ('4. Meer functies', [
            'Dubbelklik opent het bestand als voorbeeld.',
            'Rechtsklik: opslaan als, markeren als afgedrukt, uit lijst verwijderen.',
            'De Delete-toets of ‘Aangevinkte verwijderen’ verwijdert items alleen uit de lijst, niet uit de mailbox.',
            '‘Kopregels mee afdrukken’: e-mails met afbeeldingen in de tekst worden als één document met afzender, datum en onderwerp afgedrukt.',
        ]),
        ('5. Instellingen', [
            'Menu Instellingen: taal, licht of donker thema, lettergrootte.',
            '‘Starten met Windows’ start het programma automatisch, desgewenst verborgen in het systeemvak.',
            'Met de melding ingeschakeld laat het programma weten wanneer er nieuwe bijlagen zijn.',
        ]),
        ('6. Licentie', [
            'U kunt het programma 3 dagen gratis uitproberen.',
            'Daarna: menu Licentie → sleutel plakken → Activeren. Uw naam staat dan rechtsboven.',
        ]),
        ('7. Privacy', [
            'Het programma leest uw mailbox alleen. Het verwijdert, verplaatst of markeert niets.',
            'Het wachtwoord wordt versleuteld alleen op uw pc opgeslagen. Er worden geen gegevens naar de maker verzonden.',
        ]),
        ('8. Problemen oplossen', [
            '‘Aanmelding geweigerd’: gebruik een app-wachtwoord of schakel IMAP in bij uw provider.',
            'Geen printer zichtbaar: stel de printer eerst in Windows in en herstart het programma.',
            'Meer hulp: menu ? → Contact met support.',
        ]),
    ],
    'pl': [
        ('1. Pierwsze uruchomienie: konfiguracja konta e-mail', [
            'Przy pierwszym uruchomieniu otwiera się „Konfiguracja konta e-mail” (później: menu Plik).',
            'Wybierz dostawcę, wpisz adres i hasło, kliknij „Sprawdź połączenie i zapisz”.',
            'Gmail: potrzebne jest hasło aplikacji. Konto Google → Bezpieczeństwo → włącz weryfikację dwuetapową → Hasła aplikacji.',
            'GMX i WEB.DE: najpierw zezwól na IMAP w poczcie WWW (Ustawienia → POP3/IMAP).',
        ]),
        ('2. Pobieranie załączników', [
            'Program wyszukuje wiadomości z załącznikami PDF, JPEG i PNG i pokazuje je na liście.',
            '„Sprawdzaj automatycznie” utrzymuje listę aktualną. „Sprawdź pocztę teraz” szuka od razu.',
            'U góry ustawiasz okres i typy plików. Pole wyszukiwania filtruje wg nadawcy, tematu lub nazwy pliku.',
        ]),
        ('3. Drukowanie', [
            'Zaznacz załączniki (lub „Zaznacz wszystko”), wybierz drukarkę, liczbę kopii i tryb, a następnie „Drukuj zaznaczone”.',
            'Wydrukowane pozycje stają się szare, a kolumna „Wydrukowano” pokazuje datę i godzinę.',
            '„Pokaż okno drukowania” najpierw otwiera okno drukowania Windows.',
        ]),
        ('4. Inne funkcje', [
            'Dwuklik otwiera podgląd pliku.',
            'Prawy przycisk: zapisz jako, oznacz jako wydrukowane, usuń z listy.',
            'Klawisz Delete lub „Usuń zaznaczone” usuwa pozycje tylko z listy, nie ze skrzynki.',
            '„Drukuj nagłówek”: wiadomości z obrazami w treści są drukowane jako jeden dokument z nadawcą, datą i tematem.',
        ]),
        ('5. Ustawienia', [
            'Menu Ustawienia: język, jasny lub ciemny motyw, rozmiar czcionki.',
            '„Uruchamiaj z Windows” uruchamia program automatycznie, opcjonalnie ukryty w obszarze powiadomień.',
            'Przy włączonym powiadomieniu program informuje o nowych załącznikach.',
        ]),
        ('6. Licencja', [
            'Możesz testować program za darmo przez 3 dni.',
            'Potem: menu Licencja → wklej klucz → Aktywuj. Twoje imię i nazwisko pojawi się w prawym górnym rogu.',
        ]),
        ('7. Prywatność', [
            'Program tylko odczytuje skrzynkę. Niczego nie usuwa, nie przenosi ani nie oznacza.',
            'Hasło jest zapisane w postaci zaszyfrowanej tylko na Twoim komputerze. Żadne dane nie są wysyłane do producenta.',
        ]),
        ('8. Rozwiązywanie problemów', [
            '„Logowanie odrzucone”: użyj hasła aplikacji lub włącz IMAP u dostawcy.',
            'Brak drukarki: najpierw skonfiguruj ją w Windows i uruchom program ponownie.',
            'Więcej pomocy: menu ? → Kontakt z pomocą.',
        ]),
    ],
    'ru': [
        ('1. Первый запуск: настройка почтового ящика', [
            'При первом запуске открывается окно «Настройка почтового ящика» (позже: меню Файл).',
            'Выберите провайдера, введите адрес и пароль и нажмите «Проверить подключение и сохранить».',
            'Gmail: нужен пароль приложения. Аккаунт Google → Безопасность → включить двухэтапную аутентификацию → Пароли приложений.',
            'GMX и WEB.DE: сначала разрешите IMAP в веб-почте (Настройки → POP3/IMAP).',
        ]),
        ('2. Получение вложений', [
            'Программа находит письма с вложениями PDF, JPEG и PNG и показывает их в списке.',
            '«Проверять автоматически» поддерживает список в актуальном состоянии. «Проверить почту» ищет сразу.',
            'Вверху задаются период и типы файлов. Поле поиска фильтрует по отправителю, теме или имени файла.',
        ]),
        ('3. Печать', [
            'Отметьте вложения (или «Выбрать все»), выберите принтер, число копий и режим, затем нажмите «Печать отмеченных».',
            'Напечатанные записи становятся серыми, а в столбце «Напечатано» появляются дата и время.',
            '«Показывать окно печати» сначала открывает окно печати Windows.',
        ]),
        ('4. Другие функции', [
            'Двойной щелчок открывает предпросмотр файла.',
            'Правая кнопка: сохранить как, отметить как напечатанное, убрать из списка.',
            'Клавиша Delete или «Удалить отмеченные» убирает записи только из списка, не из почтового ящика.',
            '«Печатать заголовок»: письма с изображениями в тексте печатаются одним документом с отправителем, датой и темой.',
        ]),
        ('5. Настройки', [
            'Меню Настройки: язык, светлая или тёмная тема, размер шрифта.',
            '«Запускать вместе с Windows» запускает программу автоматически, при желании скрыто в области уведомлений.',
            'Если уведомления включены, программа сообщает о новых вложениях.',
        ]),
        ('6. Лицензия', [
            'Программу можно бесплатно опробовать в течение 3 дней.',
            'Затем: меню Лицензия → вставить ключ → Активировать. Ваше имя появится справа вверху.',
        ]),
        ('7. Конфиденциальность', [
            'Программа только читает почтовый ящик. Она ничего не удаляет, не перемещает и не помечает.',
            'Пароль хранится в зашифрованном виде только на вашем ПК. Никакие данные не передаются разработчику.',
        ]),
        ('8. Решение проблем', [
            '«Вход отклонён»: используйте пароль приложения или включите IMAP у провайдера.',
            'Нет принтера: сначала установите принтер в Windows и перезапустите программу.',
            'Дополнительная помощь: меню ? → Связаться с поддержкой.',
        ]),
    ],
    'tr': [
        ('1. İlk başlatma: e-posta hesabını ayarlama', [
            'İlk başlatmada “E-posta hesabını ayarla” penceresi açılır (sonra: Dosya menüsü).',
            'Sağlayıcıyı seçin, e-posta adresini ve şifreyi girin, “Bağlantıyı test et ve kaydet”e tıklayın.',
            'Gmail: uygulama şifresi gerekir. Google Hesabı → Güvenlik → 2 Adımlı Doğrulamayı açın → Uygulama şifreleri.',
            'GMX ve WEB.DE: önce web postasında IMAP erişimine izin verin (Ayarlar → POP3/IMAP).',
        ]),
        ('2. Ekleri alma', [
            'Program PDF, JPEG ve PNG ekli e-postaları bulur ve listede gösterir.',
            '“Otomatik olarak her … sn” listeyi güncel tutar. “E-postaları şimdi al” hemen arar.',
            'Üstte dönemi ve dosya türlerini ayarlarsınız. Arama alanı gönderen, konu veya dosya adına göre filtreler.',
        ]),
        ('3. Yazdırma', [
            'Ekleri işaretleyin (veya “Tümünü seç”), yazıcı, kopya ve siyah beyaz/renkli seçin, ardından “İşaretlileri yazdır”a tıklayın.',
            'Yazdırılan kayıtlar gri olur ve “Yazdırıldı” sütununda tarih ve saat görünür.',
            '“Yazdırma penceresini göster” önce Windows yazdırma penceresini açar.',
        ]),
        ('4. Diğer özellikler', [
            'Çift tıklama dosyanın önizlemesini açar.',
            'Sağ tık: farklı kaydet, yazdırıldı olarak işaretle, listeden kaldır.',
            'Delete tuşu veya “İşaretlileri sil” kayıtları yalnızca listeden kaldırır, posta kutusundan değil.',
            '“Başlığı da yazdır”: metninde resim olan e-postalar gönderen, tarih ve konuyla tek belge olarak yazdırılır.',
        ]),
        ('5. Ayarlar', [
            'Ayarlar menüsü: dil, açık veya koyu tema, yazı boyutu.',
            '“Windows ile başlat” programı otomatik başlatır, isterseniz bildirim alanında gizli olarak.',
            'Bildirim açıksa program yeni ekler geldiğinde haber verir.',
        ]),
        ('6. Lisans', [
            'Programı 3 gün ücretsiz deneyebilirsiniz.',
            'Sonra: Lisans menüsü → anahtarı yapıştırın → Etkinleştir. Adınız sağ üstte görünür.',
        ]),
        ('7. Gizlilik', [
            'Program posta kutunuzu yalnızca okur. Hiçbir şeyi silmez, taşımaz veya işaretlemez.',
            'Şifre yalnızca bilgisayarınızda şifrelenmiş olarak saklanır. Üreticiye hiçbir veri gönderilmez.',
        ]),
        ('8. Sorun giderme', [
            "“Giriş reddedildi”: uygulama şifresi kullanın veya sağlayıcınızda IMAP'i etkinleştirin.",
            "Yazıcı yok: önce yazıcıyı Windows'ta kurun ve programı yeniden başlatın.",
            'Daha fazla yardım: ? menüsü → Destekle iletişime geç.',
        ]),
    ],
}


TR['en'].update({
    'Mit 2-Faktor-Schutz brauchen Sie ein App-Passwort, das Sie in den Kontoeinstellungen Ihres Anbieters erzeugen. Sonst Ihr normales Passwort.':
        "With two-factor authentication you need an app password, which you create in your provider's account settings. Otherwise use your normal password.",
    'Falls nötig, im Webmail des Anbieters den IMAP-Zugriff einschalten. Mit 2-Faktor-Schutz ein App-Passwort verwenden.':
        "If necessary, turn on IMAP access in your provider's webmail. With two-factor authentication, use an app password.",
    'Proton Mail geht nur über die Proton Mail Bridge (ab Proton Mail Plus). Bridge starten und das dort angezeigte Passwort hier eintragen.':
        'Proton Mail only works via Proton Mail Bridge (Proton Mail Plus or higher). Start Bridge and enter the password shown there.',
    'Port:':
        'Port:',
    '993 = SSL/TLS, andere Ports = STARTTLS':
        '993 = SSL/TLS, other ports = STARTTLS',
    'A1 (Österreich)':
        'A1 (Austria)',
})

TR['fr'].update({
    'Mit 2-Faktor-Schutz brauchen Sie ein App-Passwort, das Sie in den Kontoeinstellungen Ihres Anbieters erzeugen. Sonst Ihr normales Passwort.':
        "Avec la double authentification, il faut un mot de passe d'application, à créer dans les paramètres du compte de votre fournisseur. Sinon, votre mot de passe habituel.",
    'Falls nötig, im Webmail des Anbieters den IMAP-Zugriff einschalten. Mit 2-Faktor-Schutz ein App-Passwort verwenden.':
        "Si nécessaire, activez l'accès IMAP dans le webmail de votre fournisseur. Avec la double authentification, utilisez un mot de passe d'application.",
    'Proton Mail geht nur über die Proton Mail Bridge (ab Proton Mail Plus). Bridge starten und das dort angezeigte Passwort hier eintragen.':
        'Proton Mail fonctionne uniquement via Proton Mail Bridge (à partir de Proton Mail Plus). Lancez Bridge et saisissez ici le mot de passe affiché.',
    'Port:':
        'Port :',
    '993 = SSL/TLS, andere Ports = STARTTLS':
        '993 = SSL/TLS, autres ports = STARTTLS',
    'A1 (Österreich)':
        'A1 (Autriche)',
})

TR['es'].update({
    'Mit 2-Faktor-Schutz brauchen Sie ein App-Passwort, das Sie in den Kontoeinstellungen Ihres Anbieters erzeugen. Sonst Ihr normales Passwort.':
        'Con verificación en dos pasos necesita una contraseña de aplicación, que se crea en los ajustes de la cuenta de su proveedor. Si no, su contraseña normal.',
    'Falls nötig, im Webmail des Anbieters den IMAP-Zugriff einschalten. Mit 2-Faktor-Schutz ein App-Passwort verwenden.':
        'Si hace falta, active el acceso IMAP en el webmail de su proveedor. Con verificación en dos pasos, use una contraseña de aplicación.',
    'Proton Mail geht nur über die Proton Mail Bridge (ab Proton Mail Plus). Bridge starten und das dort angezeigte Passwort hier eintragen.':
        'Proton Mail solo funciona con Proton Mail Bridge (desde Proton Mail Plus). Inicie Bridge e introduzca aquí la contraseña que muestra.',
    'Port:':
        'Puerto:',
    '993 = SSL/TLS, andere Ports = STARTTLS':
        '993 = SSL/TLS, otros puertos = STARTTLS',
    'A1 (Österreich)':
        'A1 (Austria)',
})

TR['it'].update({
    'Mit 2-Faktor-Schutz brauchen Sie ein App-Passwort, das Sie in den Kontoeinstellungen Ihres Anbieters erzeugen. Sonst Ihr normales Passwort.':
        "Con la verifica in due passaggi serve una password per le app, da creare nelle impostazioni dell'account del provider. Altrimenti la password normale.",
    'Falls nötig, im Webmail des Anbieters den IMAP-Zugriff einschalten. Mit 2-Faktor-Schutz ein App-Passwort verwenden.':
        "Se necessario, attiva l'accesso IMAP nella webmail del provider. Con la verifica in due passaggi usa una password per le app.",
    'Proton Mail geht nur über die Proton Mail Bridge (ab Proton Mail Plus). Bridge starten und das dort angezeigte Passwort hier eintragen.':
        'Proton Mail funziona solo tramite Proton Mail Bridge (da Proton Mail Plus). Avvia Bridge e inserisci qui la password mostrata.',
    'Port:':
        'Porta:',
    '993 = SSL/TLS, andere Ports = STARTTLS':
        '993 = SSL/TLS, altre porte = STARTTLS',
    'A1 (Österreich)':
        'A1 (Austria)',
})

TR['pt'].update({
    'Mit 2-Faktor-Schutz brauchen Sie ein App-Passwort, das Sie in den Kontoeinstellungen Ihres Anbieters erzeugen. Sonst Ihr normales Passwort.':
        'Com verificação em dois passos precisa de uma palavra-passe de aplicação, criada nas definições da conta do seu fornecedor. Caso contrário, a sua palavra-passe normal.',
    'Falls nötig, im Webmail des Anbieters den IMAP-Zugriff einschalten. Mit 2-Faktor-Schutz ein App-Passwort verwenden.':
        'Se necessário, ative o acesso IMAP no webmail do fornecedor. Com verificação em dois passos, use uma palavra-passe de aplicação.',
    'Proton Mail geht nur über die Proton Mail Bridge (ab Proton Mail Plus). Bridge starten und das dort angezeigte Passwort hier eintragen.':
        'O Proton Mail só funciona através do Proton Mail Bridge (a partir do Proton Mail Plus). Inicie o Bridge e introduza aqui a palavra-passe indicada.',
    'Port:':
        'Porta:',
    '993 = SSL/TLS, andere Ports = STARTTLS':
        '993 = SSL/TLS, outras portas = STARTTLS',
    'A1 (Österreich)':
        'A1 (Áustria)',
})

TR['nl'].update({
    'Mit 2-Faktor-Schutz brauchen Sie ein App-Passwort, das Sie in den Kontoeinstellungen Ihres Anbieters erzeugen. Sonst Ihr normales Passwort.':
        'Met tweestapsverificatie hebt u een app-wachtwoord nodig, dat u in de accountinstellingen van uw provider aanmaakt. Anders uw normale wachtwoord.',
    'Falls nötig, im Webmail des Anbieters den IMAP-Zugriff einschalten. Mit 2-Faktor-Schutz ein App-Passwort verwenden.':
        'Schakel zo nodig IMAP-toegang in via de webmail van uw provider. Met tweestapsverificatie: gebruik een app-wachtwoord.',
    'Proton Mail geht nur über die Proton Mail Bridge (ab Proton Mail Plus). Bridge starten und das dort angezeigte Passwort hier eintragen.':
        'Proton Mail werkt alleen via Proton Mail Bridge (vanaf Proton Mail Plus). Start Bridge en voer hier het daar getoonde wachtwoord in.',
    'Port:':
        'Poort:',
    '993 = SSL/TLS, andere Ports = STARTTLS':
        '993 = SSL/TLS, andere poorten = STARTTLS',
    'A1 (Österreich)':
        'A1 (Oostenrijk)',
})

TR['pl'].update({
    'Mit 2-Faktor-Schutz brauchen Sie ein App-Passwort, das Sie in den Kontoeinstellungen Ihres Anbieters erzeugen. Sonst Ihr normales Passwort.':
        'Przy weryfikacji dwuetapowej potrzebne jest hasło aplikacji, które tworzysz w ustawieniach konta u dostawcy. W przeciwnym razie zwykłe hasło.',
    'Falls nötig, im Webmail des Anbieters den IMAP-Zugriff einschalten. Mit 2-Faktor-Schutz ein App-Passwort verwenden.':
        'W razie potrzeby włącz dostęp IMAP w poczcie WWW dostawcy. Przy weryfikacji dwuetapowej użyj hasła aplikacji.',
    'Proton Mail geht nur über die Proton Mail Bridge (ab Proton Mail Plus). Bridge starten und das dort angezeigte Passwort hier eintragen.':
        'Proton Mail działa tylko przez Proton Mail Bridge (od Proton Mail Plus). Uruchom Bridge i wpisz tutaj wyświetlone tam hasło.',
    'Port:':
        'Port:',
    '993 = SSL/TLS, andere Ports = STARTTLS':
        '993 = SSL/TLS, inne porty = STARTTLS',
    'A1 (Österreich)':
        'A1 (Austria)',
})

TR['ru'].update({
    'Mit 2-Faktor-Schutz brauchen Sie ein App-Passwort, das Sie in den Kontoeinstellungen Ihres Anbieters erzeugen. Sonst Ihr normales Passwort.':
        'При двухфакторной защите нужен пароль приложения, который создаётся в настройках аккаунта у провайдера. Иначе — обычный пароль.',
    'Falls nötig, im Webmail des Anbieters den IMAP-Zugriff einschalten. Mit 2-Faktor-Schutz ein App-Passwort verwenden.':
        'При необходимости включите доступ по IMAP в веб-почте провайдера. При двухфакторной защите используйте пароль приложения.',
    'Proton Mail geht nur über die Proton Mail Bridge (ab Proton Mail Plus). Bridge starten und das dort angezeigte Passwort hier eintragen.':
        'Proton Mail работает только через Proton Mail Bridge (тариф Proton Mail Plus и выше). Запустите Bridge и введите показанный там пароль.',
    'Port:':
        'Порт:',
    '993 = SSL/TLS, andere Ports = STARTTLS':
        '993 = SSL/TLS, другие порты = STARTTLS',
    'A1 (Österreich)':
        'A1 (Австрия)',
})

TR['tr'].update({
    'Mit 2-Faktor-Schutz brauchen Sie ein App-Passwort, das Sie in den Kontoeinstellungen Ihres Anbieters erzeugen. Sonst Ihr normales Passwort.':
        'İki adımlı doğrulamada, sağlayıcınızın hesap ayarlarında oluşturacağınız bir uygulama şifresi gerekir. Aksi halde normal şifreniz.',
    'Falls nötig, im Webmail des Anbieters den IMAP-Zugriff einschalten. Mit 2-Faktor-Schutz ein App-Passwort verwenden.':
        'Gerekirse sağlayıcınızın web postasında IMAP erişimini açın. İki adımlı doğrulamada uygulama şifresi kullanın.',
    'Proton Mail geht nur über die Proton Mail Bridge (ab Proton Mail Plus). Bridge starten und das dort angezeigte Passwort hier eintragen.':
        "Proton Mail yalnızca Proton Mail Bridge ile çalışır (Proton Mail Plus ve üzeri). Bridge'i başlatın ve orada gösterilen şifreyi buraya girin.",
    'Port:':
        'Port:',
    '993 = SSL/TLS, andere Ports = STARTTLS':
        '993 = SSL/TLS, diğer portlar = STARTTLS',
    'A1 (Österreich)':
        'A1 (Avusturya)',
})


TR['en'].update({
    'Der Lizenzschlüssel muss 25 Zeichen haben (XXXXX-XXXXX-XXXXX-XXXXX-XXXXX).':
        'The license key must have 25 characters (XXXXX-XXXXX-XXXXX-XXXXX-XXXXX).',
    'Der Lizenzschlüssel ist ungültig. Bitte genau so einfügen, wie Sie ihn erhalten haben.':
        'The license key is invalid. Please paste it exactly as you received it.',
    'Lizenziert (Nr. {nr})':
        'Licensed (No. {nr})',
    'Nr.':
        'No.',
    'Name / Firma (optional):':
        'Name / company (optional):',
    'Vielen Dank! {app} ist jetzt lizenziert.':
        'Thank you! {app} is now licensed.',
    'Liest alle E-Mails im Zeitraum neu ein und gleicht die Liste mit dem Postfach ab.':
        'Re-reads all emails in the period and syncs the list with the mailbox.',
})

TR['fr'].update({
    'Der Lizenzschlüssel muss 25 Zeichen haben (XXXXX-XXXXX-XXXXX-XXXXX-XXXXX).':
        'La clé de licence doit comporter 25 caractères (XXXXX-XXXXX-XXXXX-XXXXX-XXXXX).',
    'Der Lizenzschlüssel ist ungültig. Bitte genau so einfügen, wie Sie ihn erhalten haben.':
        "La clé de licence n'est pas valide. Collez-la exactement telle que vous l'avez reçue.",
    'Lizenziert (Nr. {nr})':
        'Sous licence (n° {nr})',
    'Nr.':
        'n°',
    'Name / Firma (optional):':
        'Nom / entreprise (facultatif) :',
    'Vielen Dank! {app} ist jetzt lizenziert.':
        'Merci ! {app} est désormais sous licence.',
    'Liest alle E-Mails im Zeitraum neu ein und gleicht die Liste mit dem Postfach ab.':
        'Relit tous les e-mails de la période et synchronise la liste avec la boîte mail.',
})

TR['es'].update({
    'Der Lizenzschlüssel muss 25 Zeichen haben (XXXXX-XXXXX-XXXXX-XXXXX-XXXXX).':
        'La clave de licencia debe tener 25 caracteres (XXXXX-XXXXX-XXXXX-XXXXX-XXXXX).',
    'Der Lizenzschlüssel ist ungültig. Bitte genau so einfügen, wie Sie ihn erhalten haben.':
        'La clave de licencia no es válida. Péguela exactamente como la recibió.',
    'Lizenziert (Nr. {nr})':
        'Con licencia (n.º {nr})',
    'Nr.':
        'n.º',
    'Name / Firma (optional):':
        'Nombre / empresa (opcional):',
    'Vielen Dank! {app} ist jetzt lizenziert.':
        '¡Gracias! {app} ya tiene licencia.',
    'Liest alle E-Mails im Zeitraum neu ein und gleicht die Liste mit dem Postfach ab.':
        'Vuelve a leer todos los correos del periodo y sincroniza la lista con el buzón.',
})

TR['it'].update({
    'Der Lizenzschlüssel muss 25 Zeichen haben (XXXXX-XXXXX-XXXXX-XXXXX-XXXXX).':
        'La chiave di licenza deve avere 25 caratteri (XXXXX-XXXXX-XXXXX-XXXXX-XXXXX).',
    'Der Lizenzschlüssel ist ungültig. Bitte genau so einfügen, wie Sie ihn erhalten haben.':
        "La chiave di licenza non è valida. Incollala esattamente come l'hai ricevuta.",
    'Lizenziert (Nr. {nr})':
        'Con licenza (n. {nr})',
    'Nr.':
        'n.',
    'Name / Firma (optional):':
        'Nome / azienda (facoltativo):',
    'Vielen Dank! {app} ist jetzt lizenziert.':
        'Grazie! {app} è ora concesso in licenza.',
    'Liest alle E-Mails im Zeitraum neu ein und gleicht die Liste mit dem Postfach ab.':
        "Rilegge tutte le e-mail del periodo e sincronizza l'elenco con la casella.",
})

TR['pt'].update({
    'Der Lizenzschlüssel muss 25 Zeichen haben (XXXXX-XXXXX-XXXXX-XXXXX-XXXXX).':
        'A chave de licença deve ter 25 caracteres (XXXXX-XXXXX-XXXXX-XXXXX-XXXXX).',
    'Der Lizenzschlüssel ist ungültig. Bitte genau so einfügen, wie Sie ihn erhalten haben.':
        'A chave de licença é inválida. Cole-a exatamente como a recebeu.',
    'Lizenziert (Nr. {nr})':
        'Licenciado (n.º {nr})',
    'Nr.':
        'n.º',
    'Name / Firma (optional):':
        'Nome / empresa (opcional):',
    'Vielen Dank! {app} ist jetzt lizenziert.':
        'Obrigado! O {app} está agora licenciado.',
    'Liest alle E-Mails im Zeitraum neu ein und gleicht die Liste mit dem Postfach ab.':
        'Volta a ler todos os e-mails do período e sincroniza a lista com a caixa de correio.',
})

TR['nl'].update({
    'Der Lizenzschlüssel muss 25 Zeichen haben (XXXXX-XXXXX-XXXXX-XXXXX-XXXXX).':
        'De licentiesleutel moet 25 tekens hebben (XXXXX-XXXXX-XXXXX-XXXXX-XXXXX).',
    'Der Lizenzschlüssel ist ungültig. Bitte genau so einfügen, wie Sie ihn erhalten haben.':
        'De licentiesleutel is ongeldig. Plak hem precies zoals u hem hebt ontvangen.',
    'Lizenziert (Nr. {nr})':
        'Gelicentieerd (nr. {nr})',
    'Nr.':
        'nr.',
    'Name / Firma (optional):':
        'Naam / bedrijf (optioneel):',
    'Vielen Dank! {app} ist jetzt lizenziert.':
        'Bedankt! {app} is nu gelicentieerd.',
    'Liest alle E-Mails im Zeitraum neu ein und gleicht die Liste mit dem Postfach ab.':
        'Leest alle e-mails in de periode opnieuw in en synchroniseert de lijst met de mailbox.',
})

TR['pl'].update({
    'Der Lizenzschlüssel muss 25 Zeichen haben (XXXXX-XXXXX-XXXXX-XXXXX-XXXXX).':
        'Klucz licencyjny musi mieć 25 znaków (XXXXX-XXXXX-XXXXX-XXXXX-XXXXX).',
    'Der Lizenzschlüssel ist ungültig. Bitte genau so einfügen, wie Sie ihn erhalten haben.':
        'Klucz licencyjny jest nieprawidłowy. Wklej go dokładnie w otrzymanej postaci.',
    'Lizenziert (Nr. {nr})':
        'Licencja (nr {nr})',
    'Nr.':
        'nr',
    'Name / Firma (optional):':
        'Imię i nazwisko / firma (opcjonalnie):',
    'Vielen Dank! {app} ist jetzt lizenziert.':
        'Dziękujemy! {app} ma teraz licencję.',
    'Liest alle E-Mails im Zeitraum neu ein und gleicht die Liste mit dem Postfach ab.':
        'Ponownie wczytuje wszystkie wiadomości z okresu i synchronizuje listę ze skrzynką.',
})

TR['ru'].update({
    'Der Lizenzschlüssel muss 25 Zeichen haben (XXXXX-XXXXX-XXXXX-XXXXX-XXXXX).':
        'Лицензионный ключ должен содержать 25 символов (XXXXX-XXXXX-XXXXX-XXXXX-XXXXX).',
    'Der Lizenzschlüssel ist ungültig. Bitte genau so einfügen, wie Sie ihn erhalten haben.':
        'Лицензионный ключ недействителен. Вставьте его точно в том виде, в каком получили.',
    'Lizenziert (Nr. {nr})':
        'Лицензия (№ {nr})',
    'Nr.':
        '№',
    'Name / Firma (optional):':
        'Имя / компания (необязательно):',
    'Vielen Dank! {app} ist jetzt lizenziert.':
        'Спасибо! {app} теперь лицензирован.',
    'Liest alle E-Mails im Zeitraum neu ein und gleicht die Liste mit dem Postfach ab.':
        'Заново читает все письма за период и синхронизирует список с почтовым ящиком.',
})

TR['tr'].update({
    'Der Lizenzschlüssel muss 25 Zeichen haben (XXXXX-XXXXX-XXXXX-XXXXX-XXXXX).':
        'Lisans anahtarı 25 karakter olmalıdır (XXXXX-XXXXX-XXXXX-XXXXX-XXXXX).',
    'Der Lizenzschlüssel ist ungültig. Bitte genau so einfügen, wie Sie ihn erhalten haben.':
        'Lisans anahtarı geçersiz. Lütfen aldığınız şekliyle aynen yapıştırın.',
    'Lizenziert (Nr. {nr})':
        'Lisanslı (No. {nr})',
    'Nr.':
        'No.',
    'Name / Firma (optional):':
        'Ad / firma (isteğe bağlı):',
    'Vielen Dank! {app} ist jetzt lizenziert.':
        'Teşekkürler! {app} artık lisanslı.',
    'Liest alle E-Mails im Zeitraum neu ein und gleicht die Liste mit dem Postfach ab.':
        'Dönemdeki tüm e-postaları yeniden okur ve listeyi posta kutusuyla eşitler.',
})


TR['en'].update({
    'Lizenz abgelaufen am {datum}':
        'License expired on {datum}',
    'gültig bis {datum}':
        'valid until {datum}',
    'Eine Lizenz gilt jeweils 1 Jahr. Danach kann sie verlängert werden.':
        'Each license is valid for 1 year. After that it can be renewed.',
    'Lizenz verlängern:':
        'Renew license:',
    'Die Lizenz ist abgelaufen. Zum Drucken und Speichern bitte die Lizenz verlängern.':
        'The license has expired. Please renew it to print and save.',
    'Ihre Lizenz läuft in {n} Tagen ab (am {datum}). Bitte verlängern Sie sie rechtzeitig, damit Sie weiter drucken können.':
        'Your license expires in {n} days (on {datum}). Please renew it in time so you can keep printing.',
    'Lizenz verlängern …':
        'Renew license …',
    'Lizenz kaufen / verlängern …':
        'Buy / renew license …',
})

TR['fr'].update({
    'Lizenz abgelaufen am {datum}':
        'Licence expirée le {datum}',
    'gültig bis {datum}':
        "valable jusqu'au {datum}",
    'Eine Lizenz gilt jeweils 1 Jahr. Danach kann sie verlängert werden.':
        'Chaque licence est valable 1 an. Elle peut ensuite être renouvelée.',
    'Lizenz verlängern:':
        'Renouveler la licence :',
    'Die Lizenz ist abgelaufen. Zum Drucken und Speichern bitte die Lizenz verlängern.':
        'La licence a expiré. Veuillez la renouveler pour imprimer et enregistrer.',
    'Ihre Lizenz läuft in {n} Tagen ab (am {datum}). Bitte verlängern Sie sie rechtzeitig, damit Sie weiter drucken können.':
        'Votre licence expire dans {n} jours (le {datum}). Renouvelez-la à temps pour continuer à imprimer.',
    'Lizenz verlängern …':
        'Renouveler la licence …',
    'Lizenz kaufen / verlängern …':
        'Acheter / renouveler la licence …',
})

TR['es'].update({
    'Lizenz abgelaufen am {datum}':
        'Licencia caducada el {datum}',
    'gültig bis {datum}':
        'válida hasta el {datum}',
    'Eine Lizenz gilt jeweils 1 Jahr. Danach kann sie verlängert werden.':
        'Cada licencia es válida durante 1 año. Después se puede renovar.',
    'Lizenz verlängern:':
        'Renovar licencia:',
    'Die Lizenz ist abgelaufen. Zum Drucken und Speichern bitte die Lizenz verlängern.':
        'La licencia ha caducado. Renuévela para imprimir y guardar.',
    'Ihre Lizenz läuft in {n} Tagen ab (am {datum}). Bitte verlängern Sie sie rechtzeitig, damit Sie weiter drucken können.':
        'Su licencia caduca en {n} días (el {datum}). Renuévela a tiempo para seguir imprimiendo.',
    'Lizenz verlängern …':
        'Renovar licencia …',
    'Lizenz kaufen / verlängern …':
        'Comprar / renovar licencia …',
})

TR['it'].update({
    'Lizenz abgelaufen am {datum}':
        'Licenza scaduta il {datum}',
    'gültig bis {datum}':
        'valida fino al {datum}',
    'Eine Lizenz gilt jeweils 1 Jahr. Danach kann sie verlängert werden.':
        'Ogni licenza è valida 1 anno. Dopo può essere rinnovata.',
    'Lizenz verlängern:':
        'Rinnova licenza:',
    'Die Lizenz ist abgelaufen. Zum Drucken und Speichern bitte die Lizenz verlängern.':
        'La licenza è scaduta. Rinnovala per stampare e salvare.',
    'Ihre Lizenz läuft in {n} Tagen ab (am {datum}). Bitte verlängern Sie sie rechtzeitig, damit Sie weiter drucken können.':
        'La tua licenza scade tra {n} giorni (il {datum}). Rinnovala in tempo per continuare a stampare.',
    'Lizenz verlängern …':
        'Rinnova licenza …',
    'Lizenz kaufen / verlängern …':
        'Acquista / rinnova licenza …',
})

TR['pt'].update({
    'Lizenz abgelaufen am {datum}':
        'Licença expirada em {datum}',
    'gültig bis {datum}':
        'válida até {datum}',
    'Eine Lizenz gilt jeweils 1 Jahr. Danach kann sie verlängert werden.':
        'Cada licença é válida por 1 ano. Depois pode ser renovada.',
    'Lizenz verlängern:':
        'Renovar licença:',
    'Die Lizenz ist abgelaufen. Zum Drucken und Speichern bitte die Lizenz verlängern.':
        'A licença expirou. Renove-a para imprimir e guardar.',
    'Ihre Lizenz läuft in {n} Tagen ab (am {datum}). Bitte verlängern Sie sie rechtzeitig, damit Sie weiter drucken können.':
        'A sua licença expira dentro de {n} dias (em {datum}). Renove-a a tempo para continuar a imprimir.',
    'Lizenz verlängern …':
        'Renovar licença …',
    'Lizenz kaufen / verlängern …':
        'Comprar / renovar licença …',
})

TR['nl'].update({
    'Lizenz abgelaufen am {datum}':
        'Licentie verlopen op {datum}',
    'gültig bis {datum}':
        'geldig tot {datum}',
    'Eine Lizenz gilt jeweils 1 Jahr. Danach kann sie verlängert werden.':
        'Een licentie is telkens 1 jaar geldig. Daarna kan hij worden verlengd.',
    'Lizenz verlängern:':
        'Licentie verlengen:',
    'Die Lizenz ist abgelaufen. Zum Drucken und Speichern bitte die Lizenz verlängern.':
        'De licentie is verlopen. Verleng de licentie om af te drukken en op te slaan.',
    'Ihre Lizenz läuft in {n} Tagen ab (am {datum}). Bitte verlängern Sie sie rechtzeitig, damit Sie weiter drucken können.':
        'Uw licentie verloopt over {n} dagen (op {datum}). Verleng hem op tijd om te kunnen blijven afdrukken.',
    'Lizenz verlängern …':
        'Licentie verlengen …',
    'Lizenz kaufen / verlängern …':
        'Licentie kopen / verlengen …',
})

TR['pl'].update({
    'Lizenz abgelaufen am {datum}':
        'Licencja wygasła {datum}',
    'gültig bis {datum}':
        'ważna do {datum}',
    'Eine Lizenz gilt jeweils 1 Jahr. Danach kann sie verlängert werden.':
        'Każda licencja jest ważna 1 rok. Potem można ją przedłużyć.',
    'Lizenz verlängern:':
        'Przedłuż licencję:',
    'Die Lizenz ist abgelaufen. Zum Drucken und Speichern bitte die Lizenz verlängern.':
        'Licencja wygasła. Aby drukować i zapisywać, przedłuż licencję.',
    'Ihre Lizenz läuft in {n} Tagen ab (am {datum}). Bitte verlängern Sie sie rechtzeitig, damit Sie weiter drucken können.':
        'Twoja licencja wygasa za {n} dni ({datum}). Przedłuż ją na czas, aby dalej drukować.',
    'Lizenz verlängern …':
        'Przedłuż licencję …',
    'Lizenz kaufen / verlängern …':
        'Kup / przedłuż licencję …',
})

TR['ru'].update({
    'Lizenz abgelaufen am {datum}':
        'Срок лицензии истёк {datum}',
    'gültig bis {datum}':
        'действует до {datum}',
    'Eine Lizenz gilt jeweils 1 Jahr. Danach kann sie verlängert werden.':
        'Каждая лицензия действует 1 год. После этого её можно продлить.',
    'Lizenz verlängern:':
        'Продлить лицензию:',
    'Die Lizenz ist abgelaufen. Zum Drucken und Speichern bitte die Lizenz verlängern.':
        'Срок лицензии истёк. Продлите её, чтобы печатать и сохранять.',
    'Ihre Lizenz läuft in {n} Tagen ab (am {datum}). Bitte verlängern Sie sie rechtzeitig, damit Sie weiter drucken können.':
        'Ваша лицензия истекает через {n} дн. ({datum}). Продлите её вовремя, чтобы продолжать печатать.',
    'Lizenz verlängern …':
        'Продлить лицензию …',
    'Lizenz kaufen / verlängern …':
        'Купить / продлить лицензию …',
})

TR['tr'].update({
    'Lizenz abgelaufen am {datum}':
        'Lisansın süresi {datum} tarihinde doldu',
    'gültig bis {datum}':
        '{datum} tarihine kadar geçerli',
    'Eine Lizenz gilt jeweils 1 Jahr. Danach kann sie verlängert werden.':
        'Her lisans 1 yıl geçerlidir. Ardından yenilenebilir.',
    'Lizenz verlängern:':
        'Lisansı yenile:',
    'Die Lizenz ist abgelaufen. Zum Drucken und Speichern bitte die Lizenz verlängern.':
        'Lisansın süresi doldu. Yazdırmak ve kaydetmek için lütfen lisansı yenileyin.',
    'Ihre Lizenz läuft in {n} Tagen ab (am {datum}). Bitte verlängern Sie sie rechtzeitig, damit Sie weiter drucken können.':
        'Lisansınızın süresi {n} gün sonra ({datum}) doluyor. Yazdırmaya devam etmek için lütfen zamanında yenileyin.',
    'Lizenz verlängern …':
        'Lisansı yenile …',
    'Lizenz kaufen / verlängern …':
        'Lisans satın al / yenile …',
})


# Microsoft-Anmeldung (Outlook.com / Hotmail / Microsoft 365)
TR['en'].update({
    'Anmeldung über Microsoft: Beim Speichern öffnet sich Ihr Browser, dort melden Sie sich bei Microsoft an. Kein Passwort nötig. Falls die Verbindung danach abgelehnt wird: In Outlook im Web unter Einstellungen → E-Mail → Weiterleitung und IMAP den IMAP-Zugriff für Geräte und Apps erlauben.': 'Sign-in via Microsoft: when you save, your browser opens and you sign in to Microsoft there. No password needed. If the connection is refused afterwards: in Outlook on the web, go to Settings → Mail → Forwarding and IMAP and allow devices and apps to use IMAP.',
    'Die Microsoft-Anmeldung ist in dieser Version nicht eingerichtet.': 'Microsoft sign-in is not set up in this version.',
    'Die Microsoft-Anmeldung ist abgelaufen. Bitte unter „E-Mail-Konto einrichten …“ erneut bei Microsoft anmelden.': 'Your Microsoft sign-in has expired. Please sign in to Microsoft again under “Set up email account …”.',
    'Anmeldung bei Microsoft fehlgeschlagen.': 'Microsoft sign-in failed.',
    'Bei Microsoft anmelden und speichern': 'Sign in with Microsoft and save',
    'Ihr Browser wurde geöffnet. Bitte dort bei Microsoft anmelden und den Zugriff erlauben. Dieses Fenster schließt sich danach von selbst.': 'Your browser has been opened. Please sign in to Microsoft there and allow access. This window will close automatically afterwards.',
    'Microsoft hat die Anmeldung angenommen, aber der IMAP-Zugriff wurde abgelehnt. Bitte in Outlook im Web unter Einstellungen → E-Mail → Weiterleitung und IMAP den IMAP-Zugriff für Geräte und Apps erlauben und es erneut versuchen.': 'Microsoft accepted the sign-in, but IMAP access was refused. In Outlook on the web, go to Settings → Mail → Forwarding and IMAP, allow devices and apps to use IMAP and try again.',
})
TR['fr'].update({
    'Anmeldung über Microsoft: Beim Speichern öffnet sich Ihr Browser, dort melden Sie sich bei Microsoft an. Kein Passwort nötig. Falls die Verbindung danach abgelehnt wird: In Outlook im Web unter Einstellungen → E-Mail → Weiterleitung und IMAP den IMAP-Zugriff für Geräte und Apps erlauben.': 'Connexion via Microsoft : lors de l’enregistrement, votre navigateur s’ouvre et vous vous connectez à Microsoft. Aucun mot de passe nécessaire. Si la connexion est ensuite refusée : dans Outlook sur le web, sous Paramètres → Courrier → Transfert et IMAP, autorisez les appareils et applications à utiliser IMAP.',
    'Die Microsoft-Anmeldung ist in dieser Version nicht eingerichtet.': 'La connexion Microsoft n’est pas configurée dans cette version.',
    'Die Microsoft-Anmeldung ist abgelaufen. Bitte unter „E-Mail-Konto einrichten …“ erneut bei Microsoft anmelden.': 'Votre connexion Microsoft a expiré. Veuillez vous reconnecter à Microsoft via « Configurer le compte e-mail … ».',
    'Anmeldung bei Microsoft fehlgeschlagen.': 'Échec de la connexion à Microsoft.',
    'Bei Microsoft anmelden und speichern': 'Se connecter avec Microsoft et enregistrer',
    'Ihr Browser wurde geöffnet. Bitte dort bei Microsoft anmelden und den Zugriff erlauben. Dieses Fenster schließt sich danach von selbst.': 'Votre navigateur a été ouvert. Connectez-vous à Microsoft et autorisez l’accès. Cette fenêtre se fermera ensuite automatiquement.',
    'Microsoft hat die Anmeldung angenommen, aber der IMAP-Zugriff wurde abgelehnt. Bitte in Outlook im Web unter Einstellungen → E-Mail → Weiterleitung und IMAP den IMAP-Zugriff für Geräte und Apps erlauben und es erneut versuchen.': 'Microsoft a accepté la connexion, mais l’accès IMAP a été refusé. Dans Outlook sur le web, sous Paramètres → Courrier → Transfert et IMAP, autorisez les appareils et applications à utiliser IMAP, puis réessayez.',
})
TR['es'].update({
    'Anmeldung über Microsoft: Beim Speichern öffnet sich Ihr Browser, dort melden Sie sich bei Microsoft an. Kein Passwort nötig. Falls die Verbindung danach abgelehnt wird: In Outlook im Web unter Einstellungen → E-Mail → Weiterleitung und IMAP den IMAP-Zugriff für Geräte und Apps erlauben.': 'Inicio de sesión con Microsoft: al guardar se abre su navegador y allí inicia sesión en Microsoft. No se necesita contraseña. Si después se rechaza la conexión: en Outlook en la web, vaya a Configuración → Correo → Reenvío e IMAP y permita que los dispositivos y aplicaciones usen IMAP.',
    'Die Microsoft-Anmeldung ist in dieser Version nicht eingerichtet.': 'El inicio de sesión con Microsoft no está configurado en esta versión.',
    'Die Microsoft-Anmeldung ist abgelaufen. Bitte unter „E-Mail-Konto einrichten …“ erneut bei Microsoft anmelden.': 'Su sesión de Microsoft ha caducado. Vuelva a iniciar sesión en Microsoft en «Configurar cuenta de correo …».',
    'Anmeldung bei Microsoft fehlgeschlagen.': 'Error al iniciar sesión en Microsoft.',
    'Bei Microsoft anmelden und speichern': 'Iniciar sesión con Microsoft y guardar',
    'Ihr Browser wurde geöffnet. Bitte dort bei Microsoft anmelden und den Zugriff erlauben. Dieses Fenster schließt sich danach von selbst.': 'Se ha abierto su navegador. Inicie sesión en Microsoft y permita el acceso. Esta ventana se cerrará automáticamente después.',
    'Microsoft hat die Anmeldung angenommen, aber der IMAP-Zugriff wurde abgelehnt. Bitte in Outlook im Web unter Einstellungen → E-Mail → Weiterleitung und IMAP den IMAP-Zugriff für Geräte und Apps erlauben und es erneut versuchen.': 'Microsoft aceptó el inicio de sesión, pero se rechazó el acceso IMAP. En Outlook en la web, vaya a Configuración → Correo → Reenvío e IMAP, permita que los dispositivos y aplicaciones usen IMAP e inténtelo de nuevo.',
})
TR['it'].update({
    'Anmeldung über Microsoft: Beim Speichern öffnet sich Ihr Browser, dort melden Sie sich bei Microsoft an. Kein Passwort nötig. Falls die Verbindung danach abgelehnt wird: In Outlook im Web unter Einstellungen → E-Mail → Weiterleitung und IMAP den IMAP-Zugriff für Geräte und Apps erlauben.': 'Accesso tramite Microsoft: al salvataggio si apre il browser, dove accedete a Microsoft. Nessuna password necessaria. Se poi la connessione viene rifiutata: in Outlook sul web, in Impostazioni → Posta → Inoltro e IMAP, consentite a dispositivi e app di usare IMAP.',
    'Die Microsoft-Anmeldung ist in dieser Version nicht eingerichtet.': 'L’accesso Microsoft non è configurato in questa versione.',
    'Die Microsoft-Anmeldung ist abgelaufen. Bitte unter „E-Mail-Konto einrichten …“ erneut bei Microsoft anmelden.': 'L’accesso Microsoft è scaduto. Accedete di nuovo a Microsoft da «Configura account e-mail …».',
    'Anmeldung bei Microsoft fehlgeschlagen.': 'Accesso a Microsoft non riuscito.',
    'Bei Microsoft anmelden und speichern': 'Accedi con Microsoft e salva',
    'Ihr Browser wurde geöffnet. Bitte dort bei Microsoft anmelden und den Zugriff erlauben. Dieses Fenster schließt sich danach von selbst.': 'Il browser è stato aperto. Accedete a Microsoft e consentite l’accesso. Questa finestra si chiuderà poi automaticamente.',
    'Microsoft hat die Anmeldung angenommen, aber der IMAP-Zugriff wurde abgelehnt. Bitte in Outlook im Web unter Einstellungen → E-Mail → Weiterleitung und IMAP den IMAP-Zugriff für Geräte und Apps erlauben und es erneut versuchen.': 'Microsoft ha accettato l’accesso, ma l’accesso IMAP è stato rifiutato. In Outlook sul web, in Impostazioni → Posta → Inoltro e IMAP, consentite a dispositivi e app di usare IMAP e riprovate.',
})
TR['pt'].update({
    'Anmeldung über Microsoft: Beim Speichern öffnet sich Ihr Browser, dort melden Sie sich bei Microsoft an. Kein Passwort nötig. Falls die Verbindung danach abgelehnt wird: In Outlook im Web unter Einstellungen → E-Mail → Weiterleitung und IMAP den IMAP-Zugriff für Geräte und Apps erlauben.': 'Início de sessão via Microsoft: ao guardar, o seu navegador abre-se e inicia sessão na Microsoft. Não é necessária palavra-passe. Se a ligação for recusada depois: no Outlook na Web, em Definições → Correio → Reencaminhamento e IMAP, permita que dispositivos e aplicações usem IMAP.',
    'Die Microsoft-Anmeldung ist in dieser Version nicht eingerichtet.': 'O início de sessão Microsoft não está configurado nesta versão.',
    'Die Microsoft-Anmeldung ist abgelaufen. Bitte unter „E-Mail-Konto einrichten …“ erneut bei Microsoft anmelden.': 'A sua sessão Microsoft expirou. Inicie sessão novamente na Microsoft em «Configurar conta de e-mail …».',
    'Anmeldung bei Microsoft fehlgeschlagen.': 'Falha no início de sessão na Microsoft.',
    'Bei Microsoft anmelden und speichern': 'Iniciar sessão com a Microsoft e guardar',
    'Ihr Browser wurde geöffnet. Bitte dort bei Microsoft anmelden und den Zugriff erlauben. Dieses Fenster schließt sich danach von selbst.': 'O seu navegador foi aberto. Inicie sessão na Microsoft e permita o acesso. Esta janela fecha-se automaticamente depois.',
    'Microsoft hat die Anmeldung angenommen, aber der IMAP-Zugriff wurde abgelehnt. Bitte in Outlook im Web unter Einstellungen → E-Mail → Weiterleitung und IMAP den IMAP-Zugriff für Geräte und Apps erlauben und es erneut versuchen.': 'A Microsoft aceitou o início de sessão, mas o acesso IMAP foi recusado. No Outlook na Web, em Definições → Correio → Reencaminhamento e IMAP, permita que dispositivos e aplicações usem IMAP e tente novamente.',
})
TR['nl'].update({
    'Anmeldung über Microsoft: Beim Speichern öffnet sich Ihr Browser, dort melden Sie sich bei Microsoft an. Kein Passwort nötig. Falls die Verbindung danach abgelehnt wird: In Outlook im Web unter Einstellungen → E-Mail → Weiterleitung und IMAP den IMAP-Zugriff für Geräte und Apps erlauben.': 'Aanmelden via Microsoft: bij het opslaan opent uw browser en meldt u zich daar aan bij Microsoft. Geen wachtwoord nodig. Wordt de verbinding daarna geweigerd: sta in Outlook op het web onder Instellingen → E-mail → Doorsturen en IMAP toe dat apparaten en apps IMAP gebruiken.',
    'Die Microsoft-Anmeldung ist in dieser Version nicht eingerichtet.': 'Aanmelden via Microsoft is in deze versie niet ingesteld.',
    'Die Microsoft-Anmeldung ist abgelaufen. Bitte unter „E-Mail-Konto einrichten …“ erneut bei Microsoft anmelden.': 'Uw Microsoft-aanmelding is verlopen. Meld u opnieuw aan bij Microsoft via „E-mailaccount instellen …”.',
    'Anmeldung bei Microsoft fehlgeschlagen.': 'Aanmelden bij Microsoft mislukt.',
    'Bei Microsoft anmelden und speichern': 'Aanmelden bij Microsoft en opslaan',
    'Ihr Browser wurde geöffnet. Bitte dort bei Microsoft anmelden und den Zugriff erlauben. Dieses Fenster schließt sich danach von selbst.': 'Uw browser is geopend. Meld u daar aan bij Microsoft en sta de toegang toe. Dit venster sluit daarna vanzelf.',
    'Microsoft hat die Anmeldung angenommen, aber der IMAP-Zugriff wurde abgelehnt. Bitte in Outlook im Web unter Einstellungen → E-Mail → Weiterleitung und IMAP den IMAP-Zugriff für Geräte und Apps erlauben und es erneut versuchen.': 'Microsoft heeft de aanmelding geaccepteerd, maar IMAP-toegang werd geweigerd. Sta in Outlook op het web onder Instellingen → E-mail → Doorsturen en IMAP toe dat apparaten en apps IMAP gebruiken en probeer het opnieuw.',
})
TR['pl'].update({
    'Anmeldung über Microsoft: Beim Speichern öffnet sich Ihr Browser, dort melden Sie sich bei Microsoft an. Kein Passwort nötig. Falls die Verbindung danach abgelehnt wird: In Outlook im Web unter Einstellungen → E-Mail → Weiterleitung und IMAP den IMAP-Zugriff für Geräte und Apps erlauben.': 'Logowanie przez Microsoft: po zapisaniu otworzy się przeglądarka, w której logujesz się do Microsoft. Hasło nie jest potrzebne. Jeśli połączenie zostanie potem odrzucone: w Outlooku w sieci Web w Ustawienia → Poczta → Przekazywanie dalej i IMAP zezwól urządzeniom i aplikacjom na używanie IMAP.',
    'Die Microsoft-Anmeldung ist in dieser Version nicht eingerichtet.': 'Logowanie przez Microsoft nie jest skonfigurowane w tej wersji.',
    'Die Microsoft-Anmeldung ist abgelaufen. Bitte unter „E-Mail-Konto einrichten …“ erneut bei Microsoft anmelden.': 'Logowanie Microsoft wygasło. Zaloguj się ponownie do Microsoft w „Konfiguracja konta e-mail …”.',
    'Anmeldung bei Microsoft fehlgeschlagen.': 'Logowanie do Microsoft nie powiodło się.',
    'Bei Microsoft anmelden und speichern': 'Zaloguj się przez Microsoft i zapisz',
    'Ihr Browser wurde geöffnet. Bitte dort bei Microsoft anmelden und den Zugriff erlauben. Dieses Fenster schließt sich danach von selbst.': 'Przeglądarka została otwarta. Zaloguj się tam do Microsoft i zezwól na dostęp. To okno zamknie się potem samo.',
    'Microsoft hat die Anmeldung angenommen, aber der IMAP-Zugriff wurde abgelehnt. Bitte in Outlook im Web unter Einstellungen → E-Mail → Weiterleitung und IMAP den IMAP-Zugriff für Geräte und Apps erlauben und es erneut versuchen.': 'Microsoft zaakceptował logowanie, ale dostęp IMAP został odrzucony. W Outlooku w sieci Web w Ustawienia → Poczta → Przekazywanie dalej i IMAP zezwól urządzeniom i aplikacjom na używanie IMAP i spróbuj ponownie.',
})
TR['ru'].update({
    'Anmeldung über Microsoft: Beim Speichern öffnet sich Ihr Browser, dort melden Sie sich bei Microsoft an. Kein Passwort nötig. Falls die Verbindung danach abgelehnt wird: In Outlook im Web unter Einstellungen → E-Mail → Weiterleitung und IMAP den IMAP-Zugriff für Geräte und Apps erlauben.': 'Вход через Microsoft: при сохранении откроется браузер, где вы входите в Microsoft. Пароль не нужен. Если затем соединение отклоняется: в Outlook в Интернете откройте Параметры → Почта → Пересылка и IMAP и разрешите устройствам и приложениям использовать IMAP.',
    'Die Microsoft-Anmeldung ist in dieser Version nicht eingerichtet.': 'Вход через Microsoft в этой версии не настроен.',
    'Die Microsoft-Anmeldung ist abgelaufen. Bitte unter „E-Mail-Konto einrichten …“ erneut bei Microsoft anmelden.': 'Срок входа в Microsoft истёк. Войдите в Microsoft снова через «Настройка почтового ящика …».',
    'Anmeldung bei Microsoft fehlgeschlagen.': 'Не удалось войти в Microsoft.',
    'Bei Microsoft anmelden und speichern': 'Войти через Microsoft и сохранить',
    'Ihr Browser wurde geöffnet. Bitte dort bei Microsoft anmelden und den Zugriff erlauben. Dieses Fenster schließt sich danach von selbst.': 'Браузер открыт. Войдите в Microsoft и разрешите доступ. Это окно затем закроется автоматически.',
    'Microsoft hat die Anmeldung angenommen, aber der IMAP-Zugriff wurde abgelehnt. Bitte in Outlook im Web unter Einstellungen → E-Mail → Weiterleitung und IMAP den IMAP-Zugriff für Geräte und Apps erlauben und es erneut versuchen.': 'Microsoft принял вход, но доступ по IMAP отклонён. В Outlook в Интернете откройте Параметры → Почта → Пересылка и IMAP, разрешите устройствам и приложениям использовать IMAP и повторите попытку.',
})
TR['tr'].update({
    'Anmeldung über Microsoft: Beim Speichern öffnet sich Ihr Browser, dort melden Sie sich bei Microsoft an. Kein Passwort nötig. Falls die Verbindung danach abgelehnt wird: In Outlook im Web unter Einstellungen → E-Mail → Weiterleitung und IMAP den IMAP-Zugriff für Geräte und Apps erlauben.': 'Microsoft ile oturum açma: Kaydettiğinizde tarayıcınız açılır ve orada Microsoft’ta oturum açarsınız. Parola gerekmez. Bağlantı daha sonra reddedilirse: Web üzerinde Outlook’ta Ayarlar → Posta → İletme ve IMAP altında cihazların ve uygulamaların IMAP kullanmasına izin verin.',
    'Die Microsoft-Anmeldung ist in dieser Version nicht eingerichtet.': 'Microsoft ile oturum açma bu sürümde ayarlanmamış.',
    'Die Microsoft-Anmeldung ist abgelaufen. Bitte unter „E-Mail-Konto einrichten …“ erneut bei Microsoft anmelden.': 'Microsoft oturumunuzun süresi doldu. Lütfen “E-posta hesabını ayarla …” altında Microsoft’ta yeniden oturum açın.',
    'Anmeldung bei Microsoft fehlgeschlagen.': 'Microsoft’ta oturum açılamadı.',
    'Bei Microsoft anmelden und speichern': 'Microsoft ile oturum aç ve kaydet',
    'Ihr Browser wurde geöffnet. Bitte dort bei Microsoft anmelden und den Zugriff erlauben. Dieses Fenster schließt sich danach von selbst.': 'Tarayıcınız açıldı. Lütfen orada Microsoft’ta oturum açın ve erişime izin verin. Bu pencere ardından kendiliğinden kapanır.',
    'Microsoft hat die Anmeldung angenommen, aber der IMAP-Zugriff wurde abgelehnt. Bitte in Outlook im Web unter Einstellungen → E-Mail → Weiterleitung und IMAP den IMAP-Zugriff für Geräte und Apps erlauben und es erneut versuchen.': 'Microsoft oturum açmayı kabul etti ancak IMAP erişimi reddedildi. Web üzerinde Outlook’ta Ayarlar → Posta → İletme ve IMAP altında cihazların ve uygulamaların IMAP kullanmasına izin verin ve tekrar deneyin.',
})

LEGAL = {
    'de': {
        'eula_title': 'Lizenzvertrag (Endbenutzer)',
        'privacy_title': 'Datenschutzerklärung',
        'legal': 'Rechtliches',
        'stand': 'Stand: Dezember {jahr}',
        'eula': [
            ('1. Geltungsbereich',
             'Dieser Vertrag regelt die Nutzung der Software {app} zwischen {firma} („Anbieter“) und Ihnen („Nutzer“). Mit der Installation oder Nutzung stimmen Sie diesem Vertrag zu.'),
            ('2. Testversion',
             'Sie dürfen die Software {tage} Tage kostenlos und ohne Funktionseinschränkung testen. Danach sind Drucken und Speichern nur mit einem gültigen Lizenzschlüssel möglich.'),
            ('3. Nutzungsrecht',
             'Mit dem Kauf einer Lizenz erhalten Sie ein einfaches, nicht übertragbares Recht, die Software auf einem PC zu nutzen. Die Lizenz gilt 1 Jahr bis zu dem in der Software angezeigten Datum und kann danach kostenpflichtig verlängert werden; ohne Verlängerung sind Drucken und Speichern nicht mehr möglich. Für jeden weiteren PC ist eine eigene Lizenz erforderlich.'),
            ('4. Einschränkungen',
             'Es ist nicht erlaubt, den Lizenzschlüssel weiterzugeben oder zu veröffentlichen, die Software zu vermieten, die Lizenzprüfung zu umgehen oder die Software zu dekompilieren, soweit dies nicht gesetzlich ausdrücklich erlaubt ist.'),
            ('5. Urheberrecht',
             'Alle Rechte an der Software verbleiben beim Anbieter. Sie erwerben nur das in Ziffer 3 beschriebene Nutzungsrecht.'),
            ('6. Gewährleistung',
             'Es gelten die gesetzlichen Gewährleistungsrechte. Der Anbieter stellt Fehlerbehebungen und Sicherheitsupdates im gesetzlich erforderlichen Umfang bereit. Die Funktion hängt auch vom E-Mail-Anbieter (IMAP-Zugang) und vom Drucker des Nutzers ab.'),
            ('7. Haftung',
             'Der Anbieter haftet unbeschränkt bei Vorsatz, grober Fahrlässigkeit, bei Verletzung von Leben, Körper oder Gesundheit und nach dem Produkthaftungsgesetz. Bei leichter Fahrlässigkeit haftet er nur bei Verletzung wesentlicher Vertragspflichten und begrenzt auf den vorhersehbaren, typischen Schaden. Für die Sicherung Ihrer Daten sind Sie selbst verantwortlich.'),
            ('8. Marken und Fremdsoftware',
             'Gmail ist eine Marke der Google LLC. {app} steht in keiner Verbindung zu Google. Die Software enthält Open-Source-Komponenten (u. a. Qt for Python unter LGPL, PDFium, Pillow), die ihren eigenen Lizenzen unterliegen.'),
            ('9. Schlussbestimmungen',
             'Es gilt deutsches Recht unter Ausschluss des UN-Kaufrechts. Zwingende Verbraucherschutzvorschriften des Landes, in dem Sie wohnen, bleiben unberührt. Sollte eine Bestimmung unwirksam sein, bleiben die übrigen Bestimmungen wirksam.'),
        ],
        'privacy': [
            ('1. Verantwortlicher',
             'Verantwortlich ist {firma}. Kontakt: {email}'),
            ('2. Grundsatz',
             '{app} läuft ausschließlich auf Ihrem PC. Der Anbieter erhält weder Ihre E-Mails noch Ihre Zugangsdaten: keine Telemetrie, keine Nutzungsstatistik, keine Werbung. Übertragen wird nur, was unter 4 und 5 steht.'),
            ('3. Daten auf Ihrem PC',
             'Gespeichert werden nur lokal im Ordner %APPDATA%\\PrintPilotMail: Ihre Zugangsdaten (das Passwort mit Windows-Verschlüsselung), Absender, Betreff und Anhänge der gefundenen E-Mails als Zwischenspeicher, Ihre Einstellungen und Ihr Lizenzschlüssel.'),
            ('4. Verbindungen',
             'Das Programm verbindet sich nur verschlüsselt (SSL/TLS) direkt mit Ihrem E-Mail-Anbieter bzw. auf Wunsch mit der Google-Gmail-Schnittstelle. Dort gilt die Datenschutzerklärung des jeweiligen Anbieters. Gedruckt wird auf Ihrem eigenen Drucker. Verlinkte Bilder in E-Mails lädt das Programm vom Server des Absenders (abschaltbar in den Einstellungen). Die Version von der Webseite fragt bei GitHub nach Updates (abschaltbar). Nur wenn Sie die Copyshop-Erweiterung einschalten, tauscht das Programm Aufträge und Druckstatus mit dem von Ihnen eingetragenen Server aus.'),
            ('5. Lizenzprüfung',
             'Beim Aktivieren einer Lizenz, danach etwa alle 30 Tage und beim Freigeben eines PCs sendet das Programm den Lizenzschlüssel, eine aus der Windows-Kennung berechnete Gerätekennung (Hash) und die Programmversion verschlüsselt an den Lizenzserver printpilot-mail.de. So wird geprüft, auf wie vielen PCs die Lizenz aktiv ist (Art. 6 Abs. 1 lit. b DSGVO). In der Testversion findet diese Abfrage nicht statt.'),
            ('6. Support und Kauf',
             'Wenn Sie uns per E-Mail kontaktieren, verwenden wir Ihre Angaben nur zur Bearbeitung Ihrer Anfrage (Art. 6 Abs. 1 lit. b DSGVO) und löschen sie, wenn sie nicht mehr benötigt werden und keine gesetzlichen Aufbewahrungsfristen bestehen. Beim Kauf über einen Zahlungsanbieter gilt zusätzlich dessen Datenschutzerklärung.'),
            ('7. Löschen',
             '„Abmelden“ löscht das gespeicherte Passwort. Über „? → Datenordner öffnen“ können Sie alle gespeicherten Daten selbst löschen.'),
            ('8. Ihre Rechte',
             'Sie haben das Recht auf Auskunft, Berichtigung, Löschung, Einschränkung der Verarbeitung, Widerspruch und Datenübertragbarkeit sowie das Recht, sich bei einer Datenschutz-Aufsichtsbehörde zu beschweren.'),
        ],
    },
    'en': {
        'eula_title': 'End User License Agreement',
        'privacy_title': 'Privacy Policy',
        'legal': 'Legal',
        'stand': 'Last updated: December {jahr}',
        'eula': [
            ('1. Scope',
             'This agreement governs the use of the software {app} between {firma} (“Licensor”) and you (“User”). By installing or using the software you agree to this agreement.'),
            ('2. Trial version',
             'You may test the software free of charge and without restrictions for {tage} days. After that, printing and saving require a valid license key.'),
            ('3. License grant',
             'By purchasing a license you receive a simple, non-transferable right to use the software on one PC. The license is valid for 1 year until the date shown in the software and can then be renewed for a fee; without renewal, printing and saving are no longer possible. Each additional PC requires its own license.'),
            ('4. Restrictions',
             'You may not share or publish the license key, rent out the software, circumvent the license check, or decompile the software except where expressly permitted by law.'),
            ('5. Copyright',
             'All rights in the software remain with the Licensor. You only acquire the right of use described in section 3.'),
            ('6. Warranty',
             "Statutory warranty rights apply. The Licensor provides bug fixes and security updates to the extent required by law. Operation also depends on the user's email provider (IMAP access) and printer."),
            ('7. Liability',
             'The Licensor is liable without limitation for intent, gross negligence, injury to life, body or health, and under product liability law. For slight negligence, liability exists only for breach of essential contractual obligations and is limited to foreseeable, typical damage. You are responsible for backing up your data.'),
            ('8. Trademarks and third-party software',
             'Gmail is a trademark of Google LLC. {app} is not affiliated with Google. The software contains open-source components (including Qt for Python under the LGPL, PDFium, Pillow) that are subject to their own licenses.'),
            ('9. Final provisions',
             'German law applies, excluding the UN Convention on Contracts for the International Sale of Goods. Mandatory consumer protection laws of your country of residence remain unaffected. If any provision is invalid, the remaining provisions remain in effect.'),
        ],
        'privacy': [
            ('1. Controller',
             'The controller is {firma}. Contact: {email}'),
            ('2. Principle',
             '{app} runs entirely on your PC. The Licensor receives neither your emails nor your login data: no telemetry, no usage statistics, no advertising. Only the data described in sections 4 and 5 is transmitted.'),
            ('3. Data on your PC',
             'The following is stored only locally in the folder %APPDATA%\\PrintPilotMail: your login data (the password encrypted with Windows encryption), sender, subject and attachments of the emails found as a cache, your settings and your license key.'),
            ('4. Connections',
             'The program connects only via encrypted connections (SSL/TLS) directly to your email provider or, if chosen, to the Google Gmail API. Their privacy policies apply there. Printing happens on your own printer. The program loads linked images in emails from the sender’s server (can be turned off in the settings). The version from the website asks GitHub for updates (can be turned off). Only if you turn on the copy shop extension does the program exchange jobs and print status with the server you entered.'),
            ('5. License check',
             'When you activate a license, about every 30 days afterwards and when you release a PC, the program sends the license key, a device ID calculated from the Windows ID (hash) and the program version in encrypted form to the license server printpilot-mail.de. This checks on how many PCs the license is active (Art. 6(1)(b) GDPR). The trial version does not make this request.'),
            ('6. Support and purchase',
             'If you contact us by email, we use your information only to handle your request (Art. 6(1)(b) GDPR) and delete it when it is no longer needed and no statutory retention periods apply. When buying through a payment provider, its privacy policy also applies.'),
            ('7. Deletion',
             '“Sign out” deletes the saved password. Via “? → Open data folder” you can delete all stored data yourself.'),
            ('8. Your rights',
             'You have the right of access, rectification, erasure, restriction of processing, objection and data portability, and the right to lodge a complaint with a data protection supervisory authority.'),
        ],
    },
    'fr': {
        'eula_title': 'Contrat de licence utilisateur final',
        'privacy_title': 'Politique de confidentialité',
        'legal': 'Mentions légales',
        'stand': 'Mise à jour : décembre {jahr}',
        'eula': [
            ("1. Champ d'application",
             "Le présent contrat régit l'utilisation du logiciel {app} entre {firma} (« le Concédant ») et vous (« l'Utilisateur »). En installant ou en utilisant le logiciel, vous acceptez ce contrat."),
            ("2. Version d'essai",
             "Vous pouvez tester le logiciel gratuitement et sans restriction pendant {tage} jours. Ensuite, l'impression et l'enregistrement nécessitent une clé de licence valide."),
            ("3. Droit d'utilisation",
             "L'achat d'une licence vous confère un droit simple et non transférable d'utiliser le logiciel sur un PC. La licence est valable 1 an jusqu'à la date affichée dans le logiciel et peut ensuite être renouvelée contre paiement ; sans renouvellement, l'impression et l'enregistrement ne sont plus possibles. Chaque PC supplémentaire nécessite sa propre licence."),
            ('4. Restrictions',
             'Il est interdit de transmettre ou de publier la clé de licence, de louer le logiciel, de contourner la vérification de licence ou de décompiler le logiciel, sauf autorisation légale expresse.'),
            ("5. Droits d'auteur",
             "Tous les droits sur le logiciel restent la propriété du Concédant. Vous n'acquérez que le droit d'utilisation décrit à l'article 3."),
            ('6. Garantie',
             "Les garanties légales s'appliquent. Le Concédant fournit des corrections et des mises à jour de sécurité dans la mesure exigée par la loi. Le fonctionnement dépend aussi du fournisseur e-mail (accès IMAP) et de l'imprimante de l'Utilisateur."),
            ('7. Responsabilité',
             "Le Concédant est pleinement responsable en cas de faute intentionnelle, de négligence grave, d'atteinte à la vie, au corps ou à la santé, et selon la loi sur la responsabilité du fait des produits. En cas de négligence légère, il n'est responsable qu'en cas de manquement à une obligation essentielle, dans la limite du dommage prévisible et typique. La sauvegarde de vos données vous incombe."),
            ('8. Marques et logiciels tiers',
             "Gmail est une marque de Google LLC. {app} n'est pas affilié à Google. Le logiciel contient des composants open source (notamment Qt for Python sous LGPL, PDFium, Pillow) soumis à leurs propres licences."),
            ('9. Dispositions finales',
             "Le droit allemand s'applique, à l'exclusion de la Convention des Nations unies sur la vente internationale de marchandises. Les dispositions impératives de protection des consommateurs de votre pays de résidence restent applicables. Si une disposition est invalide, les autres restent en vigueur."),
        ],
        'privacy': [
            ('1. Responsable',
             'Le responsable du traitement est {firma}. Contact : {email}'),
            ('2. Principe',
             "{app} fonctionne uniquement sur votre PC. Le Concédant ne reçoit ni vos e-mails ni vos identifiants : pas de télémétrie, pas de statistiques d'utilisation, pas de publicité. Seules les données décrites aux points 4 et 5 sont transmises."),
            ('3. Données sur votre PC',
             "Sont stockés uniquement localement dans le dossier %APPDATA%\\PrintPilotMail : vos identifiants (le mot de passe chiffré par Windows), l'expéditeur, l'objet et les pièces jointes des e-mails trouvés en cache, vos paramètres et votre clé de licence."),
            ('4. Connexions',
             "Le programme se connecte uniquement de façon chiffrée (SSL/TLS) directement à votre fournisseur e-mail ou, si vous le choisissez, à l'API Gmail de Google. Leurs politiques de confidentialité s'y appliquent. L'impression se fait sur votre propre imprimante. Le programme charge les images liées dans les e-mails depuis le serveur de l'expéditeur (désactivable dans les paramètres). La version du site web interroge GitHub pour les mises à jour (désactivable). Ce n'est que si vous activez l'extension Copyshop que le programme échange les commandes et l'état d'impression avec le serveur que vous avez indiqué."),
            ('5. Vérification de licence',
             "Lors de l'activation d'une licence, puis environ tous les 30 jours et lors de la libération d'un PC, le programme envoie sous forme chiffrée la clé de licence, un identifiant d'appareil calculé à partir de l'identifiant Windows (hachage) et la version du programme au serveur de licences printpilot-mail.de. Cela permet de vérifier sur combien de PC la licence est active (art. 6, par. 1, point b du RGPD). La version d'essai n'envoie pas cette requête."),
            ('6. Support et achat',
             "Si vous nous contactez par e-mail, nous utilisons vos informations uniquement pour traiter votre demande (art. 6, par. 1, point b du RGPD) et les supprimons lorsqu'elles ne sont plus nécessaires et qu'aucune obligation légale de conservation ne s'applique. En cas d'achat via un prestataire de paiement, sa politique de confidentialité s'applique également."),
            ('7. Suppression',
             '« Se déconnecter » supprime le mot de passe enregistré. Via « ? → Ouvrir le dossier de données », vous pouvez supprimer vous-même toutes les données.'),
            ('8. Vos droits',
             "Vous disposez d'un droit d'accès, de rectification, d'effacement, de limitation du traitement, d'opposition et de portabilité, ainsi que du droit d'introduire une réclamation auprès d'une autorité de contrôle."),
        ],
    },
    'es': {
        'eula_title': 'Contrato de licencia de usuario final',
        'privacy_title': 'Política de privacidad',
        'legal': 'Aviso legal',
        'stand': 'Última actualización: diciembre de {jahr}',
        'eula': [
            ('1. Ámbito',
             'Este contrato regula el uso del software {app} entre {firma} («el Licenciante») y usted («el Usuario»). Al instalar o usar el software, acepta este contrato.'),
            ('2. Versión de prueba',
             'Puede probar el software gratis y sin limitaciones durante {tage} días. Después, imprimir y guardar requieren una clave de licencia válida.'),
            ('3. Derecho de uso',
             'Con la compra de una licencia obtiene un derecho simple e intransferible de usar el software en un PC. La licencia es válida durante 1 año hasta la fecha que muestra el software y después puede renovarse previo pago; sin renovación ya no es posible imprimir ni guardar. Cada PC adicional requiere su propia licencia.'),
            ('4. Restricciones',
             'No está permitido compartir o publicar la clave de licencia, alquilar el software, eludir la comprobación de licencia ni descompilar el software, salvo que la ley lo permita expresamente.'),
            ('5. Derechos de autor',
             'Todos los derechos sobre el software pertenecen al Licenciante. Usted solo adquiere el derecho de uso descrito en el punto 3.'),
            ('6. Garantía',
             'Se aplican los derechos legales de garantía. El Licenciante ofrece correcciones y actualizaciones de seguridad en la medida exigida por la ley. El funcionamiento depende también del proveedor de correo (acceso IMAP) y de la impresora del Usuario.'),
            ('7. Responsabilidad',
             'El Licenciante responde sin límite en caso de dolo, negligencia grave, daños a la vida, la integridad física o la salud y conforme a la ley de responsabilidad por productos. En caso de negligencia leve, solo responde por el incumplimiento de obligaciones esenciales y hasta el daño típico y previsible. Usted es responsable de hacer copias de seguridad de sus datos.'),
            ('8. Marcas y software de terceros',
             'Gmail es una marca de Google LLC. {app} no está vinculado a Google. El software contiene componentes de código abierto (entre otros, Qt for Python bajo LGPL, PDFium, Pillow) sujetos a sus propias licencias.'),
            ('9. Disposiciones finales',
             'Se aplica el derecho alemán, con exclusión de la Convención de la ONU sobre la compraventa internacional de mercaderías. Las normas imperativas de protección del consumidor de su país de residencia no se ven afectadas. Si alguna disposición fuera inválida, las demás seguirán vigentes.'),
        ],
        'privacy': [
            ('1. Responsable',
             'El responsable es {firma}. Contacto: {email}'),
            ('2. Principio',
             '{app} funciona únicamente en su PC. El Licenciante no recibe ni sus correos ni sus datos de acceso: ni telemetría, ni estadísticas de uso, ni publicidad. Solo se transmiten los datos descritos en los apartados 4 y 5.'),
            ('3. Datos en su PC',
             'Solo se guardan localmente en la carpeta %APPDATA%\\PrintPilotMail: sus datos de acceso (la contraseña cifrada con Windows), remitente, asunto y adjuntos de los correos encontrados como caché, sus ajustes y su clave de licencia.'),
            ('4. Conexiones',
             'El programa se conecta solo de forma cifrada (SSL/TLS) directamente con su proveedor de correo o, si lo elige, con la API de Gmail de Google. Allí se aplica la política de privacidad de cada proveedor. Se imprime en su propia impresora. El programa carga las imágenes enlazadas de los correos desde el servidor del remitente (se puede desactivar en los ajustes). La versión de la página web consulta las actualizaciones en GitHub (se puede desactivar). Solo si activa la extensión de copistería, el programa intercambia pedidos y estado de impresión con el servidor que usted haya indicado.'),
            ('5. Comprobación de licencia',
             'Al activar una licencia, después aproximadamente cada 30 días y al liberar un PC, el programa envía de forma cifrada la clave de licencia, un identificador del equipo calculado a partir del identificador de Windows (hash) y la versión del programa al servidor de licencias printpilot-mail.de. Así se comprueba en cuántos PC está activa la licencia (art. 6.1.b del RGPD). La versión de prueba no realiza esta consulta.'),
            ('6. Soporte y compra',
             'Si nos escribe por correo, usamos sus datos solo para tramitar su consulta (art. 6.1.b RGPD) y los borramos cuando ya no sean necesarios y no existan plazos legales de conservación. Si compra a través de un proveedor de pagos, se aplica además su política de privacidad.'),
            ('7. Eliminación',
             '«Cerrar sesión» borra la contraseña guardada. Con «? → Abrir carpeta de datos» puede borrar usted mismo todos los datos.'),
            ('8. Sus derechos',
             'Tiene derecho de acceso, rectificación, supresión, limitación del tratamiento, oposición y portabilidad, así como a presentar una reclamación ante una autoridad de protección de datos.'),
        ],
    },
    'it': {
        'eula_title': "Contratto di licenza per l'utente finale",
        'privacy_title': 'Informativa sulla privacy',
        'legal': 'Note legali',
        'stand': 'Aggiornato: dicembre {jahr}',
        'eula': [
            ('1. Ambito',
             "Il presente contratto disciplina l'uso del software {app} tra {firma} («Licenziante») e te («Utente»). Installando o usando il software accetti il contratto."),
            ('2. Versione di prova',
             'Puoi provare il software gratuitamente e senza limitazioni per {tage} giorni. In seguito, stampa e salvataggio richiedono una chiave di licenza valida.'),
            ("3. Diritto d'uso",
             "Con l'acquisto di una licenza ottieni un diritto semplice e non trasferibile di usare il software su un PC. La licenza è valida 1 anno fino alla data indicata nel software e può poi essere rinnovata a pagamento; senza rinnovo non è più possibile stampare e salvare. Ogni PC aggiuntivo richiede una propria licenza."),
            ('4. Limitazioni',
             'Non è consentito cedere o pubblicare la chiave di licenza, noleggiare il software, aggirare il controllo della licenza o decompilare il software, salvo ove espressamente consentito dalla legge.'),
            ("5. Diritto d'autore",
             "Tutti i diritti sul software restano al Licenziante. Acquisisci solo il diritto d'uso descritto al punto 3."),
            ('6. Garanzia',
             "Si applicano le garanzie di legge. Il Licenziante fornisce correzioni e aggiornamenti di sicurezza nella misura richiesta dalla legge. Il funzionamento dipende anche dal provider e-mail (accesso IMAP) e dalla stampante dell'Utente."),
            ('7. Responsabilità',
             "Il Licenziante risponde senza limiti in caso di dolo, colpa grave, lesioni alla vita, al corpo o alla salute e secondo la legge sulla responsabilità del produttore. In caso di colpa lieve risponde solo per la violazione di obblighi contrattuali essenziali, entro il danno tipico e prevedibile. Il backup dei dati è responsabilità dell'Utente."),
            ('8. Marchi e software di terzi',
             'Gmail è un marchio di Google LLC. {app} non è affiliato a Google. Il software contiene componenti open source (tra cui Qt for Python con licenza LGPL, PDFium, Pillow) soggetti alle rispettive licenze.'),
            ('9. Disposizioni finali',
             "Si applica il diritto tedesco, esclusa la Convenzione ONU sulla vendita internazionale di beni. Restano salve le norme imperative a tutela dei consumatori del tuo paese di residenza. L'eventuale invalidità di una clausola non pregiudica le altre."),
        ],
        'privacy': [
            ('1. Titolare',
             'Il titolare del trattamento è {firma}. Contatto: {email}'),
            ('2. Principio',
             "{app} funziona esclusivamente sul tuo PC. Il Licenziante non riceve né le tue e-mail né i tuoi dati di accesso: nessuna telemetria, nessuna statistica d'uso, nessuna pubblicità. Vengono trasmessi solo i dati descritti ai punti 4 e 5."),
            ('3. Dati sul tuo PC',
             'Vengono salvati solo in locale nella cartella %APPDATA%\\PrintPilotMail: i dati di accesso (la password cifrata con Windows), mittente, oggetto e allegati delle e-mail trovate come cache, le impostazioni e la chiave di licenza.'),
            ('4. Connessioni',
             "Il programma si collega solo in modo cifrato (SSL/TLS) direttamente al tuo provider e-mail o, se scelto, all'API Gmail di Google. Lì valgono le rispettive informative. La stampa avviene sulla tua stampante. Il programma carica le immagini collegate nelle e-mail dal server del mittente (disattivabile nelle impostazioni). La versione del sito web cerca gli aggiornamenti su GitHub (disattivabile). Solo se attivi l’estensione copisteria, il programma scambia ordini e stato di stampa con il server da te indicato."),
            ('5. Controllo licenza',
             "All'attivazione di una licenza, poi circa ogni 30 giorni e quando si libera un PC, il programma invia in forma cifrata la chiave di licenza, un identificativo del dispositivo calcolato dall'ID di Windows (hash) e la versione del programma al server delle licenze printpilot-mail.de. Così si verifica su quanti PC è attiva la licenza (art. 6, par. 1, lett. b GDPR). La versione di prova non effettua questa richiesta."),
            ('6. Supporto e acquisto',
             'Se ci contatti via e-mail, usiamo i tuoi dati solo per gestire la richiesta (art. 6, par. 1, lett. b GDPR) e li cancelliamo quando non servono più e non vi sono obblighi legali di conservazione. Per gli acquisti tramite un fornitore di pagamenti vale anche la sua informativa.'),
            ('7. Cancellazione',
             '«Esci» elimina la password salvata. Con «? → Apri cartella dati» puoi eliminare tu stesso tutti i dati.'),
            ('8. I tuoi diritti',
             "Hai diritto di accesso, rettifica, cancellazione, limitazione del trattamento, opposizione e portabilità dei dati, nonché di presentare reclamo a un'autorità di controllo."),
        ],
    },
    'pt': {
        'eula_title': 'Contrato de licença do utilizador final',
        'privacy_title': 'Política de privacidade',
        'legal': 'Informação legal',
        'stand': 'Atualizado: dezembro de {jahr}',
        'eula': [
            ('1. Âmbito',
             'Este contrato regula a utilização do software {app} entre {firma} («Licenciante») e o utilizador («Utilizador»). Ao instalar ou utilizar o software, aceita este contrato.'),
            ('2. Versão de teste',
             'Pode testar o software gratuitamente e sem limitações durante {tage} dias. Depois disso, imprimir e guardar exigem uma chave de licença válida.'),
            ('3. Direito de utilização',
             'Com a compra de uma licença obtém um direito simples e intransmissível de utilizar o software num PC. A licença é válida por 1 ano até à data indicada no software e pode depois ser renovada mediante pagamento; sem renovação deixa de ser possível imprimir e guardar. Cada PC adicional precisa da sua própria licença.'),
            ('4. Restrições',
             'Não é permitido partilhar ou publicar a chave de licença, alugar o software, contornar a verificação da licença ou descompilar o software, salvo quando expressamente permitido por lei.'),
            ('5. Direitos de autor',
             'Todos os direitos sobre o software permanecem com o Licenciante. Adquire apenas o direito de utilização descrito no ponto 3.'),
            ('6. Garantia',
             'Aplicam-se os direitos legais de garantia. O Licenciante fornece correções e atualizações de segurança na medida exigida por lei. O funcionamento depende também do fornecedor de e-mail (acesso IMAP) e da impressora do Utilizador.'),
            ('7. Responsabilidade',
             'O Licenciante responde sem limites em caso de dolo, negligência grave, danos à vida, ao corpo ou à saúde e nos termos da lei de responsabilidade do produtor. Em caso de negligência leve, responde apenas pela violação de obrigações contratuais essenciais, até ao dano típico e previsível. A cópia de segurança dos dados é da sua responsabilidade.'),
            ('8. Marcas e software de terceiros',
             'Gmail é uma marca da Google LLC. {app} não está associado à Google. O software contém componentes de código aberto (incluindo Qt for Python sob LGPL, PDFium, Pillow) sujeitos às suas próprias licenças.'),
            ('9. Disposições finais',
             'Aplica-se a lei alemã, excluindo a Convenção da ONU sobre a compra e venda internacional de mercadorias. As normas imperativas de proteção do consumidor do seu país de residência mantêm-se. Se alguma disposição for inválida, as restantes mantêm-se em vigor.'),
        ],
        'privacy': [
            ('1. Responsável',
             'O responsável pelo tratamento é {firma}. Contacto: {email}'),
            ('2. Princípio',
             '{app} funciona apenas no seu PC. O Licenciante não recebe os seus e-mails nem os seus dados de acesso: sem telemetria, sem estatísticas de utilização, sem publicidade. Só são transmitidos os dados descritos nos pontos 4 e 5.'),
            ('3. Dados no seu PC',
             'São guardados apenas localmente na pasta %APPDATA%\\PrintPilotMail: os seus dados de acesso (a palavra-passe encriptada pelo Windows), remetente, assunto e anexos dos e-mails encontrados em cache, as suas definições e a sua chave de licença.'),
            ('4. Ligações',
             'O programa liga-se apenas de forma encriptada (SSL/TLS) diretamente ao seu fornecedor de e-mail ou, se escolher, à API do Gmail da Google. Aí aplicam-se as respetivas políticas de privacidade. A impressão é feita na sua própria impressora. O programa carrega as imagens ligadas nos e-mails a partir do servidor do remetente (pode ser desativado nas definições). A versão do site procura atualizações no GitHub (pode ser desativado). Só se ativar a extensão de reprografia é que o programa troca pedidos e estado de impressão com o servidor que indicou.'),
            ('5. Verificação da licença',
             'Ao ativar uma licença, depois cerca de 30 em 30 dias e ao libertar um PC, o programa envia de forma encriptada a chave de licença, um identificador do dispositivo calculado a partir do ID do Windows (hash) e a versão do programa ao servidor de licenças printpilot-mail.de. Assim verifica-se em quantos PCs a licença está ativa (art. 6.º, n.º 1, al. b) do RGPD). A versão de teste não faz este pedido.'),
            ('6. Suporte e compra',
             'Se nos contactar por e-mail, usamos os seus dados apenas para tratar o pedido (art. 6.º, n.º 1, al. b) do RGPD) e apagamo-los quando deixarem de ser necessários e não existirem prazos legais de conservação. Na compra através de um fornecedor de pagamentos aplica-se também a política desse fornecedor.'),
            ('7. Eliminação',
             '«Terminar sessão» apaga a palavra-passe guardada. Em «? → Abrir pasta de dados» pode apagar todos os dados.'),
            ('8. Os seus direitos',
             'Tem direito de acesso, retificação, apagamento, limitação do tratamento, oposição e portabilidade, bem como de apresentar reclamação a uma autoridade de controlo.'),
        ],
    },
    'nl': {
        'eula_title': 'Licentieovereenkomst voor eindgebruikers',
        'privacy_title': 'Privacyverklaring',
        'legal': 'Juridisch',
        'stand': 'Bijgewerkt: december {jahr}',
        'eula': [
            ('1. Toepassingsgebied',
             'Deze overeenkomst regelt het gebruik van de software {app} tussen {firma} (‘Licentiegever’) en u (‘Gebruiker’). Door de software te installeren of te gebruiken, gaat u akkoord met deze overeenkomst.'),
            ('2. Proefversie',
             'U mag de software {tage} dagen gratis en zonder beperkingen testen. Daarna zijn afdrukken en opslaan alleen mogelijk met een geldige licentiesleutel.'),
            ('3. Gebruiksrecht',
             'Met de aankoop van een licentie krijgt u een eenvoudig, niet-overdraagbaar recht om de software op één pc te gebruiken. De licentie is 1 jaar geldig tot de in de software getoonde datum en kan daarna tegen betaling worden verlengd; zonder verlenging zijn afdrukken en opslaan niet meer mogelijk. Voor elke extra pc is een eigen licentie nodig.'),
            ('4. Beperkingen',
             'Het is niet toegestaan de licentiesleutel door te geven of te publiceren, de software te verhuren, de licentiecontrole te omzeilen of de software te decompileren, tenzij de wet dit uitdrukkelijk toestaat.'),
            ('5. Auteursrecht',
             'Alle rechten op de software blijven bij de Licentiegever. U verkrijgt alleen het gebruiksrecht uit artikel 3.'),
            ('6. Garantie',
             'De wettelijke garantierechten zijn van toepassing. De Licentiegever levert foutcorrecties en beveiligingsupdates voor zover wettelijk vereist. De werking hangt ook af van de e-mailprovider (IMAP-toegang) en de printer van de Gebruiker.'),
            ('7. Aansprakelijkheid',
             'De Licentiegever is onbeperkt aansprakelijk bij opzet, grove nalatigheid, letsel aan leven, lichaam of gezondheid en op grond van de productaansprakelijkheidswet. Bij lichte nalatigheid alleen bij schending van wezenlijke contractuele verplichtingen en beperkt tot de voorzienbare, typische schade. U bent zelf verantwoordelijk voor back-ups van uw gegevens.'),
            ('8. Merken en software van derden',
             'Gmail is een merk van Google LLC. {app} is niet verbonden aan Google. De software bevat opensourcecomponenten (onder meer Qt for Python onder LGPL, PDFium, Pillow) die onder hun eigen licenties vallen.'),
            ('9. Slotbepalingen',
             'Het Duitse recht is van toepassing, met uitsluiting van het Weens Koopverdrag. Dwingende consumentenbeschermingsregels van uw woonland blijven onverminderd van kracht. Als een bepaling ongeldig is, blijven de overige bepalingen geldig.'),
        ],
        'privacy': [
            ('1. Verwerkingsverantwoordelijke',
             'Verantwoordelijk is {firma}. Contact: {email}'),
            ('2. Uitgangspunt',
             '{app} draait volledig op uw pc. De Licentiegever ontvangt noch uw e-mails noch uw inloggegevens: geen telemetrie, geen gebruiksstatistieken, geen reclame. Alleen de gegevens onder 4 en 5 worden verzonden.'),
            ('3. Gegevens op uw pc',
             'Alleen lokaal in de map %APPDATA%\\PrintPilotMail worden opgeslagen: uw inloggegevens (het wachtwoord versleuteld met Windows), afzender, onderwerp en bijlagen van gevonden e-mails als cache, uw instellingen en uw licentiesleutel.'),
            ('4. Verbindingen',
             'Het programma maakt alleen versleuteld (SSL/TLS) rechtstreeks verbinding met uw e-mailprovider of, indien gekozen, met de Gmail-API van Google. Daar geldt hun privacyverklaring. Afdrukken gebeurt op uw eigen printer. Gekoppelde afbeeldingen in e-mails laadt het programma van de server van de afzender (uit te schakelen in de instellingen). De versie van de website vraagt bij GitHub naar updates (uit te schakelen). Alleen als u de copyshop-uitbreiding inschakelt, wisselt het programma opdrachten en printstatus uit met de door u ingevoerde server.'),
            ('5. Licentiecontrole',
             'Bij het activeren van een licentie, daarna ongeveer elke 30 dagen en bij het vrijgeven van een pc stuurt het programma de licentiesleutel, een uit de Windows-ID berekende apparaat-ID (hash) en de programmaversie versleuteld naar de licentieserver printpilot-mail.de. Zo wordt gecontroleerd op hoeveel pc’s de licentie actief is (art. 6 lid 1 onder b AVG). In de proefversie vindt deze controle niet plaats.'),
            ('6. Support en aankoop',
             'Als u ons per e-mail benadert, gebruiken we uw gegevens alleen om uw vraag te behandelen (art. 6 lid 1 sub b AVG) en verwijderen we ze zodra ze niet meer nodig zijn en er geen wettelijke bewaartermijnen gelden. Bij aankoop via een betaalprovider geldt ook diens privacyverklaring.'),
            ('7. Verwijderen',
             '‘Afmelden’ verwijdert het opgeslagen wachtwoord. Via ‘? → Gegevensmap openen’ kunt u alle gegevens zelf verwijderen.'),
            ('8. Uw rechten',
             'U hebt recht op inzage, rectificatie, wissing, beperking van de verwerking, bezwaar en overdraagbaarheid, en het recht een klacht in te dienen bij een toezichthoudende autoriteit.'),
        ],
    },
    'pl': {
        'eula_title': 'Umowa licencyjna użytkownika końcowego',
        'privacy_title': 'Polityka prywatności',
        'legal': 'Informacje prawne',
        'stand': 'Stan na: grudzień {jahr}',
        'eula': [
            ('1. Zakres',
             'Niniejsza umowa reguluje korzystanie z oprogramowania {app} między {firma} („Licencjodawca”) a Tobą („Użytkownik”). Instalując lub używając oprogramowania, akceptujesz tę umowę.'),
            ('2. Wersja próbna',
             'Możesz testować oprogramowanie bezpłatnie i bez ograniczeń przez {tage} dni. Następnie drukowanie i zapisywanie wymagają ważnego klucza licencyjnego.'),
            ('3. Prawo do korzystania',
             'Zakup licencji daje Ci zwykłe, niezbywalne prawo do używania oprogramowania na jednym komputerze. Licencja jest ważna 1 rok do daty wyświetlanej w programie i może zostać później odpłatnie przedłużona; bez przedłużenia drukowanie i zapisywanie nie są już możliwe. Każdy kolejny komputer wymaga osobnej licencji.'),
            ('4. Ograniczenia',
             'Zabronione jest udostępnianie lub publikowanie klucza licencyjnego, wynajmowanie oprogramowania, obchodzenie sprawdzania licencji oraz dekompilacja, chyba że prawo wyraźnie na to zezwala.'),
            ('5. Prawa autorskie',
             'Wszelkie prawa do oprogramowania pozostają przy Licencjodawcy. Nabywasz jedynie prawo do korzystania opisane w punkcie 3.'),
            ('6. Rękojmia',
             'Obowiązują ustawowe prawa z tytułu rękojmi. Licencjodawca zapewnia poprawki błędów i aktualizacje bezpieczeństwa w zakresie wymaganym przez prawo. Działanie zależy również od dostawcy poczty (dostęp IMAP) i drukarki Użytkownika.'),
            ('7. Odpowiedzialność',
             'Licencjodawca odpowiada bez ograniczeń za winę umyślną, rażące niedbalstwo, szkody na życiu, ciele lub zdrowiu oraz na podstawie przepisów o odpowiedzialności za produkt. Przy lekkim niedbalstwie odpowiada tylko za naruszenie istotnych obowiązków umownych, do wysokości przewidywalnej, typowej szkody. Za kopie zapasowe danych odpowiadasz sam.'),
            ('8. Znaki towarowe i oprogramowanie osób trzecich',
             'Gmail jest znakiem towarowym Google LLC. {app} nie jest powiązany z Google. Oprogramowanie zawiera komponenty open source (m.in. Qt for Python na licencji LGPL, PDFium, Pillow), które podlegają własnym licencjom.'),
            ('9. Postanowienia końcowe',
             'Obowiązuje prawo niemieckie z wyłączeniem Konwencji wiedeńskiej o umowach międzynarodowej sprzedaży towarów. Bezwzględnie obowiązujące przepisy ochrony konsumentów kraju Twojego zamieszkania pozostają nienaruszone. Nieważność jednego postanowienia nie wpływa na pozostałe.'),
        ],
        'privacy': [
            ('1. Administrator',
             'Administratorem jest {firma}. Kontakt: {email}'),
            ('2. Zasada',
             '{app} działa wyłącznie na Twoim komputerze. Licencjodawca nie otrzymuje Twoich e-maili ani danych logowania: brak telemetrii, statystyk użycia i reklam. Przesyłane są tylko dane opisane w punktach 4 i 5.'),
            ('3. Dane na Twoim komputerze',
             'Lokalnie w folderze %APPDATA%\\PrintPilotMail zapisywane są tylko: dane logowania (hasło zaszyfrowane przez Windows), nadawca, temat i załączniki znalezionych wiadomości jako pamięć podręczna, Twoje ustawienia i klucz licencyjny.'),
            ('4. Połączenia',
             'Program łączy się wyłącznie w sposób szyfrowany (SSL/TLS) bezpośrednio z Twoim dostawcą poczty lub, jeśli tak wybierzesz, z interfejsem Gmail API Google. Obowiązuje tam ich polityka prywatności. Drukowanie odbywa się na Twojej drukarce. Program pobiera obrazy podlinkowane w e-mailach z serwera nadawcy (można wyłączyć w ustawieniach). Wersja ze strony internetowej sprawdza aktualizacje w serwisie GitHub (można wyłączyć). Tylko po włączeniu rozszerzenia dla punktu ksero program wymienia zlecenia i status druku z podanym przez Ciebie serwerem.'),
            ('5. Sprawdzanie licencji',
             'Przy aktywacji licencji, następnie mniej więcej co 30 dni oraz przy zwalnianiu komputera program wysyła w postaci zaszyfrowanej klucz licencyjny, identyfikator urządzenia obliczony z identyfikatora Windows (hash) i wersję programu do serwera licencji printpilot-mail.de. W ten sposób sprawdzane jest, na ilu komputerach licencja jest aktywna (art. 6 ust. 1 lit. b RODO). Wersja próbna nie wysyła tego zapytania.'),
            ('6. Pomoc i zakup',
             'Jeśli napiszesz do nas e-mail, wykorzystamy Twoje dane wyłącznie do obsługi zapytania (art. 6 ust. 1 lit. b RODO) i usuniemy je, gdy nie będą już potrzebne i nie będą obowiązywać ustawowe okresy przechowywania. Przy zakupie przez operatora płatności obowiązuje także jego polityka prywatności.'),
            ('7. Usuwanie',
             '„Wyloguj” usuwa zapisane hasło. Przez „? → Otwórz folder danych” możesz samodzielnie usunąć wszystkie dane.'),
            ('8. Twoje prawa',
             'Masz prawo dostępu, sprostowania, usunięcia, ograniczenia przetwarzania, sprzeciwu i przenoszenia danych oraz prawo do wniesienia skargi do organu nadzorczego.'),
        ],
    },
    'ru': {
        'eula_title': 'Лицензионное соглашение с конечным пользователем',
        'privacy_title': 'Политика конфиденциальности',
        'legal': 'Правовая информация',
        'stand': 'Редакция: декабрь {jahr}',
        'eula': [
            ('1. Предмет',
             'Настоящее соглашение регулирует использование программы {app} между {firma} («Лицензиар») и вами («Пользователь»). Устанавливая или используя программу, вы принимаете это соглашение.'),
            ('2. Пробная версия',
             'Вы можете бесплатно и без ограничений пользоваться программой {tage} дн. После этого для печати и сохранения нужен действительный лицензионный ключ.'),
            ('3. Право использования',
             'Покупая лицензию, вы получаете простое непередаваемое право использовать программу на одном ПК. Лицензия действует 1 год до даты, указанной в программе, и затем может быть продлена за плату; без продления печать и сохранение становятся недоступны. Для каждого дополнительного ПК нужна отдельная лицензия.'),
            ('4. Ограничения',
             'Запрещается передавать или публиковать лицензионный ключ, сдавать программу в аренду, обходить проверку лицензии или декомпилировать программу, если это прямо не разрешено законом.'),
            ('5. Авторское право',
             'Все права на программу принадлежат Лицензиару. Вы получаете только право использования, описанное в пункте 3.'),
            ('6. Гарантия',
             'Действуют предусмотренные законом гарантийные права. Лицензиар предоставляет исправления ошибок и обновления безопасности в объёме, требуемом законом. Работа программы зависит также от почтового провайдера (доступ по IMAP) и принтера Пользователя.'),
            ('7. Ответственность',
             'Лицензиар несёт неограниченную ответственность за умысел, грубую неосторожность, вред жизни, телу или здоровью, а также по закону об ответственности за продукцию. При лёгкой неосторожности — только за нарушение существенных договорных обязанностей и в пределах предсказуемого типичного ущерба. За резервное копирование данных отвечаете вы сами.'),
            ('8. Товарные знаки и стороннее ПО',
             'Gmail — товарный знак Google LLC. {app} не связан с Google. Программа содержит компоненты с открытым исходным кодом (в том числе Qt for Python по лицензии LGPL, PDFium, Pillow), на которые распространяются их собственные лицензии.'),
            ('9. Заключительные положения',
             'Применяется право Германии, за исключением Венской конвенции о договорах международной купли-продажи товаров. Императивные нормы о защите прав потребителей страны вашего проживания сохраняют силу. Недействительность отдельного положения не влияет на остальные.'),
        ],
        'privacy': [
            ('1. Ответственное лицо',
             'Ответственное лицо: {firma}. Контакт: {email}'),
            ('2. Принцип',
             '{app} работает только на вашем ПК. Лицензиар не получает ни ваших писем, ни данных для входа: никакой телеметрии, статистики использования или рекламы. Передаются только данные, описанные в пунктах 4 и 5.'),
            ('3. Данные на вашем ПК',
             'Локально в папке %APPDATA%\\PrintPilotMail хранятся только: данные для входа (пароль зашифрован средствами Windows), отправитель, тема и вложения найденных писем в виде кэша, ваши настройки и лицензионный ключ.'),
            ('4. Соединения',
             'Программа подключается только по зашифрованному соединению (SSL/TLS) напрямую к вашему почтовому провайдеру или, по вашему выбору, к Gmail API Google. Там действуют их политики конфиденциальности. Печать выполняется на вашем принтере. Связанные изображения в письмах программа загружает с сервера отправителя (можно отключить в настройках). Версия с веб-сайта запрашивает обновления на GitHub (можно отключить). Только если вы включите расширение для копицентра, программа обменивается заказами и статусом печати с указанным вами сервером.'),
            ('5. Проверка лицензии',
             'При активации лицензии, затем примерно каждые 30 дней и при освобождении ПК программа отправляет в зашифрованном виде лицензионный ключ, идентификатор устройства, вычисленный из идентификатора Windows (хеш), и версию программы на сервер лицензий printpilot-mail.de. Так проверяется, на скольких ПК активна лицензия (ст. 6 п. 1 лит. b GDPR). Пробная версия этот запрос не отправляет.'),
            ('6. Поддержка и покупка',
             'Если вы пишете нам по электронной почте, мы используем ваши данные только для ответа на запрос (ст. 6(1)(b) GDPR) и удаляем их, когда они больше не нужны и нет установленных законом сроков хранения. При покупке через платёжный сервис действует также его политика конфиденциальности.'),
            ('7. Удаление',
             '«Выйти» удаляет сохранённый пароль. Через «? → Открыть папку данных» вы можете сами удалить все данные.'),
            ('8. Ваши права',
             'Вы имеете право на доступ, исправление, удаление, ограничение обработки, возражение и переносимость данных, а также право подать жалобу в надзорный орган по защите данных.'),
        ],
    },
    'tr': {
        'eula_title': 'Son Kullanıcı Lisans Sözleşmesi',
        'privacy_title': 'Gizlilik Politikası',
        'legal': 'Yasal bilgiler',
        'stand': 'Güncelleme: Aralık {jahr}',
        'eula': [
            ('1. Kapsam',
             'Bu sözleşme, {app} yazılımının {firma} (“Lisans Veren”) ile sizin (“Kullanıcı”) aranızda kullanımını düzenler. Yazılımı kurarak veya kullanarak bu sözleşmeyi kabul etmiş olursunuz.'),
            ('2. Deneme sürümü',
             'Yazılımı {tage} gün boyunca ücretsiz ve kısıtlamasız deneyebilirsiniz. Ardından yazdırma ve kaydetme için geçerli bir lisans anahtarı gerekir.'),
            ('3. Kullanım hakkı',
             'Lisans satın alarak yazılımı bir bilgisayarda kullanmak için basit ve devredilemez bir hak edinirsiniz. Lisans, yazılımda gösterilen tarihe kadar 1 yıl geçerlidir ve ardından ücret karşılığında yenilenebilir; yenilenmezse yazdırma ve kaydetme artık mümkün değildir. Her ek bilgisayar için ayrı lisans gerekir.'),
            ('4. Kısıtlamalar',
             'Lisans anahtarını paylaşmak veya yayımlamak, yazılımı kiralamak, lisans kontrolünü atlatmak veya yazılımı yasaların açıkça izin verdiği durumlar dışında kaynak koda dönüştürmek yasaktır.'),
            ('5. Telif hakkı',
             "Yazılım üzerindeki tüm haklar Lisans Veren'e aittir. Yalnızca 3. maddede tanımlanan kullanım hakkını edinirsiniz."),
            ('6. Garanti',
             'Yasal garanti hakları geçerlidir. Lisans Veren, yasaların gerektirdiği ölçüde hata düzeltmeleri ve güvenlik güncellemeleri sağlar. Çalışma ayrıca Kullanıcının e-posta sağlayıcısına (IMAP erişimi) ve yazıcısına bağlıdır.'),
            ('7. Sorumluluk',
             'Lisans Veren; kast, ağır ihmal, hayata, vücuda veya sağlığa verilen zararlar ile ürün sorumluluğu yasası kapsamında sınırsız sorumludur. Hafif ihmalde yalnızca temel sözleşme yükümlülüklerinin ihlalinden ve öngörülebilir, tipik zararla sınırlı olarak sorumludur. Verilerinizin yedeklenmesinden siz sorumlusunuz.'),
            ('8. Markalar ve üçüncü taraf yazılımlar',
             "Gmail, Google LLC'nin markasıdır. {app} Google ile bağlantılı değildir. Yazılım, kendi lisanslarına tabi açık kaynak bileşenler (ör. LGPL lisanslı Qt for Python, PDFium, Pillow) içerir."),
            ('9. Son hükümler',
             'BM Uluslararası Mal Satımına İlişkin Sözleşmeler Hakkında Antlaşma hariç olmak üzere Alman hukuku uygulanır. İkamet ettiğiniz ülkenin emredici tüketici koruma hükümleri saklıdır. Bir hükmün geçersiz olması diğer hükümleri etkilemez.'),
        ],
        'privacy': [
            ('1. Sorumlu',
             "Veri sorumlusu {firma}'dır. İletişim: {email}"),
            ('2. İlke',
             '{app} tamamen bilgisayarınızda çalışır. Lisans Veren e-postalarınızı ve giriş bilgilerinizi almaz: telemetri, kullanım istatistiği veya reklam yoktur. Yalnızca 4. ve 5. maddelerde açıklanan veriler aktarılır.'),
            ('3. Bilgisayarınızdaki veriler',
             'Yalnızca yerel olarak %APPDATA%\\PrintPilotMail klasöründe saklanır: giriş bilgileriniz (şifre Windows ile şifrelenmiş), bulunan e-postaların göndereni, konusu ve ekleri önbellek olarak, ayarlarınız ve lisans anahtarınız.'),
            ('4. Bağlantılar',
             "Program yalnızca şifreli (SSL/TLS) olarak doğrudan e-posta sağlayıcınıza veya seçerseniz Google Gmail API'sine bağlanır. Orada ilgili sağlayıcının gizlilik politikası geçerlidir. Yazdırma kendi yazıcınızda yapılır. Program, e-postalardaki bağlantılı görselleri gönderenin sunucusundan yükler (ayarlardan kapatılabilir). Web sitesindeki sürüm güncellemeleri GitHub’da arar (kapatılabilir). Program yalnızca fotokopici eklentisini açarsanız siparişleri ve yazdırma durumunu girdiğiniz sunucuyla paylaşır."),
            ('5. Lisans kontrolü',
             'Bir lisans etkinleştirilirken, ardından yaklaşık 30 günde bir ve bir bilgisayar serbest bırakılırken program; lisans anahtarını, Windows kimliğinden hesaplanan cihaz kimliğini (hash) ve program sürümünü şifreli olarak printpilot-mail.de lisans sunucusuna gönderir. Böylece lisansın kaç bilgisayarda etkin olduğu kontrol edilir (GDPR md. 6/1-b). Deneme sürümü bu sorguyu yapmaz.'),
            ('6. Destek ve satın alma',
             'Bize e-posta yazarsanız bilgilerinizi yalnızca talebinizi işlemek için kullanırız (GDPR md. 6(1)(b)) ve artık gerekmediğinde ve yasal saklama süreleri yoksa sileriz. Bir ödeme sağlayıcısı üzerinden satın alımda onun gizlilik politikası da geçerlidir.'),
            ('7. Silme',
             '“Çıkış yap” kayıtlı şifreyi siler. “? → Veri klasörünü aç” ile tüm verileri kendiniz silebilirsiniz.'),
            ('8. Haklarınız',
             'Erişim, düzeltme, silme, işlemeyi kısıtlama, itiraz ve veri taşınabilirliği haklarına ve bir denetim makamına şikâyette bulunma hakkına sahipsiniz.'),
        ],
    },
}


def legal(code=None):
    return LEGAL.get(code or _current) or LEGAL["en"]


# ---------------------------------------------------------------------------
# Bedienungsanleitung ab Version 3.3
# ---------------------------------------------------------------------------
MANUAL.update({
    'de': [
        ('1. E-Mail-Konten einrichten', [
            'Beim ersten Start öffnet sich die Kontoeinrichtung. Später: Knopf „E-Mail-Konten …“ oben rechts oder Menü Datei.',
            'Bis zu drei Postfächer lassen sich verknüpfen (Hauptkonto, Konto 2 und Konto 3). Die Anhänge aller Konten erscheinen gemeinsam in einer Liste.',
            'Anbieter wählen (an der E-Mail-Adresse wird er meist automatisch erkannt), Adresse und Passwort eintragen, dann „Verbindung prüfen und speichern“.',
            'Gmail: Sie brauchen ein App-Passwort. Google-Konto → Sicherheit → 2-Schritt-Bestätigung einschalten → App-Passwörter → 16-stelliges Passwort kopieren.',
            'GMX und WEB.DE: vorher im Webmail unter Einstellungen → POP3/IMAP den IMAP-Zugriff erlauben.',
            'Outlook.com, Hotmail, Live und Microsoft 365: Anbieter „Microsoft“ wählen. Die Anmeldung läuft im Browser bei Microsoft, im Programm wird kein Passwort gespeichert. Bei Firmenkonten muss die IT je nach Einstellung einmalig zustimmen.',
        ]),
        ('2. Anhänge abrufen', [
            'Das Programm sucht E-Mails mit PDF-, JPEG- und PNG-Anhängen und zeigt sie in der Liste.',
            'Bilder, die direkt im Text einer E-Mail stehen und nicht als Anhang geschickt wurden, werden automatisch in einen Anhang umgewandelt. Sie erscheinen in der Liste mit dem Zusatz „(Bild im Text)“ und lassen sich wie jeder andere Anhang drucken. Sehr kleine Bilder wie Logos und Symbole werden dabei übergangen.',
            'Steht ein Bild nur als Link im Text (z. B. aus dem Browser kopiert und eingefügt), lädt das Programm es herunter und übernimmt es ebenfalls. Newsletter sind davon ausgenommen. Abschalten: Menü Einstellungen → „Verlinkte Bilder aus dem E-Mail-Text laden“.',
            '„Automatisch abrufen alle … Sek.“ hält die Liste aktuell. „E-Mails jetzt abrufen“ sucht sofort.',
            'Oben stellen Sie Zeitraum und Dateitypen ein. Das Suchfeld filtert nach Absender, Betreff oder Dateiname.',
            'Die Spalte „Konto“ zeigt, aus welchem Postfach ein Anhang stammt. Spalten lassen sich mit der Maus verschieben, die Reihenfolge bleibt gespeichert.',
        ]),
        ('3. Drucken', [
            'Zum Markieren genügt ein Klick auf die Zeile, Sie müssen nicht genau ins Kästchen treffen. Ein zweiter Klick hebt die Markierung wieder auf. „Alle auswählen“ markiert alle Einträge.',
            'Drucker, Kopien und Schwarzweiß oder Farbe wählen, dann „Markierte drucken“.',
            'Jeder Anhang wird als eigener Druckauftrag mit allen Seiten gedruckt. Seiten im Querformat werden automatisch passend gedreht.',
            '„Beidseitig drucken“: ausgeschaltet (Standard) kommt jede Seite auf ein eigenes Blatt, eingeschaltet werden Vorder- und Rückseite bedruckt, wenn der Drucker das kann.',
            'Gedruckte Einträge werden grau und bekommen in der Spalte „Gedruckt“ Datum und Uhrzeit.',
            '„Druckdialog anzeigen“ öffnet vor dem Druck das Windows-Druckfenster, z. B. für das Papierfach.',
        ]),
        ('4. Weitere Funktionen', [
            'Doppelklick öffnet die Datei in der Vorschau.',
            'Rechtsklick: Speichern unter, als gedruckt markieren, aus Liste entfernen.',
            'Entf-Taste oder „Markierte löschen“ entfernt Einträge nur aus der Liste, nicht aus dem Postfach.',
            '„Kopffeld mitdrucken“: E-Mails, deren Bilder im Text stehen, werden als ganzes Dokument mit Absender, Datum und Betreff gedruckt.',
        ]),
        ('5. Einstellungen', [
            'Menü Einstellungen: Sprache, helles oder dunkles Design, Schriftgröße.',
            '„Mit Windows starten“ startet das Programm automatisch, auf Wunsch unsichtbar im Infobereich neben der Uhr.',
            'Mit „Hinweis bei neuen Anhängen“ meldet sich das Programm, sobald neue Anhänge eingehen.',
            'Im Infobereich oder minimiert läuft das Programm besonders sparsam und gibt Arbeitsspeicher an Windows zurück.',
        ]),
        ('6. Updates', [
            'Menü ? → „Nach Updates suchen …“ prüft, ob es eine neue Version gibt. Zusätzlich sucht das Programm einmal am Tag selbst (abschaltbar über „Automatisch nach Updates suchen“).',
            'Bei einer neuen Version auf „Installieren“ klicken. Das Programm lädt das Update, beendet sich kurz und startet aktualisiert neu. Einstellungen, Konten und Lizenz bleiben erhalten.',
        ]),
        ('7. Lizenz', [
            'Sie können das Programm 14 Tage kostenlos testen.',
            'Der Lizenzstatus steht unten rechts in der Fußzeile. Über „Lizenz eingeben / kaufen …“ oder Menü Lizenz fügen Sie den Lizenzschlüssel ein und klicken auf „Aktivieren“.',
        ]),
        ('8. Datenschutz', [
            'Das Programm liest Ihre Postfächer nur. Es löscht, verschiebt oder markiert nichts.',
            'Passwörter und Microsoft-Anmeldungen werden verschlüsselt nur auf Ihrem PC gespeichert. Es werden keine Daten an den Hersteller gesendet. Die Update-Prüfung fragt nur die aktuelle Versionsnummer ab.',
        ]),
        ('9. Probleme lösen', [
            '„Anmeldung abgelehnt“: App-Passwort verwenden bzw. IMAP beim Anbieter freischalten.',
            'Microsoft-Firmenkonto mit Hinweis auf eine Freigabe: den angezeigten Link an Ihre IT weitergeben.',
            'Ein Konto meldet einen Fehler: Der Hinweis steht in der Fußzeile und unter „E-Mail-Konten …“. Die übrigen Konten laufen weiter.',
            'Kein Drucker in der Liste: Drucker zuerst in Windows einrichten und das Programm neu starten.',
            'Weitere Hilfe: Menü ? → Support kontaktieren.',
        ]),
    ],
    'en': [
        ('1. Setting up email accounts', [
            'The account setup opens on first start. Later: the “Email accounts …” button at the top right or the File menu.',
            'Up to three mailboxes can be linked (main account, account 2 and account 3). Attachments from all accounts appear together in one list.',
            'Choose your provider (usually detected automatically from the email address), enter address and password, then click “Test connection and save”.',
            'Gmail: you need an app password. Google Account → Security → turn on 2-Step Verification → App passwords → copy the 16-character password.',
            'GMX and WEB.DE: first allow IMAP access in webmail under Settings → POP3/IMAP.',
            'Outlook.com, Hotmail, Live and Microsoft 365: choose the “Microsoft” provider. You sign in to Microsoft in your browser; no password is stored in the program. For work accounts, your IT may need to approve once.',
        ]),
        ('2. Fetching attachments', [
            'The program searches for emails with PDF, JPEG and PNG attachments and shows them in the list.',
            'Pictures placed directly in the text of an email instead of being attached are automatically turned into attachments. They appear in the list marked “(image in text)” and can be printed like any other attachment. Very small pictures such as logos and icons are skipped.',
            'If a picture is only linked in the text (e.g. copied from a browser and pasted), the program downloads it and adds it too. Newsletters are excluded. To turn this off: Settings menu → “Load linked images from the email text”.',
            '“Check automatically every … s” keeps the list up to date. “Check emails now” searches immediately.',
            'At the top you set the time range and file types. The search box filters by sender, subject or file name.',
            'The “Account” column shows which mailbox an attachment came from. Columns can be rearranged by dragging; the order is remembered.',
        ]),
        ('3. Printing', [
            'To check an attachment, just click its row – you don’t have to hit the checkbox exactly. Click again to uncheck it. “Select all” checks every entry.',
            'Choose printer, copies and black & white or colour, then click “Print checked”.',
            'Each attachment is printed as its own print job with all pages. Landscape pages are rotated automatically.',
            '“Double-sided”: off (default) prints every page on its own sheet; on prints both sides if the printer supports it.',
            'Printed entries turn grey and show date and time in the “Printed” column.',
            '“Show print dialog” opens the Windows print window before printing, e.g. to choose the paper tray.',
        ]),
        ('4. More features', [
            'Double-click opens the file in the preview.',
            'Right-click: save as, mark as printed, remove from list.',
            'The Delete key or “Delete checked” only removes entries from the list, not from the mailbox.',
            '“Print email header”: emails whose images are in the text are printed as a whole document with sender, date and subject.',
        ]),
        ('5. Settings', [
            'Settings menu: language, light or dark theme, font size.',
            '“Start with Windows” starts the program automatically, optionally hidden in the notification area next to the clock.',
            'With “Notify about new attachments” the program tells you as soon as new attachments arrive.',
            'In the notification area or minimised, the program runs especially lightly and returns memory to Windows.',
        ]),
        ('6. Updates', [
            'Menu ? → “Check for updates …” checks whether a new version is available. The program also checks once a day on its own (can be turned off with “Check for updates automatically”).',
            'When a new version is available, click “Install”. The program downloads the update, closes briefly and restarts updated. Settings, accounts and licence are kept.',
        ]),
        ('7. Licence', [
            'You can try the program free for 14 days.',
            'The licence status is shown at the bottom right of the status bar. Use “Enter / buy licence …” or the Licence menu to paste your licence key and click “Activate”.',
        ]),
        ('8. Privacy', [
            'The program only reads your mailboxes. It never deletes, moves or flags anything.',
            'Passwords and Microsoft sign-ins are stored encrypted on your PC only. No data is sent to the manufacturer. The update check only asks for the current version number.',
        ]),
        ('9. Troubleshooting', [
            '“Login rejected”: use an app password or enable IMAP with your provider.',
            'Microsoft work account asking for approval: give the displayed link to your IT.',
            'An account reports an error: the message appears in the status bar and under “Email accounts …”. The other accounts keep working.',
            'No printer in the list: set up the printer in Windows first and restart the program.',
            'More help: menu ? → Contact support.',
        ]),
    ],
})
MANUAL.update({
    'fr': [
        ('1. Configurer les comptes e-mail', [
            'La configuration du compte s’ouvre au premier démarrage. Ensuite : bouton « Comptes e-mail … » en haut à droite ou menu Fichier.',
            'Jusqu’à trois boîtes aux lettres peuvent être reliées (compte principal, compte 2 et compte 3). Les pièces jointes de tous les comptes apparaissent dans une seule liste.',
            'Choisissez le fournisseur (généralement reconnu automatiquement d’après l’adresse), saisissez l’adresse et le mot de passe, puis « Tester la connexion et enregistrer ».',
            'Gmail : un mot de passe d’application est nécessaire. Compte Google → Sécurité → activer la validation en deux étapes → Mots de passe des applications.',
            'Outlook.com, Hotmail, Live et Microsoft 365 : choisissez le fournisseur « Microsoft ». La connexion se fait dans le navigateur chez Microsoft, aucun mot de passe n’est enregistré dans le programme. Pour les comptes professionnels, votre service informatique doit parfois donner son accord une fois.',
        ]),
        ('2. Relever les pièces jointes', [
            'Le programme cherche les e-mails avec des pièces jointes PDF, JPEG et PNG et les affiche dans la liste.',
            'Les images placées directement dans le texte d’un e-mail, et non jointes, sont automatiquement transformées en pièce jointe. Elles apparaissent avec la mention « (image dans le texte) » et s’impriment comme toute autre pièce jointe. Les très petites images comme les logos sont ignorées.',
            '« Relever automatiquement toutes les … s » garde la liste à jour. « Relever les e-mails » cherche immédiatement.',
            'En haut, vous réglez la période et les types de fichiers. Le champ de recherche filtre par expéditeur, objet ou nom de fichier.',
            'La colonne « Compte » indique de quelle boîte vient une pièce jointe. Les colonnes se déplacent à la souris, l’ordre est conservé.',
        ]),
        ('3. Imprimer', [
            'Pour sélectionner une pièce jointe, il suffit de cliquer sur sa ligne, inutile de viser la case. Un second clic annule la sélection. « Tout sélectionner » coche toutes les entrées.',
            'Choisissez l’imprimante, le nombre de copies et noir et blanc ou couleur, puis « Imprimer la sélection ».',
            'Chaque pièce jointe est imprimée comme une tâche séparée avec toutes ses pages. Les pages au format paysage sont tournées automatiquement.',
            '« Recto verso » : désactivé (par défaut), chaque page est imprimée sur une feuille ; activé, recto et verso sont imprimés si l’imprimante le permet.',
            'Les entrées imprimées deviennent grises et reçoivent la date et l’heure dans la colonne « Imprimé ».',
            '« Afficher la boîte d’impression » ouvre la fenêtre d’impression de Windows avant l’impression, par ex. pour le bac à papier.',
        ]),
        ('4. Autres fonctions', [
            'Un double-clic ouvre le fichier dans l’aperçu.',
            'Clic droit : enregistrer sous, marquer comme imprimé, retirer de la liste.',
            'La touche Suppr ou « Supprimer la sélection » retire les entrées de la liste seulement, pas de la boîte aux lettres.',
            '« Imprimer l’en-tête » : les e-mails dont les images sont dans le texte sont imprimés en entier avec expéditeur, date et objet.',
        ]),
        ('5. Paramètres', [
            'Menu Paramètres : langue, thème clair ou sombre, taille de police.',
            '« Démarrer avec Windows » lance le programme automatiquement, si souhaité invisible dans la zone de notification.',
            'Réduit ou dans la zone de notification, le programme fonctionne de façon très économe.',
        ]),
        ('6. Mises à jour', [
            'Menu ? → « Rechercher des mises à jour … » vérifie s’il existe une nouvelle version. Le programme vérifie aussi une fois par jour (désactivable).',
            'Pour une nouvelle version, cliquez sur « Installer ». Le programme télécharge la mise à jour, se ferme brièvement et redémarre. Paramètres, comptes et licence sont conservés.',
        ]),
        ('7. Licence', [
            'Vous pouvez tester le programme gratuitement pendant 14 jours.',
            'L’état de la licence figure en bas à droite. Via le lien de licence ou le menu Licence, collez la clé et cliquez sur « Activer ».',
        ]),
        ('8. Protection des données', [
            'Le programme lit seulement vos boîtes aux lettres. Il ne supprime, ne déplace et ne marque rien.',
            'Les mots de passe et connexions Microsoft sont enregistrés chiffrés uniquement sur votre PC. Aucune donnée n’est envoyée au fabricant. La recherche de mises à jour ne demande que le numéro de version.',
        ]),
        ('9. Résoudre les problèmes', [
            '« Connexion refusée » : utilisez un mot de passe d’application ou activez IMAP chez votre fournisseur.',
            'Compte professionnel Microsoft demandant une autorisation : transmettez le lien affiché à votre service informatique.',
            'Un compte signale une erreur : le message apparaît dans la barre d’état et sous « Comptes e-mail … ». Les autres comptes continuent de fonctionner.',
            'Aucune imprimante dans la liste : installez d’abord l’imprimante dans Windows puis redémarrez le programme.',
            'Autre aide : menu ? → Contacter le support.',
        ]),
    ],
    'es': [
        ('1. Configurar las cuentas de correo', [
            'Al iniciar por primera vez se abre la configuración de la cuenta. Después: botón «Cuentas de correo …» arriba a la derecha o menú Archivo.',
            'Se pueden vincular hasta tres buzones (cuenta principal, cuenta 2 y cuenta 3). Los adjuntos de todas las cuentas aparecen juntos en una lista.',
            'Elija el proveedor (normalmente se detecta por la dirección), introduzca dirección y contraseña y pulse «Probar conexión y guardar».',
            'Gmail: necesita una contraseña de aplicación. Cuenta de Google → Seguridad → activar la verificación en dos pasos → Contraseñas de aplicaciones.',
            'Outlook.com, Hotmail, Live y Microsoft 365: elija el proveedor «Microsoft». El inicio de sesión se hace en el navegador con Microsoft; el programa no guarda ninguna contraseña. En cuentas de empresa, su departamento de TI puede tener que aprobarlo una vez.',
        ]),
        ('2. Obtener adjuntos', [
            'El programa busca correos con adjuntos PDF, JPEG y PNG y los muestra en la lista.',
            'Las imágenes que están directamente en el texto de un correo, y no como adjunto, se convierten automáticamente en un adjunto. Aparecen con la indicación «(imagen en el texto)» y se imprimen como cualquier otro adjunto. Las imágenes muy pequeñas, como logotipos, se omiten.',
            '«Comprobar automáticamente cada … s» mantiene la lista al día. «Comprobar correo ahora» busca de inmediato.',
            'Arriba se ajustan el periodo y los tipos de archivo. El campo de búsqueda filtra por remitente, asunto o nombre de archivo.',
            'La columna «Cuenta» indica de qué buzón procede un adjunto. Las columnas se pueden mover con el ratón; el orden se guarda.',
        ]),
        ('3. Imprimir', [
            'Para marcar un adjunto basta con hacer clic en su fila, no hace falta acertar en la casilla. Otro clic lo desmarca. «Seleccionar todo» marca todas las entradas.',
            'Elija impresora, copias y blanco y negro o color, y pulse «Imprimir marcados».',
            'Cada adjunto se imprime como un trabajo independiente con todas sus páginas. Las páginas apaisadas se giran automáticamente.',
            '«Doble cara»: desactivado (predeterminado), cada página va en una hoja; activado, se imprimen ambas caras si la impresora lo permite.',
            'Las entradas impresas se vuelven grises y muestran fecha y hora en la columna «Impreso».',
            '«Mostrar diálogo de impresión» abre la ventana de impresión de Windows antes de imprimir, p. ej. para elegir la bandeja.',
        ]),
        ('4. Otras funciones', [
            'Doble clic abre el archivo en la vista previa.',
            'Clic derecho: guardar como, marcar como impreso, quitar de la lista.',
            'La tecla Supr o «Eliminar marcados» quita entradas solo de la lista, no del buzón.',
            '«Imprimir encabezado»: los correos con imágenes en el texto se imprimen completos con remitente, fecha y asunto.',
        ]),
        ('5. Ajustes', [
            'Menú Ajustes: idioma, tema claro u oscuro, tamaño de letra.',
            '«Iniciar con Windows» abre el programa automáticamente, si se desea oculto en el área de notificación.',
            'Minimizado o en el área de notificación, el programa consume muy pocos recursos.',
        ]),
        ('6. Actualizaciones', [
            'Menú ? → «Buscar actualizaciones …» comprueba si hay una versión nueva. Además, el programa lo comprueba una vez al día (se puede desactivar).',
            'Si hay una versión nueva, pulse «Instalar». El programa descarga la actualización, se cierra un momento y se reinicia. Ajustes, cuentas y licencia se conservan.',
        ]),
        ('7. Licencia', [
            'Puede probar el programa gratis durante 14 días.',
            'El estado de la licencia aparece abajo a la derecha. Con el enlace de licencia o el menú Licencia, pegue la clave y pulse «Activar».',
        ]),
        ('8. Privacidad', [
            'El programa solo lee sus buzones. No borra, mueve ni marca nada.',
            'Las contraseñas y los inicios de sesión de Microsoft se guardan cifrados solo en su PC. No se envía ningún dato al fabricante. La búsqueda de actualizaciones solo consulta el número de versión.',
        ]),
        ('9. Solución de problemas', [
            '«Inicio de sesión rechazado»: use una contraseña de aplicación o active IMAP en su proveedor.',
            'Cuenta de empresa de Microsoft que pide aprobación: entregue el enlace mostrado a su departamento de TI.',
            'Una cuenta muestra un error: el aviso aparece en la barra de estado y en «Cuentas de correo …». Las demás cuentas siguen funcionando.',
            'No aparece ninguna impresora: configúrela primero en Windows y reinicie el programa.',
            'Más ayuda: menú ? → Contactar con soporte.',
        ]),
    ],
    'it': [
        ('1. Configurare gli account e-mail', [
            'Al primo avvio si apre la configurazione dell’account. In seguito: pulsante «Account e-mail …» in alto a destra o menu File.',
            'Si possono collegare fino a tre caselle (account principale, account 2 e account 3). Gli allegati di tutti gli account compaiono insieme in un’unica lista.',
            'Scegliete il provider (di solito riconosciuto dall’indirizzo), inserite indirizzo e password e cliccate «Verifica connessione e salva».',
            'Gmail: serve una password per le app. Account Google → Sicurezza → attivare la verifica in due passaggi → Password per le app.',
            'Outlook.com, Hotmail, Live e Microsoft 365: scegliete il provider «Microsoft». L’accesso avviene nel browser presso Microsoft; il programma non salva alcuna password. Per gli account aziendali l’IT potrebbe dover approvare una volta.',
        ]),
        ('2. Scaricare gli allegati', [
            'Il programma cerca le e-mail con allegati PDF, JPEG e PNG e le mostra nella lista.',
            'Le immagini inserite direttamente nel testo di un’e-mail, e non allegate, vengono trasformate automaticamente in allegato. Compaiono con la dicitura «(immagine nel testo)» e si stampano come qualsiasi altro allegato. Le immagini molto piccole, come i loghi, vengono ignorate.',
            '«Controlla automaticamente ogni … s» mantiene la lista aggiornata. «Controlla e-mail ora» cerca subito.',
            'In alto impostate periodo e tipi di file. Il campo di ricerca filtra per mittente, oggetto o nome del file.',
            'La colonna «Account» indica da quale casella proviene un allegato. Le colonne si spostano con il mouse e l’ordine viene salvato.',
        ]),
        ('3. Stampare', [
            'Per selezionare un allegato basta cliccare sulla riga, non serve centrare la casella. Un secondo clic toglie la selezione. «Seleziona tutto» seleziona tutte le voci.',
            'Scegliete stampante, copie e bianco e nero o colore, poi «Stampa selezionati».',
            'Ogni allegato viene stampato come lavoro separato con tutte le pagine. Le pagine orizzontali vengono ruotate automaticamente.',
            '«Fronte/retro»: disattivato (predefinito) ogni pagina su un foglio; attivato stampa su entrambi i lati, se la stampante lo supporta.',
            'Le voci stampate diventano grigie e mostrano data e ora nella colonna «Stampato».',
            '«Mostra finestra di stampa» apre la finestra di stampa di Windows prima di stampare, ad es. per il cassetto della carta.',
        ]),
        ('4. Altre funzioni', [
            'Il doppio clic apre il file nell’anteprima.',
            'Clic destro: salva con nome, segna come stampato, rimuovi dalla lista.',
            'Il tasto Canc o «Elimina selezionati» toglie le voci solo dalla lista, non dalla casella.',
            '«Stampa intestazione»: le e-mail con immagini nel testo vengono stampate intere con mittente, data e oggetto.',
        ]),
        ('5. Impostazioni', [
            'Menu Impostazioni: lingua, tema chiaro o scuro, dimensione del carattere.',
            '«Avvia con Windows» apre il programma automaticamente, se desiderato nascosto nell’area di notifica.',
            'Ridotto a icona o nell’area di notifica, il programma usa pochissime risorse.',
        ]),
        ('6. Aggiornamenti', [
            'Menu ? → «Cerca aggiornamenti …» verifica se c’è una nuova versione. Inoltre il programma controlla una volta al giorno (disattivabile).',
            'Per una nuova versione cliccate «Installa». Il programma scarica l’aggiornamento, si chiude brevemente e si riavvia. Impostazioni, account e licenza restano invariati.',
        ]),
        ('7. Licenza', [
            'Potete provare il programma gratuitamente per 14 giorni.',
            'Lo stato della licenza è in basso a destra. Tramite il link della licenza o il menu Licenza incollate la chiave e cliccate «Attiva».',
        ]),
        ('8. Privacy', [
            'Il programma legge soltanto le vostre caselle. Non elimina, sposta o contrassegna nulla.',
            'Password e accessi Microsoft sono salvati cifrati solo sul vostro PC. Nessun dato viene inviato al produttore. La ricerca di aggiornamenti chiede solo il numero di versione.',
        ]),
        ('9. Risoluzione dei problemi', [
            '«Accesso rifiutato»: usate una password per le app o attivate IMAP presso il provider.',
            'Account aziendale Microsoft che chiede un’approvazione: inoltrate il link mostrato al vostro reparto IT.',
            'Un account segnala un errore: il messaggio compare nella barra di stato e in «Account e-mail …». Gli altri account continuano a funzionare.',
            'Nessuna stampante nella lista: configurate prima la stampante in Windows e riavviate il programma.',
            'Altro aiuto: menu ? → Contatta il supporto.',
        ]),
    ],
    'pt': [
        ('1. Configurar as contas de e-mail', [
            'No primeiro arranque abre-se a configuração da conta. Depois: botão «Contas de e-mail …» em cima à direita ou menu Ficheiro.',
            'Podem ser ligadas até três caixas de correio (conta principal, conta 2 e conta 3). Os anexos de todas as contas aparecem juntos numa lista.',
            'Escolha o fornecedor (normalmente reconhecido pelo endereço), introduza endereço e palavra-passe e clique em «Testar ligação e guardar».',
            'Gmail: precisa de uma palavra-passe de aplicação. Conta Google → Segurança → ativar a verificação em dois passos → Palavras-passe de aplicações.',
            'Outlook.com, Hotmail, Live e Microsoft 365: escolha o fornecedor «Microsoft». O início de sessão é feito no navegador junto da Microsoft; o programa não guarda nenhuma palavra-passe. Em contas empresariais, a equipa de TI pode ter de aprovar uma vez.',
        ]),
        ('2. Obter anexos', [
            'O programa procura e-mails com anexos PDF, JPEG e PNG e mostra-os na lista.',
            'As imagens colocadas diretamente no texto de um e-mail, e não anexadas, são automaticamente convertidas num anexo. Aparecem com a indicação «(imagem no texto)» e imprimem-se como qualquer outro anexo. Imagens muito pequenas, como logótipos, são ignoradas.',
            '«Verificar automaticamente a cada … s» mantém a lista atualizada. «Verificar e-mails agora» procura de imediato.',
            'Em cima define o período e os tipos de ficheiro. O campo de pesquisa filtra por remetente, assunto ou nome do ficheiro.',
            'A coluna «Conta» mostra de que caixa vem cada anexo. As colunas podem ser movidas com o rato; a ordem é guardada.',
        ]),
        ('3. Imprimir', [
            'Para assinalar um anexo basta clicar na linha, não é preciso acertar na caixa. Um segundo clique retira a marca. «Selecionar tudo» assinala todas as entradas.',
            'Escolha impressora, cópias e preto e branco ou cor, e clique em «Imprimir assinalados».',
            'Cada anexo é impresso como um trabalho separado com todas as páginas. As páginas em paisagem são rodadas automaticamente.',
            '«Frente e verso»: desligado (predefinição), cada página numa folha; ligado, imprime dos dois lados se a impressora o suportar.',
            'As entradas impressas ficam cinzentas e mostram data e hora na coluna «Impresso».',
            '«Mostrar caixa de impressão» abre a janela de impressão do Windows antes de imprimir, p. ex. para o tabuleiro de papel.',
        ]),
        ('4. Outras funções', [
            'Duplo clique abre o ficheiro na pré-visualização.',
            'Clique direito: guardar como, marcar como impresso, remover da lista.',
            'A tecla Delete ou «Eliminar assinalados» remove entradas apenas da lista, não da caixa de correio.',
            '«Imprimir cabeçalho»: e-mails com imagens no texto são impressos por inteiro com remetente, data e assunto.',
        ]),
        ('5. Definições', [
            'Menu Definições: idioma, tema claro ou escuro, tamanho da letra.',
            '«Iniciar com o Windows» abre o programa automaticamente, se desejado oculto na área de notificação.',
            'Minimizado ou na área de notificação, o programa usa muito poucos recursos.',
        ]),
        ('6. Atualizações', [
            'Menu ? → «Procurar atualizações …» verifica se existe uma versão nova. O programa verifica também uma vez por dia (pode ser desativado).',
            'Se houver uma versão nova, clique em «Instalar». O programa descarrega a atualização, fecha-se brevemente e reinicia. Definições, contas e licença mantêm-se.',
        ]),
        ('7. Licença', [
            'Pode experimentar o programa gratuitamente durante 14 dias.',
            'O estado da licença aparece em baixo à direita. Através da ligação da licença ou do menu Licença, cole a chave e clique em «Ativar».',
        ]),
        ('8. Privacidade', [
            'O programa apenas lê as suas caixas de correio. Não apaga, move nem marca nada.',
            'Palavras-passe e inícios de sessão da Microsoft são guardados cifrados apenas no seu PC. Não são enviados dados ao fabricante. A procura de atualizações só consulta o número da versão.',
        ]),
        ('9. Resolução de problemas', [
            '«Início de sessão recusado»: use uma palavra-passe de aplicação ou ative o IMAP no fornecedor.',
            'Conta empresarial Microsoft que pede aprovação: envie a ligação mostrada à sua equipa de TI.',
            'Uma conta indica um erro: a mensagem aparece na barra de estado e em «Contas de e-mail …». As outras contas continuam a funcionar.',
            'Nenhuma impressora na lista: configure primeiro a impressora no Windows e reinicie o programa.',
            'Mais ajuda: menu ? → Contactar suporte.',
        ]),
    ],
    'nl': [
        ('1. E-mailaccounts instellen', [
            'Bij de eerste start opent het instellen van het account. Later: knop „E-mailaccounts …” rechtsboven of menu Bestand.',
            'Er kunnen tot drie mailboxen worden gekoppeld (hoofdaccount, account 2 en account 3). De bijlagen van alle accounts staan samen in één lijst.',
            'Kies de provider (meestal automatisch herkend aan het adres), vul adres en wachtwoord in en klik op „Verbinding testen en opslaan”.',
            'Gmail: u hebt een app-wachtwoord nodig. Google-account → Beveiliging → verificatie in twee stappen inschakelen → App-wachtwoorden.',
            'Outlook.com, Hotmail, Live en Microsoft 365: kies de provider „Microsoft”. U meldt zich in de browser aan bij Microsoft; het programma slaat geen wachtwoord op. Bij zakelijke accounts moet de IT-afdeling soms eenmalig toestemming geven.',
        ]),
        ('2. Bijlagen ophalen', [
            'Het programma zoekt e-mails met PDF-, JPEG- en PNG-bijlagen en toont ze in de lijst.',
            'Afbeeldingen die direct in de tekst van een e-mail staan en niet als bijlage zijn verstuurd, worden automatisch omgezet in een bijlage. Ze staan in de lijst met „(afbeelding in tekst)” en kunnen worden afgedrukt zoals elke andere bijlage. Heel kleine afbeeldingen zoals logo’s worden overgeslagen.',
            '„Automatisch ophalen elke … s” houdt de lijst actueel. „Nu e-mails ophalen” zoekt meteen.',
            'Bovenaan stelt u periode en bestandstypen in. Het zoekveld filtert op afzender, onderwerp of bestandsnaam.',
            'De kolom „Account” toont uit welke mailbox een bijlage komt. Kolommen kunt u met de muis verslepen; de volgorde blijft bewaard.',
        ]),
        ('3. Afdrukken', [
            'Om een bijlage aan te vinken volstaat een klik op de regel; u hoeft het vakje niet precies te raken. Nog een klik haalt het vinkje weg. „Alles selecteren” vinkt alle regels aan.',
            'Kies printer, aantal kopieën en zwart-wit of kleur, en klik op „Aangevinkte afdrukken”.',
            'Elke bijlage wordt als aparte afdruktaak met alle pagina’s afgedrukt. Liggende pagina’s worden automatisch gedraaid.',
            '„Dubbelzijdig”: uit (standaard) komt elke pagina op een eigen vel; aan worden voor- en achterkant bedrukt als de printer dat kan.',
            'Afgedrukte regels worden grijs en krijgen datum en tijd in de kolom „Afgedrukt”.',
            '„Afdrukvenster tonen” opent vóór het afdrukken het Windows-afdrukvenster, bijv. voor de papierlade.',
        ]),
        ('4. Overige functies', [
            'Dubbelklikken opent het bestand in het voorbeeld.',
            'Rechtsklikken: opslaan als, als afgedrukt markeren, uit lijst verwijderen.',
            'De Delete-toets of „Aangevinkte verwijderen” haalt regels alleen uit de lijst, niet uit de mailbox.',
            '„Kopregels mee afdrukken”: e-mails met afbeeldingen in de tekst worden als geheel afgedrukt met afzender, datum en onderwerp.',
        ]),
        ('5. Instellingen', [
            'Menu Instellingen: taal, licht of donker thema, lettergrootte.',
            '„Starten met Windows” start het programma automatisch, desgewenst onzichtbaar in het systeemvak.',
            'Geminimaliseerd of in het systeemvak gebruikt het programma zeer weinig bronnen.',
        ]),
        ('6. Updates', [
            'Menu ? → „Naar updates zoeken …” controleert of er een nieuwe versie is. Daarnaast controleert het programma dit eenmaal per dag (uit te schakelen).',
            'Bij een nieuwe versie klikt u op „Installeren”. Het programma downloadt de update, sluit kort af en start bijgewerkt opnieuw. Instellingen, accounts en licentie blijven behouden.',
        ]),
        ('7. Licentie', [
            'U kunt het programma 14 dagen gratis uitproberen.',
            'De licentiestatus staat rechtsonder. Via de licentielink of het menu Licentie plakt u de sleutel en klikt u op „Activeren”.',
        ]),
        ('8. Privacy', [
            'Het programma leest uw mailboxen alleen. Het verwijdert, verplaatst of markeert niets.',
            'Wachtwoorden en Microsoft-aanmeldingen worden versleuteld alleen op uw pc opgeslagen. Er worden geen gegevens naar de fabrikant gestuurd. De updatecontrole vraagt alleen het versienummer op.',
        ]),
        ('9. Problemen oplossen', [
            '„Aanmelding geweigerd”: gebruik een app-wachtwoord of schakel IMAP in bij uw provider.',
            'Zakelijk Microsoft-account dat om goedkeuring vraagt: geef de getoonde link door aan uw IT-afdeling.',
            'Een account meldt een fout: de melding staat in de statusbalk en onder „E-mailaccounts …”. De andere accounts werken gewoon door.',
            'Geen printer in de lijst: richt de printer eerst in Windows in en start het programma opnieuw.',
            'Meer hulp: menu ? → Contact met support.',
        ]),
    ],
    'pl': [
        ('1. Konfiguracja kont e-mail', [
            'Przy pierwszym uruchomieniu otwiera się konfiguracja konta. Później: przycisk „Konta e-mail …” w prawym górnym rogu lub menu Plik.',
            'Można połączyć do trzech skrzynek (konto główne, konto 2 i konto 3). Załączniki ze wszystkich kont pojawiają się razem na jednej liście.',
            'Wybierz dostawcę (zwykle rozpoznawany automatycznie po adresie), wpisz adres i hasło, a następnie „Sprawdź połączenie i zapisz”.',
            'Gmail: potrzebne jest hasło aplikacji. Konto Google → Bezpieczeństwo → włącz weryfikację dwuetapową → Hasła do aplikacji.',
            'Outlook.com, Hotmail, Live i Microsoft 365: wybierz dostawcę „Microsoft”. Logowanie odbywa się w przeglądarce u Microsoft; program nie zapisuje hasła. W przypadku kont firmowych dział IT może musieć jednorazowo wyrazić zgodę.',
        ]),
        ('2. Pobieranie załączników', [
            'Program wyszukuje wiadomości z załącznikami PDF, JPEG i PNG i pokazuje je na liście.',
            'Obrazy umieszczone bezpośrednio w treści wiadomości, a nie jako załącznik, są automatycznie zamieniane na załącznik. Pojawiają się z dopiskiem „(obraz w treści)” i drukuje się je jak każdy inny załącznik. Bardzo małe obrazy, np. logo, są pomijane.',
            '„Sprawdzaj automatycznie co … s” utrzymuje listę aktualną. „Sprawdź pocztę teraz” wyszukuje od razu.',
            'U góry ustawiasz okres i typy plików. Pole wyszukiwania filtruje po nadawcy, temacie lub nazwie pliku.',
            'Kolumna „Konto” pokazuje, z której skrzynki pochodzi załącznik. Kolumny można przesuwać myszą; kolejność jest zapamiętywana.',
        ]),
        ('3. Drukowanie', [
            'Aby zaznaczyć załącznik, wystarczy kliknąć jego wiersz – nie trzeba trafiać dokładnie w pole. Kolejne kliknięcie usuwa zaznaczenie. „Zaznacz wszystko” zaznacza wszystkie pozycje.',
            'Wybierz drukarkę, liczbę kopii oraz druk czarno-biały lub kolorowy i kliknij „Drukuj zaznaczone”.',
            'Każdy załącznik jest drukowany jako osobne zadanie ze wszystkimi stronami. Strony w poziomie są automatycznie obracane.',
            '„Dwustronnie”: wyłączone (domyślnie) każda strona na osobnym arkuszu; włączone drukuje obie strony, jeśli drukarka to obsługuje.',
            'Wydrukowane pozycje stają się szare i otrzymują datę i godzinę w kolumnie „Wydrukowano”.',
            '„Pokaż okno drukowania” otwiera przed drukiem okno drukowania Windows, np. aby wybrać podajnik.',
        ]),
        ('4. Inne funkcje', [
            'Dwukrotne kliknięcie otwiera plik w podglądzie.',
            'Prawy przycisk myszy: zapisz jako, oznacz jako wydrukowane, usuń z listy.',
            'Klawisz Delete lub „Usuń zaznaczone” usuwa pozycje tylko z listy, nie ze skrzynki.',
            '„Drukuj nagłówek”: wiadomości z obrazami w treści są drukowane w całości z nadawcą, datą i tematem.',
        ]),
        ('5. Ustawienia', [
            'Menu Ustawienia: język, jasny lub ciemny motyw, wielkość czcionki.',
            '„Uruchamiaj z Windows” uruchamia program automatycznie, na życzenie niewidocznie w obszarze powiadomień.',
            'Zminimalizowany lub w obszarze powiadomień program zużywa bardzo mało zasobów.',
        ]),
        ('6. Aktualizacje', [
            'Menu ? → „Sprawdź aktualizacje …” sprawdza, czy jest nowa wersja. Program sprawdza to też raz dziennie (można wyłączyć).',
            'Gdy jest nowa wersja, kliknij „Zainstaluj”. Program pobiera aktualizację, na chwilę się zamyka i uruchamia ponownie. Ustawienia, konta i licencja pozostają bez zmian.',
        ]),
        ('7. Licencja', [
            'Możesz bezpłatnie testować program przez 14 dni.',
            'Stan licencji widać w prawym dolnym rogu. Przez link licencji lub menu Licencja wklej klucz i kliknij „Aktywuj”.',
        ]),
        ('8. Prywatność', [
            'Program tylko czyta Twoje skrzynki. Niczego nie usuwa, nie przenosi ani nie oznacza.',
            'Hasła i logowania Microsoft są zapisywane w postaci zaszyfrowanej wyłącznie na Twoim komputerze. Żadne dane nie są wysyłane do producenta. Sprawdzanie aktualizacji pobiera tylko numer wersji.',
        ]),
        ('9. Rozwiązywanie problemów', [
            '„Logowanie odrzucone”: użyj hasła aplikacji lub włącz IMAP u dostawcy.',
            'Firmowe konto Microsoft wymagające zgody: przekaż wyświetlony link do działu IT.',
            'Konto zgłasza błąd: komunikat pojawia się na pasku stanu i w „Konta e-mail …”. Pozostałe konta działają dalej.',
            'Brak drukarki na liście: najpierw skonfiguruj drukarkę w Windows i uruchom program ponownie.',
            'Dalsza pomoc: menu ? → Kontakt z pomocą.',
        ]),
    ],
    'ru': [
        ('1. Настройка почтовых ящиков', [
            'При первом запуске открывается настройка учётной записи. Позже: кнопка «Почтовые ящики …» справа вверху или меню «Файл».',
            'Можно подключить до трёх почтовых ящиков (основной, ящик 2 и ящик 3). Вложения из всех ящиков отображаются в одном списке.',
            'Выберите провайдера (обычно определяется по адресу автоматически), введите адрес и пароль и нажмите «Проверить подключение и сохранить».',
            'Gmail: нужен пароль приложения. Аккаунт Google → Безопасность → включить двухэтапную аутентификацию → Пароли приложений.',
            'Outlook.com, Hotmail, Live и Microsoft 365: выберите провайдера «Microsoft». Вход выполняется в браузере на сайте Microsoft, программа не хранит пароль. Для рабочих учётных записей ИТ-отделу может потребоваться один раз дать согласие.',
        ]),
        ('2. Получение вложений', [
            'Программа ищет письма с вложениями PDF, JPEG и PNG и показывает их в списке.',
            'Изображения, вставленные прямо в текст письма, а не прикреплённые как вложение, автоматически превращаются во вложение. Они отмечены в списке как «(изображение в тексте)» и печатаются как обычные вложения. Очень маленькие изображения, например логотипы, пропускаются.',
            '«Проверять автоматически каждые … с» поддерживает список в актуальном состоянии. «Проверить почту» ищет сразу.',
            'Вверху задаются период и типы файлов. Поле поиска фильтрует по отправителю, теме или имени файла.',
            'Столбец «Ящик» показывает, из какого ящика пришло вложение. Столбцы можно перетаскивать мышью, порядок сохраняется.',
        ]),
        ('3. Печать', [
            'Чтобы отметить вложение, достаточно щёлкнуть по строке — не нужно точно попадать в флажок. Повторный щелчок снимает отметку. «Выбрать все» отмечает все строки.',
            'Выберите принтер, число копий и чёрно-белую или цветную печать, затем нажмите «Печать отмеченных».',
            'Каждое вложение печатается отдельным заданием со всеми страницами. Альбомные страницы поворачиваются автоматически.',
            '«Двусторонняя печать»: выключено (по умолчанию) — каждая страница на отдельном листе; включено — печать с двух сторон, если принтер это умеет.',
            'Напечатанные строки становятся серыми, в столбце «Напечатано» появляются дата и время.',
            '«Показывать окно печати» открывает окно печати Windows перед печатью, например для выбора лотка.',
        ]),
        ('4. Другие функции', [
            'Двойной щелчок открывает файл в предпросмотре.',
            'Правый щелчок: сохранить как, отметить как напечатанное, убрать из списка.',
            'Клавиша Delete или «Удалить отмеченные» убирает строки только из списка, но не из почтового ящика.',
            '«Печатать заголовок»: письма с изображениями в тексте печатаются целиком с отправителем, датой и темой.',
        ]),
        ('5. Настройки', [
            'Меню «Настройки»: язык, светлая или тёмная тема, размер шрифта.',
            '«Запускать вместе с Windows» запускает программу автоматически, при желании скрыто в области уведомлений.',
            'В свёрнутом виде или в области уведомлений программа расходует очень мало ресурсов.',
        ]),
        ('6. Обновления', [
            'Меню ? → «Проверить обновления …» проверяет, есть ли новая версия. Кроме того, программа проверяет это раз в день (можно отключить).',
            'Если есть новая версия, нажмите «Установить». Программа загрузит обновление, ненадолго закроется и запустится снова. Настройки, ящики и лицензия сохраняются.',
        ]),
        ('7. Лицензия', [
            'Программу можно бесплатно опробовать в течение 14 дней.',
            'Состояние лицензии отображается справа внизу. Через ссылку лицензии или меню «Лицензия» вставьте ключ и нажмите «Активировать».',
        ]),
        ('8. Конфиденциальность', [
            'Программа только читает ваши почтовые ящики. Она ничего не удаляет, не перемещает и не помечает.',
            'Пароли и входы Microsoft хранятся в зашифрованном виде только на вашем ПК. Производителю никакие данные не передаются. При проверке обновлений запрашивается только номер версии.',
        ]),
        ('9. Устранение проблем', [
            '«Вход отклонён»: используйте пароль приложения или включите IMAP у провайдера.',
            'Рабочая учётная запись Microsoft требует согласия: передайте показанную ссылку в ИТ-отдел.',
            'Ящик сообщает об ошибке: сообщение видно в строке состояния и в «Почтовые ящики …». Остальные ящики продолжают работать.',
            'Нет принтера в списке: сначала настройте принтер в Windows и перезапустите программу.',
            'Дополнительная помощь: меню ? → Связаться с поддержкой.',
        ]),
    ],
    'tr': [
        ('1. E-posta hesaplarını ayarlama', [
            'İlk başlatmada hesap kurulumu açılır. Daha sonra: sağ üstteki „E-posta hesapları …” düğmesi veya Dosya menüsü.',
            'En fazla üç posta kutusu bağlanabilir (ana hesap, hesap 2 ve hesap 3). Tüm hesapların ekleri tek bir listede birlikte görünür.',
            'Sağlayıcıyı seçin (genellikle adresten otomatik tanınır), adresi ve parolayı girin, ardından „Bağlantıyı test et ve kaydet”e tıklayın.',
            'Gmail: bir uygulama şifresi gerekir. Google Hesabı → Güvenlik → 2 adımlı doğrulamayı açın → Uygulama şifreleri.',
            'Outlook.com, Hotmail, Live ve Microsoft 365: „Microsoft” sağlayıcısını seçin. Oturum tarayıcıda Microsoft’ta açılır; program parola saklamaz. Kurumsal hesaplarda BT ekibinin bir kez onay vermesi gerekebilir.',
        ]),
        ('2. Ekleri alma', [
            'Program PDF, JPEG ve PNG eki olan e-postaları arar ve listede gösterir.',
            'E-postanın metninde doğrudan yer alan ve ek olarak gönderilmemiş resimler otomatik olarak eke dönüştürülür. Listede „(metindeki resim)” notuyla görünür ve diğer ekler gibi yazdırılır. Logolar gibi çok küçük resimler atlanır.',
            '„Otomatik olarak her … sn” listeyi güncel tutar. „E-postaları şimdi al” hemen arar.',
            'Üst kısımda zaman aralığını ve dosya türlerini ayarlarsınız. Arama kutusu gönderene, konuya veya dosya adına göre süzer.',
            '„Hesap” sütunu bir ekin hangi posta kutusundan geldiğini gösterir. Sütunlar fareyle taşınabilir; sıra kaydedilir.',
        ]),
        ('3. Yazdırma', [
            'Bir eki işaretlemek için satırına tıklamanız yeterlidir, kutuyu tam tutturmanız gerekmez. İkinci tıklama işareti kaldırır. „Tümünü seç” tüm satırları işaretler.',
            'Yazıcıyı, kopya sayısını ve siyah beyaz ya da renkli baskıyı seçin, ardından „İşaretlileri yazdır”a tıklayın.',
            'Her ek, tüm sayfalarıyla ayrı bir yazdırma işi olarak basılır. Yatay sayfalar otomatik olarak döndürülür.',
            '„Çift taraflı”: kapalı (varsayılan) her sayfa ayrı bir kağıda; açık, yazıcı destekliyorsa iki yüze de basılır.',
            'Yazdırılan satırlar griye döner ve „Yazdırıldı” sütununda tarih ve saat görünür.',
            '„Yazdırma penceresini göster” yazdırmadan önce Windows yazdırma penceresini açar, örneğin kağıt tepsisi için.',
        ]),
        ('4. Diğer işlevler', [
            'Çift tıklama dosyayı önizlemede açar.',
            'Sağ tıklama: farklı kaydet, yazdırıldı olarak işaretle, listeden kaldır.',
            'Delete tuşu veya „İşaretlileri sil” satırları yalnızca listeden kaldırır, posta kutusundan değil.',
            '„Başlığı da yazdır”: metninde resim olan e-postalar gönderen, tarih ve konuyla birlikte bütün olarak yazdırılır.',
        ]),
        ('5. Ayarlar', [
            'Ayarlar menüsü: dil, açık veya koyu tema, yazı boyutu.',
            '„Windows ile başlat” programı otomatik başlatır, istenirse bildirim alanında gizli olarak.',
            'Simge durumunda veya bildirim alanında program çok az kaynak kullanır.',
        ]),
        ('6. Güncellemeler', [
            'Menü ? → „Güncellemeleri denetle …” yeni bir sürüm olup olmadığını kontrol eder. Program ayrıca günde bir kez kendisi kontrol eder (kapatılabilir).',
            'Yeni bir sürüm varsa „Yükle”ye tıklayın. Program güncellemeyi indirir, kısa süre kapanır ve güncellenmiş olarak yeniden başlar. Ayarlar, hesaplar ve lisans korunur.',
        ]),
        ('7. Lisans', [
            'Programı 14 gün ücretsiz deneyebilirsiniz.',
            'Lisans durumu sağ altta görünür. Lisans bağlantısı veya Lisans menüsü üzerinden anahtarı yapıştırın ve „Etkinleştir”e tıklayın.',
        ]),
        ('8. Gizlilik', [
            'Program posta kutularınızı yalnızca okur. Hiçbir şeyi silmez, taşımaz veya işaretlemez.',
            'Parolalar ve Microsoft oturumları şifrelenmiş olarak yalnızca bilgisayarınızda saklanır. Üreticiye hiçbir veri gönderilmez. Güncelleme denetimi yalnızca sürüm numarasını sorar.',
        ]),
        ('9. Sorun giderme', [
            '„Oturum açma reddedildi”: bir uygulama şifresi kullanın veya sağlayıcınızda IMAP’i etkinleştirin.',
            'Onay isteyen kurumsal Microsoft hesabı: gösterilen bağlantıyı BT ekibinize iletin.',
            'Bir hesap hata bildiriyor: mesaj durum çubuğunda ve „E-posta hesapları …” altında görünür. Diğer hesaplar çalışmaya devam eder.',
            'Listede yazıcı yok: önce yazıcıyı Windows’ta kurun ve programı yeniden başlatın.',
            'Daha fazla yardım: menü ? → Destekle iletişime geç.',
        ]),
    ],
})

# Ab 3.5: weitere Dateiformate, Listen-/Druckoptionen in den Einstellungen
_FMT = {
    'de': 'Das Programm sucht E-Mails mit Anhängen im Format PDF, JPEG, PNG, TIFF (auch mehrseitige Scans), GIF, BMP und WebP und zeigt sie in der Liste. Welche Formate erscheinen, stellen Sie oben in der Suchleiste ein.',
    'en': 'The program searches for emails with PDF, JPEG, PNG, TIFF (including multi-page scans), GIF, BMP and WebP attachments and shows them in the list. Choose which formats appear in the search bar at the top.',
    'fr': 'Le programme cherche les e-mails avec des pièces jointes PDF, JPEG, PNG, TIFF (y compris les scans multipages), GIF, BMP et WebP et les affiche dans la liste. Les formats affichés se choisissent dans la barre de recherche.',
    'es': 'El programa busca correos con adjuntos PDF, JPEG, PNG, TIFF (también escaneos de varias páginas), GIF, BMP y WebP y los muestra en la lista. Los formatos que aparecen se eligen en la barra de búsqueda.',
    'it': 'Il programma cerca le e-mail con allegati PDF, JPEG, PNG, TIFF (anche scansioni di più pagine), GIF, BMP e WebP e le mostra nella lista. I formati visibili si scelgono nella barra di ricerca.',
    'pt': 'O programa procura e-mails com anexos PDF, JPEG, PNG, TIFF (incluindo digitalizações de várias páginas), GIF, BMP e WebP e mostra-os na lista. Os formatos visíveis escolhem-se na barra de pesquisa.',
    'nl': "Het programma zoekt e-mails met PDF-, JPEG-, PNG-, TIFF- (ook scans met meerdere pagina's), GIF-, BMP- en WebP-bijlagen en toont ze in de lijst. Welke formaten verschijnen, kiest u in de zoekbalk.",
    'pl': 'Program wyszukuje wiadomości z załącznikami PDF, JPEG, PNG, TIFF (także wielostronicowe skany), GIF, BMP i WebP i pokazuje je na liście. Widoczne formaty wybiera się na pasku wyszukiwania.',
    'ru': 'Программа ищет письма с вложениями PDF, JPEG, PNG, TIFF (в том числе многостраничные сканы), GIF, BMP и WebP и показывает их в списке. Отображаемые форматы выбираются в строке поиска.',
    'tr': 'Program PDF, JPEG, PNG, TIFF (çok sayfalı taramalar dahil), GIF, BMP ve WebP eki olan e-postaları arar ve listede gösterir. Görünecek biçimler arama çubuğunda seçilir.',
}
_OPT = {
    'de': 'Unter Einstellungen → „Liste und Drucken“: Gedruckte ausblenden, Logos und Symbole ausblenden, Bilder aus dem E-Mail-Text ausblenden und verlinkte Bilder laden.',
    'en': 'Settings → “List and printing”: hide printed entries, hide logos and icons, hide images from the email text and load linked images.',
    'fr': 'Paramètres → « Liste et impression » : masquer les entrées imprimées, masquer logos et icônes, masquer les images du texte et charger les images liées.',
    'es': 'Ajustes → «Lista e impresión»: ocultar impresos, ocultar logotipos e iconos, ocultar imágenes del texto y cargar imágenes enlazadas.',
    'it': 'Impostazioni → «Elenco e stampa»: nascondere gli stampati, nascondere loghi e icone, nascondere le immagini del testo e caricare le immagini collegate.',
    'pt': 'Definições → «Lista e impressão»: ocultar impressos, ocultar logótipos e ícones, ocultar imagens do texto e carregar imagens ligadas.',
    'nl': 'Instellingen → „Lijst en afdrukken”: afgedrukte verbergen, logo’s en pictogrammen verbergen, afbeeldingen uit de tekst verbergen en gekoppelde afbeeldingen laden.',
    'pl': 'Ustawienia → „Lista i drukowanie”: ukrywanie wydrukowanych, ukrywanie logo i ikon, ukrywanie obrazów z treści oraz wczytywanie obrazów z linków.',
    'ru': 'Настройки → «Список и печать»: скрывать напечатанное, скрывать логотипы и значки, скрывать изображения из текста и загружать изображения по ссылкам.',
    'tr': 'Ayarlar → „Liste ve yazdırma”: yazdırılanları gizle, logoları ve simgeleri gizle, metindeki resimleri gizle ve bağlantılı resimleri yükle.',
}
for _l, _txt in _FMT.items():
    try:
        MANUAL[_l][1][1][0] = _txt
        MANUAL[_l][4][1].append(_OPT[_l])
    except Exception:
        pass

_HDR = {
    'de': '„Header mitdrucken“ (in der Druckleiste): Über jedem markierten Anhang werden Absender, Empfänger, Datum, Betreff und Dateiname der E-Mail mitgedruckt.',
    'en': '“Print header” (in the print bar): sender, recipient, date, subject and file name of the email are printed above each checked attachment.',
    'fr': '« Imprimer l’en-tête » (barre d’impression) : l’expéditeur, le destinataire, la date, l’objet et le nom du fichier sont imprimés au-dessus de chaque pièce jointe cochée.',
    'es': '«Imprimir encabezado» (barra de impresión): sobre cada adjunto marcado se imprimen remitente, destinatario, fecha, asunto y nombre de archivo.',
    'it': '«Stampa intestazione» (barra di stampa): sopra ogni allegato selezionato vengono stampati mittente, destinatario, data, oggetto e nome del file.',
    'pt': '«Imprimir cabeçalho» (barra de impressão): por cima de cada anexo assinalado são impressos remetente, destinatário, data, assunto e nome do ficheiro.',
    'nl': '„Header afdrukken” (in de afdrukbalk): boven elke aangevinkte bijlage worden afzender, ontvanger, datum, onderwerp en bestandsnaam afgedrukt.',
    'pl': '„Drukuj nagłówek” (pasek drukowania): nad każdym zaznaczonym załącznikiem drukowane są nadawca, odbiorca, data, temat i nazwa pliku.',
    'ru': '«Печатать заголовок» (панель печати): над каждым отмеченным вложением печатаются отправитель, получатель, дата, тема и имя файла.',
    'tr': '„Başlığı yazdır” (yazdırma çubuğu): işaretli her ekin üstüne gönderen, alıcı, tarih, konu ve dosya adı yazdırılır.',
}
for _l, _txt in _HDR.items():
    try:
        MANUAL[_l][3][1][3] = _txt
    except Exception:
        pass
