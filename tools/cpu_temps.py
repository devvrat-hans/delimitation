"""Read Apple Silicon temperature sensors without sudo (IOHIDEventSystemClient).

Usage: python tools/cpu_temps.py        -> prints every sensor
       from cpu_temps import read_temps -> {sensor_name: celsius}
"""
import ctypes
import ctypes.util

_iokit = ctypes.cdll.LoadLibrary(ctypes.util.find_library("IOKit"))
_cf = ctypes.cdll.LoadLibrary(ctypes.util.find_library("CoreFoundation"))

CFIndex = ctypes.c_long
_cf.CFDictionaryCreateMutable.restype = ctypes.c_void_p
_cf.CFDictionaryCreateMutable.argtypes = [ctypes.c_void_p, CFIndex, ctypes.c_void_p, ctypes.c_void_p]
_cf.CFDictionarySetValue.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
_cf.CFNumberCreate.restype = ctypes.c_void_p
_cf.CFNumberCreate.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p]
_cf.CFStringCreateWithCString.restype = ctypes.c_void_p
_cf.CFStringCreateWithCString.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_uint32]
_cf.CFStringGetCString.argtypes = [ctypes.c_void_p, ctypes.c_char_p, CFIndex, ctypes.c_uint32]
_cf.CFStringGetCString.restype = ctypes.c_bool
_cf.CFArrayGetCount.argtypes = [ctypes.c_void_p]
_cf.CFArrayGetCount.restype = CFIndex
_cf.CFArrayGetValueAtIndex.argtypes = [ctypes.c_void_p, CFIndex]
_cf.CFArrayGetValueAtIndex.restype = ctypes.c_void_p
_cf.CFRelease.argtypes = [ctypes.c_void_p]

_iokit.IOHIDEventSystemClientCreate.restype = ctypes.c_void_p
_iokit.IOHIDEventSystemClientCreate.argtypes = [ctypes.c_void_p]
_iokit.IOHIDEventSystemClientSetMatching.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
_iokit.IOHIDEventSystemClientCopyServices.restype = ctypes.c_void_p
_iokit.IOHIDEventSystemClientCopyServices.argtypes = [ctypes.c_void_p]
_iokit.IOHIDServiceClientCopyProperty.restype = ctypes.c_void_p
_iokit.IOHIDServiceClientCopyProperty.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
_iokit.IOHIDServiceClientCopyEvent.restype = ctypes.c_void_p
_iokit.IOHIDServiceClientCopyEvent.argtypes = [ctypes.c_void_p, ctypes.c_int64, ctypes.c_int32, ctypes.c_int64]
_iokit.IOHIDEventGetFloatValue.restype = ctypes.c_double
_iokit.IOHIDEventGetFloatValue.argtypes = [ctypes.c_void_p, ctypes.c_int32]

kCFStringEncodingUTF8 = 0x08000100
kCFNumberSInt32Type = 3
kIOHIDEventTypeTemperature = 15
_kCFTypeDictionaryKeyCallBacks = ctypes.c_void_p.in_dll(_cf, "kCFTypeDictionaryKeyCallBacks")
_kCFTypeDictionaryValueCallBacks = ctypes.c_void_p.in_dll(_cf, "kCFTypeDictionaryValueCallBacks")


def _cfstr(s):
    return _cf.CFStringCreateWithCString(None, s.encode(), kCFStringEncodingUTF8)


def _cfnum(n):
    v = ctypes.c_int32(n)
    return _cf.CFNumberCreate(None, kCFNumberSInt32Type, ctypes.byref(v))


def _client():
    d = _cf.CFDictionaryCreateMutable(None, 0, ctypes.addressof(_kCFTypeDictionaryKeyCallBacks),
                                      ctypes.addressof(_kCFTypeDictionaryValueCallBacks))
    _cf.CFDictionarySetValue(d, _cfstr("PrimaryUsagePage"), _cfnum(0xFF00))
    _cf.CFDictionarySetValue(d, _cfstr("PrimaryUsage"), _cfnum(5))
    c = _iokit.IOHIDEventSystemClientCreate(None)
    _iokit.IOHIDEventSystemClientSetMatching(c, d)
    return c


_CLIENT = None
_PRODUCT = None


def read_temps() -> dict:
    global _CLIENT, _PRODUCT
    if _CLIENT is None:
        _CLIENT = _client()
        _PRODUCT = _cfstr("Product")
    services = _iokit.IOHIDEventSystemClientCopyServices(_CLIENT)
    out = {}
    if not services:
        return out
    buf = ctypes.create_string_buffer(256)
    for i in range(_cf.CFArrayGetCount(services)):
        sc = _cf.CFArrayGetValueAtIndex(services, i)
        name_ref = _iokit.IOHIDServiceClientCopyProperty(sc, _PRODUCT)
        name = f"sensor{i}"
        if name_ref:
            if _cf.CFStringGetCString(name_ref, buf, 256, kCFStringEncodingUTF8):
                name = buf.value.decode(errors="replace")
            _cf.CFRelease(name_ref)
        ev = _iokit.IOHIDServiceClientCopyEvent(sc, kIOHIDEventTypeTemperature, 0, 0)
        if ev:
            t = _iokit.IOHIDEventGetFloatValue(ev, kIOHIDEventTypeTemperature << 16)
            _cf.CFRelease(ev)
            if 0 < t < 150:
                key = name
                j = 2
                while key in out:
                    key = f"{name} #{j}"
                    j += 1
                out[key] = round(t, 1)
    _cf.CFRelease(services)
    return out


def cpu_max(temps: dict = None) -> float:
    """Hottest CPU-die reading (sensors whose names look like CPU/SoC die probes)."""
    temps = read_temps() if temps is None else temps
    keys = [k for k in temps if any(s in k for s in ("tdie", "MTR", "ACC", "CPU", "PMU tdev"))]
    vals = [temps[k] for k in (keys or temps)]
    return max(vals) if vals else float("nan")


if __name__ == "__main__":
    t = read_temps()
    for k in sorted(t):
        print(f"{t[k]:6.1f}  {k}")
    print("CPU max:", cpu_max(t))
