"""
Section 2, Task 5 -- comparison-counting benchmark.

Generates synthetic in-memory task dictionaries (same fields the real
endpoints operate on: title, priority, due_date) at three sizes, and
runs the counting wrappers against them. Prints results and also saves
them to benchmark_results.txt for the README.

Usage:
    python3 benchmark.py
"""
import random
import string

from app.algorithms import insertion_sort_count, binary_search_count, linear_search_count

SIZES = [10, 500, 3000]
PRIORITIES = ["low", "medium", "high"]
RANK = {"low": 1, "medium": 2, "high": 3}


def make_tasks(n):
    tasks = []
    for i in range(n):
        title = "".join(random.choices(string.ascii_lowercase, k=8)) + f"-{i}"
        priority = random.choice(PRIORITIES)
        tasks.append(
            {
                "title": title,
                "priority": priority,
                "priority_rank": RANK[priority],
                "due_date": random.choice(["today", "tomorrow", None, "next friday"]),
            }
        )
    return tasks


def run_benchmark():
    lines = []
    lines.append(f"{'size':>6} | {'insertion_sort_count':>21} | {'binary_search_count':>20} | {'linear_search_count':>20}")
    lines.append("-" * 80)

    for n in SIZES:
        tasks = make_tasks(n)

        # insertion_sort_count -- sort by priority_rank
        sort_input = [dict(t) for t in tasks]
        sort_comparisons = insertion_sort_count(sort_input, "priority_rank")

        # binary_search_count -- search for a title known to exist (pick middle element after sort)
        search_index = [{"title": t["title"]} for t in tasks]
        insertion_sort_count(search_index, "title")  # sort first, required for binary search
        target_title = search_index[len(search_index) // 2]["title"]
        binary_result = binary_search_count(search_index, target_title, "title")

        # linear_search_count -- search the unsorted index for the same target
        unsorted_index = [{"title": t["title"]} for t in tasks]
        linear_result = linear_search_count(unsorted_index, target_title, "title")

        lines.append(
            f"{n:>6} | {sort_comparisons:>21} | {binary_result['comparison_count']:>20} | {linear_result['comparison_count']:>20}"
        )

    output = "\n".join(lines)
    print(output)
    with open("benchmark_results.txt", "w") as f:
        f.write(output + "\n")


if __name__ == "__main__":
    run_benchmark()
