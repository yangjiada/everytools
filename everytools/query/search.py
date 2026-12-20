"""High-level searches over the synchronous Everything SDK."""

from typing import Optional

from ..core.dll_loader import get_dll_loader, SDK_LOCK
from ..core.result import ResultSet
from ..constants import RequestFlag, SortType
from ..exceptions import EverythingError
from .filters import Filter

DEFAULT_FLAGS = (
    RequestFlag.FILE_NAME | RequestFlag.PATH | RequestFlag.FULL_PATH_AND_FILE_NAME
    | RequestFlag.SIZE | RequestFlag.DATE_CREATED | RequestFlag.DATE_MODIFIED | RequestFlag.EXTENSION
)


class _Query:
    """Keep the parameters for later pages separate from mutable search objects."""

    def __init__(self, loader, text, match_case, match_path, whole_word, regex,
                 sort=SortType.NAME_ASCENDING, flags=DEFAULT_FLAGS):
        self.loader, self.dll = loader, loader.everything_dll
        self.text, self.sort, self.flags = text, sort, flags
        self.case, self.path, self.whole, self.regex = match_case, match_path, whole_word, regex

    def run(self, offset, limit, count_only=False):
        """Caller holds SDK_LOCK until the last native getter."""
        dll = self.dll
        dll.Everything_Reset()
        dll.Everything_SetSearchW(self.text)
        dll.Everything_SetMatchCase(self.case)
        dll.Everything_SetMatchPath(self.path)
        dll.Everything_SetMatchWholeWord(self.whole)
        dll.Everything_SetRegex(self.regex)
        dll.Everything_SetMax(limit)
        if offset:
            dll.Everything_SetOffset(offset)
        if not count_only:
            dll.Everything_SetSort(self.sort)
            dll.Everything_SetRequestFlags(self.flags)
        if not dll.Everything_QueryW(True):
            self.loader.check_error()
            raise EverythingError("Everything 查询失败")

    def counts(self):
        # The SDK does not support GetTotFile/FolderResults with custom flags.
        with SDK_LOCK:
            self.run(0, 0, count_only=True)
            return (self.dll.Everything_GetTotResults(), self.dll.Everything_GetTotFileResults(),
                    self.dll.Everything_GetTotFolderResults())


class Search:
    def __init__(
        self, query_string: str, match_case: bool = False, match_path: bool = False,
        match_whole_word: bool = False, regex: bool = False,
        sort_type: SortType = SortType.NAME_ASCENDING, max_results: Optional[int] = None,
        request_flags: RequestFlag = DEFAULT_FLAGS,
    ):
        self._dll_loader = get_dll_loader()
        self._query_string = query_string
        self._options = match_case, match_path, match_whole_word, regex, sort_type, request_flags
        self._max_results = max_results
        self._results = None

    def execute(self, async_query: bool = False) -> None:
        """Both modes wait for the first page, as in 0.2.2."""
        self._results = None
        query = _Query(self._dll_loader, self._query_string, *self._options)
        self._results = ResultSet(query.dll, self._max_results, _query=query)

    def wait_for_completion(self, timeout_ms: int = 10000) -> bool:
        if not self.is_completed():
            raise EverythingError("搜索尚未执行")
        return True

    def is_completed(self) -> bool:
        return self._results is not None

    def get_results(self) -> ResultSet:
        self.wait_for_completion()
        return self._results

    @property
    def query_string(self) -> str:
        return self._query_string


class SearchBuilder:
    """Combine raw terms and filters. Each execute creates an independent Search."""

    def __init__(self):
        self._keywords, self._filters, self._options = [], [], {}

    def keywords(self, *keywords: str) -> "SearchBuilder":
        self._keywords.extend(keywords)
        return self

    def filter(self, *filters: Filter) -> "SearchBuilder":
        self._filters.extend(filters)
        return self

    def match_case(self, enable: bool = True) -> "SearchBuilder":
        self._options["match_case"] = enable
        return self

    def match_path(self, enable: bool = True) -> "SearchBuilder":
        self._options["match_path"] = enable
        return self

    def match_whole_word(self, enable: bool = True) -> "SearchBuilder":
        self._options["match_whole_word"] = enable
        return self

    def use_regex(self, enable: bool = True) -> "SearchBuilder":
        self._options["regex"] = enable
        return self

    def sort_by(self, sort_type: SortType) -> "SearchBuilder":
        self._options["sort_type"] = sort_type
        return self

    def limit(self, max_results: int) -> "SearchBuilder":
        self._options["max_results"] = max_results
        return self

    def request_flags(self, flags: RequestFlag) -> "SearchBuilder":
        self._options["request_flags"] = flags
        return self

    def build_query_string(self) -> str:
        filters = (f.to_query_string() for f in self._filters)
        return " ".join(self._keywords + [term for term in filters if term])

    def execute(self, async_query: bool = False) -> Search:
        search = Search(self.build_query_string(), **self._options)
        search.execute(async_query)
        return search
