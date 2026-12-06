"""Read per-core CPU temperatures from the Apple SMC (no sudo needed).

These are the same SMC sensors that menu-bar temperature apps show as
"CPU Performance Core N" / "CPU Efficiency Core N".
"""
import ctypes
import ctypes.util
import struct

_iokit = ctypes.cdll.LoadLibrary(ctypes.util.find_library("IOKit"))
_libc = ctypes.cdll.LoadLibrary(ctypes.util.find_library("c"))


class _Vers(ctypes.Structure):
    _fields_ = [("major", ctypes.c_ubyte), ("minor", ctypes.c_ubyte), ("build", ctypes.c_ubyte),
                ("reserved", ctypes.c_ubyte), ("release", ctypes.c_uint16)]


class _PLimit(ctypes.Structure):
    _fields_ = [("version", ctypes.c_uint16), ("length", ctypes.c_uint16), ("cpuPLimit", ctypes.c_uint32),
                ("gpuPLimit", ctypes.c_uint32), ("memPLimit", ctypes.c_uint32)]


class _KeyInfo(ctypes.Structure):
    _fields_ = [("dataSize", ctypes.c_uint32), ("dataType", ctypes.c_uint32), ("dataAttributes", ctypes.c_ubyte)]


class _SMCKeyData(ctypes.Structure):
    _fields_ = [("key", ctypes.c_uint32), ("vers", _Vers), ("pLimitData", _PLimit), ("keyInfo", _KeyInfo),
                ("result", ctypes.c_ubyte), ("status", ctypes.c_ubyte), ("data8", ctypes.c_ubyte),
                ("data32", ctypes.c_uint32), ("bytes", ctypes.c_ubyte * 32)]


_iokit.IOServiceMatching.restype = ctypes.c_void_p
_iokit.IOServiceMatching.argtypes = [ctypes.c_char_p]
_iokit.IOServiceGetMatchingService.restype = ctypes.c_uint32
_iokit.IOServiceGetMatchingService.argtypes = [ctypes.c_uint32, ctypes.c_void_p]
_iokit.IOServiceOpen.argtypes = [ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint32)]
_iokit.IOConnectCallStructMethod.argtypes = [ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_size_t,
                                              ctypes.c_void_p, ctypes.POINTER(ctypes.c_size_t)]
_task_self = ctypes.c_uint32.in_dll(_libc, "mach_task_self_")

_CONN = None


def _fourcc(s):
    return struct.unpack(">I", s.encode())[0]


def _str(v):
    return struct.pack(">I", v).decode(errors="replace")


def _call(inp):
    out = _SMCKeyData()
    size = ctypes.c_size_t(ctypes.sizeof(_SMCKeyData))
    r = _iokit.IOConnectCallStructMethod(_CONN, 2, ctypes.byref(inp), ctypes.sizeof(_SMCKeyData),
                                         ctypes.byref(out), ctypes.byref(size))
    if r != 0:
        raise OSError(f"SMC call failed: {r}")
    return out


def _open():
    global _CONN
    if _CONN is None:
        svc = _iokit.IOServiceGetMatchingService(0, _iokit.IOServiceMatching(b"AppleSMC"))
        conn = ctypes.c_uint32()
        if _iokit.IOServiceOpen(svc, _task_self.value, 0, ctypes.byref(conn)) != 0:
            raise OSError("cannot open AppleSMC")
        _CONN = conn.value


def _key_info(key):
    inp = _SMCKeyData()
    inp.key = _fourcc(key)
    inp.data8 = 9  # kSMCGetKeyInfo
    return _call(inp).keyInfo


def read_key(key):
    _open()
    ki = _key_info(key)
    inp = _SMCKeyData()
    inp.key = _fourcc(key)
    inp.keyInfo.dataSize = ki.dataSize
    inp.data8 = 5  # kSMCReadKey
    out = _call(inp)
    raw = bytes(out.bytes[: ki.dataSize])
    t = _str(ki.dataType)
    if t == "flt " and ki.dataSize == 4:
        return struct.unpack("<f", raw)[0]
    if t == "sp78" and ki.dataSize == 2:
        return struct.unpack(">h", raw)[0] / 256.0
    return None


_TEMP_KEYS = None


def temp_keys():
    """All SMC keys that look like CPU temperature sensors (Tp*/Te*/Tc*)."""
    global _TEMP_KEYS
    if _TEMP_KEYS is None:
        _open()
        n = struct.unpack(">I", bytes(_call_read_raw("#KEY")[:4]))[0]
        keys = []
        for i in range(n):
            inp = _SMCKeyData()
            inp.data8 = 8  # kSMCGetKeyFromIndex
            inp.data32 = i
            k = _str(_call(inp).key)
            if k[:2] in ("Tp", "Te", "Tc"):
                keys.append(k)
        _TEMP_KEYS = keys
    return _TEMP_KEYS


def _call_read_raw(key):
    ki = _key_info(key)
    inp = _SMCKeyData()
    inp.key = _fourcc(key)
    inp.keyInfo.dataSize = ki.dataSize
    inp.data8 = 5
    return _call(inp).bytes


def cpu_temps() -> dict:
    out = {}
    for k in temp_keys():
        try:
            v = read_key(k)
        except OSError:
            continue
        if v is not None and 5 < v < 130:
            out[k] = round(v, 1)
    return out


def cpu_max() -> float:
    t = cpu_temps()
    return max(t.values()) if t else float("nan")


if __name__ == "__main__":
    t = cpu_temps()
    for k in sorted(t):
        print(f"{k}: {t[k]}")
    print("CPU max:", cpu_max())
