"""Composable Everything search terms. Sizes use bytes."""

from abc import ABC, abstractmethod


class Filter(ABC):
    @abstractmethod
    def to_query_string(self) -> str:
        """Render a term or the empty string for an inactive filter."""


def _range(prefix, low, high):
    if low is None:
        return "" if high is None else f"{prefix}:<{high}"
    return f"{prefix}:>{low}" if high is None else f"{prefix}:{low}..{high}"


class SizeFilter(Filter):
    def __init__(self):
        self._min_size = self._max_size = None

    def larger_than(self, size: int):
        self._min_size = size
        return self

    def smaller_than(self, size: int):
        self._max_size = size
        return self

    def between(self, min_size: int, max_size: int):
        self._min_size, self._max_size = min_size, max_size
        return self

    def larger_than_mb(self, size_mb: float):
        return self.larger_than(int(size_mb * 1024**2))

    def smaller_than_mb(self, size_mb: float):
        return self.smaller_than(int(size_mb * 1024**2))

    def larger_than_gb(self, size_gb: float):
        return self.larger_than(int(size_gb * 1024**3))

    def smaller_than_gb(self, size_gb: float):
        return self.smaller_than(int(size_gb * 1024**3))

    def to_query_string(self) -> str:
        return _range("size", self._min_size, self._max_size)


class FileFilter(SizeFilter):
    def __init__(self):
        super().__init__()
        self._extensions = set()
        self._content = None
        self._duplicates = False

    def with_extensions(self, *extensions: str):
        self._extensions.update(ext.lstrip(".") for ext in extensions)
        return self

    def with_size_range(self, min_size=None, max_size=None):
        return self.between(min_size, max_size)

    def with_content(self, content: str):
        self._content = content
        return self

    def duplicates_only(self, enable: bool = True):
        self._duplicates = enable
        return self

    def to_query_string(self) -> str:
        parts = []
        if self._extensions:
            parts.append("ext:" + ";".join(sorted(self._extensions)))
        parts.append(super().to_query_string())
        if self._content:
            content = self._content.replace('"', '\\"')
            parts.append(f'content:"{content}"')
        if self._duplicates:
            parts.append("dupe:")
        return " ".join(filter(None, parts))

    def _preset(self, groups, kind):
        for key, extensions in groups.items():
            if kind in (key, "all"):
                self.with_extensions(*extensions.split())


class MediaFilter(FileFilter):
    def __init__(self, media_type: str = "all"):
        super().__init__()
        self._preset({
            "audio": "mp3 wav flac aac ogg wma m4a aiff alac ape midi mid",
            "video": "mp4 avi mkv mov wmv flv webm m4v mpg mpeg 3gp ts",
            "image": "jpg jpeg png gif bmp tiff webp raw svg psd ai ico",
        }, media_type)


class DocumentFilter(FileFilter):
    def __init__(self, doc_type: str = "all"):
        super().__init__()
        self._preset({
            "office": "doc docx xls xlsx ppt pptx odt ods odp rtf dotx",
            "pdf": "pdf",
            "text": "txt md json xml html htm csv log ini cfg conf",
        }, doc_type)


class FolderFilter(Filter):
    def __init__(self):
        self._empty = False
        self._min_items = self._max_items = None

    def empty_only(self, enable: bool = True):
        self._empty = enable
        return self

    def with_items_count(self, min_items=None, max_items=None):
        self._min_items, self._max_items = min_items, max_items
        return self

    def to_query_string(self) -> str:
        count = _range("childcount", self._min_items, self._max_items)
        return " ".join(filter(None, ("folder:", "empty:" if self._empty else "", count)))


class DateFilter(Filter):
    def __init__(self):
        self._prefix = "dm"
        self._start_date = self._end_date = None

    def by_created_date(self):
        self._prefix = "dc"
        return self

    def by_modified_date(self):
        self._prefix = "dm"
        return self

    def by_accessed_date(self):
        self._prefix = "da"
        return self

    def in_range(self, start_date=None, end_date=None):
        return self.after(start_date).before(end_date)

    def after(self, date):
        self._start_date = date
        return self

    def before(self, date):
        self._end_date = date
        return self

    def modified_after(self, date: str):
        return self.by_modified_date().after(date)

    def created_after(self, date: str):
        return self.by_created_date().after(date)

    @classmethod
    def today(cls):
        return cls().after("today")

    @classmethod
    def yesterday(cls):
        return cls().after("yesterday")

    @classmethod
    def this_week(cls):
        return cls().after("thisweek")

    @classmethod
    def last_week(cls):
        return cls().after("lastweek")

    def to_query_string(self) -> str:
        if self._end_date is None and self._start_date in ("today", "yesterday", "thisweek", "lastweek"):
            return f"{self._prefix}:{self._start_date}"
        return _range(self._prefix, self._start_date, self._end_date)
