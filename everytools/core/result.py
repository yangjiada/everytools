"""Copy each native page under the SDK lock. Never hold it across a yield."""

import ctypes
import ntpath
from operator import index

from .dll_loader import SDK_LOCK, UINT64
from ..constants import RequestFlag as Flag
from ..exceptions import EverythingError
from ..utils.time_utils import _format, _legacy_date, _timestamp, MAX_WINDOWS_TICKS

PAGE_SIZE = 4096


class FileResult:
    """One editable row. All optional fields are None when unavailable."""

    def __init__(
        self, name, path, full_path=None, size=None, date_created=None, date_modified=None,
        date_accessed=None, date_run=None, extension=None, attributes=None, is_file=True,
        is_folder=False, is_volume=False, run_count=None, highlighted_name=None,
        highlighted_path=None,
    ):
        self.name = name
        self.path = path
        self.full_path = full_path or (ntpath.join(path, name) if path and name else None)
        self.size = size
        self.date_created = date_created
        self.date_modified = date_modified
        self.date_accessed = date_accessed
        self.date_run = date_run
        self.extension = extension
        self.attributes = attributes
        self.is_file = is_file
        self.is_folder = is_folder
        self.is_volume = is_volume
        self.run_count = run_count
        self.highlighted_name = highlighted_name
        self.highlighted_path = highlighted_path

    def to_dict(self):
        return vars(self).copy()

    def __str__(self):
        return f"{self.full_path} {'(文件夹)' if self.is_folder else ''}"

    def __repr__(self):
        return f"FileResult(name='{self.name}', path='{self.path}', is_file={self.is_file})"


def _read_uint64(getter, i):
    value = UINT64()
    if getter(i, value) and value.value != MAX_WINDOWS_TICKS:
        return value.value


def _full_path(dll, i):
    get = dll.Everything_GetResultFullPathNameW
    length = get(i, None, 0)
    if not length:
        return ""
    buf = ctypes.create_unicode_buffer(length + 1)
    get(i, buf, len(buf))
    return buf.value


def _rows(dll, count, convert_date):
    flags = dll.Everything_GetResultListRequestFlags()

    def date(getter, i):
        ticks = _read_uint64(getter, i)
        if ticks:
            return _format(_timestamp(ticks)) if convert_date else _legacy_date(ticks)

    # Resolve the field mask once per page, not once per cell.
    get_name = dll.Everything_GetResultFileNameW if flags & Flag.FILE_NAME else None
    get_path = dll.Everything_GetResultPathW if flags & Flag.PATH else None
    full_path = flags & Flag.FULL_PATH_AND_FILE_NAME
    get_size = dll.Everything_GetResultSize if flags & Flag.SIZE else None
    created = dll.Everything_GetResultDateCreated if flags & Flag.DATE_CREATED else None
    modified = dll.Everything_GetResultDateModified if flags & Flag.DATE_MODIFIED else None
    accessed = dll.Everything_GetResultDateAccessed if flags & Flag.DATE_ACCESSED else None
    run = dll.Everything_GetResultDateRun if flags & Flag.DATE_RUN else None
    ext = dll.Everything_GetResultExtensionW if flags & Flag.EXTENSION else None
    attributes = dll.Everything_GetResultAttributes if flags & Flag.ATTRIBUTES else None
    runs = dll.Everything_GetResultRunCount if flags & Flag.RUN_COUNT else None
    highlight = dll.Everything_GetResultHighlightedFileNameW if flags & Flag.HIGHLIGHTED_FILE_NAME else None
    location = dll.Everything_GetResultHighlightedPathW if flags & Flag.HIGHLIGHTED_PATH else None

    for i in range(count):
        name = get_name(i) if get_name else None
        path = get_path(i) if get_path else None
        full = _full_path(dll, i) if full_path and not (path and name) else None
        yield (
            name, path, full, _read_uint64(get_size, i) if get_size else None,
            date(created, i) if created else None, date(modified, i) if modified else None,
            date(accessed, i) if accessed else None, date(run, i) if run else None,
            ext(i) if ext else None, attributes(i) if attributes else None,
            bool(dll.Everything_IsFileResult(i)), bool(dll.Everything_IsFolderResult(i)),
            bool(dll.Everything_IsVolumeResult(i)), runs(i) if runs else None,
            highlight(i) if highlight else None, location(i) if location else None,
        )


class ResultSet:
    """Visible rows, with the unbounded match count in total_results."""

    def __init__(self, dll, max_results=None, convert_date=True, *, _query=None):
        if max_results is not None and index(max_results) < 0:
            raise ValueError("max_results must be non-negative")
        self._query, self._convert_date = _query, convert_date
        self._counts = None
        with SDK_LOCK:
            if _query is None:  # Direct construction reads the current SDK window.
                self._total_results = dll.Everything_GetNumResults()
                self._counts = (dll.Everything_GetTotFileResults(), dll.Everything_GetTotFolderResults())
            else:
                _query.run(0, PAGE_SIZE if max_results is None else min(PAGE_SIZE, max_results))
                self._total_results = dll.Everything_GetTotResults()
            self._length = self._total_results if max_results is None else min(self._total_results, max_results)
            count = min(PAGE_SIZE, self._length) if _query else self._length
            self._first = self._copy(dll, count)

    def _copy(self, dll, count):
        if dll.Everything_GetNumResults() < count:
            raise EverythingError("索引变化导致返回行数不足，请重新搜索")
        return tuple(_rows(dll, count, self._convert_date))

    def _select(self, indices):
        start, page = 0, self._first
        for i in indices:
            if not start <= i < start + len(page):
                start = i // PAGE_SIZE * PAGE_SIZE
                if start == 0:
                    page = self._first
                else:
                    count = min(PAGE_SIZE, len(self) - start)
                    with SDK_LOCK:
                        self._query.run(start, count)
                        page = self._copy(self._query.dll, count)
            yield FileResult(*page[i - start])

    def __len__(self):
        return self._length

    def __iter__(self):
        return self._select(range(len(self)))

    def __getitem__(self, key):
        indices = range(len(self))[key]
        if isinstance(key, slice):
            return list(self._select(indices))
        return next(self._select((indices,)))

    def to_list(self):
        return [row.to_dict() for row in self]

    @property
    def total_results(self):
        return self._total_results

    def _split_counts(self):
        if self._counts is None:
            _, files, folders = self._query.counts()
            self._counts = files, folders
        return self._counts

    @property
    def total_files(self):
        return self._split_counts()[0]

    @property
    def total_folders(self):
        return self._split_counts()[1]
