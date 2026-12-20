"""Offline model of one process-wide result list, including a failing native getter."""

from datetime import datetime
from types import SimpleNamespace

import pytest
from hypothesis import given, strategies as st

from everytools import (
    DateFilter, EveryTools, EverythingError, FileFilter, FolderFilter, RequestFlag as F,
    Search, SearchBuilder, SizeFilter, SortType,
)
from everytools.core import dll_loader, result
from everytools.core.everything import Everything
from everytools.exceptions import ERROR_CODE_TO_EXCEPTION, IPCError, raise_for_error_code
from everytools.utils.time_utils import (
    MAX_WINDOWS_TICKS, WINDOWS_TICKS_TO_POSIX_EPOCH as EPOCH, datetime_to_filetime,
    filetime_to_datetime, filetime_to_timestamp,
)

EXT = st.text("abcXYZ123中文", min_size=1, max_size=8)
SIZES = st.lists(st.one_of(st.sampled_from([0, None, MAX_WINDOWS_TICKS]), st.integers(0, 2**63 - 1)), max_size=20)
DEFAULT = F.FILE_NAME | F.PATH | F.FULL_PATH_AND_FILE_NAME | F.SIZE | F.DATE_CREATED | F.DATE_MODIFIED | F.EXTENSION


class SDK:
    """Only supports the fields in DEFAULT. A missing value leaves the buffer untouched."""

    def __init__(self, sizes, seconds):
        self.sizes, self.seconds, self.calls = sizes, seconds, []
        self.failed = False

    def Everything_Reset(self):
        self.offset, self.limit, self.flags, self.sort = 0, 2**32 - 1, 3, 1

    def __getattr__(self, name):
        if name.startswith("Everything_Set"):
            field = {"SearchW": "text", "Max": "limit", "Offset": "offset",
                     "RequestFlags": "flags", "Sort": "sort"}.get(name[14:], name[14:])
            return lambda value: setattr(self, field, value)
        raise AttributeError(name)

    def Everything_QueryW(self, wait):
        assert wait
        self.calls.append((self.text, self.offset, self.limit, self.flags, self.sort))
        return not self.failed

    def Everything_GetTotResults(self):
        return len(self.sizes)

    def Everything_GetTotFileResults(self):
        assert self.flags == 3
        return len(self.sizes)

    def Everything_GetTotFolderResults(self):
        assert self.flags == 3
        return 0

    def Everything_GetNumResults(self):
        return min(len(self.sizes) - self.offset, self.limit)

    def Everything_GetResultListRequestFlags(self):
        return self.flags

    def Everything_GetResultFileNameW(self, i):
        assert 0 <= i < self.Everything_GetNumResults()
        return f"{self.text}-{self.offset + i}"

    def Everything_GetResultPathW(self, i):
        return "C:\\目录"

    def Everything_GetResultExtensionW(self, i):
        assert self.flags & F.EXTENSION
        return self.text[4:].split(" ")[0]

    def Everything_GetResultSize(self, i, out):
        assert self.flags & F.SIZE
        value = self.sizes[self.offset + i]
        if value is None:
            return False
        out.value = value
        return True

    def Everything_GetResultDateCreated(self, i, out):
        assert self.flags & F.DATE_CREATED
        out.value = EPOCH + self.seconds * 10_000_000
        return True

    def Everything_GetResultDateModified(self, i, out):
        assert self.flags & F.DATE_MODIFIED
        out.value = EPOCH + (self.seconds + 1) * 10_000_000
        return True

    def Everything_IsFileResult(self, i):
        return 1

    def Everything_IsFolderResult(self, i):
        return 0

    Everything_IsVolumeResult = Everything_IsFolderResult


@pytest.fixture(autouse=True)
def fake(monkeypatch):
    loader = SimpleNamespace(machine=64, version="test", major_version=1, minor_version=0,
                             revision=0, build_number=0, everything_dll=SDK([], 1),
                             check_error=lambda: raise_for_error_code(2))
    monkeypatch.setattr(dll_loader, "_dll_loader_instance", loader)
    monkeypatch.setattr(result, "PAGE_SIZE", 4)


@given(EXT, st.text(max_size=30), SIZES, st.integers(0, 21))
def test_legacy_extension_and_empty_iterator(ext, keyword, sizes, limit):
    """ca396a5, 30f3e20. The old max_num=0 means unlimited."""
    et = EveryTools()
    sdk = et.everything_dll
    sdk.sizes = sizes
    sdk.calls.clear()
    et.search_ext(ext=ext, keywords=keyword)
    assert et.get_search_keyword() == f"ext:{ext} {keyword}"
    assert et.get_num_total_results() == et.get_num_total_file() == len(sizes)
    rows = et.results(max_num=limit)
    assert iter(rows) is rows
    output = list(rows)
    assert [r["file_extension"] for r in output] == [ext] * len(sizes[:limit or None])
    assert [r["size"] for r in output] == [None if x == MAX_WINDOWS_TICKS else x for x in sizes[:limit or None]]
    assert sdk.calls[0][2] == 0 and (sizes or len(sdk.calls) == 1)
    assert all(r["created_date"] == datetime.fromtimestamp(1).strftime("%Y-%m-%d %H:%M:%S") for r in output)


