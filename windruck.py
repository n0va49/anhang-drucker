"""Direkter Windows-Druck über GDI (nur Windows).

Warum: Qt setzt beim Druck nur das öffentliche Farbfeld (dmColor) der
Druckereinstellungen. Viele Druckertreiber (HP, Brother, Canon, Kyocera …)
merken sich die Farbwahl aber in ihrem eigenen, privaten Teil der
Einstellungen. Steht dort „Graustufen“ (z. B. als Windows-Standard des
Druckers), druckt der Treiber schwarzweiß – auch wenn im Programm „Farbe“
gewählt ist.

Hier holen wir die Druckereinstellungen vom Treiber, setzen Farbe, Kopien
und Duplex und lassen den Treiber sie mit DocumentProperties(DM_IN_BUFFER |
DM_OUT_BUFFER) in seine privaten Einstellungen übernehmen. Mit diesen
Einstellungen wird der Druckauftrag gestartet; die Seiten werden als
fertige Bitmaps (in Streifen) an den Drucker übergeben.
"""
import ctypes
import struct
from ctypes import wintypes as W

DM_ORIENTATION = 0x00000001
DM_COPIES = 0x00000100
DM_COLOR = 0x00000800
DM_DUPLEX = 0x00001000
DM_COLLATE = 0x00008000
DMCOLOR_MONOCHROME = 1
DMCOLOR_COLOR = 2
DMDUP_SIMPLEX = 1
DMDUP_VERTICAL = 2          # Bindung an der langen Kante (Hochformat)
DMORIENT_PORTRAIT = 1
DMORIENT_LANDSCAPE = 2
DM_OUT_BUFFER = 2
DM_IN_BUFFER = 8
DC_COPIES = 18
DC_COLORDEVICE = 32
HORZRES, VERTRES, LOGPIXELSX, LOGPIXELSY = 8, 10, 88, 90
COLORONCOLOR = 3
SRCCOPY = 0x00CC0020
DIB_RGB_COLORS = 0

# Offsets in DEVMODEW
_OFS_FIELDS = 72
_OFS_ORIENT = 76
_OFS_COPIES = 86
_OFS_COLOR = 92
_OFS_DUPLEX = 94
_OFS_COLLATE = 100

BAND_ROWS = 512


class DOCINFOW(ctypes.Structure):
    _fields_ = [('cbSize', ctypes.c_int), ('lpszDocName', W.LPCWSTR), ('lpszOutput', W.LPCWSTR),
                ('lpszDatatype', W.LPCWSTR), ('fwType', W.DWORD)]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [('biSize', W.DWORD), ('biWidth', W.LONG), ('biHeight', W.LONG), ('biPlanes', W.WORD),
                ('biBitCount', W.WORD), ('biCompression', W.DWORD), ('biSizeImage', W.DWORD),
                ('biXPelsPerMeter', W.LONG), ('biYPelsPerMeter', W.LONG), ('biClrUsed', W.DWORD),
                ('biClrImportant', W.DWORD)]


_api = {}


