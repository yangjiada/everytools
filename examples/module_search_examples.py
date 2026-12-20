"""Combine the legacy examples with builder filters and aggregate queries."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from everytools import DateFilter, EveryTools, FileFilter, SearchBuilder, SortType
from examples.quick_start_examples import (
    demo_advanced_search as advanced_search_examples,
    demo_basic_search as basic_search_examples,
    demo_file_type_search as file_type_search_examples,
)


def search_builder_examples():
    search = (SearchBuilder().keywords("config").filter(FileFilter().with_extensions("json", "ini"))
              .sort_by(SortType.NAME_ASCENDING).limit(5).execute())
    for row in search.get_results():
        print(row.full_path, row.size, row.date_modified)


def practical_examples():
    et = EveryTools()
    for term in ("copy", "size:>100MB", "ext:py dm:today", "size:0"):
        et.search(term)
        print(term, [r["name"] for r in et.results(5, SortType.SIZE_DESCENDING)])
    rows = SearchBuilder().filter(DateFilter.today()).limit(5).execute().get_results()
    print("Modified today", rows.total_results, [row.name for row in rows])


def search_statistics():
    et = EveryTools()
    for extensions in ("py", "js", "txt;md;doc;docx;pdf", "jpg;png;gif;bmp", "zip;rar;7z"):
        et.search_ext(extensions)
        print(extensions, et.get_num_total_results())


def main():
    basic_search_examples()
    file_type_search_examples()
    advanced_search_examples()
    search_builder_examples()
    practical_examples()
    search_statistics()


if __name__ == "__main__":
    main()
