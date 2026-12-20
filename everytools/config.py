"""Legacy integer constants, derived from the SDK sort enum."""

from .constants import SortType

for _sort in SortType:
    globals()["EVERYTHING_SORT_" + _sort.name] = _sort.value
