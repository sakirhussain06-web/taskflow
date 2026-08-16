"""
Section 2 -- Integrated Algorithms Engine.

Hand-rolled sorting and searching. No built-in sorted()/list.sort() is
used anywhere in this module or by the endpoints that call it.
"""
from typing import List, Dict, Any, Union

NOT_FOUND = -1  # documented sentinel used by binary_search / linear_search


# ---------------------------------------------------------------------------
# Task 1: insertion sort (in place)
# ---------------------------------------------------------------------------
def insertion_sort(records: List[Dict[str, Any]], key: str) -> None:
    """
    Sorts `records` in place, ascending by record[key].
    Standard insertion-sort: starting from the second element, compare
    against previous elements and shift them right to make room.
    """
    for i in range(1, len(records)):
        current = records[i]
        j = i - 1
        while j >= 0 and records[j][key] > current[key]:
            records[j + 1] = records[j]
            j -= 1
        records[j + 1] = current


# ---------------------------------------------------------------------------
# Task 2: binary search (list must already be sorted by key)
# ---------------------------------------------------------------------------
def binary_search(
    sorted_records: List[Dict[str, Any]], target_value: Any, key: str
) -> Union[int, int]:
    low, high = 0, len(sorted_records) - 1
    while low <= high:
        mid = (low + high) // 2
        mid_value = sorted_records[mid][key]
        if mid_value == target_value:
            return mid
        elif mid_value < target_value:
            low = mid + 1
        else:
            high = mid - 1
    return NOT_FOUND


# ---------------------------------------------------------------------------
# Task 3: linear search baseline
# ---------------------------------------------------------------------------
def linear_search(
    records: List[Dict[str, Any]], target_value: Any, key: str
) -> Union[int, int]:
    for i, record in enumerate(records):
        if record[key] == target_value:
            return i
    return NOT_FOUND


# ---------------------------------------------------------------------------
# Task 5: comparison-counting wrappers (same logic, instrumented)
# ---------------------------------------------------------------------------
def insertion_sort_count(records: List[Dict[str, Any]], key: str) -> int:
    """Sorts records in place exactly as insertion_sort does; returns
    ONLY the integer comparison count."""
    comparisons = 0
    for i in range(1, len(records)):
        current = records[i]
        j = i - 1
        while j >= 0:
            comparisons += 1
            if records[j][key] > current[key]:
                records[j + 1] = records[j]
                j -= 1
            else:
                break
        records[j + 1] = current
    return comparisons


def binary_search_count(
    sorted_records: List[Dict[str, Any]], target_value: Any, key: str
) -> Dict[str, int]:
    comparisons = 0
    low, high = 0, len(sorted_records) - 1
    index = NOT_FOUND
    while low <= high:
        mid = (low + high) // 2
        comparisons += 1
        mid_value = sorted_records[mid][key]
        if mid_value == target_value:
            index = mid
            break
        elif mid_value < target_value:
            low = mid + 1
        else:
            high = mid - 1
    return {"index": index, "comparison_count": comparisons}


def linear_search_count(
    records: List[Dict[str, Any]], target_value: Any, key: str
) -> Dict[str, int]:
    comparisons = 0
    index = NOT_FOUND
    for i, record in enumerate(records):
        comparisons += 1
        if record[key] == target_value:
            index = i
            break
    return {"index": index, "comparison_count": comparisons}