@given(SIZES, st.integers(1, 2**31), st.one_of(st.none(), st.integers(0, 22)), st.booleans())
def test_default_fields_pages_and_isolation(sizes, seconds, limit, async_query):
    """82765c7. Both constructors request all default fields, including real zero sizes."""
    sdk = dll_loader.get_dll_loader().everything_dll
    sdk.sizes, sdk.seconds, sdk.failed = sizes, seconds, False
    direct = Search("first", max_results=limit)
    assert not direct.is_completed()
    with pytest.raises(EverythingError):
        direct.get_results()
    direct.execute(async_query)
    assert sdk.calls[-1] == ("first", 0, min(4, limit) if limit is not None else 4, DEFAULT, 1)
    assert direct.wait_for_completion()
    first = direct.get_results()
    builder = SearchBuilder().keywords("second").limit(limit).execute().get_results()
    assert sdk.calls[-1][3] == DEFAULT
    assert first.total_results == first.total_files == len(sizes)
    assert first.total_folders == 0
    assert len(first) == len(builder) == len(sizes[:limit])
    for rows, term in ((first, "first"), (builder, "second")):
        sdk.calls.clear()
        data = rows.to_list()
        assert [r["name"] for r in data] == [f"{term}-{i}" for i in range(len(rows))]
        assert [r["size"] for r in data] == [None if x == MAX_WINDOWS_TICKS else x for x in sizes[:limit]]
        assert all(r["date_created"] == datetime.fromtimestamp(seconds) and
                   r["date_modified"] == datetime.fromtimestamp(seconds + 1) for r in data)
        assert [c[1] for c in sdk.calls] == list(range(4, len(rows), 4))
        assert all(c[3] == DEFAULT for c in sdk.calls)
        assert [r.to_dict() for r in rows[::-2]] == data[::-2]
    direct._query_string = "third"
    direct.execute()
    assert direct.get_results() is not first
    sdk.failed = True
    with pytest.raises(IPCError):
        direct.execute()
    assert not direct.is_completed()
    sdk.failed = False
    direct.execute()
    assert direct.is_completed()


@given(st.integers(0, 15), st.sampled_from(list(SortType)), st.booleans())
def test_flag_projection_and_options(bits, sort, enable):
    sdk = dll_loader.get_dll_loader().everything_dll
    sdk.sizes = [0]
    flags = F.FILE_NAME | F.PATH | F(bits << 3)
    row = (SearchBuilder().keywords("test").sort_by(sort).match_path(enable).use_regex(enable)
           .match_whole_word(enable).match_case(enable).request_flags(flags).limit(1).execute().get_results()[0])
    assert sdk.calls[-1] == ("test", 0, 1, flags, sort)
    assert (sdk.MatchCase, sdk.MatchPath, sdk.MatchWholeWord, sdk.Regex) == (enable,) * 4
    for bit, value in enumerate([row.extension, row.size, row.date_created, row.date_modified]):
        assert (value is not None) == bool(bits & (1 << bit))
    with Everything() as et:
        assert next(et.search("x").limit(1).results())["name"] == "x-0"


@given(st.sampled_from(["today", "yesterday", "this_week", "last_week"]),
       st.sampled_from(["modified", "created", "accessed"]), EXT)
def test_relative_dates(method, field, keyword):
    """1541e17. Every shortcut is independent and retains the date column."""
    shortcut = getattr(DateFilter, method)
    date = getattr(shortcut(), "by_" + field + "_date")()
    token = method.replace("_", "")
    assert shortcut().to_query_string() == "dm:" + token
    assert SearchBuilder().keywords(keyword).filter(date).build_query_string() == f"{keyword} d{field[0]}:{token}"


@given(st.lists(EXT, min_size=1), st.integers(0, 2**48), st.integers(0, 2**48))
def test_composed_filters(exts, low, high):
    f = FileFilter().with_extensions(*exts).with_extensions(*("." + e for e in exts))
    size = SizeFilter().larger_than(low).smaller_than(high)
    assert f.with_size_range(low, high).to_query_string() == "ext:" + ";".join(sorted(set(exts))) + f" size:{low}..{high}"
    assert size.to_query_string() == f"size:{low}..{high}"
    assert FolderFilter().with_items_count(low, high).to_query_string() == f"folder: childcount:{low}..{high}"
    assert SizeFilter().smaller_than_gb(high).to_query_string() == f"size:<{high * 1024**3}"


@given(st.integers(1, 2**31), st.binary(max_size=7))
def test_filetime(seconds, malformed):
    raw = datetime_to_filetime(seconds)
    assert filetime_to_timestamp(raw) == seconds
    assert filetime_to_datetime(raw) == datetime.fromtimestamp(seconds)
    assert datetime_to_filetime(filetime_to_datetime(raw)) == raw
    for invalid in (malformed, bytes(8), datetime_to_filetime(None), datetime_to_filetime(0)):
        assert filetime_to_timestamp(invalid) is filetime_to_datetime(invalid) is None


@given(st.integers(0, 15), st.sampled_from(list(SortType)))
def test_sdk_constants(code, sort):
    from everytools import config
    assert getattr(config, "EVERYTHING_SORT_" + sort.name) == sort.value
    if code:
        with pytest.raises(ERROR_CODE_TO_EXCEPTION.get(code, EverythingError)):
            raise_for_error_code(code)
    else:
        assert raise_for_error_code(code) is None


@given(EXT, EXT, st.integers(1, 15))
def test_legacy_iterator_captures_query(a, b, count):
    et = EveryTools()
    et.everything_dll.sizes = [0] * count
    et.search_ext(a)
    pending = et.results()
    et.search_ext(b)
    assert [r["file_extension"] for r in pending] == [a] * count

def test_every_window_around_page_boundaries():
    sdk = dll_loader.get_dll_loader().everything_dll
    for n in range(11):
        sdk.sizes = list(range(n))
        for limit in [None, *range(12)]:
            rows = SearchBuilder().keywords("x").limit(limit).execute().get_results()
            expected = sdk.sizes[:limit]
            assert [row.size for row in rows] == expected
            assert [row.size for row in rows[::-1]] == expected[::-1]
            if expected:
                rows[0].size = 100
                assert rows[0].size == 0
            with pytest.raises(IndexError):
                rows[len(rows)]
