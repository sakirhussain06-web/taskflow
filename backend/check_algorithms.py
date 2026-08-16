"""
Section 2, Task 7 -- plain if/else checks (no assert/pytest/unittest).

Run:
    python3 check_algorithms.py
"""
from app.algorithms import (
    insertion_sort,
    binary_search,
    linear_search,
    insertion_sort_count,
    binary_search_count,
    linear_search_count,
)


def check(case_name, result, expected):
    if result == expected:
        print(f"PASS: {case_name}")
    else:
        print(f"FAIL: {case_name} - expected {expected}, got {result}")


def run_checks():
    # --- insertion_sort on empty list ---
    empty = []
    insertion_sort(empty, "v")
    check("insertion_sort empty list stays empty", empty, [])

    # --- insertion_sort on single-element list ---
    single = [{"v": 42}]
    insertion_sort(single, "v")
    check("insertion_sort single-element list unchanged", single, [{"v": 42}])

    # --- binary_search: first, last, middle of a sorted distinct list ---
    sorted_records = [{"id": i, "v": i} for i in range(1, 8)]  # v = 1..7
    check("binary_search finds first index", binary_search(sorted_records, 1, "v"), 0)
    check("binary_search finds last index", binary_search(sorted_records, 7, "v"), 6)
    check("binary_search finds middle index", binary_search(sorted_records, 4, "v"), 3)

    # --- binary_search: absent target ---
    check("binary_search returns not-found for absent value", binary_search(sorted_records, 99, "v"), -1)

    # --- insertion_sort_count on a small hand-checkable list ---
    small = [{"v": 3}, {"v": 1}, {"v": 2}]
    count = insertion_sort_count(small, "v")
    is_sorted = [r["v"] for r in small] == [1, 2, 3]
    check("insertion_sort_count leaves list correctly sorted", is_sorted, True)
    check(
        "insertion_sort_count returns int > 0",
        (type(count) == int and count > 0),
        True,
    )

    # --- binary_search_count on a sorted list, known index ---
    known = [{"v": i} for i in range(1, 6)]  # v = 1..5, index of v=3 is 2
    result = binary_search_count(known, 3, "v")
    check(
        "binary_search_count returns correct index and positive comparison_count",
        (result["index"] == 2 and isinstance(result["comparison_count"], int) and result["comparison_count"] > 0),
        True,
    )

    # --- linear_search_count for an absent value ---
    unsorted = [{"v": 5}, {"v": 1}, {"v": 9}, {"v": 3}]
    result2 = linear_search_count(unsorted, 999, "v")
    check(
        "linear_search_count absent value: index=-1 and comparison_count=len(list)",
        (result2["index"] == -1 and result2["comparison_count"] == len(unsorted)),
        True,
    )


if __name__ == "__main__":
    run_checks()
