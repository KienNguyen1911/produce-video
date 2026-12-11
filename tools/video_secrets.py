"""Windows DPAPI credential storage; plaintext keys never live in the project."""
from __future__ import annotations
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path

SECRET_FILE = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "hermes" / "secrets" / "video-tools.dpapi"

class Blob(ctypes.Structure):
    _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_ubyte))]

def _crypt(data: bytes, decrypt: bool = False) -> bytes:
    if os.name != "nt":
        raise RuntimeError("This credential store requires Windows DPAPI.")
    crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    kernel32.LocalFree.restype = ctypes.c_void_p
    buf = ctypes.create_string_buffer(data)
    src = Blob(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_ubyte)))
    dst = Blob()
    if decrypt:
        fn = crypt32.CryptUnprotectData
        fn.argtypes = [ctypes.POINTER(Blob), ctypes.POINTER(ctypes.c_wchar_p), ctypes.POINTER(Blob), ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(Blob)]
        ok = fn(ctypes.byref(src), None, None, None, None, 1, ctypes.byref(dst))
    else:
        fn = crypt32.CryptProtectData
        fn.argtypes = [ctypes.POINTER(Blob), wintypes.LPCWSTR, ctypes.POINTER(Blob), ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(Blob)]
        ok = fn(ctypes.byref(src), "Video tools API credentials", None, None, None, 1, ctypes.byref(dst))
    fn.restype = wintypes.BOOL
    if not ok:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        return ctypes.string_at(dst.pbData, dst.cbData)
    finally:
        kernel32.LocalFree(dst.pbData)

def load_keys() -> dict:
    if not SECRET_FILE.exists():
        return {}
    return json.loads(_crypt(SECRET_FILE.read_bytes(), decrypt=True).decode("utf-8"))

def save_keys(updates: dict) -> dict:
    keys = load_keys()
    for name, value in updates.items():
        if not isinstance(value, str) or not value or any(c.isspace() for c in value):
            raise ValueError(f"Invalid credential value for {name}; keep the original token intact.")
        keys[name] = value
    SECRET_FILE.parent.mkdir(parents=True, exist_ok=True)
    temp = SECRET_FILE.with_suffix(".new")
    encrypted = _crypt(json.dumps(keys).encode("utf-8"))
    temp.write_bytes(encrypted)
    temp.replace(SECRET_FILE)
    restored = load_keys()
    if any(restored.get(k) != v for k, v in updates.items()):
        raise RuntimeError("Credential verification failed.")
    return {"stored": sorted(updates), "encrypted": True, "path": str(SECRET_FILE)}
