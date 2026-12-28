# -*- coding: utf-8 -*-
"""
Microsoft-Store-Version (MSIX-Paket).

Aus dem Store installiert, läuft PrintPilot Mail in einem App-Paket. Dort gilt:
  * Updates kommen über den Store, die eigene Update-Funktion bleibt aus.
  * Der Registry-Autostart wirkt nicht, stattdessen gibt es eine „StartupTask“.
  * %APPDATA% wird für das Programm umgeleitet. Andere Programme (z. B. die
    PDF-Anzeige) finden Dateien nur über den echten Pfad im Paketordner.

Außerhalb eines Pakets liefert paket_familie() None und nichts ändert sich.
"""
import os
import shutil
import sys
import threading

TASK_ID = "PrintPilotAutostart"  # gleicher Name wie in store/AppxManifest.xml
_STARTUP_TASK = 1020             # ActivationKind.StartupTask
_AKTIV = (2, 4)                  # StartupTaskState: Enabled, EnabledByPolicy
_familie = False                 # False = noch nicht ermittelt


class AutostartGesperrt(Exception):
    """Der Nutzer (oder eine Richtlinie) hat den Autostart in Windows abgeschaltet."""


def paket_familie():
    """Familienname des App-Pakets oder None, wenn das Programm nicht aus einem Paket läuft."""
    global _familie
    if _familie is False:
        _familie = None
        if sys.platform == "win32":
            import ctypes
            laenge = ctypes.c_uint32(0)
            fn = ctypes.windll.kernel32.GetCurrentPackageFamilyName
            if fn(ctypes.byref(laenge), None) == 122:  # ERROR_INSUFFICIENT_BUFFER
                puffer = ctypes.create_unicode_buffer(laenge.value)
                if fn(ctypes.byref(laenge), puffer) == 0:
                    _familie = puffer.value
    return _familie


def ist_store():
    return paket_familie() is not None


def daten_ordner(appdata_ordner):
    """Echter Datenordner im Paket; übernimmt beim ersten Start die Daten der exe-Version."""
    ziel = os.path.join(os.environ["LOCALAPPDATA"], "Packages", paket_familie(),
                        "LocalCache", "Roaming", "PrintPilotMail")
    if not os.path.isdir(ziel):
        if os.path.isdir(appdata_ordner):
            tmp = ziel + ".neu"
            shutil.rmtree(tmp, ignore_errors=True)
            shutil.copytree(appdata_ordner, tmp, ignore=shutil.ignore_patterns("*.lock"))
            os.rename(tmp, ziel)
        else:
            os.makedirs(ziel, exist_ok=True)
    return ziel


def _im_thread(fn):
    """WinRT-Aufrufe warten lassen, ohne den Fenster-Thread (STA) zu blockieren."""
    erg = {}

    def lauf():
        try:
            erg["wert"] = fn()
        except Exception as e:
            erg["fehler"] = e
    t = threading.Thread(target=lauf, daemon=True)
    t.start()
    t.join(15)
    if "fehler" in erg:
        raise erg["fehler"]
    if "wert" not in erg:
        raise TimeoutError("StartupTask")
    return erg["wert"]


def autostart_aktiv():
    def fn():
        from winrt.windows.applicationmodel import StartupTask
        return int(StartupTask.get_async(TASK_ID).get().state) in _AKTIV
    return _im_thread(fn)


def autostart_setzen(an):
    def fn():
        from winrt.windows.applicationmodel import StartupTask
        task = StartupTask.get_async(TASK_ID).get()
        if int(task.state) in _AKTIV:
            if not an:
                task.disable()
            return True
        return not an or int(task.request_enable_async().get()) in _AKTIV
    if not _im_thread(fn):
        raise AutostartGesperrt()


def durch_autostart_gestartet():
    def fn():
        import winrt.windows.applicationmodel.activation  # noqa: F401  (Typ des Ergebnisses)
        from winrt.windows.applicationmodel import AppInstance
        args = AppInstance.get_activated_event_args()
        return args is not None and int(args.kind) == _STARTUP_TASK
    return _im_thread(fn)
