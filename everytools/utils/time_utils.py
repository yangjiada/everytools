"""Windows FILETIME (100 ns since 1601, little endian) and local dates."""

import struct
import time
from datetime import datetime

DEBUG = False
WINDOWS_TICKS = 10_000_000
WINDOWS_EPOCH = datetime(1601, 1, 1)
POSIX_EPOCH = datetime(1970, 1, 1)
EPOCH_DIFF = int((POSIX_EPOCH - WINDOWS_EPOCH).total_seconds())
WINDOWS_TICKS_TO_POSIX_EPOCH = EPOCH_DIFF * WINDOWS_TICKS
MAX_WINDOWS_TICKS = 0xFFFFFFFFFFFFFFFF
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def _timestamp(ticks):
    seconds = (ticks - WINDOWS_TICKS_TO_POSIX_EPOCH) / WINDOWS_TICKS
    if 0 < seconds <= time.time() + 3_153_600_000:
        return seconds


def _legacy_date(ticks):
    return _format((ticks - WINDOWS_TICKS_TO_POSIX_EPOCH) / WINDOWS_TICKS, _DATE_FORMAT)


def _format(seconds, format_str=None):
    if seconds is None:
        return None
    try:
        if format_str is not None:
            return time.strftime(format_str, time.localtime(seconds))
        return datetime.fromtimestamp(seconds)
    except (ValueError, OverflowError, OSError):
        return None


def _ticks(filetime):
    try:
        return struct.unpack("<Q", filetime)[0]
    except (struct.error, TypeError):
        return 0


def filetime_to_datetime(filetime: bytes):
    return _format(filetime_to_timestamp(filetime))


def filetime_to_timestamp(filetime: bytes):
    return _timestamp(_ticks(filetime))


def filetime_to_str(filetime: bytes, format_str: str = _DATE_FORMAT):
    return _format(filetime_to_timestamp(filetime), format_str)


def datetime_to_filetime(dt) -> bytes:
    if dt is None:
        return struct.pack("<Q", MAX_WINDOWS_TICKS)
    if isinstance(dt, datetime):
        try:
            seconds = dt.replace(microsecond=0).timestamp()
        except OSError:  # Windows can reject the first day of 1970 in timestamp().
            seconds = time.mktime(dt.timetuple())
        ticks = int(seconds) * WINDOWS_TICKS + dt.microsecond * 10
        return struct.pack("<Q", WINDOWS_TICKS_TO_POSIX_EPOCH + ticks)
    return struct.pack("<Q", WINDOWS_TICKS_TO_POSIX_EPOCH + int(dt * WINDOWS_TICKS))
