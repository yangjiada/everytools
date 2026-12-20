"""Windows Everything SDK search and query builders."""

__version__ = "0.2.3"
__author__ = "Jan Yang"
__email__ = "yang.jiada@foxmail.com"

from .constants import SortType, RequestFlag, ErrorCode
from .everytools import EveryTools
from .exceptions import EverythingError
from .query import Search, SearchBuilder, FileFilter, FolderFilter
from .query.filters import Filter, SizeFilter, DateFilter, MediaFilter, DocumentFilter

__all__ = [
    "EveryTools", "Search", "SearchBuilder", "Filter", "FileFilter", "FolderFilter",
    "DateFilter", "MediaFilter", "DocumentFilter", "SizeFilter", "SortType",
    "RequestFlag", "ErrorCode", "EverythingError",
]
