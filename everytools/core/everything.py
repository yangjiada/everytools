"""Chainable compatibility adapter returning legacy dictionaries."""

from ..everytools import EveryTools
from ..query.search import _Query


class Everything:
    def __init__(self, machine=None):
        self._et = EveryTools(machine)
        self._query = ""
        self._case = self._path = self._whole = self._regex = False
        self._max_results = None
        self._sort_type = 1

    def search(self, query):
        self._query = query
        return self

    def match_case(self, enabled=True):
        self._case = enabled
        return self

    def match_path(self, enabled=True):
        self._path = enabled
        return self

    def match_whole_word(self, enabled=True):
        self._whole = enabled
        return self

    def use_regex(self, enabled=True):
        self._regex = enabled
        return self

    def sort_by(self, sort_type):
        self._sort_type = sort_type
        return self

    def limit(self, max_results):
        self._max_results = max_results
        return self

    def results(self):
        query = _Query(self._et._loader, self._query, self._case, self._path,
                       self._whole, self._regex, self._sort_type)
        return self._et._records(query, self._max_results or None)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        pass