def _load():
    if _api:
        return _api
    ws = ctypes.WinDLL('winspool.drv', use_last_error=True)
    gdi = ctypes.WinDLL('gdi32', use_last_error=True)
    f = ws.OpenPrinterW
    f.argtypes = [W.LPCWSTR, ctypes.POINTER(W.HANDLE), ctypes.c_void_p]
    f.restype = W.BOOL
    f = ws.ClosePrinter
    f.argtypes = [W.HANDLE]
    f.restype = W.BOOL
    f = ws.DocumentPropertiesW
    f.argtypes = [W.HWND, W.HANDLE, W.LPCWSTR, ctypes.c_void_p, ctypes.c_void_p, W.DWORD]
    f.restype = W.LONG
    f = ws.DeviceCapabilitiesW
    f.argtypes = [W.LPCWSTR, W.LPCWSTR, W.WORD, ctypes.c_void_p, ctypes.c_void_p]
    f.restype = ctypes.c_int
    f = gdi.CreateDCW
    f.argtypes = [W.LPCWSTR, W.LPCWSTR, W.LPCWSTR, ctypes.c_void_p]
    f.restype = W.HDC
    f = gdi.DeleteDC
    f.argtypes = [W.HDC]
    f.restype = W.BOOL
    f = gdi.StartDocW
    f.argtypes = [W.HDC, ctypes.POINTER(DOCINFOW)]
    f.restype = ctypes.c_int
    for name in ('EndDoc', 'AbortDoc', 'StartPage', 'EndPage'):
        f = getattr(gdi, name)
        f.argtypes = [W.HDC]
        f.restype = ctypes.c_int
    f = gdi.GetDeviceCaps
    f.argtypes = [W.HDC, ctypes.c_int]
    f.restype = ctypes.c_int
    f = gdi.SetStretchBltMode
    f.argtypes = [W.HDC, ctypes.c_int]
    f.restype = ctypes.c_int
    f = gdi.StretchDIBits
    f.argtypes = [W.HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                  ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, W.UINT, W.DWORD]
    f.restype = ctypes.c_int
    _api.update(ws=ws, gdi=gdi)
    return _api


def devmode(name, copies=1, collate=True, color=True, duplex=False, landscape=False):
    """Druckereinstellungen des Treibers mit Farbe/Kopien/Duplex/Ausrichtung, vom Treiber geprüft.
    Gibt (buffer, treiber_kopien) zurück; treiber_kopien False = Kopien selbst drucken."""
    api = _load()
    ws = api['ws']
    h = W.HANDLE()
    if not ws.OpenPrinterW(name, ctypes.byref(h), None):
        raise OSError(ctypes.get_last_error(), 'OpenPrinter')
    try:
        size = ws.DocumentPropertiesW(None, h, name, None, None, 0)
        if size <= 0:
            raise OSError(ctypes.get_last_error(), 'DocumentProperties')
        size = max(size, 220)
        src = ctypes.create_string_buffer(size)
        if ws.DocumentPropertiesW(None, h, name, ctypes.addressof(src), None, DM_OUT_BUFFER) < 0:
            raise OSError(ctypes.get_last_error(), 'DocumentProperties')
        fields = struct.unpack_from('<I', src, _OFS_FIELDS)[0]
        max_copies = ws.DeviceCapabilitiesW(name, None, DC_COPIES, None, None)
        driver_copies = copies <= 1 or max_copies >= copies
        struct.pack_into('<h', src, _OFS_ORIENT, DMORIENT_LANDSCAPE if landscape else DMORIENT_PORTRAIT)
        fields |= DM_ORIENTATION
        struct.pack_into('<h', src, _OFS_COLOR, DMCOLOR_COLOR if color else DMCOLOR_MONOCHROME)
        fields |= DM_COLOR
        struct.pack_into('<h', src, _OFS_COPIES, copies if driver_copies else 1)
        fields |= DM_COPIES
        if duplex or fields & DM_DUPLEX:
            struct.pack_into('<h', src, _OFS_DUPLEX, DMDUP_VERTICAL if duplex else DMDUP_SIMPLEX)
            fields |= DM_DUPLEX
        if fields & DM_COLLATE:
            struct.pack_into('<h', src, _OFS_COLLATE, 1 if collate else 0)
        struct.pack_into('<I', src, _OFS_FIELDS, fields)
        out = ctypes.create_string_buffer(size)
        r = ws.DocumentPropertiesW(None, h, name, ctypes.addressof(out), ctypes.addressof(src),
                                   DM_IN_BUFFER | DM_OUT_BUFFER)
        dm = out if r >= 0 else src
        return dm, driver_copies
    finally:
        ws.ClosePrinter(h)


def color_mode_of(dm):
    """Farbwert in einem DEVMODE-Puffer (zum Prüfen)."""
    return struct.unpack_from('<h', dm, _OFS_COLOR)[0]


