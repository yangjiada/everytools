from .constants import ErrorCode


class EverythingError(Exception):
    """Everything搜索操作中的一般错误"""


class DLLNotFoundError(EverythingError):
    """无法找到或加载Everything DLL时的错误"""


class MemoryError(EverythingError):
    """内存分配错误"""


class IPCError(EverythingError):
    """IPC通信错误"""


class RegisterClassError(EverythingError):
    """注册窗口类错误"""


class CreateWindowError(EverythingError):
    """创建窗口错误"""


class CreateThreadError(EverythingError):
    """创建线程错误"""


class InvalidIndexError(EverythingError):
    """无效索引错误"""


class InvalidCallError(EverythingError):
    """无效调用错误"""


# 错误代码到异常类的映射
ERROR_CODE_TO_EXCEPTION = {
    ErrorCode.EVERYTHING_ERROR_MEMORY: MemoryError,
    ErrorCode.EVERYTHING_ERROR_IPC: IPCError,
    ErrorCode.EVERYTHING_ERROR_REGISTERCLASSEX: RegisterClassError,
    ErrorCode.EVERYTHING_ERROR_CREATEWINDOW: CreateWindowError,
    ErrorCode.EVERYTHING_ERROR_CREATETHREAD: CreateThreadError,
    ErrorCode.EVERYTHING_ERROR_INVALIDINDEX: InvalidIndexError,
    ErrorCode.EVERYTHING_ERROR_INVALIDCALL: InvalidCallError,
}


def raise_for_error_code(error_code):
    if error_code == ErrorCode.EVERYTHING_OK:
        return

    exception_class = ERROR_CODE_TO_EXCEPTION.get(error_code, EverythingError)
    raise exception_class(f"Everything SDK错误: {error_code}")
