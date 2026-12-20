"""Shared SDK bindings. The native query and result list are process-global."""

import ctypes as c
from pathlib import Path
from threading import RLock

from ..exceptions import DLLNotFoundError, raise_for_error_code
from ..utils.download import download_sdk_dll, get_architecture

SDK_LOCK = RLock()
DWORD, WCHAR, UINT64 = c.c_uint32, c.c_wchar_p, c.c_ulonglong


def _bind(dll, names, result, *args):
    for name in names.split():
        fn = getattr(dll, "Everything_" + name)
        fn.argtypes, fn.restype = list(args), result


class DLLLoader:
    def __init__(self, machine=None):
        self.machine = get_architecture() if machine is None else machine
        if self.machine not in (32, 64):
            raise ValueError("machine must be 32 or 64")
        self.everything_dll = self._load_dll()
        self._setup_function_types()
        dll = self.everything_dll
        self.major_version = dll.Everything_GetMajorVersion()
        self.minor_version = dll.Everything_GetMinorVersion()
        self.revision = dll.Everything_GetRevision()
        self.build_number = dll.Everything_GetBuildNumber()
        self.version = f"{self.major_version}.{self.minor_version}.{self.revision}.{self.build_number}"

    def _load_dll(self):
        path = Path(__file__).resolve().parents[1] / "dll" / f"Everything{self.machine}.dll"
        try:
            if not path.exists():
                download_sdk_dll(str(path.parent))
            return c.WinDLL(str(path))
        except Exception as exc:
            raise DLLNotFoundError(f"无法加载 Everything DLL: {exc}") from exc

    def _setup_function_types(self):
        dll = self.everything_dll
        _bind(dll, "SetSearchW", None, WCHAR)
        _bind(dll, "GetSearchW", WCHAR)
        _bind(dll, "SetMax SetOffset SetSort SetRequestFlags SetReplyID", None, DWORD)
        _bind(dll, "GetMax GetOffset GetSort GetRequestFlags GetReplyID GetNumResults "
              "GetTotResults GetTotFileResults GetTotFolderResults GetNumFileResults "
              "GetNumFolderResults GetResultListRequestFlags GetResultListSort", DWORD)
        _bind(dll, "GetResultFileNameW GetResultPathW GetResultExtensionW "
              "GetResultHighlightedFileNameW GetResultHighlightedPathW "
              "GetResultHighlightedFullPathAndFileNameW GetResultFileListFileNameW", WCHAR, DWORD)
        _bind(dll, "GetResultDateCreated GetResultDateModified GetResultDateAccessed "
              "GetResultDateRun GetResultDateRecentlyChanged GetResultSize", c.c_int,
              DWORD, c.POINTER(UINT64))
        _bind(dll, "GetResultFullPathNameW", DWORD, DWORD, WCHAR, DWORD)
        _bind(dll, "IsQueryReply", c.c_int, DWORD, c.c_size_t, c.c_ssize_t, DWORD)
        _bind(dll, "SetReplyWindow", None, c.c_void_p)
        _bind(dll, "GetReplyWindow", c.c_void_p)
        _bind(dll, "GetRunCountFromFileNameW IncRunCountFromFileNameW", DWORD, WCHAR)
        _bind(dll, "SetRunCountFromFileNameW", c.c_int, WCHAR, DWORD)

    def check_error(self):
        raise_for_error_code(self.everything_dll.Everything_GetLastError())

    def is_db_loaded(self):
        return bool(self.everything_dll.Everything_IsDBLoaded())

    def is_admin(self):
        return bool(self.everything_dll.Everything_IsAdmin())


_dll_loader_instance = None


def get_dll_loader(machine=None) -> DLLLoader:
    global _dll_loader_instance
    with SDK_LOCK:
        if _dll_loader_instance is None:
            _dll_loader_instance = DLLLoader(machine)
        elif machine is not None and machine != _dll_loader_instance.machine:
            raise DLLNotFoundError("请求的 DLL 位数与已加载的 DLL 不符")
        return _dll_loader_instance
