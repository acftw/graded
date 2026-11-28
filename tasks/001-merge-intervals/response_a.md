Here's a clean way to do it: sort the intervals by their start, then sweep through them once, extending the current interval whenever the next one overlaps it.

```python
def merge_intervals(intervals):
    if not intervals:
        return []

    intervals.sort(key=lambda x: x[0])
    merged = [list(intervals[0])]

    for start, end in intervals[1:]:
        if start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])

    return merged
```

**How it works**

1. Sorting by start means any interval that overlaps the current one must come right after it.
2. For each interval, if its start is at or before the end of the last merged interval, the two overlap (this includes intervals that just touch), so we extend the end.
3. Otherwise there is a gap, and the interval starts a new group.

**Complexity:** sorting is O(n log n) and the sweep is O(n), so the total is O(n log n) time, with O(n) extra space for the result.

```text
>>> merge_intervals([[1, 3], [2, 6], [8, 10], [15, 18]])
[[1, 6], [8, 10], [15, 18]]
```
