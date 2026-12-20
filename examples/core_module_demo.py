"""Inspect search options, legacy dictionaries and SDK state."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from everytools import EveryTools, SortType
from examples import quick_start_examples as quick


class EveryToolsDemo:
    demo_basic_search = staticmethod(quick.demo_basic_search)
    demo_file_type_search = staticmethod(quick.demo_file_type_search)

    def __init__(self):
        self.et = EveryTools()
        print("Everything", self.et.version, "admin", self.et.is_admin())

    def demo_search_options(self):
        for option in ("math_case", "math_path", "whole_world", "regex"):
            self.et.search("^test" if option == "regex" else "Test", **{option: True})
            print(option, self.et.get_num_total_results())

    def demo_location_search(self):
        self.et.search_in_located(str(quick.ROOT), "*.py")
        print("Project files", self.et.get_num_total_results())

    def demo_sorting_and_filtering(self):
        self.et.search_ext("py")
        for sort in (SortType.NAME_ASCENDING, SortType.SIZE_DESCENDING, SortType.DATE_MODIFIED_DESCENDING):
            print(sort.name, [r["name"] for r in self.et.results(3, sort)])

    def demo_advanced_queries(self):
        for query in ("size:>1MB", "dm:today", "size:0", "ext:py test", "ext:json config"):
            self.et.search(query)
            print(query, self.et.get_num_total_results(), next(self.et.results(1), None))

    def demo_result_details(self):
        self.et.search("setup.py")
        for row in self.et.results(2):
            print(row, self._format_size(row["size"]))

    def _format_size(self, size_bytes):
        return "unknown" if size_bytes is None else f"{size_bytes:,} B"

    def demo_error_handling(self):
        print("Last error", self.et.get_last_error(), "DB loaded", self.et.is_db_loaded())

    def run_all_demos(self):
        for demo in (self.demo_basic_search, self.demo_search_options, self.demo_file_type_search,
                     self.demo_location_search, self.demo_sorting_and_filtering, self.demo_advanced_queries,
                     self.demo_result_details, self.demo_error_handling):
            demo()


def main():
    EveryToolsDemo().run_all_demos()


if __name__ == "__main__":
    main()
