"""Per-Workspace provider secrets in the server user's OS credential store."""
import ctypes as c
import platform
import shutil
import subprocess


class Unavailable(Exception):
    pass


def keychain(service, account, action, value):
    security = c.CDLL('/System/Library/Frameworks/Security.framework/Security')
    core = c.CDLL('/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation')
    ref, length, data = c.c_void_p(), c.c_uint32(), c.c_void_p()
    service, account = service.encode(), account.encode()
    security.SecKeychainSetUserInteractionAllowed.argtypes = [c.c_ubyte]
    if security.SecKeychainSetUserInteractionAllowed(False):
        raise Unavailable()
    security.SecKeychainFindGenericPassword.argtypes = [c.c_void_p, c.c_uint32, c.c_char_p,
        c.c_uint32, c.c_char_p, c.POINTER(c.c_uint32), c.POINTER(c.c_void_p), c.POINTER(c.c_void_p)]
    security.SecKeychainAddGenericPassword.argtypes = [c.c_void_p, c.c_uint32, c.c_char_p,
        c.c_uint32, c.c_char_p, c.c_uint32, c.c_char_p, c.POINTER(c.c_void_p)]
    security.SecKeychainItemModifyAttributesAndData.argtypes = [c.c_void_p, c.c_void_p, c.c_uint32, c.c_char_p]
    security.SecKeychainItemDelete.argtypes = [c.c_void_p]
    security.SecKeychainItemFreeContent.argtypes = [c.c_void_p, c.c_void_p]
    core.CFRelease.argtypes, core.CFRelease.restype = [c.c_void_p], None
    reading = action == "get"
    status = security.SecKeychainFindGenericPassword(None, len(service), service, len(account), account,
        c.byref(length) if reading else None, c.byref(data) if reading else None, c.byref(ref))
    try:
        if status == -25300:  # errSecItemNotFound
            if action != "set":
                return None
            status = security.SecKeychainAddGenericPassword(None, len(service), service, len(account),
                                                             account, len(value), value, None)
        elif status == 0:
            if reading:
                return c.string_at(data, length.value)
            if action == "set":
                status = security.SecKeychainItemModifyAttributesAndData(ref, None, len(value), value)
            else:
                status = security.SecKeychainItemDelete(ref)
        if status:
            raise Unavailable()
    finally:
        if data:
            security.SecKeychainItemFreeContent(None, data)
        if ref:
            core.CFRelease(ref)


def secret_service(service, account, action, value):
    tool = shutil.which("secret-tool")
    if not tool:
        raise Unavailable()
    command = {"get": ["lookup"], "set": ["store", "--label=ODGI · Intelligence"], "remove": ["clear"]}[action]
    result = subprocess.run([tool, *command, "service", service, "account", account], input=value or b"",
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=12)
    if result.returncode == 0:
        return result.stdout.rstrip(b"\n") if action == "get" else None
    if action == "set" or result.returncode != 1 or result.stderr:
        raise Unavailable()
    return None


class Vault:
    def __init__(self, workspace):
        self.service = "ODGI Workspace " + workspace

    def access(self, account, action="get", value=None):
        backend = {"Darwin": keychain, "Linux": secret_service}.get(platform.system())
        if not backend:
            raise Unavailable()
        try:
            result = backend(self.service, account, action, value.encode("ascii") if value else None)
            return result.decode("ascii") if result is not None else None
        except (OSError, ValueError, subprocess.SubprocessError):
            raise Unavailable() from None
