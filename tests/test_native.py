"""Read-only integration checks against a running Everything instance."""

import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from everytools import EveryTools, RequestFlag, SearchBuilder
from everytools.core import get_api, get_dll_loader

pytestmark = pytest.mark.skipif(os.name != "nt", reason="Windows SDK")


@pytest.fixture(scope="module")
def query():
    if not get_dll_loader().is_db_loaded():
        pytest.skip("Everything is not running")
    root = Path(__file__).resolve().parents[1] / "everytools"
    query = f'"{root}\\" ext:py'
    if not SearchBuilder().keywords(query).limit(1).execute().get_results():
        pytest.skip("Checkout is outside the index")
    return query


def test_metadata_and_native_path(query):
    rows = SearchBuilder().keywords(query).limit(3).execute().get_results()
    api = get_api()
    assert api.get_max() == 3
    assert api.get_num_results() == len(rows) <= 3
    for i, row in enumerate(rows):
        path = Path(row.full_path)
        assert api.get_result_full_path_name(i) == str(path)
        assert row.size == path.stat().st_size
        assert abs(row.date_modified.timestamp() - path.stat().st_mtime) < 0.001
        assert row.date_created and row.extension == "py"
    et = EveryTools()
    et.search(query)
    assert et.get_num_total_results() == rows.total_results == rows.total_files
    assert [(r["name"], r["size"]) for r in et.results(3)] == [(r.name, r.size) for r in rows]
    only = RequestFlag.FULL_PATH_AND_FILE_NAME
    assert SearchBuilder().keywords(query).request_flags(only).limit(1).execute().get_results()[0].full_path == rows[0].full_path


def test_interleaved_searches(query):
    def search(term):
        return SearchBuilder().keywords(term).limit(2).execute().get_results()
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(search, [query, query + " !ext:py"] * 8))
    assert all(rows and rows[0].extension == "py" for rows in results[::2])
    assert not any(results[1::2])
