"""Run from the checkout with python examples/quick_start_examples.py."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from everytools import EveryTools, SortType

ROOT = Path(__file__).resolve().parents[1]


def demo_basic_search():
    et = EveryTools()
    et.search("python")
    print(et.get_search_keyword(), et.get_num_total_results(), et.get_num_total_file(), et.get_num_total_folder())
    for row in et.results(max_num=5):
        print(row["path"], row["name"], row["size"])


def demo_file_type_search():
    et = EveryTools()
    for search in (et.search_audio, et.search_zip, et.search_doc, et.search_exe,
                   et.search_pic, et.search_video, et.search_folder):
        search()
        print(search.__name__, et.get_num_total_results())
    et.search_ext("py", "test")
    print("Python tests", et.get_num_total_results())


def demo_advanced_search():
    et = EveryTools()
    et.search_in_located(str(ROOT), "test")
    print("Project tests", et.get_num_total_results())
    et.search("size:>1MB")
    for row in et.results(3, SortType.SIZE_DESCENDING):
        print(row["name"], row["size"])


def demo_practical_usage():
    et = EveryTools()
    for term in ("config", "ext:log", "ext:tmp;temp"):
        et.search(term)
        print(term, et.get_num_total_results(), [r["name"] for r in et.results(3)])


def main():
    demo_basic_search()
    demo_file_type_search()
    demo_advanced_search()
    demo_practical_usage()


if __name__ == "__main__":
    main()
