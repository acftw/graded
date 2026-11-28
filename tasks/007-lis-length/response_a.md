This uses the classic "patience sorting" idea with binary search, which runs in O(n log n):

```cpp
#include <algorithm>
#include <iostream>
#include <vector>

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);

    int n;
    std::cin >> n;

    std::vector<int> tails;  // tails[k] = smallest tail of an increasing subsequence of length k + 1
    tails.reserve(n);

    for (int i = 0; i < n; ++i) {
        int x;
        std::cin >> x;
        auto it = std::lower_bound(tails.begin(), tails.end(), x);
        if (it == tails.end()) {
            tails.push_back(x);
        } else {
            *it = x;
        }
    }

    std::cout << tails.size() << '\n';
    return 0;
}
```

**Algorithm**

- `tails[k]` holds the smallest possible last element of a strictly increasing subsequence of length `k + 1`. This array is always sorted.
- For each number `x`, `lower_bound` finds the first tail that is `>= x`. Replacing it with `x` keeps the tails as small as possible; if there is none, `x` extends the longest subsequence.
- Using `lower_bound` (not `upper_bound`) means an equal value replaces rather than extends, which is what makes the subsequence strictly increasing.

**Complexity:** O(n log n) time and O(n) memory, which is comfortably fast for n = 200000.
