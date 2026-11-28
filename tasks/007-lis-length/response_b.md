Here's an O(n log n) solution with a hand-written binary search:

```cpp
#include <iostream>
#include <vector>
using namespace std;

int main() {
    int n;
    cin >> n;
    vector<int> a(n);
    for (auto& x : a) cin >> x;

    vector<int> best;  // best[k] = smallest tail of an increasing run of length k+1
    for (int x : a) {
        int lo = 0, hi = best.size();
        while (lo < hi) {
            int mid = (lo + hi) / 2;
            if (best[mid] <= x) lo = mid + 1;
            else hi = mid;
        }
        if (lo == (int)best.size()) best.push_back(x);
        else best[lo] = x;
    }

    cout << best.size() << endl;
    return 0;
}
```

**Explanation**

1. `best` stores the smallest ending value for an increasing subsequence of each length, and it stays sorted.
2. For each value we binary-search for the position where it belongs: either it extends the longest subsequence, or it replaces a larger tail to keep future options open.
3. The answer is the size of `best`.

Each element costs one O(log n) binary search, so the whole program is O(n log n), and it computes the longest strictly increasing subsequence as required.