class Job:
    """Ein Druckauftrag. Ablauf: start() → je Seite page(qimage) → end()."""

    def __init__(self, name, docname, copies=1, collate=True, color=True, duplex=False, output=None,
                 landscape=False):
        self.name = name
        self.docname = docname or 'PrintPilot Mail'
        self.copies = max(1, int(copies or 1))
        self.collate = collate
        self.color = color
        self.duplex = duplex
        self.output = output
        self.landscape = bool(landscape)
        self.hdc = None
        self.started = False
        self.driver_copies = True
        self._dm = None

    # ---- Einrichtung (Fehler hier → Aufrufer kann auf Qt zurückfallen)
    def open(self):
        api = _load()
        self._dm, self.driver_copies = devmode(self.name, self.copies, self.collate, self.color, self.duplex,
                                                  self.landscape)
        self.hdc = api['gdi'].CreateDCW(None, self.name, None, ctypes.addressof(self._dm))
        if not self.hdc:
            raise OSError(ctypes.get_last_error(), 'CreateDC')
        g = api['gdi']
        self.width = g.GetDeviceCaps(self.hdc, HORZRES)
        self.height = g.GetDeviceCaps(self.hdc, VERTRES)
        self.dpi_x = max(72, g.GetDeviceCaps(self.hdc, LOGPIXELSX))
        self.dpi_y = max(72, g.GetDeviceCaps(self.hdc, LOGPIXELSY))
        if self.width <= 0 or self.height <= 0:
            self.close()
            raise OSError(0, 'GetDeviceCaps')
        return self

    @property
    def manual_copies(self):
        return 1 if self.driver_copies else self.copies

    def start(self):
        api = _load()
        di = DOCINFOW()
        self._di = di
        di.cbSize = ctypes.sizeof(DOCINFOW)
        di.lpszDocName = self.docname[:200]
        di.lpszOutput = self.output
        if api['gdi'].StartDocW(self.hdc, ctypes.byref(di)) <= 0:
            raise RuntimeError('StartDoc')
        api['gdi'].SetStretchBltMode(self.hdc, COLORONCOLOR)
        self.started = True

    def page(self, img):
        """img: QImage im Format RGB32, deckt den bedruckbaren Bereich ab."""
        api = _load()
        g = api['gdi']
        if g.StartPage(self.hdc) <= 0:
            raise RuntimeError('StartPage')
        w, h = img.width(), img.height()
        stride = img.bytesPerLine()
        buf = img.bits()                      # beschreibbarer Speicher des Bildes
        base = ctypes.addressof(ctypes.c_char.from_buffer(buf))
        bmi = BITMAPINFOHEADER()
        bmi.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        bmi.biWidth = w
        bmi.biPlanes = 1
        bmi.biBitCount = 32
        bmi.biCompression = 0
        y = 0
        while y < h:
            rows = min(BAND_ROWS, h - y)
            bmi.biHeight = -rows
            dy0 = round(y * self.height / h)
            dy1 = round((y + rows) * self.height / h)
            if dy1 > dy0:
                res = g.StretchDIBits(self.hdc, 0, dy0, self.width, dy1 - dy0, 0, 0, w, rows,
                                      base + y * stride, ctypes.addressof(bmi), DIB_RGB_COLORS, SRCCOPY)
                if res == 0 or res == -1:
                    raise RuntimeError('StretchDIBits')
            y += rows
        if g.EndPage(self.hdc) <= 0:
            raise RuntimeError('EndPage')

    def end(self):
        api = _load()
        try:
            if self.started and api['gdi'].EndDoc(self.hdc) <= 0:
                raise RuntimeError('EndDoc')
        finally:
            self.started = False
            self.close()

    def abort(self):
        try:
            if self.started:
                _load()['gdi'].AbortDoc(self.hdc)
        finally:
            self.started = False
            self.close()

    def close(self):
        if self.hdc:
            try:
                _load()['gdi'].DeleteDC(self.hdc)
            except Exception:
                pass
            self.hdc = None
